import csv
from dataclasses import asdict, dataclass
from pathlib import Path

from config import OFFERS_CSV_PATH, REJECTED_CSV_PATH

CSV_COLUMNS = [
    "id",
    "date_added",
    "date_posted",
    "score",
    "title",
    "company",
    "location",
    "work_mode",
    "reason",
    "url",
    "source",
    "status",
]
REJECTED_COLUMNS = ["date_checked", "title", "company", "url"]


@dataclass
class SavedOffer:
    """Evaluated internship offer persisted to offers.csv."""

    date_added: str
    date_posted: str
    score: int
    title: str
    company: str
    location: str
    work_mode: str
    reason: str
    url: str
    source: str
    status: str = "New"
    id: int | None = None


@dataclass
class RejectedOffer:
    """Evaluated offer rejected by the agent, stored to avoid re-evaluation."""

    date_checked: str
    title: str
    company: str
    url: str


def load_seen_keys(path: Path = OFFERS_CSV_PATH) -> tuple[set[str], set[tuple[str, str]]]:
    """Read already saved URLs and (title, company) pairs from a CSV file."""
    seen_urls: set[str] = set()
    seen_pairs: set[tuple[str, str]] = set()

    if not path.exists() or path.stat().st_size == 0:
        return seen_urls, seen_pairs

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            url = (row.get("url") or "").strip()
            title = (row.get("title") or "").strip().lower()
            company = (row.get("company") or "").strip().lower()
            if url:
                seen_urls.add(url)
            if title and company:
                seen_pairs.add((title, company))

    return seen_urls, seen_pairs


def load_all_seen_keys(
    offers_path: Path = OFFERS_CSV_PATH,
    rejected_path: Path = REJECTED_CSV_PATH,
) -> tuple[set[str], set[tuple[str, str]]]:
    """Combine seen URLs and (title, company) pairs from both offers.csv and rejected.csv."""
    offers_urls, offers_pairs = load_seen_keys(offers_path)
    rejected_urls, rejected_pairs = load_seen_keys(rejected_path)
    return offers_urls | rejected_urls, offers_pairs | rejected_pairs


def _get_next_offer_id(path: Path) -> int:
    """Compute the next sequential integer ID based on max existing ID or row count."""
    if not path.exists() or path.stat().st_size == 0:
        return 1

    max_id = 0
    row_count = 0
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_count += 1
            raw_id = (row.get("id") or "").strip()
            try:
                parsed_id = int(raw_id)
                if parsed_id > max_id:
                    max_id = parsed_id
            except ValueError:
                pass

    return max(max_id, row_count) + 1


def _append_unique_items(
    items: list,
    path: Path,
    columns: list[str],
    assign_ids: bool = False,
) -> list:
    """Filter out items already present in `path` and append the new ones."""
    if not items:
        return []

    seen_urls, seen_pairs = load_seen_keys(path)
    added_items: list = []

    for item in items:
        url = item.url.strip()
        title_clean = item.title.strip()
        company_clean = item.company.strip()
        pair = (title_clean.lower(), company_clean.lower())

        if url and url in seen_urls:
            continue
        if title_clean and company_clean and pair in seen_pairs:
            continue

        if url:
            seen_urls.add(url)
        if title_clean and company_clean:
            seen_pairs.add(pair)

        added_items.append(item)

    if not added_items:
        return []

    if assign_ids:
        next_id = _get_next_offer_id(path)
        for item in added_items:
            item.id = next_id
            next_id += 1

    file_exists_and_nonempty = path.exists() and path.stat().st_size > 0
    mode = "a" if file_exists_and_nonempty else "w"

    with path.open(mode, encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        if not file_exists_and_nonempty:
            writer.writeheader()
        writer.writerows(asdict(item) for item in added_items)

    return added_items


def append_offers(
    offers: list[SavedOffer],
    path: Path = OFFERS_CSV_PATH,
) -> list[SavedOffer]:
    """Append only unseen offers to offers.csv and return the newly saved offers."""
    return _append_unique_items(offers, path, CSV_COLUMNS, assign_ids=True)


def append_rejected(
    offers: list[RejectedOffer],
    path: Path = REJECTED_CSV_PATH,
) -> int:
    """Append unseen rejected offers to rejected.csv and return the count of added rows."""
    return len(_append_unique_items(offers, path, REJECTED_COLUMNS))


def load_recent_offers(
    limit: int = 3,
    path: Path = OFFERS_CSV_PATH,
) -> list[SavedOffer]:
    """Read up to `limit` saved offers from offers.csv."""
    if not path.exists() or path.stat().st_size == 0 or limit <= 0:
        return []

    offers: list[SavedOffer] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw_id = (row.get("id") or "").strip()
            try:
                offer_id = int(raw_id) if raw_id else None
            except ValueError:
                offer_id = None
            try:
                score = int(row.get("score") or 0)
            except ValueError:
                score = 0
            offers.append(
                SavedOffer(
                    date_added=(row.get("date_added") or "").strip(),
                    date_posted=(row.get("date_posted") or "").strip(),
                    score=score,
                    title=(row.get("title") or "").strip(),
                    company=(row.get("company") or "").strip(),
                    location=(row.get("location") or "").strip(),
                    work_mode=(row.get("work_mode") or "").strip(),
                    reason=(row.get("reason") or "").strip(),
                    url=(row.get("url") or "").strip(),
                    source=(row.get("source") or "").strip(),
                    status=(row.get("status") or "New").strip() or "New",
                    id=offer_id,
                )
            )
            if len(offers) >= limit:
                break

    return offers
