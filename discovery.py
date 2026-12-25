"""Simple string matching and counts, shared by the Streamlit views."""
import json
import re
from datetime import date
from pipeline import DATA, ENGLISH_STOP_WORDS

WORLD = json.loads((DATA / "countries.json").read_text())
ALIASES = {
    "India": "indian|delhi|mumbai|kolkata|bengaluru|chennai|hyderabad",
    "United States": "usa|american|washington|new york|california|white house",
    "United Kingdom": "uk|britain|british|england|london|scotland|wales",
    "Russian Federation": "russia|russian|moscow", "Ukraine":"ukrainian|kyiv",
    "China":"chinese|beijing", "Pakistan":"pakistani|islamabad",
    "Israel":"israeli", "Palestine":"gaza|palestinian|west bank",
    "Republic of Korea":"south korea", "Dem. Rep. Korea":"north korea",
    "United Arab Emirates":"uae|dubai", "Iran":"iranian|tehran",
    "Japan":"japanese|tokyo", "Germany":"german|berlin", "France":"french|paris"
}
NAMES = {alias:name for name in WORLD for alias in
         [name.lower(), *ALIASES.get(name,"").split("|")] if alias}
PLACES = re.compile(r"\b(?:"+"|".join(map(re.escape,sorted(NAMES,key=len,reverse=True)))+r")\b")
INTERESTS = ["Artificial Intelligence","Cricket"]
EXTRA = {"Artificial Intelligence":r"\b(ai|artificial intelligence|chatgpt)\b",
         "Cricket":r"\b(cricket|ipl|t20|odi|wickets?)\b"}


def countries(row):
    text = row["title"]+" "+row["description"]
    found = {NAMES[m] for m in PLACES.findall(text.lower())}
    if re.search(r"\b(?:US|U\.S\.)\b",text):
        found.add("United States")
    if row.get("section") == "India":
        found.add("India")
    return found


def score(row, interests, opened, saved, votes):
    category = row["category"]
    text = row["title"]+" "+row["description"]
    chosen = category in interests or any(t in interests and re.search(pattern,text,re.I)
                                          for t,pattern in EXTRA.items())
    points = 5*chosen
    for key,article in opened.items():
        if article["category"] == category:
            points += 2
    for article in saved.values():
        if article["category"] == category:
            points += 4
    for topic,value in votes.values():
        if topic == category:
            points += 3*value
    return points - 5*(row["id"] in opened)


def groups(rows):
    """Pair related headlines from distinct publishers within two days."""
    ignored = ENGLISH_STOP_WORDS | set("over new after says live news updates india amid more first from into about".split())
    terms = [set(re.findall(r"[a-z]{4,}",r["title"].lower()))-ignored for r in rows]
    related = {}
    for i,a in enumerate(rows):
        for j in range(i+1,len(rows)):
            b = rows[j]
            if a["source"] == b["source"] or not (a["date"] and b["date"]):
                continue
            if abs((date.fromisoformat(a["date"][:10])-date.fromisoformat(b["date"][:10])).days)>2:
                continue
            common = terms[i] & terms[j]
            if len(common)>=3 and len(common)*2>=min(len(terms[i]),len(terms[j])):
                related.setdefault(a["id"],[]).append(b)
                related.setdefault(b["id"],[]).append(a)
    return related
