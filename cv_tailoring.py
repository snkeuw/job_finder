from datetime import date
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from config import BASE_CV_PATH, CV_MODEL_NAME, PROFILE_PATH
from notifier import notify_discord_cv
from prompts import CV_TAILOR_INSTRUCTION, CV_TAILOR_PROMPT_TEMPLATE
from storage import SavedOffer, load_description, load_offer_by_id


class TailoredCVResponse(BaseModel):
    latex_code: str = Field(
        description="Complete, compilable LaTeX document from \\documentclass to \\end{document}"
    )
    changes_summary: list[str] = Field(
        description="3-5 concise bullet points describing what was tailored for this offer"
    )


def _get_client() -> genai.Client:
    """Load GEMINI_API_KEY from .env/environment and return a configured Gemini client."""
    load_dotenv()
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise SystemExit(
            "Missing API key! Open the .env file and paste your Google AI Studio key "
            "after the equals sign in GEMINI_API_KEY=..."
        )
    return genai.Client(api_key=api_key)


def tailor_cv_latex(
    client: genai.Client,
    base_cv: str,
    profile: str,
    offer: SavedOffer,
    description: str,
) -> TailoredCVResponse:
    """Call Gemini API to tailor base_cv to the offer's full description."""
    prompt = CV_TAILOR_PROMPT_TEMPLATE.format(
        title=offer.title,
        company=offer.company,
        location=offer.location,
        work_mode=offer.work_mode,
        description=description,
        profile=profile,
        base_cv=base_cv,
    )

    response = client.models.generate_content(
        model=CV_MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=CV_TAILOR_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=TailoredCVResponse,
        ),
    )

    if response.parsed is not None:
        return response.parsed
    return TailoredCVResponse.model_validate_json(response.text)


def compile_latex_to_pdf(latex_code: str) -> bytes:
    """Compile LaTeX source to PDF bytes using pdflatex in an isolated temporary directory."""
    pdflatex_bin = shutil.which("pdflatex")
    if not pdflatex_bin:
        raise RuntimeError(
            "pdflatex is not installed or not in PATH. "
            "Install MiKTeX/TinyTeX locally or compile via GitHub Actions."
        )

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        tex_path = tmp_path / "cv.tex"
        pdf_path = tmp_path / "cv.pdf"
        tex_path.write_text(latex_code, encoding="utf-8")

        for _pass in range(2):
            result = subprocess.run(
                [pdflatex_bin, "-interaction=nonstopmode", "-halt-on-error", "cv.tex"],
                cwd=tmp_path,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )

            if result.returncode != 0:
                combined_log = (result.stdout + "\n" + result.stderr).strip().splitlines()
                tail = "\n".join(combined_log[-25:])
                raise RuntimeError(f"pdflatex compilation failed:\n{tail}")

        if not pdf_path.exists():
            raise RuntimeError("pdflatex finished without errors, but cv.pdf was not created.")

        return pdf_path.read_bytes()


def generate_tailored_cv(
    offer_id: int | None = None,
    custom_description: str | None = None,
) -> tuple[SavedOffer, bytes, str, list[str]]:
    """Tailor cv.tex for an offer ID and/or custom description and return (offer, pdf_bytes, latex_code, changes)."""
    cleaned_desc = (custom_description or "").strip()
    if offer_id is None and not cleaned_desc:
        raise ValueError("Provide either offer_id or custom_description.")

    if offer_id is not None:
        offer = load_offer_by_id(offer_id)
        if offer is None:
            raise ValueError(f"Offer ID {offer_id} was not found in offers.csv.")
        description = cleaned_desc or load_description(offer_id)
        if not description:
            raise ValueError(
                f"No saved full description found for offer ID {offer_id} in descriptions.json. "
                "Provide custom_description instead."
            )
    else:
        description = cleaned_desc
        offer = SavedOffer(
            date_added=date.today().isoformat(),
            date_posted="",
            score=0,
            title="Custom Offer",
            company="Custom",
            location="See description",
            work_mode="Unknown",
            reason="",
            url="",
            source="manual",
            id=None,
            description=description,
        )

    if not BASE_CV_PATH.exists():
        raise FileNotFoundError(f"Base CV file not found: {BASE_CV_PATH}")
    if not PROFILE_PATH.exists():
        raise FileNotFoundError(f"Profile file not found: {PROFILE_PATH}")

    base_cv = BASE_CV_PATH.read_text(encoding="utf-8")
    profile = PROFILE_PATH.read_text(encoding="utf-8")

    client = _get_client()
    tailored = tailor_cv_latex(client, base_cv, profile, offer, description)
    pdf_bytes = compile_latex_to_pdf(tailored.latex_code)
    return offer, pdf_bytes, tailored.latex_code, tailored.changes_summary


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    raw_id = (sys.argv[1] if len(sys.argv) > 1 else os.getenv("OFFER_ID", "")).strip()
    custom_desc = os.getenv("CUSTOM_DESCRIPTION", "").strip()

    target_id: int | None = None
    if raw_id:
        try:
            target_id = int(raw_id)
        except ValueError:
            raise SystemExit(f"Invalid offer ID: {raw_id!r}. Expected an integer.")

    if target_id is None and not custom_desc:
        raise SystemExit(
            "Usage: python cv_tailoring.py <offer_id> (or set OFFER_ID / CUSTOM_DESCRIPTION env vars)"
        )

    offer, pdf_data, _latex, changes = generate_tailored_cv(
        offer_id=target_id,
        custom_description=custom_desc or None,
    )
    target_label = f"offer #{target_id}" if target_id is not None else "custom offer"
    print(f"Generated tailored CV PDF for {target_label} ({len(pdf_data)} bytes).")
    if changes:
        print("\nChanges summary:")
        for bullet in changes:
            print(f"  - {bullet}")

    if notify_discord_cv(offer, pdf_data, changes):
        print(f"Sent tailored CV PDF for {target_label} to Discord.")
