import json
from urllib.parse import urljoin

from scrapling.engines.toolbelt.custom import Response

from ..data import create_df


def parse_job_cards(page: Response):
    df = create_df()
    BASE_JOB_URL = "https://techny.dev"

    job_cards = page.css("main div.row")

    for job in job_cards:
        # Job Title & URL
        title_el = job.css("a.title[href]").first
        if title_el is None:
            continue
        title = title_el.get_all_text(strip=True)
        href = title_el.attrib["href"].strip()
        if not title or not href:
            continue
        job_url = urljoin(BASE_JOB_URL, href)

        # Company Name & URL (handles both public and "Confidential" postings)
        company_el = job.css(".c-co a").first
        if company_el is not None:
            company_name = company_el.get_all_text(strip=True) or None
            company_href = company_el.attrib.get("href", "").strip()
            company_url = urljoin(BASE_JOB_URL, company_href) if company_href else None
        else:
            company_name = (job.css(".c-co::text").get() or "").strip() or None
            company_url = None

        # Location & Date Posted
        city = job.css(".c-where span::text").get()
        country = job.css(".c-where img::attr(alt)").get()
        if city and country:
            location = f"{country.strip()}, {city.strip()}"
        else:
            location = None

        date_posted = (job.css(".c-when::text").get() or "").strip() or None

        card = {
            "site": "techny",
            "job_url": job_url,
            "title": title,
            "company_name": company_name,
            "company_url": company_url,
            "location": location,
            "date_posted": date_posted,
        }
        df.loc[len(df), list(card)] = list(card.values())
    return df


def parse_job_details(job: Response):
    for script in job.css(
        'script[type="application/ld+json"]::text'
    ).getall():
        try:
            data = json.loads(script)
        except json.JSONDecodeError:
            continue

        if isinstance(data, dict) and data.get("@type") == "JobPosting":
            return {
                "date_posted": data.get("datePosted"),
                "description": data.get("description"),
            }

    return {}
