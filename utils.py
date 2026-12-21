import hashlib
from datetime import datetime, timedelta, timezone
from math import ceil
from cleantext import clean
from rapidfuzz import fuzz

from bs4 import BeautifulSoup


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

def compare_descriptions(job_description, db_descriptions):
    for d in db_descriptions:
        similarity = fuzz.ratio(job_description, d)
        if similarity >= 99:
            return d
    return None


def get_scrape_from(previous_scrape, delta: timedelta):
    if previous_scrape is not None:
        return previous_scrape
    return datetime.now(timezone.utc).replace(microsecond=0) - delta


def hash_text(text: str):
    return hashlib.sha256(text.encode()).hexdigest()


def clean_text(text):
    if not isinstance(text, str):
        return ""
    text = BeautifulSoup(text, "html.parser").get_text(separator=" ", strip=True)
    text = clean(text=text, to_ascii=False, lower=False, no_line_breaks=True)
    text = text.casefold()
    return text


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
