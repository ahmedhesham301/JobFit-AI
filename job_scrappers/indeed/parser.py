from datetime import datetime, timezone
from urllib.parse import urlencode

from scrapling import Selector

from ..data import COUNTRY_MAP
from .fetcher import HYBRID, REMOTE

COUNTRY_NAMES = {
    config["indeed-co"]: name.title()
    for name, config in COUNTRY_MAP.items()
    if "indeed-co" in config
}

JOB_TYPES = {
    "CF3CP": "Full-time",
    "75GKK": "Part-time",
    "NJXCK": "Contract",
    "T9BXE": "Contract",
    "T65DZ": "Contract",
    "VDTG7": "Internship",
    "4HKF7": "Temporary",
    "CJWTS": "Temporary",
    "TQKYQ": "Per diem",
    "UXQZ8": "Volunteer",
}


def parse_job(job, country_code, scrape_from):
    key = (job.get("key") or "").strip()
    title = (job.get("title") or "").strip()
    if not key or not title:
        return None

    # Indeed filters by whole hours. Keep the original UTC cutoff across pages.
    posted = datetime.fromtimestamp(int(job.get("dateOnIndeed")) / 1000, timezone.utc)
    if posted < scrape_from:
        return None

    base_url = f"https://{country_code.lower()}.indeed.com"
    employer = job.get("employer") or {}
    page = employer.get("relativeCompanyPageUrl")
    details = (employer.get("dossier") or {}).get("employerDetails") or {}
    industry = details.get("industry")
    if industry:
        industry = industry.removeprefix("Iv1").replace("_", " ").strip().title()
    location = job.get("location") or {}
    country = location.get("countryCode")
    parts = [
        location.get("city") or location.get("admin1Code"),
        COUNTRY_NAMES.get(country, country),
    ]
    attributes = [a.get("key") for a in job.get("attributes") or [] if a]
    types = dict.fromkeys(JOB_TYPES[a] for a in attributes if a in JOB_TYPES)
    html = (job.get("description") or {}).get("html")
    description = Selector(html).get_all_text(" ", strip=True) if html else None

    return {
        "site": "indeed",
        "id": key,
        "job_url": f"{base_url}/viewjob?{urlencode({'jk': key})}",
        "title": title,
        "company_name": employer.get("name") or job.get("sourceEmployerName"),
        "company_url": f"{base_url}{page}" if page else None,
        "location": ", ".join(part for part in parts if part) or None,
        "job_type": ", ".join(types) or None,
        "is_remote": REMOTE in attributes and HYBRID not in attributes,
        "description": description or None,
        "industry": industry,
        "date_posted": posted.isoformat(),
    }
