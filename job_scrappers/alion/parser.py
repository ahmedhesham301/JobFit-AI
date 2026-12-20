import re
from urllib.parse import unquote, urljoin, urlsplit

import pandas as pd
from scrapling import Selector

from ..data import create_df
from ..utils import iter_json_ld
from .fetcher import BASE_URL

LEVELS = {
    "Intern", "Junior", "Middle", "Senior", "Lead", "Staff", "Staff+", "Architect",
    "Principal",
}
TYPES = {"Full-Time", "Part-Time", "Contractor", "Internship", "Temporary", "Contract"}


def _text(element):
    if element is not None:
        return " ".join(element.get_all_text(" ", strip=True).split()) or None


def _url(href, kind):
    if not isinstance(href, str):
        return None
    try:
        parts = urlsplit(urljoin(BASE_URL, href.strip()))
    except ValueError:
        return None
    path = parts.path.rstrip("/")
    if parts.hostname == "alion.io" and re.fullmatch(f"/{kind}/[^/]+", path):
        return BASE_URL + path


def _search_urls(page):
    # The JSON-LD often describes the unfiltered page. Only use URL matches.
    urls = {}
    for node in iter_json_ld(page):
        items = node.get("itemListElement")
        if node.get("@type") != "ItemList" or not isinstance(items, list):
            continue
        for item in items:
            if isinstance(item, dict) and (url := _url(item.get("url"), "job")):
                urls[unquote(urlsplit(url).path)] = url
    return urls


def _metadata(position):
    line = _text(position.xpath("./div[1]/div[2]").first) or ""
    fields = {}
    for part in map(str.strip, line.split("·")):
        if part in LEVELS:
            fields["job_level"] = part
        elif part in TYPES:
            fields["job_type"] = part
        elif match := re.fullmatch(r"(\d+)\+? years? exp", part):
            fields["scraped_experience_years"] = int(match[1])
        elif match := re.fullmatch(r"(In office|Hybrid|Remote)(?: \((.+)\))?", part):
            fields["is_remote"] = match[1] == "Remote"
            if match[2] and not match[2].startswith("location not specified"):
                fields["location"] = match[2]
    return fields


def parse_job_cards(page):
    urls = _search_urls(page)
    rows = {}
    for company in page.css("#job_items article.job_item"):
        employer = company.css(".job_item_title").first
        name = _text(employer)
        href = employer.attrib.get("href") if employer is not None else None
        company_url = _url(href, "company")
        for position in company.css(".job_item_position"):
            link = position.css("a[href]:has(h3)").first
            if link is None:
                continue
            title = _text(link.css("h3").first)
            url = _url(link.attrib["href"], "job")
            if not title or not url:
                continue
            url = urls.get(unquote(urlsplit(url).path), url)
            if url in rows:
                continue
            job_id = re.search(
                r"windowDetails\((\d+)\)", link.attrib.get("data-onclick", "")
            )
            chips = position.css(".technology_chip:not(.job_stack_more)")
            skills = filter(None, map(_text, chips))
            rows[url] = {
                "site": "alion",
                "id": job_id[1] if job_id else None,
                "job_url": url,
                "title": title,
                "company_name": name,
                "company_url": company_url,
                "date_posted": _text(position.css(".job_chip_date").first),
                "skills": ", ".join(dict.fromkeys(skills)) or None,
                **_metadata(position),
            }

    # Empty fields (e.g. industry) must accept text during deferred enrichment.
    jobs = pd.DataFrame(list(rows.values()), columns=create_df().columns, dtype=object)
    return jobs.astype({"description": "string"})


def _strings(value):
    values = value if isinstance(value, list) else [value]
    return ", ".join(s.strip() for s in values if isinstance(s, str) and s.strip()) or None


def _locations(value):
    locations = value if isinstance(value, list) else [value]
    results = []
    for location in locations:
        address = location.get("address") if isinstance(location, dict) else None
        if not isinstance(address, dict):
            continue
        country = address.get("addressCountry")
        if isinstance(country, dict):
            country = country.get("name")
        if country == "EG":
            country = "Egypt"
        city = address.get("addressLocality") or address.get("addressRegion")
        name = _strings([city, country])
        if name and name not in results:
            results.append(name)
    return " / ".join(results) or None


def parse_job_details(page):
    details = {}
    for posting in iter_json_ld(page):
        if posting.get("@type") != "JobPosting":
            continue
        employer = posting.get("hiringOrganization")
        if isinstance(employer, dict):
            details["company_name"] = _strings(employer.get("name"))
            details["company_url"] = _url(employer.get("url"), "company")
        details.update(
            title=_strings(posting.get("title")),
            date_posted=_strings(posting.get("datePosted")),
            location=_locations(posting.get("jobLocation")),
            job_type=_strings(posting.get("employmentType")),
            industry=_strings(posting.get("industry")),
            skills=_strings(posting.get("skills")),
        )
        if posting.get("jobLocationType") == "TELECOMMUTE":
            details["is_remote"] = True
        experience = posting.get("experienceRequirements")
        if isinstance(experience, dict):
            months = str(experience.get("monthsOfExperience"))
            if re.fullmatch(r"\d{1,4}", months):
                details["scraped_experience_years"] = int(months) / 12

        html = posting.get("description")
        if isinstance(html, str) and html.strip():
            details["description"] = _text(Selector(html))
        break

    if not details.get("description"):
        details["description"] = _text(page.css("[data-job-description]").first)
    return {key: value for key, value in details.items() if value is not None}
