from datetime import date
import os
from pathlib import Path
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from collector import RawOffer, collect_offers
from config import (
    BATCH_SIZE,
    MAX_DESCRIPTION_CHARS,
    MIN_SCORE,
    MODEL_NAME,
    NUM_QUERIES,
    PROFILE_PATH,
)
from notifier import notify_discord
from storage import (
    RejectedOffer,
    SavedOffer,
    append_offers,
    append_rejected,
    load_all_seen_keys,
)

PLACEHOLDER_KEYS = {
    "paste_your_google_ai_studio_api_key_here",
    "wklej_tutaj_swoj_klucz_z_google_ai_studio",
}

PLANNER_INSTRUCTION = (
    "You are a technical career search planner. "
    "Given a candidate profile, generate concise, high-signal job board search queries "
    "tailored for LinkedIn and Indeed. Focus strictly on internships/student roles."
)

EVALUATOR_INSTRUCTION = (
    "You are a strict technical internship evaluator. "
    "Evaluate each candidate job listing against the candidate profile based on its full description.\n"
    "Rules:\n"
    "- Set is_internship=False or score <= 2 for Mid/Senior/Lead roles, non-internship full-time jobs, "
    "PhD-only roles when the candidate is a Bachelor's student, pure manual BI/reporting roles if the candidate "
    "targets quantitative/engineering/modelling work\n"
    "- Give high scores (4-5) to genuine internships in the candidate's target fields (Quant, Risk Modelling, "
    "Data Science, Machine Learning, Data Engineering) in the preferred location or remote in Poland.\n"
    "- Never invent details not present in the listing."
)


class SearchQuery(BaseModel):
    search_term: str = Field(
        description="Short 2-4 word job board query, e.g. 'Quantitative Intern'"
    )
    location: str = Field(
        description="City and country or country, e.g. 'Krakow, Poland' or 'Poland'"
    )


class SearchPlan(BaseModel):
    queries: list[SearchQuery]


class OfferEvaluation(BaseModel):
    offer_id: int = Field(description="Exact integer ID of the offer from the prompt")
    is_internship: bool = Field(
        description="True only if this is genuinely an internship / student / entry-level intern role"
    )
    score: int = Field(
        ge=1,
        le=5,
        description="Fit score from 1 (poor) to 5 (excellent) against the candidate profile",
    )
    work_mode: str = Field(description="One of: On-site, Hybrid, Remote, Unknown")
    reason: str = Field(
        description="Concise 1-2 sentence explanation of why it fits or does not fit the profile"
    )


class EvaluationBatch(BaseModel):
    evaluations: list[OfferEvaluation]


def get_client() -> genai.Client:
    """Load GEMINI_API_KEY from .env and return a configured Gemini client."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key in PLACEHOLDER_KEYS:
        raise SystemExit(
            "Missing API key! Open the .env file and paste your Google AI Studio key "
            "after the equals sign in GEMINI_API_KEY=..."
        )
    return genai.Client(api_key=api_key)


def load_profile(path: Path = PROFILE_PATH) -> str:
    """Read the user's professional context from profile.md."""
    if not path.exists():
        raise SystemExit(f"Profile file not found: {path}")
    content = path.read_text(encoding="utf-8").strip()
    if not content:
        raise SystemExit(f"Profile file is empty: {path}")
    return content


def _parse_structured(response, schema_cls):
    """Extract a validated Pydantic object from a structured Gemini response."""
    if response.parsed is not None:
        return response.parsed
    return schema_cls.model_validate_json(response.text)


def plan_search_queries(client: genai.Client, profile: str) -> list[tuple[str, str]]:
    """Use Gemini to generate targeted (search_term, location) queries from profile.md."""
    prompt = (
        f"Generate exactly {NUM_QUERIES} diverse, short job board search queries (2-4 words each) "
        "for LinkedIn and Indeed based on the candidate profile below.\n"
        "Cover the main target role families and include both the preferred city and broader country "
        "(for remote/nationwide internships).\n\n"
        "=== CANDIDATE PROFILE ===\n"
        f"{profile}"
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=PLANNER_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=SearchPlan,
        ),
    )

    plan: SearchPlan = _parse_structured(response, SearchPlan)
    unique_queries: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for q in plan.queries:
        term = q.search_term.strip()
        loc = q.location.strip()
        key = (term.lower(), loc.lower())
        if term and loc and key not in seen:
            seen.add(key)
            unique_queries.append((term, loc))

    return unique_queries[:NUM_QUERIES]


def _format_offer_for_prompt(offer_id: int, offer: RawOffer) -> str:
    """Format a RawOffer cleanly for the evaluator batch prompt."""
    desc = offer.description[:MAX_DESCRIPTION_CHARS].strip()
    if len(offer.description) > MAX_DESCRIPTION_CHARS:
        desc += "\n[... description truncated ...]"
    if not desc:
        desc = (
            "[Full description unavailable — evaluate cautiously based on title, "
            "company, and location, and mention this in reason]"
        )

    return (
        f"--- OFFER ID: {offer_id} ---\n"
        f"Title: {offer.title}\n"
        f"Company: {offer.company}\n"
        f"Location: {offer.location}\n"
        f"Posted: {offer.date_posted or 'unknown'}\n"
        f"Source: {offer.source}\n"
        f"Description:\n{desc}\n"
    )


def evaluate_offers(
    client: genai.Client,
    profile: str,
    offers: list[RawOffer],
) -> tuple[list[SavedOffer], list[RejectedOffer]]:
    """Evaluate raw offers in batches against profile.md and split into matched and rejected."""
    today = date.today().isoformat()
    matched: list[SavedOffer] = []
    rejected: list[RejectedOffer] = []

    for start in range(0, len(offers), BATCH_SIZE):
        batch = offers[start : start + BATCH_SIZE]
        batch_num = (start // BATCH_SIZE) + 1
        total_batches = (len(offers) + BATCH_SIZE - 1) // BATCH_SIZE
        print(f"Evaluating batch {batch_num}/{total_batches} ({len(batch)} offers)...")

        offers_block = "\n".join(
            _format_offer_for_prompt(i, offer) for i, offer in enumerate(batch)
        )
        prompt = (
            f"Today's date is {today}.\n"
            "Evaluate every offer below against the candidate profile. "
            "Return an evaluation for each offer_id.\n\n"
            "=== CANDIDATE PROFILE ===\n"
            f"{profile}\n\n"
            "=== OFFERS TO EVALUATE ===\n"
            f"{offers_block}"
        )

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=EVALUATOR_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=EvaluationBatch,
            ),
        )

        result: EvaluationBatch = _parse_structured(response, EvaluationBatch)
        seen_batch_ids: set[int] = set()

        for ev in result.evaluations:
            if not (0 <= ev.offer_id < len(batch)) or ev.offer_id in seen_batch_ids:
                continue
            seen_batch_ids.add(ev.offer_id)

            raw = batch[ev.offer_id]
            if not ev.is_internship or ev.score < MIN_SCORE:
                rejected.append(
                    RejectedOffer(
                        date_checked=today,
                        title=raw.title,
                        company=raw.company,
                        url=raw.job_url,
                    )
                )
                continue

            matched.append(
                SavedOffer(
                    date_added=today,
                    date_posted=raw.date_posted,
                    score=ev.score,
                    title=raw.title,
                    company=raw.company,
                    location=raw.location,
                    work_mode=ev.work_mode,
                    reason=ev.reason.strip(),
                    url=raw.job_url,
                    source=raw.source,
                )
            )

    matched.sort(key=lambda o: (o.score, o.date_posted), reverse=True)
    return matched, rejected


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    client = get_client()
    profile = load_profile()

    print(f"Step 1: Planning search queries from {PROFILE_PATH} using {MODEL_NAME}...")
    queries = plan_search_queries(client, profile)
    if not queries:
        raise SystemExit("Planner did not return any search queries.")

    print("Planned queries:")
    for i, (term, loc) in enumerate(queries, start=1):
        print(f"  {i}. '{term}' in '{loc}'")

    print("\nStep 2: Collecting recent offers from job boards...")
    raw_offers = collect_offers(queries=queries)

    seen_urls, seen_pairs = load_all_seen_keys()
    unseen_offers: list[RawOffer] = []
    skipped_seen = 0

    for offer in raw_offers:
        url = offer.job_url.strip()
        pair = (offer.title.strip().lower(), offer.company.strip().lower())
        if (url and url in seen_urls) or (offer.title.strip() and offer.company.strip() and pair in seen_pairs):
            skipped_seen += 1
            continue
        unseen_offers.append(offer)

    print(
        f"\nCollected {len(raw_offers)} unique offers "
        f"({skipped_seen} already in offers.csv/rejected.csv, {len(unseen_offers)} new to evaluate)."
    )

    if not unseen_offers:
        print("No new offers to evaluate today.")
        return

    print("\nStep 3: Evaluating full descriptions with Gemini...")
    matched, rejected = evaluate_offers(client, profile, unseen_offers)

    added_offers = append_offers(matched)
    added_count = len(added_offers)
    rejected_saved = append_rejected(rejected)
    rejected_count = len(unseen_offers) - len(matched)
    print(
        f"\nDone! Evaluated {len(unseen_offers)} new offers -> "
        f"{len(matched)} matched (score >= {MIN_SCORE}), {rejected_count} filtered out, "
        f"{added_count} saved to offers.csv, {rejected_saved} saved to rejected.csv."
    )

    if added_offers:
        try:
            if notify_discord(added_offers):
                print(f"Sent {added_count} new offer(s) to Discord.")
        except Exception as exc:
            print(f"[!] Discord notification failed (offers.csv was still saved): {exc}")

    if added_offers:
        print("\n=== SAVED TOP MATCHES ===")
        for i, offer in enumerate(added_offers, start=1):
            id_label = f"#{offer.id} " if offer.id is not None else ""
            print(
                f"{i}. {id_label}[{offer.score}/5] {offer.title} | {offer.company} | "
                f"{offer.location} ({offer.work_mode})\n"
                f"   Why: {offer.reason}\n"
                f"   URL: {offer.url}"
            )


if __name__ == "__main__":
    main()
