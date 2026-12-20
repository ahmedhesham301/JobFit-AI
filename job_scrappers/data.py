import pandas as pd


def create_df():
    return pd.DataFrame(
        columns=[
            "site",
            "id",
            "job_url",
            "title",
            "company_name",
            "company_url",
            "location",
            "is_remote",
            "job_type",
            "job_level",
            "scraped_experience_years",
            "description",
            "skills",
            "why_skipped",
            "industry",
            "date_posted",
            "discovered_at",
            "sent_at",
            "times_sent",
        ]
    ).astype({"description": "string"})


COUNTRY_MAP = {
    "worldwide": {"gulftalent": "", "indeed": " ", "techny": None, "workable": None, "alion": None},
    "egypt": {
        "linkedin": "egypt",
        "wuzzuf": "Egypt",
        "bayt": "egypt",
        "gulftalent": "10229362000000",
        "indeed-co": "EG",
        "techny": "egypt",
        "workable": "Egypt",
        "alion": "24",
    },
    "germany": {
        "indeed-co": "DE",
        "indeed-language": "de",
    },
}
