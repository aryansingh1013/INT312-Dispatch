"""Presentation only: HTML fragments, score explanations and chart styling."""
import re
from collections import Counter
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from discovery import EXTRA, score


def styles():
    return "<style>" + Path(__file__).with_name("dispatch.css").read_text(encoding="utf8") + "</style>"


def wordmark():
    return ('<div class="mark">Dispatch<b>.</b>'
            '<small>Many sources. One perspective. Yours.</small></div>')


def ticker(rows):
    links = "".join(f'<a target="_blank" rel="noopener noreferrer" href="{escape(r["url"])}">'
                    f'{escape(r["title"])}</a>' for r in rows[:8])
    # The list appears twice so the loop has no gap. The copy is hidden from screen readers.
    copy = links.replace("<a ", '<a tabindex="-1" aria-hidden="true" ')
    return f'<div class="tick"><b>Latest headlines</b><div><section>{links}{copy}</section></div></div>'


def summary(text):
    """Mark cut text with an ellipsis. Live text is cut at 220 characters, batches at 18 words."""
    if len(text) >= 220:
        return text.rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return text + "…" if len(text.split()) == 18 and text[-1] not in ".!?" else text


def story_html(r, when, related=0, lead=False):
    image = (f'<img loading="{"eager" if lead else "lazy"}" referrerpolicy="no-referrer" alt="" '
             f'data-topic="{escape(r["category"])}" src="{escape(r["image"])}">') if r["image"] else ""
    note = f" · {related} related" if related else ""
    text = f'<p class="dek">{escape(summary(r["description"]))}</p>' if r["description"] else ""
    return (f'<div class="shot"><span>{escape(r["category"])}</span>{image}</div>',
            f'<div class="meta"><b>{escape(r["category"])}</b> · {escape(r["source"])} · {escape(when)}{note}</div>'
            f'<a class="head" target="_blank" rel="noopener noreferrer" href="{escape(r["url"])}">'
            f'{escape(r["title"])}</a>{text}')


def explain(row, interests, opened, saved, votes):
    """Split discovery.score() into readable parts. test_explain checks they add up."""
    category = row["category"]
    text = row["title"] + " " + row["description"]
    matched = [i for i in interests if i == category or
               (i in EXTRA and re.search(EXTRA[i], text, re.I))]
    reads = sum(a["category"] == category for a in opened.values())
    saves = sum(a["category"] == category for a in saved.values())
    likes = sum(t == category and v == 1 for t, v in votes.values())
    dislikes = sum(t == category and v == -1 for t, v in votes.values())
    parts = [("Matches your interest in " + ", ".join(matched), 5 * bool(matched)),
             (f"{reads} opened in {category}", 2 * reads),
             (f"{saves} saved in {category}", 4 * saves),
             (f"{likes} liked in {category}", 3 * likes),
             (f"{dislikes} disliked in {category}", -3 * dislikes),
             ("You already opened this story", -5 * (row["id"] in opened))]
    return score(row, interests, opened, saved, votes), [p for p in parts if p[1]]


NOISE = set("over new after says live news updates amid more first from into about "
            "year day back us how why she he my man people ahead december".split())


def keywords(rows, n=15):
    """Number of stories using each stored keyword, without generic headline words."""
    found = Counter(w for r in rows for w in r["keywords"] if w not in NOISE)
    return found.most_common(n)


def bars(totals, dark, highlight=None):
    """Horizontal bars, largest first. totals is a list of (label, number)."""
    ink, muted, teal, orange = (("#F2F5F8", "#9BA9BC", "#00E5B0", "#FF8A4C") if dark
                                else ("#101828", "#52606D", "#007A5E", "#B8460E"))
    labels, values = zip(*totals)
    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", text=values, textposition="outside",
                           cliponaxis=False, hovertemplate="%{y}: %{x} articles<extra></extra>",
                           marker_color=[orange if x == highlight else teal for x in labels]))
    fig.update_layout(height=34 * len(labels) + 20, margin=dict(l=0, r=36, t=4, b=4), bargap=.42,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Public Sans, sans-serif", size=14, color=ink),
                      xaxis=dict(visible=False), yaxis=dict(autorange="reversed", automargin=True, ticksuffix="  "))
    return fig


def compare_batches(original, latest):
    """Share of each batch by category. Shares are fair because the batches differ in size."""
    a, b = (Counter(r["category"] for r in rows) for rows in (original, latest))
    table = pd.DataFrame([{"Category": c, "Original": a[c], "Latest": b[c],
                           "Original %": round(100 * a[c] / len(original), 1),
                           "Latest %": round(100 * b[c] / len(latest), 1)} for c in sorted(a | b)])
    table["Change (points)"] = (table["Latest %"] - table["Original %"]).round(1)
    return table.sort_values("Latest", ascending=False)


STAGES = [
    ("RSS feeds", "15 feeds, 11 publishers", "Public feeds listed in pipeline.py. Some can be unavailable at any moment."),
    ("Python collection", "pipeline.collect()", "Requests all feeds in parallel and keeps up to 24 entries from each."),
    ("Data cleaning", "process() and unique()", "Removes HTML and invalid links. Keeps the newest copy of a repeated title or URL."),
    ("JSON to TSV", "ID, section, title, summary", "The original run saved raw.json, then wrote news.tsv. The recurring batch writes the TSV directly from the collected records."),
    ("HDFS", "Distributed storage", "Stores the TSV. NameNode keeps metadata, DataNode keeps blocks."),
    ("YARN", "Resource management", "ResourceManager allocates containers. NodeManager runs the tasks."),
    ("Java MapReduce", "hadoop/News.java", "The Java driver sets the input, output, mapper and a single reducer."),
    ("Mapper → Shuffle → Reducer", "One mapper, one reducer", "The mapper picks a category from the word rules. Shuffle groups by category. The reducer writes and counts the articles."),
    ("Verified output", "IDs and categories checked", "Python compares every result with the reference rules and rejects any mismatch."),
    ("GitHub", "data/latest.json", "The verified batch is committed to the main branch."),
    ("Streamlit", "This dashboard", "Reads the exported files. No Hadoop cluster runs in Streamlit Cloud."),
]
HIVE = ("Hive analysis", "Separate branch from HDFS", "Two GROUP BY queries count the original 138 articles by category and publisher.")


def flow():
    cells = "".join(f'<div tabindex="0" style="--i:{i}"{" class=hive" if s is HIVE else ""}><b>{s[0]}</b>'
                    f'<span>{s[1]}</span><p>{s[2]}</p></div>' for i, s in enumerate(STAGES + [HIVE]))
    return f'<div class="flow">{cells}</div>'
