from datetime import date
import json
import os
import re
import sys
import time

from dotenv import load_dotenv
import requests

from config import (
    DEFAULT_EMBED_COLOR,
    DISCORD_BATCH_DELAY_SECONDS,
    DISCORD_PREVIEW_LIMIT,
    DISCORD_TIMEOUT_SECONDS,
    MAX_EMBEDS_PER_MESSAGE,
    SCORE_COLORS,
)
from storage import SavedOffer, load_recent_offers

PLACEHOLDER_WEBHOOKS = {
    "paste_your_discord_webhook_url_here",
    "paste_your_cv_discord_webhook_url_here",
}


def _build_embed(offer: SavedOffer) -> dict:
    """Build a Discord embed payload for a single evaluated internship offer."""
    id_prefix = f"#{offer.id} " if offer.id is not None else ""
    title = f"{id_prefix}[{offer.score}/5] {offer.title}".strip()
    embed: dict = {
        "title": title[:250],
        "color": SCORE_COLORS.get(offer.score, DEFAULT_EMBED_COLOR),
        "description": offer.reason[:1000],
        "fields": [
            {"name": "ID", "value": f"#{offer.id}" if offer.id is not None else "N/A", "inline": True},
            {"name": "Company", "value": offer.company or "Unknown", "inline": True},
            {"name": "Location", "value": offer.location or "Unknown", "inline": True},
            {"name": "Work Mode", "value": offer.work_mode or "Unknown", "inline": True},
            {"name": "Posted", "value": offer.date_posted or "Unknown", "inline": True},
            {"name": "Source", "value": offer.source or "Unknown", "inline": True},
            {
                "name": "Description Saved",
                "value": "Yes" if offer.description.strip() else "No",
                "inline": True,
            },
        ],
    }

    url = offer.url.strip()
    if url.startswith(("http://", "https://")):
        embed["url"] = url

    return embed


def notify_discord(
    offers: list[SavedOffer],
    webhook_url: str | None = None,
) -> bool:
    """Send rich Discord embed notifications for newly saved offers."""
    if not offers:
        return False

    if webhook_url is None:
        load_dotenv()
        webhook_url = os.getenv("DISCORD_WEBHOOK_URL")

    url = (webhook_url or "").strip()
    if not url or url in PLACEHOLDER_WEBHOOKS:
        print("Discord notification skipped: DISCORD_WEBHOOK_URL is not set.")
        return False

    total = len(offers)
    for start in range(0, total, MAX_EMBEDS_PER_MESSAGE):
        batch = offers[start : start + MAX_EMBEDS_PER_MESSAGE]
        payload: dict = {"embeds": [_build_embed(offer) for offer in batch]}
        if start == 0:
            payload["content"] = f"Found **{total}** new internship match(es)!"

        response = requests.post(url, json=payload, timeout=DISCORD_TIMEOUT_SECONDS)
        response.raise_for_status()

        if start + MAX_EMBEDS_PER_MESSAGE < total:
            time.sleep(DISCORD_BATCH_DELAY_SECONDS)

    return True


def _build_cv_filename(offer: SavedOffer) -> str:
    """Build a safe, readable PDF attachment filename like CV_id5_UBS.pdf."""
    safe_company = re.sub(r"[^A-Za-z0-9_-]+", "_", offer.company or "Company").strip("_")
    safe_company = (safe_company or "Company")[:40]
    id_part = f"id{offer.id}" if offer.id is not None else "offer"
    return f"CV_{id_part}_{safe_company}.pdf"


def notify_discord_cv(
    offer: SavedOffer,
    pdf_bytes: bytes,
    changes_summary: list[str],
    webhook_url: str | None = None,
) -> bool:
    """Send a tailored CV PDF attachment and change summary to DISCORD_WEBHOOK_URL2."""
    if webhook_url is None:
        load_dotenv()
        webhook_url = os.getenv("DISCORD_WEBHOOK_URL2")

    url = (webhook_url or "").strip()
    if not url or url in PLACEHOLDER_WEBHOOKS:
        print("Discord CV notification skipped: DISCORD_WEBHOOK_URL2 is not set.")
        return False

    if changes_summary:
        description = "**Changes made:**\n" + "\n".join(f"- {item}" for item in changes_summary)
    else:
        description = "No change summary provided."

    id_label = f"#{offer.id}" if offer.id is not None else "Offer"
    embed: dict = {
        "title": f"Tailored CV for {id_label}: {offer.title}"[:250],
        "color": SCORE_COLORS.get(5, DEFAULT_EMBED_COLOR),
        "description": description[:4000],
        "fields": [
            {"name": "Company", "value": offer.company or "Unknown", "inline": True},
            {"name": "Location", "value": offer.location or "Unknown", "inline": True},
            {"name": "Work Mode", "value": offer.work_mode or "Unknown", "inline": True},
        ],
    }

    offer_url = offer.url.strip()
    if offer_url.startswith(("http://", "https://")):
        embed["url"] = offer_url

    filename = _build_cv_filename(offer)
    response = requests.post(
        url,
        data={"payload_json": json.dumps({"embeds": [embed]})},
        files={"file": (filename, pdf_bytes, "application/pdf")},
        timeout=DISCORD_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return True


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    sample_offers = load_recent_offers(limit=DISCORD_PREVIEW_LIMIT)
    if not sample_offers:
        today = date.today().isoformat()
        sample_offers = [
            SavedOffer(
                id=1,
                date_added=today,
                date_posted=today,
                score=5,
                title="Quantitative Developer Intern (Sample)",
                company="Example Capital",
                location="Krakow, Poland",
                work_mode="Hybrid",
                reason="Sample preview notification generated because offers.csv is empty.",
                url="https://example.com/internship",
                source="sample",
                description="Sample description",
            )
        ]

    sent = notify_discord(sample_offers)
    if sent:
        print(f"Sent {len(sample_offers)} preview offer(s) to Discord.")
