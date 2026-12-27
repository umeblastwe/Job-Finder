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

TAGS = {
    "Digital Marketing": ["digital marketing", "performance marketing", "growth marketing", "marketing specialist",
                          "marketing executive", "marketing coordinator", "marketing intern", "email marketing"],
    "SEO": ["seo", "link building"],
    "Paid Ads": ["ppc", "paid media", "paid ads", "meta ads", "google ads", "media buyer"],
    "Social & Content": ["social media", "content writer", "content marketing", "copywriter"],
    "Data & BI": ["data analyst", "data analysis", "business intelligence", "bi analyst", "bi developer",
                  "power bi", "analytics", "reporting analyst", "sql analyst"],
    "Marketing Analytics": ["marketing analyst", "marketing analytics"],
    "E-commerce": ["ecommerce", "e-commerce", "shopify"],
}
KEYWORDS = [k for words in TAGS.values() for k in words]

SOURCES = {
    "Jobicy": "https://jobicy.com/api/v2/remote-jobs?count=100",
    "Remotive": "https://remotive.com/api/remote-jobs",
    "RemoteOK": "https://remoteok.com/api",
    "Jobicy SEO": "https://jobicy.com/api/v2/remote-jobs?count=50&tag=seo",
    "Jobicy Marketing": "https://jobicy.com/api/v2/remote-jobs?count=50&industry=marketing",
    "Jobicy Data": "https://jobicy.com/api/v2/remote-jobs?count=50&tag=data+analyst",
}
STATUS = {}  # har source se kitni jobs aayin

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (personal job finder)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

SEARCHES = ["digital marketing", "data analyst", "power bi", "seo", "marketing analyst",
            "social media", "content writer", "email marketing", "google ads", "meta ads",
            "business intelligence", "shopify", "ecommerce"]

# In sites ko script scrape nahi karti; ready-made search links deti hai
SITES = {
    "LinkedIn": "https://www.linkedin.com/jobs/search/?keywords={q}&location=Pakistan&f_WT=2",
    "LinkedIn (Worldwide)": "https://www.linkedin.com/jobs/search/?keywords={q}&location=Worldwide&f_WT=2",
    "Indeed": "https://pk.indeed.com/jobs?q=remote+{q}",
    "Glassdoor": "https://www.glassdoor.com/Job/jobs.htm?sc.keyword=remote+{q}",
    "Rozee.pk": "https://www.rozee.pk/job/jsearch/q/{q}",
    "Google Jobs": "https://www.google.com/search?q=remote+{q}+jobs+pakistan",
}

def himalayas():
    """Himalayas ka public API, Pakistan filter ke saath."""
    out = []
    for q in SEARCHES:
        try:
            data = get(f"https://himalayas.app/jobs/api/search?q={quote_plus(q)}&country=PK&sort=recent")
        except Exception as e:
            print(f"Himalayas '{q}': fail ({e})")
            continue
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

def normalize(source, data):
    rows = data if isinstance(data, list) else data.get("jobs", [])
    for j in rows:
        yield {
            "title": html.unescape(str(j.get("jobTitle") or j.get("title") or j.get("position") or "")),
            "company": html.unescape(str(j.get("companyName") or j.get("company_name") or j.get("company") or "")),
            "location": str(j.get("jobGeo") or j.get("candidate_required_location") or j.get("location") or ""),
            "url": str(j.get("url") or ""),
            "source": source.split()[0],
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
    if not {"Data & BI", "Marketing Analytics"} & set(tags_for(j["title"])):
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

CSS = """
:root{--bg:#f5f6fb;--card:#fff;--text:#161a2b;--muted:#646b85;--line:#e4e7f0;--accent:#4f46e5;--soft:#eef0ff}
@media(prefers-color-scheme:dark){:root{--bg:#0f1120;--card:#181b2e;--text:#eceefa;--muted:#9aa0bd;--line:#2a2e48;--accent:#8b85ff;--soft:#252845}}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,Segoe UI,sans-serif;background:var(--bg);color:var(--text)}
header{background:linear-gradient(120deg,#4f46e5,#9333ea);color:#fff;padding:36px 16px}
.wrap{max-width:1100px;margin:auto;padding:0 16px}header h1{margin:0 0 6px;font-size:30px}header p{margin:0;opacity:.9}
#q{width:100%;padding:13px 16px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--text);font-size:16px;margin:20px 0 10px}
.row{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
.chip{border:1px solid var(--line);background:var(--card);color:var(--text);border-radius:99px;padding:7px 14px;cursor:pointer;font-size:14px;text-decoration:none}
.chip.on{background:var(--accent);border-color:var(--accent);color:#fff}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:16px;margin:16px 0}
.c{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px;display:flex;flex-direction:column;gap:10px}
.c[hidden]{display:none}.c.done{opacity:.55}.c h3{margin:0;font-size:17px}.c p{margin:0;color:var(--muted);font-size:14px}
.t{background:var(--soft);color:var(--accent);border-radius:6px;padding:3px 8px;font-size:12px;font-weight:600}
mark{background:#fde047;color:#111;border-radius:6px;padding:1px 6px;font-size:12px}mark:empty{display:none}
html{scroll-behavior:smooth}
body{background:radial-gradient(900px 500px at 100% 0,rgba(147,51,234,.12),transparent),var(--bg)}
nav{position:sticky;top:0;z-index:5;backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
nav .wrap{display:flex;justify-content:space-between;align-items:center;padding-top:12px;padding-bottom:12px}
nav b{font-size:18px}
:root[data-theme=dark]{--bg:#0f1120;--card:#181b2e;--text:#eceefa;--muted:#9aa0bd;--line:#2a2e48;--accent:#8b85ff;--soft:#252845}
:root[data-theme=light]{--bg:#f5f6fb;--card:#fff;--text:#161a2b;--muted:#646b85;--line:#e4e7f0;--accent:#4f46e5;--soft:#eef0ff}
header{margin:20px auto 0;max-width:1068px;border-radius:24px;padding:48px 16px;box-shadow:0 20px 50px rgba(79,70,229,.3)}
header h1{font-size:clamp(28px,5vw,46px);letter-spacing:-1px}
.stats{display:flex;gap:12px;flex-wrap:wrap;margin-top:22px}
.stats div{background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.25);border-radius:14px;padding:12px 18px;min-width:120px}
.stats strong{display:block;font-size:24px}
.c{transition:transform .2s,box-shadow .2s,border-color .2s}
.c:hover{transform:translateY(-4px);box-shadow:0 14px 34px rgba(79,70,229,.18);border-color:var(--accent)}
.top{display:flex;gap:12px;align-items:flex-start}.top>div:nth-child(2){flex:1;min-width:0}
.av{width:44px;height:44px;flex:none;border-radius:12px;display:grid;place-items:center;color:#fff;font-weight:700;background:linear-gradient(135deg,#4f46e5,#ec4899)}
.star{background:none;border:0;font-size:22px;cursor:pointer;color:var(--muted)}.star.on{color:#f59e0b}
.chip:hover{border-color:var(--accent)}
textarea{width:100%;background:var(--bg);color:var(--text);border:1px solid var(--line);border-radius:10px;padding:10px}
.act{margin-top:auto;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.btn{background:var(--accent);color:#fff;border:0;border-radius:10px;padding:9px 16px;text-decoration:none;cursor:pointer;font-size:14px}
.btn.alt{background:var(--soft);color:var(--accent)}details summary{cursor:pointer;color:var(--accent);font-size:14px}
footer{color:var(--muted);font-size:13px;padding:20px 0 40px}
"""

JS = """
const cards=[...document.querySelectorAll('.c')],f={cat:'All',src:'All',level:'All'};
function load(k){try{return new Set(JSON.parse(localStorage.getItem(k)||'[]'))}catch(e){return new Set()}}
function save(k,s){try{localStorage.setItem(k,JSON.stringify([...s]))}catch(e){}}
const seen=load('seen'),done=load('applied'),stars=load('saved');let onlySaved=false;
const root=document.documentElement;
try{const t=localStorage.getItem('theme');if(t)root.dataset.theme=t}catch(e){}
document.getElementById('theme').onclick=()=>{
 const dark=root.dataset.theme?root.dataset.theme=='dark':matchMedia('(prefers-color-scheme:dark)').matches;
 root.dataset.theme=dark?'light':'dark';try{localStorage.setItem('theme',root.dataset.theme)}catch(e){}};
document.getElementById('saved').onclick=e=>{onlySaved=!onlySaved;e.target.classList.toggle('on',onlySaved);apply()};
cards.forEach(c=>{const s=c.querySelector('.star'),u=c.dataset.url;s.classList.toggle('on',stars.has(u));
 s.onclick=()=>{stars.has(u)?stars.delete(u):stars.add(u);s.classList.toggle('on',stars.has(u));save('saved',stars);apply()}});
cards.forEach(c=>{const u=c.dataset.url,box=c.querySelector('input');
 if(!seen.has(u)){c.querySelector('mark').textContent='NEW';seen.add(u)}
 box.checked=done.has(u);c.classList.toggle('done',box.checked);
 box.onchange=()=>{box.checked?done.add(u):done.delete(u);c.classList.toggle('done',box.checked);save('applied',done)};
 c.querySelector('.copy').onclick=e=>navigator.clipboard.writeText(c.querySelector('textarea').value)
  .then(()=>{e.target.textContent='Copied!'})});
save('seen',seen);
function apply(){const q=document.getElementById('q').value.toLowerCase();let n=0;
 cards.forEach(c=>{const d=c.dataset;
  const ok=(f.cat=='All'||d.cat.split('|').includes(f.cat))&&(f.src=='All'||d.src==f.src)
   &&(f.level=='All'||d.level==f.level)&&d.text.includes(q)&&(!onlySaved||stars.has(d.url));
  c.hidden=!ok;if(ok)n++});
 document.getElementById('n').textContent=n}
document.querySelectorAll('button[data-k]').forEach(b=>b.onclick=()=>{f[b.dataset.k]=b.dataset.v;
 document.querySelectorAll('button[data-k="'+b.dataset.k+'"]').forEach(x=>x.classList.toggle('on',x==b));apply()});
document.getElementById('q').oninput=apply;
"""

def tags_for(title):
    t = title.lower()
    return [name for name, words in TAGS.items() if any(re.search(rf"\b{re.escape(w)}\b", t) for w in words)]

def level(title):
    t = title.lower()
    if re.search(r"\b(senior|sr|lead|head|director|manager|principal)\b", t):
        return "Senior"
    if re.search(r"\b(intern|internship|junior|jr|entry|trainee|associate|assistant)\b", t):
        return "Entry/Junior"
    return "Mid/Open"

def chips(key, values):
    return "<div class=row>" + "".join(
        f"<button class='chip{' on' if v == 'All' else ''}' data-k='{key}' data-v='{html.escape(v)}'>"
        f"{html.escape(v if v != 'All' else {'cat': 'All categories', 'level': 'All levels', 'src': 'All sources'}[key])}</button>"
        for v in ["All"] + values) + "</div>"

def card(j):
    e = html.escape
    cats, lvl = tags_for(j["title"]), level(j["title"])
    badges = "".join(f"<span class=t>{e(x)}</span>" for x in cats + [lvl])
    text = e(f"{j['title']} {j['company']} {j['location']}".lower())
    return (f"<div class=c data-url=\"{e(j['url'])}\" data-cat=\"{e('|'.join(cats))}\" data-src=\"{e(j['source'])}\" "
            f"data-level=\"{lvl}\" data-text=\"{text}\">"
            f"<div class=top><div class=av>{e((j['company'] or '?')[0].upper())}</div><div><h3><mark></mark> {e(j['title'])}</h3>"
            f"<p>{e(j['company'])} · {e(j['location'] or 'Location not given')}</p></div>"
            f"<button class=star title=Save aria-label=Save>★</button></div>"
            f"<div class=row>{badges}<span class=t>{e(j['source'])}</span><span class=t>Pakistan: {j['pakistan']}</span></div>"
            f"<details><summary>Cover letter</summary><textarea rows=10>{e(cover_letter(j))}</textarea>"
            f"<button class='btn alt copy'>Copy</button></details>"
            f"<div class=act><a class=btn href=\"{e(j['url'])}\" target=_blank rel=noopener>Apply</a>"
            f"<label><input type=checkbox> Applied</label></div></div>")

def page(jobs):
    sources = sorted({j["source"] for j in jobs})
    links = "".join(
        f"<details><summary>{html.escape(site)}</summary><div class=row>" + "".join(
            f"<a class=chip target=_blank rel=noopener href='{html.escape(url.format(q=quote_plus(q).replace('+', '%20') if 'rozee' in url else quote_plus(q)))}'>{q}</a>"
            for q in SEARCHES) + "</div></details>" for site, url in SITES.items())
    report = " · ".join(f"{html.escape(k)}: {html.escape(v)}" for k, v in STATUS.items())
    return ("<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>Job Finder</title><style>{CSS}</style><nav><div class=wrap><b>JobFinder</b><button class=chip id=theme>Light / Dark</button></div></nav><header><div class=wrap><h1>Remote Job Finder</h1>"
            "<p>Digital marketing aur data analysis jobs, Pakistan ke liye</p><div class=stats>"
            f"<div><strong>{len(jobs)}</strong>Total jobs</div>"
            f"<div><strong>{sum(level(j['title']) == 'Entry/Junior' for j in jobs)}</strong>Entry/Junior</div>"
            f"<div><strong>{sum(j['pakistan'] == 'Yes' for j in jobs)}</strong>Pakistan: Yes</div>"
            "</div></div></header><main class=wrap>"
            "<input id=q placeholder='Job ya company search karein...'>"
            + chips("cat", list(TAGS)) + chips("level", ["Entry/Junior", "Mid/Open", "Senior"]) + chips("src", sources)
            + "<div class=row><button class=chip id=saved>★ Saved jobs</button></div>"
            + f"<h2><span id=n>{len(jobs)}</span> jobs</h2><div class=grid>{''.join(map(card, jobs))}</div>"
            f"<h2>Doosri sites par search</h2>{links}<footer>Sources se mili jobs (filter se pehle) — {report}</footer></main>"
            f"<script>{JS}</script>")

def write(jobs):
    Path("jobs.html").write_text(page(jobs), encoding="utf-8")
    with open("jobs.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["new", "title", "company", "location", "pakistan", "source", "url"])
        w.writeheader(); w.writerows(jobs)

def collect():
    found = []
    loaders = {n: (lambda n=n, u=u: list(normalize(n, get(u)))) for n, u in SOURCES.items()}
    loaders["Himalayas"] = himalayas
    STATUS.clear()
    for name, load in loaders.items():
        try:
            rows = load()
            print(f"{name}: {len(rows)} jobs mile")
            found += rows
            STATUS[name] = str(len(rows))
        except Exception as e:
            print(f"{name}: fail ({e})")
            STATUS[name] = "fail"
    return select(found)

def main():
    jobs = mark_new(collect())
    write(jobs)
    print(f"{len(jobs)} matching jobs -> jobs.html, jobs.csv")
    webbrowser.open(Path("jobs.html").resolve().as_uri())

if __name__ == "__main__":
    main()
