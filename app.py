from collections import Counter
from datetime import datetime, timezone, timedelta
from html import escape

import pandas as pd
import plotly.express as px
import streamlit as st

from pipeline import DATA, load
from ranking import rank

st.set_page_config(page_title="Dispatch | News", layout="wide")
st.html("""<style>
.block-container{max-width:1220px;padding-top:3.6rem}
.mast{font: bold 52px Georgia;letter-spacing:-3px;border-bottom:3px solid #152d30}
.mast span,.tag{color:#006858}
.tag{font:700 12px sans-serif;letter-spacing:1px;text-transform:uppercase;margin:6px 0}
.story{font: bold 24px/1.14 Georgia;letter-spacing:-.5px;margin:8px 0}
.photo{width:100%;aspect-ratio:1.85;object-fit:cover;background:#e4ebe6;border-radius:6px}
</style><div class="mast">Dispatch<span>.</span></div>""")

IST = timezone(timedelta(hours=5, minutes=30))


@st.cache_data(ttl=300, show_spinner="Checking news feeds…")
def news(use_export):
    return (*load(use_export), datetime.now(IST))


@st.fragment(run_every=300)
def update_feed(checked):
    if (datetime.now(IST) - checked).total_seconds() >= 300:
        st.rerun()


with st.container(horizontal=True, vertical_alignment="center"):
    use_export = (DATA / "hadoop.json").exists() and st.toggle(
        "Use Hadoop snapshot", help="Show the 138 articles from the INT312 YARN demonstration.")
    if not use_export and st.button("Refresh news", icon=":material/refresh:"):
        news.clear(False)
rows, origin, checked = news(use_export)
if not use_export:
    update_feed(checked)
sources = sorted({r["source"] for r in rows})
topics = sorted({r["category"] for r in rows})
if use_export:
    status = "Hadoop export · 24 Dec 2026 · Saved YARN results"
elif "Offline" in origin:
    status = "Offline archive · NASA"
    st.warning("Feeds are unavailable. Showing saved stories until the next check.")
else:
    status = "Live RSS · Checked " + checked.strftime("%d %b, %H:%M IST")
st.caption(f"{status}   /   {len(rows)} stories   /   {len(sources)} publishers")
page = st.radio("Sections", ["Latest", "For You", "Trending", "Analytics", "About"],
                horizontal=True, label_visibility="collapsed")
history = st.session_state.setdefault("history", [])
interests = st.session_state.setdefault("topics", [])


@st.dialog("Story details", width="large")
def story(row):
    if row["id"] not in history:
        history.append(row["id"])
    st.subheader(row["title"])
    st.write(row["description"])
    st.link_button("Read at " + row["source"], row["url"], type="primary")
    st.divider()
    st.markdown("**More in this category**")
    related = rank(rows, "", [], [], rows.index(row)+1)[:4]
    if not related:
        st.caption("No other stories in this category yet.")
    for item in related:
        st.link_button(item["title"], item["url"])


if page == "About":
    st.header("How Dispatch works")
    st.write("Multi-Source News Aggregation & Personalized Recommendation Engine")
    st.subheader("System architecture")
    st.code("RSS feeds → raw entries → clean & deduplicate\n"
            "→ Python topic scoring → article records\n"
            "→ Category matching → Streamlit")
    st.write("Topic words and feed sections vote for a category. Opening story details adds the article to your session profile. For You shows unopened stories first, then prioritizes selected topics and categories you open most often. External link clicks are not tracked.")
    st.write("Live RSS checks for updates every five minutes while this page is open. Refresh news checks immediately. Missing feeds are skipped. If all fail, a saved NASA archive appears. Publishers own their articles.")
    st.write("Hadoop snapshot — HDFS → Java MapReduce on YARN → JSON export. The mapper scores keywords and the reducer groups articles by category. Streamlit reads the saved output.")
    if use_export:
        st.code("application_1798127931784_0001")
    st.stop()

if page == "Analytics":
    st.header("Coverage snapshot")
    df = pd.DataFrame(rows)
    for col, field in zip(st.columns(2), ["category", "source"]):
        counts = df[field].value_counts()
        col.plotly_chart(px.bar(x=counts.values, y=counts.index, orientation="h",
            labels={"x":"Articles", "y":""}, title="Articles by "+field,
            color_discrete_sequence=["#006858"]))
    dates = df.date.str[:10].replace("", None).dropna().value_counts().sort_index()
    st.plotly_chart(px.line(x=dates.index, y=dates.values, markers=True,
        labels={"x":"Publication date","y":"Articles"}, title="Publishing activity"))
    words = Counter(w for r in rows for w in r["keywords"]).most_common(12)
    st.subheader("Recurring keywords")
    st.write(" · ".join(f"{w} ({n})" for w,n in words))
    st.stop()

if page == "For You":
    interests = st.multiselect("Choose interests", topics, default=[t for t in interests if t in topics])
    st.session_state.topics = interests
    st.caption(f"{len(history)} stories opened this session. Choose topics or open story details to personalize your feed.")
elif page == "Trending":
    st.caption("Categories with more stories appear first. Ties show the newest story first. No traffic data is used.")

a,b,c = st.columns([2,1,1])
query = a.text_input("Search", placeholder="Search headlines and summaries…", label_visibility="collapsed")
source = b.selectbox("Publisher", ["All publishers"]+sources, label_visibility="collapsed")
order = c.selectbox("Sort", (["Recommended"] if page != "Latest" else []) +
                    ["Newest first","Oldest first"], label_visibility="collapsed")
topic = st.pills("Topics", topics, label_visibility="collapsed")
india = any(r.get("section") == "India" for r in rows) and st.checkbox("India feed only")
feed = rank(rows, page, interests, history) if order == "Recommended" else rows
if order == "Oldest first":
    feed = sorted(rows, key=lambda r:(not r["date"], r["date"]))
feed = [r for r in feed if (not topic or topic == r["category"])
        and (not india or r.get("section") == "India")
        and (source == "All publishers" or r["source"] == source)
        and query.lower().strip() in (r["title"]+" "+r["description"]).lower()]
if not feed:
    st.info("No matches. Clear a filter or try another search.")
    st.stop()
pages = (len(feed)+8)//9
number = st.selectbox("Page", range(1,pages+1), format_func=lambda i:f"Page {i} of {pages}",
                      label_visibility="collapsed", width=160) if pages > 1 else 1
for i,row in enumerate(feed[(number-1)*9:number*9]):
    if i%3 == 0:
        columns = st.columns(3, gap="medium")
    with columns[i%3]:
        st.divider()
        if row["image"]:
            st.html(f'<img class="photo" alt="" referrerpolicy="no-referrer" src="{escape(row["image"])}">')
        st.html(f'<div class="tag">{escape(row["category"])} &nbsp; / &nbsp; {escape(row["source"])}</div>'
                f'<div class="story">{escape(row["title"])}</div>')
        st.caption(datetime.fromisoformat(row["date"]).astimezone(IST).strftime(
            "%d %b %Y · %H:%M IST") if row["date"] else "Date unavailable")
        st.text(row["description"] or "Visit the publisher for the full story.")
        with st.container(horizontal=True):
            if st.button("Details & similar", key=row["id"]):
                story(row)
            st.link_button("Original ↗", row["url"])
