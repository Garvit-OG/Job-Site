import json, os, re, urllib.request, smtplib
from email.message import EmailMessage

# (platform, slug). The slug is the last part of a company's careers URL, e.g. jobs.lever.co/<slug>
# These are starting examples: check them in the run log and add your own.
COMPANIES = [("lever", "cred"), ("greenhouse", "postman")]

WANT = r"intern|graduate|trainee|fresher|associate|analyst|junior|entry"
FIELD = r"electronic|embedded|hardware|vlsi|analog|signal|image|vision|machine learning|\bml\b|\bai\b|data|product|business|design|graduate|trainee"
SKIP = r"senior|\bsr\b|lead|manager|principal|head|director|software|\bsde\b|developer|full.?stack|front.?end|back.?end"
PLACES = r"india|remote|bangalore|bengaluru|hyderabad|pune|mumbai|delhi|gurgaon|gurugram|noida|chennai"

def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)

def fetch(kind, slug):
    if kind == "greenhouse":
        for j in get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")["jobs"]:
            yield j["title"], j["location"]["name"], j["absolute_url"]
    elif kind == "lever":
        for j in get(f"https://api.lever.co/v0/postings/{slug}?mode=json"):
            yield j["text"], j["categories"].get("location", ""), j["hostedUrl"]
    elif kind == "ashby":
        for j in get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")["jobs"]:
            yield j["title"], j.get("location", ""), j["jobUrl"]

def has(pattern, text):
    return re.search(pattern, text, re.I)

old = json.load(open("jobs.json")) if os.path.exists("jobs.json") else []
seen = set(json.load(open("seen.json"))) if os.path.exists("seen.json") else set()
jobs, failed = [], set()
for kind, slug in COMPANIES:
    try:
        for title, loc, url in fetch(kind, slug):
            if has(WANT, title) and has(FIELD, title) and not has(SKIP, title) and has(PLACES, loc):
                jobs.append({"title": title, "company": slug, "location": loc, "url": url})
        print("ok", slug)
    except Exception as e:
        failed.add(slug)
        print("FAILED", slug, e)

jobs += [j for j in old if j["company"] in failed]
new = [j for j in jobs if j["url"] not in seen]
user, password = os.getenv("GMAIL_ADDRESS"), os.getenv("GMAIL_APP_PASSWORD")
if new and user and password:
    msg = EmailMessage()
    msg["Subject"] = f"{len(new)} new job matches"
    msg["From"] = msg["To"] = user
    msg.set_content("\n\n".join(f"{j['title']}\n{j['company']}, {j['location']}\n{j['url']}" for j in new))
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
        server.login(user, password)
        server.send_message(msg)
    seen.update(j["url"] for j in new)
json.dump(jobs, open("jobs.json", "w"), indent=1)
json.dump(sorted(seen), open("seen.json", "w"))
