# Dispatch

[Task 1 — CMD and viva walkthrough](TASK-1-VIVA.md)

Task 2 adds live news, automatic checks every two minutes, manual refresh, India filtering and IST timestamps.

Multi-Source News Aggregation & Personalized Recommendation Engine for INT312.

## Windows CMD

From the project root, use Python 3.13. The Windows default on the development machine is Python 2.7.

```bat
"%LocalAppData%\Programs\Python\Python313\python.exe" -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python -m streamlit run app.py
```

For a fresh manual build, create the directories with `mkdir INT312 && cd INT312 && mkdir data tests .streamlit` before adding the source files. A checkout already contains these directories.

## Pipeline

1. pipeline.py reads 15 RSS feeds from 11 publishers. The number available can change. It skips invalid records and keeps the newest entry for each normalized title or canonical URL.
2. discovery.py scores selected interests (+5), opened categories (+2 per story), saves (+4), likes (+3) and dislikes (-3). An opened article loses five points. Details records an open. External clicks are not tracked. Profiles last for the current session.
3. The Globe view uses a Streamlit custom component with bundled [Natural Earth country outlines](https://www.naturalearthdata.com/about/terms-of-use/). It needs no other web server. Country matches are based on place mentions and feed sections. Perspectives suggests related coverage using shared words, not verified equivalence.
4. [Task 2 batch and Hive guide](TASK-2.md)

## Deployment

Push the project to GitHub on main. At [Community Cloud](https://share.streamlit.io/) create a public app from the repository, select main and app.py, select Python 3.13 under advanced settings and deploy. No secrets required. Verify in a signed-out browser by loading stories and opening Analytics. Check build logs for dependency errors and confirm the Python version if imports fail.

## Hadoop practical

[Successful YARN run and screenshot commands](hadoop/YARN.md) · [Earlier Windows local runner](hadoop/REPORT.md)

Hadoop 3.2.4 processed 138 articles from four publishers using Java 8 and HDFS. The Windows local runner was followed by a Linux YARN run in Docker. The website defaults to live RSS. Turn on Use Hadoop snapshot for the original results in data/hadoop.json. No cluster runs in Streamlit Cloud.

The Java driver reads rules.txt generated alongside news.tsv by python -m hadoop.news prepare. The verified YARN reducer output was downloaded to C:/INT312Lab/yarn-result.tsv. Running python -m hadoop.news publish checks IDs and category assignments against raw.json, joins the records and writes the snapshot. Update the date and application ID in app.py when replacing the snapshot.

The decorative globe uses CSS 3D transforms and pauses on hover. Live mode checks the age of the feed every ten seconds and reloads the data after two minutes. The saved YARN snapshot stays fixed.
