"""Refresh the public HAIGC headline feed. No external dependencies."""
import datetime as dt
import email.utils
import json
import pathlib
import re
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

OUT = pathlib.Path("docs/news.json")
FEEDS = [
    ("Tech Policy Press", "https://www.techpolicy.press/rss/feed.xml", False),
    ("Transformer", "https://www.transformernews.ai/feed", True),
    ("arXiv (preprints)", "https://rss.arxiv.org/rss/cs.AI", True),
]
AI = re.compile(r"\b(ai|artificial intelligence|machine learning|algorithmic|frontier model|generative|chatbot|automation|deepfake)\b", re.I)
TAGS = [
    ("Employment", r"\b(jobs?|employment|workforce|labou?r|workers?|displacement|retraining)\b"),
    ("Ethics & rights", r"\b(ethics?|rights|privacy|bias|discrimination|surveillance|fairness|deepfake)\b"),
    ("Safety", r"\b(safety|risks?|alignment|security|cybersecurity|deception|audits?|evaluation|guardrails|oversight|frontier)\b"),
    ("Governance", r"\b(governance|regulation|policy|agenda|legislation|government|law|regulatory|treaty)\b"),
]
def tag(text):
    return next((name for name, pattern in TAGS if re.search(pattern,text,re.I)), "Research & technology")
def field(item, *names):
    for child in item:
        if child.tag.split("}")[-1] in names and child.text:
            return child.text.strip()
    return ""
def parse_date(s):
    try:
        return email.utils.parsedate_to_datetime(s).date().isoformat()
    except (ValueError, TypeError, OverflowError):
        try:
            return dt.date.fromisoformat(s[:10]).isoformat()
        except (ValueError, TypeError):
            return ""
def read_feed(source,url,all_ai):
    req = urllib.request.Request(url, headers={"User-Agent":"HAIGC Global AI Watch/1.0 (public headline index)"})
    with urllib.request.urlopen(req, timeout=25) as response:
        root = ET.fromstring(response.read(6_000_000))
    rows = []
    for el in root.iter():
        if el.tag.split("}")[-1] not in ("item","entry"):
            continue
        title = re.sub(r"\s+"," ",field(el,"title")).strip()
        link = field(el,"link")
        if not link:
            link = next((c.get("href","") for c in el if c.tag.split("}")[-1]=="link" and c.get("rel","alternate")=="alternate"),"")
        link = urllib.parse.urljoin(url,link)
        if not title or re.search(r"\bgift guide\b|\bis hiring\b",title,re.I) or urllib.parse.urlparse(link).scheme != "https":
            continue
        description = field(el,"description","summary")
        if not all_ai and not AI.search(title+" "+description):
            continue
        date = parse_date(field(el,"pubDate","published","updated","date"))
        if not date:
            continue
        rows.append(dict(title=title[:300],source=source,date=date,category=tag(title),url=link))
    return rows[:16]
def main():
    old = json.loads(OUT.read_text()) if OUT.exists() else {"items":[]}
    fresh = []
    success = 0
    for source,url,all_ai in FEEDS:
        try:
            rows = read_feed(source,url,all_ai)
            if not rows:
                raise ValueError("No eligible headlines")
            fresh.extend(rows)
            success += 1
        except Exception as exc:
            print(f"{source}: {exc}")
    if not success:
        raise SystemExit("All sources unavailable; preserved previous snapshot.")
    existing = old.get("items", [])
    unique = {}
    for row in existing + fresh:
        unique[row["url"].split("?")[0].rstrip("/")] = row
    rows = sorted(unique.values(),key=lambda row:row["date"],reverse=True)
    limit = {}
    result = []
    for row in rows:
        source = row["source"]
        limit[source] = limit.get(source,0)+1
        if limit[source]<=12:
            result.append(row)
    data = {"updated":dt.datetime.now(dt.timezone.utc).isoformat(),"mode":"RSS refresh","items":result[:40],"sources_ok":success,"sources_total":len(FEEDS)}
    OUT.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":
    main()
