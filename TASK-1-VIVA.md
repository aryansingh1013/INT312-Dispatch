# Task 1 — INT312 viva and live demonstration

Start Docker Desktop and use Windows CMD. Docker provides Linux because Windows blocked YARN symbolic links. Hadoop 3.2.4 does the actual work.

## 1. Confirm the cluster

```bat
docker ps
docker exec int312-yarn jps
```

If stopped, run `docker start int312-yarn` and check jps again. Only if all four services are absent, run `docker exec -d int312-yarn bash yarn.sh`, wait 30 seconds and check again. The NameNode manages file locations, DataNode stores blocks, ResourceManager assigns resources and NodeManager runs tasks.

## 2. Show the original input

```bat
docker exec int312-yarn bash yarn.sh hdfs dfs -ls /int312/input
docker exec int312-yarn bash yarn.sh hdfs dfs -cat /int312/input/news.tsv | more
docker exec int312-yarn wc -l news.tsv
```

Press Q to exit more. The local input copy contains 138 lines. Show [News.java](hadoop/News.java). Each line has an ID, feed section, headline and summary. The mapper gives one point per matching keyword and one for the section. It emits category and article. Hadoop groups by category. The reducer retains each article and counts the group. The driver configures and submits the job.

## 3. Run and monitor

Choose a fresh output name for each attempt. Use practice1 for rehearsal and viva1 for the demonstration. If used, increment the number.

```bat
set "OUT=/int312/viva1"
docker exec int312-yarn bash yarn.sh hadoop jar news.jar News /int312/input %OUT%
```

Open [YARN](http://localhost:18088/cluster) and select the newest application. Show map and reduce reaching 100%, FINISHED, SUCCEEDED and 138 input and output records. The new application ID differs from the original.

## 4. Show results

```bat
docker exec int312-yarn bash yarn.sh hdfs dfs -ls %OUT%
docker exec int312-yarn bash yarn.sh hdfs dfs -cat %OUT%/part-r-00000 | more
docker exec int312-yarn bash yarn.sh hdfs dfs -cat %OUT%/part-r-00000 | findstr /B Technology
```

Show _SUCCESS and the reducer file on [HDFS](http://localhost:19871/). For unchanged input expect Technology 27, Sports 24, Health 22, World 16, Environment 15, Science 15, Business 12, Politics 5 and Entertainment 2.

## 5. Connect the website

Open [Dispatch](https://dispatch-int312.streamlit.app/). Turn **Use Hadoop snapshot** ON. Compare the 138 stories and Analytics counts with CMD. Select Science in For You. Open a story and show related articles. About shows the original exported job ID. A new CMD run does not overwrite the website.

Task 2 introduced live RSS as the default after the report screenshots were taken. Switch the snapshot off to demonstrate fresh feeds. Python handles live topics. The saved batch uses Java MapReduce on YARN.
