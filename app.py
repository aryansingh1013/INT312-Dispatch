import json
import re
from collections import Counter
from datetime import datetime, timezone, timedelta
from html import escape

import pandas as pd
import plotly.express as px
import streamlit as st

from design import bars, compare_batches, explain, flow, keywords, story_html, styles, summary, ticker, wordmark
from discovery import countries, WORLD, INTERESTS, groups, score, IGNORED
from pipeline import DATA, RULES, load
from ranking import rank

st.set_page_config(page_title="Dispatch | News", layout="wide")

REFRESH_SECONDS = 120
IST = timezone(timedelta(hours=5, minutes=30))
VIVA = "application_1798127931784_0001"

state = st.session_state


@st.cache_data(ttl=REFRESH_SECONDS, show_spinner="Checking news feeds…")
def news(use_export):
    return (*load(use_export), datetime.now(IST))


@st.fragment(run_every=10)
def update_feed(checked):
    if (datetime.now(IST) - checked).total_seconds() >= REFRESH_SECONDS and not state.get("reading"):
        st.rerun()


def date_label(value):
    if not value:
        return "Date unavailable"
    return datetime.fromisoformat(value).astimezone(IST).strftime("%d %b %Y · %H:%M IST")


GLOBE = st.components.v2.component(
    "dispatch_world",
    html='<div class="w"><canvas tabindex="0" role="img" aria-label="News globe. Use the country list beside it to choose by name."></canvas>'
         '<output hidden></output><nav><button data-do="in" aria-label="Zoom in">+</button>'
         '<button data-do="out" aria-label="Zoom out">−</button><button data-do="reset">Reset</button>'
         '<button data-do="pause">Pause</button></nav></div>',
    css=""".w{position:relative;background:#050912;border-radius:8px;overflow:hidden}
canvas{display:block;width:100%;aspect-ratio:1;touch-action:pan-y;cursor:grab}
canvas:focus-visible{outline:2px solid #00E5B0;outline-offset:-3px}
output{position:absolute;transform:translate(-50%,-100%);background:#111A2A;color:#F2F5F8;border:1px solid #2c3d57;
border-radius:5px;padding:5px 9px;font:500 13px "Public Sans",sans-serif;white-space:nowrap;pointer-events:none}
nav{position:absolute;right:12px;bottom:12px;display:flex;gap:6px}
button{min-width:40px;height:40px;padding:0 12px;font:600 14px "Public Sans",sans-serif;color:#F2F5F8;background:#111A2Acc;
border:1px solid #2c3d57;border-radius:6px;cursor:pointer}button:hover{border-color:#00E5B0}""",
    js=(DATA.parent / "globe.js").read_text(encoding="utf8"))


def globe_page(rows, places, counts):
    order = sorted(WORLD, key=lambda c: (-counts[c], c))       # all countries, busiest first
    state.setdefault("region", order[0])

    def pick():
        name = state.earth.get("country")
        if name in WORLD:
            state.region = name

    left, right = st.columns([3, 2], gap="medium")             # 60% and 40%
    with left:
        GLOBE(data={"map": WORLD, "counts": dict(counts), "center": state.region},
              key="earth", on_country_change=pick)
    with right:
        region = st.selectbox("Find a country", order, key="region",
                              format_func=lambda c: f"{c} ({counts[c]})")
        found = [r for r in rows if region in places[r["id"]]]
        st.subheader(region)
        if not found:
            st.write(f"No articles in this collection mention {region}. Choose a marked country to read its coverage.")
            return
        top, n = Counter(r["category"] for r in found).most_common(1)[0]
        dates = [r["date"] for r in found if r["date"]]
        st.write(f"**{len(found)}** matching articles. Most are in **{top}** ({n}).")
        st.caption("Publishers: " + ", ".join(sorted({r["source"] for r in found})))
        if dates:
            st.caption("Latest: " + date_label(max(dates)))
        for r in found[:5]:
            st.html(story_html(dict(r, description=""), date_label(r["date"]))[1])


def snapshot(latest=False):
    try:
        filename = "latest.json" if latest else "hadoop.json"
        data = json.loads((DATA / filename).read_text(encoding="utf8"))
        articles = data["rows"] if latest else data
        if not articles:
            raise ValueError
        required = {"id", "title", "description", "source", "category", "date", "image", "url", "keywords"}
        for r in articles:
            if not required.issubset(r):
                raise ValueError
            if r["date"] and not isinstance(r["date"], str):
                raise ValueError
            if r["date"]:
                _ = datetime.fromisoformat(r["date"])
        if latest:
            return articles, "YARN · " + date_label(data["time"]), data["application"]
        return articles, "Original Hadoop snapshot · 24 Dec 2026", VIVA
    except (OSError, KeyError, TypeError, ValueError):
        st.warning(("Latest YARN batch" if latest else "Original Hadoop snapshot") + " unavailable. Try Live RSS news.")


def closed():
    state.reading = False


def choose_page(section):
    state.page = section


def feedback(r, value):
    key = r["id"]
    if not value:
        if key in saved:
            del saved[key]
        else:
            saved[key] = r
        return
    previous = votes.pop(key, None)
    liked.pop(key, None)
    if previous != (r["category"], value):
        votes[key] = (r["category"], value)
        if value == 1:
            liked[key] = r


def actions(r, section, slim=False):
    key = r["id"]
    with st.container(horizontal=True, gap="xsmall", key=f"actions_{section}_{key}"):
        if section != "dialog" and st.button("Details", key=f"{section}_open_{key}"):
            opened.pop(key, None)
            opened[key] = r
            profile["log"].append((datetime.now(IST), r["category"]))
            state.reading = True
            story(r)
        if slim:
            return
        for value, label in [(0, "Saved" if key in saved else "Save"), (1, "Like"), (-1, "Dislike")]:
            active = key in saved if not value else votes.get(key, (None, 0))[1] == value
            st.button(label, key=f"{section}_{value}_{key}", on_click=feedback, args=(r, value),
                      type="primary" if active else "secondary")


@st.dialog("Story details", width="large", on_dismiss=closed)
def story(r):
    st.subheader(r["title"])
    st.caption(r["source"] + " · " + date_label(r["date"]))
    if r["image"]:
        st.html(story_html(r, "")[0])
    st.text(summary(r["description"]) or "Open the publisher’s article for the full story.")
    st.link_button("Read at " + r["source"], r["url"], type="primary")
    actions(r, "dialog")
    others = related.get(r["id"], [])[:5]
    same = [x for x in rows if x["category"] == r["category"] and x["id"] != r["id"]][:4]
    for heading, items in [("Other publishers", others), ("More in this category", same)]:
        if items:
            st.subheader(heading)
            for x in items:
                st.link_button(x["source"] + " · " + x["title"], x["url"])


def card(r, section, slim=False, lead=False, ranked=False):
    seen.add(r["id"])
    photo, text = story_html(dict(r, description="") if slim else r, date_label(r["date"]),
                             len(related.get(r["id"], [])), lead)
    with st.container(key="lead" if lead else f"story_{section}_{r['id']}", gap="xsmall"):
        if not slim and not ranked:
            st.html(photo)
        st.html(text)
        actions(r, section, slim)
        if ranked:
            total, reasons = explain(r, profile["interests"], opened, saved, votes)
            with st.expander(f"Why recommended? Score {total:+d}"):
                for reason, points in reasons:
                    st.write(f"**{points:+d}** · {reason}")
                if not reasons:
                    st.write("No matching preferences yet. Ties are ordered newest first.")


def grid(items, section):
    for i in range(0, len(items), 3):
        for col, r in zip(st.columns(3, gap="medium"), items[i:i+3]):
            with col:
                card(r, section)


def paged(items, section, style="grid"):
    if not items:
        st.caption("No stories match this selection.")
        return
    pages = (len(items) + 8) // 9
    number = st.selectbox("Page", range(1, pages+1), format_func=lambda n: f"{n} of {pages}",
                          key="pg_" + section, width=140) if pages > 1 else 1
    start = min(number-1, pages-1) * 9
    subset = items[start:start+9]
    if style == "grid":
        grid(subset, section)
        return
    for i, r in enumerate(subset, start+1):
        left, right = st.columns([1, 2] if style == "personal" else [1, 9])
        if style == "personal":
            left.html(story_html(r, "")[0])
        else:
            left.subheader(f"{i:02d}")
        with right:
            card(r, section, slim=style == "trend", ranked=style == "personal")


def lead_block(items):
    lead = next((r for r in items[:8] if r["image"] and r["description"]), items[0])
    left, right = st.columns([2.1, 1], gap="large")
    with left:
        card(lead, "main", lead=True)
    with right:
        for r in [x for x in items if x != lead][:5]:
            card(r, "side", slim=True)


def personal():
    return sorted(rows, key=lambda r: score(r, profile["interests"], opened, saved, votes), reverse=True)


def interests():
    profile["interests"] = st.pills("Your interests", sorted(list(RULES) + INTERESTS),
                                   selection_mode="multi", default=profile["interests"], key="topics_" + name)


def matches(home=False):
    st.caption("Possible matches from different publishers within two calendar days share at least three meaningful words and at least half the shorter headline’s meaningful words.")
    used = set(seen)
    count = 0
    for r in rows:
        others = [x for x in related.get(r["id"], []) if x["id"] not in used]
        if r["id"] in used or not others:
            continue
        if not home:
            st.divider()
            st.subheader(r["title"])
        terms = lambda x: set(re.findall(r"[a-z]{4,}", x["title"].lower())) - IGNORED
        common = set.union(*(terms(r) & terms(x) for x in others))
        st.html('<div class="meta"><b>' + escape(" · ".join(sorted(common))) + '</b></div>')
        items = [r] + others
        used.update(x["id"] for x in items)
        if home:
            for x in items:
                card(x, "match", slim=True)
        else:
            grid(items, "match")
        count += 1
        if home and count == 3:
            break
    if not count:
        st.caption("No more matching headlines in this collection.")


def front():
    lead_block(rows)
    remaining = lambda: [r for r in rows if r["id"] not in seen]
    if remaining():
        st.subheader("Latest news")
        grid(remaining()[:6], "fresh")
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("India")
        local = [r for r in remaining() if "India" in places[r["id"]]]
        for i, r in enumerate(local[:4]):
            card(r, "local", slim=i > 0)
        if not local:
            st.caption("No additional India coverage in this collection.")
    with right:
        st.subheader("Recommended")
        if any((opened, saved, votes, profile["interests"])):
            for r in [x for x in personal() if x["id"] not in seen][:4]:
                card(r, "picks", slim=True)
        else:
            st.write("Choose topics or open story details to personalise your news.")
        st.button("For You →", on_click=choose_page, args=("For You",))
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Perspectives")
        matches(True)
    with right:
        chart("Categories", categories)
    st.subheader("All stories")
    a, b, c = st.columns(3)
    publisher = a.selectbox("Publisher", ["All"] + sources)
    topic = b.selectbox("Topic", ["All"] + sorted(set(r["category"] for r in rows)))
    order = c.selectbox("Sort", ["Newest", "Oldest", "Trending"])
    items = [r for r in rows if publisher in ("All", r["source"]) and topic in ("All", r["category"])]
    if order == "Oldest":
        items.reverse()
    if publisher == topic == "All" and order == "Newest":
        items = remaining()
        st.caption("Continuing with stories not shown above.")
    paged(rank(items, order, [], []), "all")


def plot(fig, key):
    st.plotly_chart(fig, key=key, theme=None, config={"displayModeBar": False})


def chart(title, totals):
    st.subheader(title)
    if totals:
        plot(bars(totals, dark), title)
    else:
        st.caption("No data in this collection.")


def overview(trending=False):
    left, right = st.columns(2, gap="large")
    with left:
        chart("Categories", categories)
    with right:
        chart("Publishers", Counter(r["source"] for r in rows).most_common())
    chart("Keywords", keywords(rows))
    chart("Country mentions", counts.most_common(10 if trending else 12))
    st.caption("One story can mention several countries. Matches include place names, aliases and the India feed.")
    days = Counter(datetime.fromisoformat(r["date"]).astimezone(IST).date() for r in rows if r["date"])
    if days:
        st.subheader("Daily coverage · IST")
        dates = [max(days) - timedelta(days=d) for d in reversed(range(14))]
        st.bar_chart(pd.DataFrame({"Articles": [days[d] for d in dates]}, index=pd.to_datetime(dates)),
                     color=teal, height=250)
        st.caption(f"{sum(n for d, n in days.items() if d < dates[0])} older articles outside this 14-day window.")


def analytics():
    for col, (label, value) in zip(st.columns(4), [
        ("Articles", len(rows)), ("Publishers", len(sources)), ("Categories", len(categories)),
        ("Duplicates removed", getattr(rows, "duplicates", "—"))
    ]):
        col.metric(label, value)
    if not hasattr(rows, "duplicates"):
        st.caption("Duplicate count unavailable for this collection.")
    st.caption(status + " · " + (job or "No Hadoop job"))
    overview()
    st.subheader("Category share by batch")
    original, latest = snapshot(), snapshot(True)
    if original and latest:
        table = compare_batches(original[0], latest[0])
        st.caption("Publisher coverage and batch sizes vary. Changes reflect the collected articles.")
        fig = px.bar(table, x="Category", y=["Original %", "Latest %"], barmode="group",
                     labels={"value": "Share (%)", "variable": "Batch"},
                     color_discrete_sequence=[teal, "#ED8646"])
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          font_color="#F2F5F8" if dark else "#101828", margin=dict(t=12))
        plot(fig, "batch_share")
        st.dataframe(table, hide_index=True)
    st.subheader("Hive · Original 138 articles")
    try:
        hive = pd.read_csv(DATA / "hive.tsv", sep="\t", names=["Group", "Name", "Articles"])
        for col, field, title in zip(st.columns(2), ["category", "source"], ["Hive categories", "Hive publishers"]):
            totals = hive[hive.Group == field].sort_values("Articles", ascending=False)
            with col:
                chart(title, list(zip(totals.Name, totals.Articles)))
        st.code((DATA.parent / "hadoop/analytics.hql").read_text(), language="sql")
    except (OSError, ValueError, KeyError):
        st.warning("Original Hive analysis unavailable.")


def reader():
    st.header("Reader profiles")
    st.caption("Profiles and feedback stay in this browser session. Reloading or closing the page can clear them.")
    selected = st.selectbox("Active reader", list(profiles), index=list(profiles).index(name))
    if selected != name:
        state.active = selected
        st.rerun()
    with st.form("create", clear_on_submit=True):
        nickname = st.text_input("New reader nickname", max_chars=24, key="nickname").strip()
        if st.form_submit_button("Create profile") and nickname:
            if nickname in profiles:
                st.warning("Choose a different nickname.")
            else:
                state.active = nickname
                st.rerun()
    interests()
    st.write(f"{len(opened)} stories opened in Dispatch · {len(saved)} saved · {len(liked)} liked")
    if opened or saved:
        chart("Favourite categories · opens and saves",
              Counter(x["category"] for x in [*opened.values(), *saved.values()]).most_common())
    if profile["log"]:
        st.subheader("Reading activity")
        st.dataframe([{"Opened (IST)": t.strftime("%d %b %Y %H:%M:%S"), "Category": c}
                      for t, c in reversed(profile["log"])], hide_index=True)
        if st.checkbox("Confirm clearing history for this reader"):
            if st.button("Clear reading history"):
                opened.clear()
                profile["log"].clear()
                st.rerun()
    for title, collection in [("Recently opened", opened), ("Saved", saved), ("Liked", liked)]:
        with st.expander(title):
            for r in list(reversed(collection.values()))[:15 if collection is opened else None]:
                st.html(story_html(dict(r, description=""), date_label(r["date"]))[1])


MODES = ["Live RSS news", "Original Hadoop snapshot", "Latest YARN batch"]
SECTIONS = ["Latest", "For You", "Globe", "Trending", "India", "Perspectives",
            "Saved", "Analytics", "Profile", "About"]

st.html(styles())
with st.container(horizontal=True, vertical_alignment="bottom", key="top"):
    st.html(wordmark(), width=280)
    query = st.text_input("Search all news", key="query", placeholder="Search headlines and summaries",
                          label_visibility="collapsed", width="stretch").strip().lower()
    mode = st.selectbox("Data source", MODES, key="mode", label_visibility="collapsed", width=230)
    refresh = mode == MODES[0] and st.button("Refresh news", icon=":material/refresh:")
if refresh:
    news.clear(False)

if mode != MODES[0]:
    batch = snapshot(mode == MODES[2])
    if not batch:
        st.stop()
    rows, status, job = batch
else:
    rows, origin, checked = news(False)
    update_feed(checked)
    job = None
    if "Offline" in origin:
        status = "Offline archive · NASA"
        st.warning("Feeds unavailable. Showing saved stories until the next check.")
    else:
        status = "Live RSS · Checked " + checked.strftime("%H:%M:%S IST")
sources = sorted({r["source"] for r in rows})

with st.container(key="nav"):
    page = st.radio("Sections", SECTIONS, key="page", horizontal=True, label_visibility="collapsed")
with st.container(key="status_live" if status.startswith("Live") else "status_saved"):
    st.caption(f"{status}   /   {len(rows)} stories   /   {len(sources)} publishers")
st.html(ticker(rows))

profiles = state.setdefault("profiles", {})
name = state.setdefault("active", "Reader")
profile = profiles.setdefault(name, dict(saved={}, opened={}, votes={}, interests=[]))
liked = profile.setdefault("liked", {})
profile.setdefault("log", [])
saved, opened, votes = (profile[k] for k in ("saved", "opened", "votes"))
seen = set()
related = groups(rows)
places = {r["id"]: countries(r) for r in rows}
counts = Counter(place for found in places.values() for place in sorted(found))
categories = Counter(r["category"] for r in rows).most_common()
dark = st.context.theme.type != "light"
teal = "#00E5B0" if dark else "#007A5E"

if query:
    st.subheader("Results for “" + state.query.strip() + "”")
    paged([r for r in rows if query in (r["title"] + " " + r["description"]).lower()], "search")
elif page == "Latest":
    front()
elif page == "For You":
    interests()
    paged(personal(), "personal", "personal")
elif page == "Globe":
    globe_page(rows, places, counts)
    st.caption("Drag to rotate or use arrow keys. Country matches use names, aliases and the India feed. A story can appear in multiple countries.")
elif page == "Trending":
    st.caption("Ranking uses the number of articles per category. Ties show newer stories first. No reader traffic is measured.")
    overview(True)
    st.subheader("Trending stories")
    paged(rank(rows, "Trending", [], []), "trend", "trend")
elif page == "India":
    if mode == MODES[1]:
        st.caption("This snapshot has no feed-section field, so India is matched from place names only.")
    local = [r for r in rows if "India" in places[r["id"]]]
    if local:
        lead_block(local)
        chart("India by category", Counter(r["category"] for r in local).most_common())
        if len(local) > 6:
            paged(local[6:], "india")
    else:
        st.info("No India stories in this collection.")
elif page == "Perspectives":
    st.header("Possible matches")
    matches()
elif page == "Saved":
    if saved:
        paged(list(reversed(saved.values())), "saved")
    else:
        st.info("Save a story to find it here.")
elif page == "Profile":
    reader()
elif page == "Analytics":
    analytics()
elif page == "About":
    st.header("How Dispatch works")
    st.write("Dispatch collects public RSS stories, removes duplicates and groups articles by category. For You ranks stories using your interests, opens, saves and votes.")
    st.html(flow())
    st.caption("The moving dots show direction only. They do not show a running job. Live mode goes straight from cleaning to Streamlit and does not use Hadoop.")
    st.write("Live RSS checks every two minutes while open. If all feeds fail, a saved NASA archive remains available.")
    st.write("The hourly batch needs the local computer and Docker running. Streamlit reads the last verified export from GitHub.")
    latest = snapshot(True)
    if latest:
        st.code(latest[1] + " · " + latest[2])
    st.caption("Change the colour theme in Streamlit settings.")
