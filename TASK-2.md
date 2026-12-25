# Task 2 — Live Dispatch and local processing

[Open Dispatch](https://dispatch-int312.streamlit.app/). The public website uses Streamlit only. Docker runs the local lab separately.

## Choose a dataset

- Leave Use Hadoop snapshot off for live RSS. It checks approximately every two minutes while open.
- Turn it on and choose Viva for the 138 articles in the report. The application ID ends in 0001.
- Choose Latest YARN run for the newer verified batch. The first Task 2 run processed 315 stories from 11 publishers. The ID ends in 0002. About displays the active batch ID.
- Analytics reports the current dataset. The separate Hive section always shows the original viva totals. The original report documents the earlier interface and recommendation rules.

## Windows CMD

Start Docker Desktop and verify the four services using the [Task 1 guide](TASK-1-VIVA.md). Use the existing int312-yarn container with its compiled news.jar and rules.txt.

~~~bat
cd /d "%USERPROFILE%\OneDrive\Desktop\INT312"
.venv\Scripts\python.exe -m hadoop.batch
~~~

This collects current feeds, uploads a fresh TSV file, submits the Java job and compares every ID and category before replacing data/latest.json. The log and output stay in .batches under the timestamp. Each HDFS run uses its own /int312/batches directory. Repeated runs use disk space.

To repeat locally, keep the following command open. Press Ctrl+C to stop. Leave out --hourly for one run.

~~~bat
.venv\Scripts\python.exe -m hadoop.batch --hourly
~~~

To also commit the verified export to main and trigger deployment each time, use the following instead. This requires GitHub credentials and a synchronized main branch. It publishes the news snapshot publicly. Avoid editing the repository during publication.

~~~bat
.venv\Scripts\python.exe -m hadoop.batch --hourly --push
~~~

## Hive practical

The verified viva export was reduced to three tab-separated fields per record (category, publisher and ID) and placed in /int312/dispatch_hive/articles.tsv. Hive 3.1.3 in the lab container uses an embedded Derby catalog. The external table reads HDFS and the two GROUP BY queries count records by category and by publisher.

~~~bat
docker exec int312-yarn bash hive.sh
~~~

Compare the output with data/hive.tsv. Both groups total 138. The website only reads the saved counts. The Hive queries and newer YARN batches do not alter the original viva input.
