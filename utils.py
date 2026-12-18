import hashlib
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from math import ceil

from bs4 import BeautifulSoup


_SENTENCE_BREAK = re.compile(
    r"(?i:https?://|www\.)\S+|\b[\w.+-]+@[\w.-]+"
    r"|((?<=[a-z]{2})[.!?](?=[A-Z][a-z])"
    r"|(?<=[A-Z]{2})[.!?](?=[A-Z][a-z]{3}))"
)


def job_name(title, company):
    title = title.strip() if isinstance(title, str) else ""
    company = company.strip() if isinstance(company, str) else ""
    return f"{title or 'Untitled job'} — {company or 'Unknown company'}"


def website_name(site):
    site = site.strip() if isinstance(site, str) else ""
    if not site:
        return "Unknown website"
    return {"linkedin": "LinkedIn", "wuzzuf": "WUZZUF"}.get(
        site.lower(), site.capitalize()
    )


def get_scrape_from(previous_scrape, delta: timedelta):
    if previous_scrape is not None:
        return previous_scrape
    return datetime.now(timezone.utc).replace(microsecond=0) - delta


def hash_text(text: str):
    return hashlib.sha256(text.encode()).hexdigest()


def clean_description(description):
    if not isinstance(description, str):
        return ""
    text = BeautifulSoup(description, "html.parser").get_text(" ")
    text = unicodedata.normalize("NFKC", text).replace("\\", "")
    # Preserve URLs and email addresses while splitting sentences before case folding.
    text = _SENTENCE_BREAK.sub(lambda m: m[0] + " " if m[1] else m[0], text)
    text = " ".join(text.casefold().split())
    return re.sub(r" +([,.;:!?])(?= |$)", r"\1", text)


def get_seconds_old(scrape_from):
    # Convert the fixed cutoff when this search starts, including any queue delay.
    # JobSpy's LinkedIn filter uses seconds; round up to avoid narrowing the window.
    seconds_old = max(
        1, ceil((datetime.now(timezone.utc) - scrape_from).total_seconds())
    )
    return seconds_old


def print_search_msg(title, website, country, seconds_old):
    hours, minutes = divmod(seconds_old // 60, 60)
    print(
        f"searching for job {title} for the past {hours}:{minutes:02d} "
        f"in {country} "
        f"on {website}"
    )


def print_found_jobs(job_title, website, country, df):
    summary = (
        f"\nRole: {job_title}\n"
        f"Country: {country}\n"
        f"Website: {website}\n"
        f"Found {len(df)} jobs\n"
        f"{'-' * 50}\n"
    )
    # JobSpy can return an empty DataFrame without any columns.
    if not df.empty:
        summary += "\n".join(
            f"  {i}. {title}" for i, title in enumerate(df["title"], start=1)
        )
    print(summary + "\n")
