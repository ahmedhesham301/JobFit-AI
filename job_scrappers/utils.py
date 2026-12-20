import json

from scrapling.fetchers import StealthyFetcher


def solve_captcha(url, allowed_cookies):
    response = StealthyFetcher.fetch(url, headless=True, solve_cloudflare=True)

    if isinstance(response.cookies, dict):
        raw_cookies = response.cookies
    elif response.cookies:
        raw_cookies = {c["name"]: c["value"] for c in response.cookies}
    else:
        raw_cookies = {}

    # Safely filter only allowed cookies
    cookies = {k: raw_cookies[k] for k in allowed_cookies if k in raw_cookies}

    # Sync User-Agent only when cookies are present to avoid UA/TLS mismatch without cf_clearance
    headers = {}
    if cookies and hasattr(response, "request_headers") and response.request_headers:
        user_agent = response.request_headers.get(
            "user-agent"
        ) or response.request_headers.get("User-Agent")
        if user_agent:
            headers["User-Agent"] = user_agent

    kwargs = {
        "impersonate": "chrome",
        "headers": headers,
        "cookies": cookies,
    }

    return kwargs


def iter_json_ld(page):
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
