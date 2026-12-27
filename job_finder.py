"""Job Finder: remote jobs for Pakistan (digital marketing + data analysis).
Run:  python job_finder.py   ->  jobs.html khulega
"""
import csv, html, json, re, urllib.request, webbrowser
from urllib.parse import quote_plus
from pathlib import Path

# ---- Apni details yahan badlein ----
NAME = "Umaid Bawany"
SKILLS = "Power BI, DAX, SQL and Python"
PORTFOLIO = "https://umaidbawanyportfolio.netlify.app/"

KEYWORDS = ["digital marketing", "data analyst", "data analysis", "marketing analyst",
            "business intelligence", "bi analyst", "power bi", "analytics", "seo",
            "performance marketing", "ppc", "paid media", "growth marketing", "reporting analyst"]

SOURCES = {
    "Jobicy": "https://jobicy.com/api/v2/remote-jobs?count=100",
    "Remotive": "https://remotive.com/api/remote-jobs",
    "RemoteOK": "https://remoteok.com/api",
}

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (personal job finder)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

SEARCHES = ["digital marketing", "data analyst", "power bi", "seo", "marketing analyst"]

# In sites ko script scrape nahi karti; ready-made search links deti hai
SITES = {
    "LinkedIn": "https://www.linkedin.com/jobs/search/?keywords={q}&location=Pakistan&f_WT=2",
    "LinkedIn (Worldwide)": "https://www.linkedin.com/jobs/search/?keywords={q}&location=Worldwide&f_WT=2",
    "Indeed": "https://pk.indeed.com/jobs?q=remote+{q}",
    "Glassdoor": "https://www.glassdoor.com/Job/jobs.htm?sc.keyword=remote+{q}",
    "Google Jobs": "https://www.google.com/search?q=remote+{q}+jobs+pakistan",
}

def himalayas():
    """Himalayas ka public API, Pakistan filter ke saath."""
    out = []
    for q in SEARCHES:
        data = get(f"https://himalayas.app/jobs/api/search?q={quote_plus(q)}&country=PK&sort=recent")
        for j in data.get("jobs", []):
            places = j.get("locationRestrictions") or []
            names = [p.get("name", "") if isinstance(p, dict) else str(p) for p in places]
            if not names:
                loc = "Worldwide"
            elif "Pakistan" in names:
                loc = "Pakistan"
            else:
                loc = ", ".join(names)
            out.append({"title": str(j.get("title") or ""), "company": str(j.get("companyName") or ""),
                        "location": loc, "url": str(j.get("applicationLink") or j.get("guid") or ""),
                        "source": "Himalayas"})
    return out

def site_links():
    rows = []
    for site, url in SITES.items():
        links = " · ".join(f"<a href='{html.escape(url.format(q=quote_plus(q)))}' target=_blank>{q}</a>" for q in SEARCHES)
        rows.append(f"<p><b>{site}:</b> {links}</p>")
    return "".join(rows)

def normalize(source, data):
    rows = data if isinstance(data, list) else data.get("jobs", [])
    for j in rows:
        yield {
            "title": html.unescape(str(j.get("jobTitle") or j.get("title") or j.get("position") or "")),
            "company": html.unescape(str(j.get("companyName") or j.get("company_name") or j.get("company") or "")),
            "location": str(j.get("jobGeo") or j.get("candidate_required_location") or j.get("location") or ""),
            "url": str(j.get("url") or ""),
            "source": source,
        }

def eligibility(location):
    loc = location.lower().strip()
    if re.search(r"pakistan|anywhere|worldwide|global", loc):
        return "Yes"
    if not loc or re.search(r"\b(asia|apac)\b", loc):
        return "Check"
    return None  # USA / Europe only waghera

def relevant(title):
    return any(re.search(rf"\b{re.escape(k)}\b", title.lower()) for k in KEYWORDS)

def select(jobs):
    seen, out = set(), []
    for j in jobs:
        key = (j["title"].lower(), j["company"].lower())
        status = eligibility(j["location"])
        if status and relevant(j["title"]) and j["url"].startswith("https://") and key not in seen:
            seen.add(key)
            out.append({**j, "pakistan": status})
    return sorted(out, key=lambda j: j["pakistan"] != "Yes")

def cover_letter(j):
    if re.search(r"marketing|seo|ppc|paid media", j["title"].lower()):
        about = ("I am a BBA student specializing in digital marketing. I have run Meta Ads campaigns "
                 "and on-page SEO for e-commerce stores, including my own eyewear brand, Shades Wala.")
    else:
        about = (f"I am a BI and data analytics freelancer based in Pakistan, working with {SKILLS}. "
                 "I have served clients in real estate, e-commerce and sports analytics.")
    return (f"Dear {j['company']} team,\n\nI am applying for the {j['title']} role. {about}\n\n"
            f"Portfolio: {PORTFOLIO}\n\nThank you,\n{NAME}")

def mark_new(jobs, store="seen.json"):
    """Jo job pehle nahi dekhi usay NEW mark karo, aur sab se upar lao."""
    path = Path(store)
    try:
        seen = set(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        seen = set()
    for j in jobs:
        j["new"] = "" if j["url"] in seen else "NEW"
    path.write_text(json.dumps(sorted(seen | {j["url"] for j in jobs})), encoding="utf-8")
    return sorted(jobs, key=lambda j: j["new"] != "NEW")

def page(jobs):
    cards = "".join(
        f"<div class=c data-url=\"{html.escape(j['url'])}\"><h3><mark>{j.get('new', '')}</mark> {html.escape(j['title'])}</h3>"
        f"<p>{html.escape(j['company'])} · {html.escape(j['location'] or 'Location not given')} · "
        f"{j['source']} · Pakistan: <b>{j['pakistan']}</b></p>"
        f"<textarea rows=9>{html.escape(cover_letter(j))}</textarea><br>"
        f"<a href=\"{html.escape(j['url'])}\" target=_blank>Apply page kholein</a></div>" for j in jobs)
    return ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>"
            "<title>Job Finder</title><style>body{font-family:sans-serif;max-width:700px;margin:auto;padding:12px}"
            ".c{border:1px solid #ccc;border-radius:8px;padding:12px;margin:12px 0}textarea{width:100%}</style>"
            f"<h2>Doosri sites par search</h2>{site_links()}<h2>{len(jobs)} jobs</h2>{cards}")

def write(jobs):
    Path("jobs.html").write_text(page(jobs), encoding="utf-8")
    with open("jobs.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["new", "title", "company", "location", "pakistan", "source", "url"])
        w.writeheader(); w.writerows(jobs)

def collect():
    found = []
    loaders = {n: (lambda n=n, u=u: list(normalize(n, get(u)))) for n, u in SOURCES.items()}
    loaders["Himalayas"] = himalayas
    for name, load in loaders.items():
        try:
            rows = load()
            print(f"{name}: {len(rows)} jobs mile")
            found += rows
        except Exception as e:
            print(f"{name}: fail ({e})")
    return select(found)

def main():
    jobs = mark_new(collect())
    write(jobs)
    print(f"{len(jobs)} matching jobs -> jobs.html, jobs.csv")
    webbrowser.open(Path("jobs.html").resolve().as_uri())

if __name__ == "__main__":
    main()
