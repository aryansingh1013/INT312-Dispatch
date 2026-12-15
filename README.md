# Dispatch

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

1. pipeline.py requests seven RSS sections concurrently. It strips HTML, normalizes whitespace and UTC dates, extracts frequent non-stopwords, scores topic matches plus a feed prior, then keeps the newest record per canonical link or normalized headline. Run `python pipeline.py` to refresh the NASA archive from live entries.
2. ranking.py combines TF-IDF vectors for selected topics and the mean of opened stories. Cosine similarity scores document alignment. Unseen stories come first. Cold starts preserve date order. Trending measures similarity to the collection plus a declining bonus by date rank. Similar stories use a single document as the query.
3. app.py caches results for 15 minutes. Details opens a session-local reading interaction. Charts cover the entire loaded dataset. Topic rules can misclassify stories and syndicated paraphrases may survive deduplication. Feed availability and remote thumbnails depend on publishers.

## Deployment

Push the project to GitHub on main. At [Community Cloud](https://share.streamlit.io/) create a public app from the repository, select main and app.py, select Python 3.13 under advanced settings and deploy. No secrets required. Verify in a signed-out browser by loading stories and opening Analytics. Check build logs for dependency errors and confirm the Python version if imports fail.

## Future Hadoop integration

No Hadoop job has been executed for this prototype. The optional data/hadoop.json path expects a nonempty UTF-8 array matching data/sample.json, newest first, with unique IDs and HTTP(S) source links. Only publish it after validating real Streaming output. It takes precedence over live feeds. Commit the export and push to refresh the app. Raw articles and intermediates are currently processed in memory.
