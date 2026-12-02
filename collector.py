from dataclasses import dataclass
import sys
import time

from jobspy import scrape_jobs
import pandas as pd

from config import (
    COUNTRY_INDEED,
    DEFAULT_SEARCH_QUERIES,
    FETCH_DESCRIPTION,
    HOURS_OLD,
    QUERY_DELAY_SECONDS,
    RESULTS_PER_QUERY,
    SITES,
)
from storage import make_offer_pair


@dataclass
class RawOffer:
    """Normalized job listing collected from a job board."""

    title: str
    company: str
    location: str
    date_posted: str
    job_url: str
    source: str
    description: str


def _clean_text(value) -> str:
    """Convert None or pandas NaN values safely into a stripped string."""
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def collect_offers(
    queries: list[tuple[str, str]] | None = None,
    hours_old: int = HOURS_OLD,
    results_per_query: int = RESULTS_PER_QUERY,
) -> list[RawOffer]:
    """Collect and deduplicate recent job offers across configured queries and sites."""
    active_queries = queries if queries is not None else DEFAULT_SEARCH_QUERIES
    offers: list[RawOffer] = []
    seen_urls: set[str] = set()
    seen_pairs: set[tuple[str, str]] = set()

    for idx, (query, location) in enumerate(active_queries):
        print(f"Querying '{query}' in '{location}'...")
        try:
            df = scrape_jobs(
                site_name=SITES,
                search_term=query,
                location=location,
                results_wanted=results_per_query,
                hours_old=hours_old,
                country_indeed=COUNTRY_INDEED,
                fetch_description=FETCH_DESCRIPTION,
                verbose=0,
            )
        except Exception as exc:
            print(f"  [!] Query failed for '{query}' ({location}): {exc}")
        else:
            if df is not None and not df.empty:
                for _, row in df.iterrows():
                    title = _clean_text(row.get("title"))
                    company = _clean_text(row.get("company"))
                    job_url = _clean_text(row.get("job_url"))
                    pair = make_offer_pair(title, company)

                    if job_url and job_url in seen_urls:
                        continue
                    if pair[0] and pair[1] and pair in seen_pairs:
                        continue

                    if job_url:
                        seen_urls.add(job_url)
                    if pair[0] and pair[1]:
                        seen_pairs.add(pair)

                    offers.append(
                        RawOffer(
                            title=title,
                            company=company,
                            location=_clean_text(row.get("location")),
                            date_posted=_clean_text(row.get("date_posted")),
                            job_url=job_url,
                            source=_clean_text(row.get("site")),
                            description=_clean_text(row.get("description")),
                        )
                    )

        # Short pause between queries to avoid triggering rate limits
        if idx < len(active_queries) - 1:
            time.sleep(QUERY_DELAY_SECONDS)

    return offers


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    collected = collect_offers()
    print(f"\nCollected {len(collected)} unique recent offers:\n")
    for i, offer in enumerate(collected, start=1):
        print(
            f"{i}. {offer.title} | {offer.company} | {offer.location} "
            f"[{offer.source}, posted: {offer.date_posted or 'unknown'}, desc_len: {len(offer.description)}]\n"
            f"   URL: {offer.job_url}"
        )
