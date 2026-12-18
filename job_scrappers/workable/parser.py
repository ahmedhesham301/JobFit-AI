import json
import re
from urllib.parse import urljoin, urlsplit

import pandas as pd
from scrapling import Selector
from scrapling.engines.toolbelt.custom import Response

from ..data import create_df

BASE_URL = "https://jobs.workable.com"


def _text(element):
    if element is None:
        return None
    return " ".join(element.get_all_text(" ", strip=True).split()) or None


def _url(href):
    if not isinstance(href, str) or not href.strip():
        return None
    try:
        url = urljoin(BASE_URL, href.strip())
        parts = urlsplit(url)
    except ValueError:
        return None
    return url if parts.scheme in ("http", "https") and parts.netloc else None


def _json_ld(page):
    for script in page.css('script[type="application/ld+json"]::text').getall():
        try:
            data = json.loads(script)
        except json.JSONDecodeError:
            continue
        nodes = data if isinstance(data, list) else [data]
        for node in nodes:
            if isinstance(node, dict):
                yield node
                graph = node.get("@graph")
                if isinstance(graph, list):
                    yield from (n for n in graph if isinstance(n, dict))


def _search_urls(page):
    # Workable's JSON-LD ItemList supplies canonical URLs for the initial batch.
    # Match by path because the rendered list can grow or change order.
    urls = {}
    for node in _json_ld(page):
        if node.get("@type") == "ItemList":
            for item in node.get("itemListElement") or []:
                url = _url(item.get("url")) if isinstance(item, dict) else None
                if url and urlsplit(url).hostname == "jobs.workable.com":
                    urls[urlsplit(url).path] = url
    return urls


def _search_data(page):
    for script in page.css("script::text").getall():
        if "window.jobBoard" not in script:
            continue
        match = re.search(r"\binitialState\s*:\s*", script)
        if not match:
            continue
        try:
            state, _ = json.JSONDecoder().raw_decode(script, match.end())
        except json.JSONDecodeError:
            continue
        if not isinstance(state, dict):
            continue
        for entry in state.values():
            data = entry.get("data") if isinstance(entry, dict) else None
            if isinstance(data, dict) and isinstance(data.get("jobs"), list):
                return data
    return None


def parse_embedded_cards(page: Response):
    """Only skip rendering when the public page includes every result."""
    data = _search_data(page)
    if data is None:
        if page.css('[data-ui="job-item"], [data-ui="no-jobs-found"]'):
            return parse_job_cards(page)
        return None
    jobs = data["jobs"]
    if data.get("nextPageToken") or len(jobs) != data.get("totalSize"):
        return None
    urls = _search_urls(page)
    rows = []
    for job in jobs:
        card = _embedded_card(job, urls)
        if card is None:
            return None
        rows.append(card)
    return _cards_df(rows)


def _embedded_card(job, urls):
    if not isinstance(job, dict):
        return None
    url = _url(job.get("url"))
    title = job.get("title")
    company = job.get("company") or {}
    if not url or not isinstance(title, str) or not title.strip():
        return None
    workplace = job.get("workplace")
    locations = job.get("locations") or []
    if not isinstance(company, dict) or not isinstance(locations, list):
        return None
    location = next((loc for loc in locations if loc and loc != "TELECOMMUTE"), None)
    return {
        "site": "workable",
        "job_url": urls.get(urlsplit(url).path, url),
        "title": title.strip(),
        "company_name": company.get("title"),
        "company_url": _url(company.get("url")),
        "location": location,
        "is_remote": workplace == "remote" if workplace else None,
        "job_type": job.get("employmentType") or None,
        "date_posted": job.get("created"),
    }


def _cards_df(rows):
    jobs = pd.DataFrame.from_records(rows, columns=create_df().columns)
    return jobs.astype({"description": "string"})


def parse_job_cards(page: Response):
    urls = _search_urls(page)
    rows = []
    for job in page.css('[data-ui="job-item"]'):
        title_link = job.css('[data-ui="job-card-title"] a').first
        if title_link is None:
            continue
        job_url = _url(title_link.attrib.get("href"))
        title = job.attrib.get("data-job-title", "").strip() or _text(title_link)
        if not title or not job_url:
            continue

        company_href = job.css('[data-ui="job-card-company-label"] a::attr(href)').get()
        company_name = job.attrib.get("data-company-name", "").strip()
        if not company_name:
            label = _text(job.css('[data-ui="job-card-company-label"]').first)
            company_name = label.removeprefix("at ") if label else None

        workplace = _text(job.css('[data-ui="job-card-workplace"]').first)
        card = {
            "site": "workable",
            "job_url": urls.get(urlsplit(job_url).path, job_url),
            "title": title,
            "company_name": company_name,
            "company_url": _url(company_href),
            "location": _text(job.css('[data-ui="job-card-location"]').first),
            "is_remote": workplace == "Remote" if workplace else None,
            "job_type": _text(job.css('[data-ui="job-card-employment-type"]').first),
            "date_posted": _text(job.css('[data-ui="job-card-date"]').first),
        }
        rows.append(card)
    return _cards_df(rows)


def parse_job_details(job: Response):
    details = {}
    for posting in _json_ld(job):
        if posting.get("@type") != "JobPosting":
            continue
        if posting.get("datePosted"):
            details["date_posted"] = posting["datePosted"]
        html = posting.get("description")
        if isinstance(html, str) and html.strip():
            description = _text(Selector(html))
            if description:
                details["description"] = description
                break

    if "description" not in details:
        sections = job.css('[data-ui^="job-breakdown-"][data-ui$="-parsed-html"]')
        description = "\n\n".join(filter(None, map(_text, sections)))
        if description:
            details["description"] = description
    if "date_posted" not in details:
        date = _text(job.css('[data-ui="overview-date-posted"]').first)
        if date:
            details["date_posted"] = date
    return details
