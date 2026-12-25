import json
from collections import Counter
from datetime import datetime, timezone, timedelta
from html import escape
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from design import masthead
from discovery import countries, WORLD, INTERESTS, groups, score
from pipeline import DATA, FEEDS, RULES, load
from ranking import rank

st.set_page_config(page_title="Dispatch | News", layout="wide")
st.html(masthead())
REFRESH_SECONDS = 120
IST = timezone(timedelta(hours=5, minutes=30))
VIVA = "application_1798127931784_0001"
latest = json.loads((DATA/"latest.json").read_text(encoding="utf8"))
state = st.session_state


@st.cache_data(ttl=REFRESH_SECONDS, show_spinner="Checking news feeds…")
def news(use_export):
    return (*load(use_export), datetime.now(IST))


@st.fragment(run_every=10)
def update_feed(checked):
    if (datetime.now(IST) - checked).total_seconds() >= REFRESH_SECONDS:
        st.rerun()


def date_label(value):
    if not value:
        return "Date unavailable"
    return datetime.fromisoformat(value).astimezone(IST).strftime("%d %b %Y · %H:%M IST")


with st.container(horizontal=True, vertical_alignment="center", key="feed_controls"):
    feed_status = st.empty()
    use_export = st.toggle("Use Hadoop snapshot", help="Choose the viva dataset or the latest verified YARN run.")
    if use_export:
        batch = st.selectbox("Batch", ["Viva · 138 stories", "Latest YARN run"], label_visibility="collapsed", width=200)
    elif st.button("Refresh news", icon=":material/refresh:"):
        news.clear(False)
if use_export and batch == "Latest YARN run":
    rows = latest["rows"]
    status = "YARN · " + date_label(latest["time"])
    job = latest["application"]
else:
    rows, origin, checked = news(use_export)
    job = VIVA if use_export else None
    if use_export:
        status = "Viva snapshot · 24 Dec 2026"
    else:
        update_feed(checked)
        if "Offline" in origin:
            status = "Offline archive · NASA"
            st.warning("Feeds unavailable. Showing saved stories until the next check.")
        else:
            status = "Live RSS · Checked " + checked.strftime("%H:%M:%S IST")
sources = sorted({r["source"] for r in rows})
feed_status.caption(f"{status}   /   {len(rows)} stories   /   {len(sources)} publishers")
page = st.radio("Sections", ["Latest","For You","Globe","Trending","India","Perspectives","Saved","Analytics","Profile","About"],
                horizontal=True, label_visibility="collapsed")
profiles = state.setdefault("profiles", {})
name = state.setdefault("active", "Reader")
profile = profiles.setdefault(name, dict(saved={}, opened={}, votes={}, interests=[]))
saved, opened, votes = (profile[k] for k in ("saved","opened","votes"))
if page == "Profile":
    st.header("Reader profiles")
    st.caption("Profiles, saved stories and feedback stay in this browser session. Reloading or closing it can clear them.")
    selected = st.selectbox("Active reader", list(profiles), index=list(profiles).index(name))
    if selected != name:
        state.active = selected
        st.rerun()
    with st.form("create", clear_on_submit=True):
        nickname = st.text_input("New reader nickname",max_chars=24).strip()
        if st.form_submit_button("Create profile") and nickname:
            state.active = nickname
            st.rerun()
    st.write(f"{len(opened)} opened · {len(saved)} saved · {len(votes)} ratings")
    if st.button("Clear reading history"):
        opened.clear()
        st.rerun()

if page in ("Profile","For You","Latest"):
    with st.expander("Choose your interests", expanded=page != "Latest"):
        profile["interests"] = st.multiselect("Topics for "+name, sorted(list(RULES)+INTERESTS),
                                               default=profile["interests"], key="topics_"+name)
        st.caption("Choose a topic, then open For You. Likes, saves and reading history also influence the order.")
if page == "Profile":
    st.subheader("Recently opened")
    for r in reversed(list(opened.values())[-15:]):
        st.link_button(r["title"], r["url"])
    st.stop()

if page == "About":
    st.header("How Dispatch works")
    st.code("RSS → clean and deduplicate → category rules → reader preferences\nHDFS → Java MapReduce on YARN → verified export → Streamlit")
    st.write("Live mode checks public RSS feeds about every two minutes while open. Refresh news checks immediately. A saved NASA archive covers a complete outage.")
    st.write("For You adds 5 points for a chosen interest. Each opened story adds 2 to its category, each bookmark adds 4, and each like adds 3. A dislike subtracts 3 from the category. Already opened stories lose 5 points. Dates break ties.")
    st.write("Story groups use shared headline words. Country matches use feed sections and place names. Both can miss context. Open the original publisher to check a story.")
    st.write("Hadoop runs locally. The website reads exported results. Hive groups the original viva records by category and publisher.")
    if job:
        st.code(job)
    st.write("Choose a light or dark theme in Streamlit Settings. Reader profiles last for this session.")
    st.link_button("Map data · Natural Earth", "https://www.naturalearthdata.com/")
    st.stop()

places = {r["id"]:countries(r) for r in rows}
counts = Counter(place for names in places.values() for place in names)
related = groups(rows)
if page == "Analytics":
    st.header("Coverage dashboard")
    today = datetime.now(IST).date()
    published = sum(bool(r["date"]) and datetime.fromisoformat(r["date"]).astimezone(IST).date()==today for r in rows)
    metrics = [("Articles",len(rows)),("Published today",published),("Publishers",len(sources)),
               ("Duplicates removed",getattr(rows,"duplicates","N/A"))]
    for col,(label,value) in zip(st.columns(4),metrics):
        col.metric(label,value)
    if hasattr(rows,"responding"):
        st.caption(f"{rows.responding} of {len(FEEDS)} feeds returned usable stories. Today uses Indian Standard Time.")
    else:
        st.caption("Duplicate counts are only available for live collection.")
    df=pd.DataFrame(rows)
    for col,field in zip(st.columns(2),["category","source"]):
        totals=df[field].value_counts()
        col.plotly_chart(px.bar(x=totals.values,y=totals.index,orientation="h",
            labels={"x":"Articles","y":""},title="Articles by "+field,color_discrete_sequence=["#20af9b"]))
    dates=pd.to_datetime(df.date,utc=True,errors="coerce").dt.tz_convert(IST).dt.date.value_counts().sort_index()
    if len(dates):
        st.plotly_chart(px.line(x=dates.index,y=dates.values,markers=True,
                    labels={"x":"Date","y":"Articles"},title="Publishing activity"))
    st.subheader("Recurring keywords")
    st.write(" · ".join(f"{w} ({n})" for w,n in Counter(w for r in rows for w in r["keywords"]).most_common(12)))
    st.subheader("Latest verified Hadoop batch")
    st.text(f'{latest["application"]} · {len(latest["rows"])} records · {date_label(latest["time"])}')
    st.subheader("Hive results · 138-story viva dataset")
    st.caption("Saved query results for the original YARN run. These totals stay fixed when the live feed changes.")
    hive=pd.read_csv(DATA/"hive.tsv",sep="\t",names=["Group","Name","Articles"])
    for col,group in zip(st.columns(2),["category","source"]):
        col.dataframe(hive[hive.Group==group].sort_values("Articles",ascending=False),hide_index=True)
    st.code((DATA.parent/"hadoop/analytics.hql").read_text(),language="sql")
    st.stop()

def mark(r):
    opened.pop(r["id"],None)
    opened[r["id"]]=r


@st.dialog("Story details",width="large")
def story(r):
    st.subheader(r["title"])
    st.text(r["description"])
    st.link_button("Read at "+r["source"],r["url"],type="primary")
    if related.get(r["id"]):
        st.subheader("Other publishers")
        for item in related[r["id"]][:5]:
            st.link_button(item["source"]+" · "+item["title"],item["url"])
    st.subheader("More in this category")
    for item in [x for x in rows if x["category"]==r["category"] and x["id"]!=r["id"]][:4]:
        st.link_button(item["title"],item["url"])


def actions(r):
    key=r["id"]
    with st.container(horizontal=True,gap="small"):
        if st.button("Details",key="open"+key):
            mark(r)
            story(r)
        if st.button("Saved" if key in saved else "Save",key="save"+key,
                     type="primary" if key in saved else "secondary"):
            if key in saved:
                del saved[key]
            else:
                saved[key]=r
            st.rerun()
        for value,icon,label in [(1,"thumb_up","Like"),(-1,"thumb_down","Dislike")]:
            active=votes.get(key,("",0))[1]==value
            if st.button(":material/"+icon+":",key=label+key,help=label,
                         type="primary" if active else "secondary"):
                if active:
                    del votes[key]
                else:
                    votes[key]=(r["category"],value)
                st.rerun()


feed=rows
if page=="Globe":
    st.header("Explore the world")
    st.caption("Drag to rotate, zoom with + or −, and select a marker or highlighted country. Counts include mentions, so a story can appear in several places.")
    if not counts:
        st.info("No country mentions in this collection.")
        st.stop()
    globe=st.components.v2.component("dispatch_world",
        html='<div><canvas width="800" height="800" aria-label="World news globe"></canvas><button value="0.5" aria-label="Zoom in">+</button><button value="-0.5" aria-label="Zoom out">−</button></div>',
        css="div{background:#07192e;text-align:center;border-radius:22px;padding:12px}canvas{display:block;width:100%;max-width:480px;margin:auto;touch-action:none;cursor:grab}button{font:24px sans-serif;background:#144260;color:white;border:0;border-radius:10px;margin:4px;width:46px;cursor:pointer}",
        js=Path(__file__).with_name("globe.js").read_text(encoding="utf8"))
    left,right=st.columns([1.55,1])
    names=[c for c,_ in counts.most_common()]
    if state.get("region") not in names:
        state.region=names[0]
    def select_region():
        pick=state["earth"].get("country")
        if pick in names:
            state.region=pick
    with left:
        globe(data={"map":WORLD,"counts":dict(counts),"center":state.region},key="earth",on_country_change=select_region)
    with right:
        region=st.selectbox("Country",names,key="region",format_func=lambda x:f"{x} ({counts[x]})")
        feed=[r for r in rows if region in places[r["id"]]]
        st.subheader(region)
        for item in feed[:3]:
            st.link_button(item["title"],item["url"])
elif page=="Saved":
    st.header("Saved by "+name)
    feed=list(reversed(saved.values()))
    st.caption("Bookmarks from all feeds in this session. Select Saved on a story to remove it.")
elif page=="India":
    st.header("India")
    feed=[r for r in rows if "India" in places[r["id"]]]
elif page=="Perspectives":
    st.header("Across publishers")
    st.caption("Possible matches share at least three headline words within two calendar days. Compare the original reporting below.")
    seen=set()
    for r in rows:
        if r["id"] in seen or r["id"] not in related:
            continue
        others=[o for o in related[r["id"]] if o["id"] not in seen]
        if not others:
            continue
        with st.container(border=True):
            st.subheader(r["title"])
            for item in [r]+others:
                st.link_button(item["source"]+" · "+item["title"],item["url"])
                seen.add(item["id"])
    if not seen:
        st.info("No matching headlines from different publishers yet.")
    st.stop()
elif page=="For You":
    st.caption(f"Ranked for {name} · {len(opened)} opened · {len(saved)} saved")
elif page=="Trending":
    st.caption("Topics with more articles appear first. Dates break ties. This measures coverage, not clicks.")
if not feed:
    st.info("Save a story to find it here." if page=="Saved" else "No stories available for this view.")
    st.stop()

if page=="Latest":
    ticker="".join(f'<a target="_blank" rel="noopener noreferrer" href="{escape(r["url"])}">{escape(r["title"])}</a>' for r in rows[:7])
    st.html(f'<div class="ticker"><b>HEADLINES</b><div><section>{ticker}</section></div></div>')
a,b,c=st.columns([2,1,1])
query=a.text_input("Search",placeholder="Search headlines and summaries…", label_visibility="collapsed")
source=b.selectbox("Publisher",["All publishers"]+sorted({r["source"] for r in feed}),label_visibility="collapsed")
order=c.selectbox("Sort",(["Recommended"] if page in ("For You","Trending") else [])+
                  (["Recently saved"] if page=="Saved" else [])+["Newest first","Oldest first"],label_visibility="collapsed")
with st.container(horizontal=True,vertical_alignment="center"):
    topic=st.pills("Topics",sorted({r["category"] for r in feed}),label_visibility="collapsed")
    picker=st.container(width=145)
if order=="Recommended":
    if page=="For You":
        feed=sorted(feed,key=lambda r:score(r,profile["interests"],opened,saved,votes),reverse=True)
    else:
        feed=rank(feed,page,[],[])
elif order=="Oldest first":
    feed=sorted(feed,key=lambda r:(not r["date"],r["date"]))
elif order=="Newest first":
    feed=sorted(feed,key=lambda r:r["date"],reverse=True)
feed=[r for r in feed if (not topic or topic==r["category"])
     and (source=="All publishers" or r["source"]==source)
     and query.lower().strip() in (r["title"]+" "+r["description"]).lower()]
if not feed:
    st.info("No matches. Clear a filter or try another search.")
    st.stop()
featured=page=="Latest"
size=10 if featured else 9
pages=(len(feed)+size-1)//size
number=picker.selectbox("Page",range(1,pages+1),format_func=lambda i:f"Page {i} of {pages}",
                         label_visibility="collapsed", key=f"page_{page}_{topic}_{source}_{query}_{order}_{job}") if pages>1 else 1
items=feed[(number-1)*size:number*size]


def display(r,lead=False):
    pic=f'<img class="photo" referrerpolicy="no-referrer" alt="" src="{escape(r["image"])}">' if r["image"] else ""
    if lead and pic:
        image_col,body=st.columns([1.15,1],vertical_alignment="center")
        image_col.html(pic)
    else:
        if pic:
            st.html(pic)
        body=st.container()
    with body:
        count=len(related.get(r["id"],[]))
        extra=f" · {count} related" if count else ""
        st.html(f'<div class="tag">{escape(r["category"])} / {escape(r["source"])}{extra}</div>'
                f'<a class="story" target="_blank" rel="noopener noreferrer" href="{escape(r["url"])}">{escape(r["title"])}</a>')
        st.caption(date_label(r["date"]))
        if r["description"]:
            st.text(r["description"])
        actions(r)


if featured:
    with st.container(key="lead"):
        display(items[0],True)
    items=items[1:]
for i,r in enumerate(items):
    if i%3==0:
        columns=st.columns(3,gap="medium")
    with columns[i%3], st.container(key="article_"+r["id"]):
        display(r)
