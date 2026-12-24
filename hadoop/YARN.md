# INT312 report screenshots

Use Windows CMD. The Docker container runs Hadoop 3.2.4 and Java 8 on Linux because native Windows denied symbolic links. Docker only provides the environment. The course work is HDFS, Java MapReduce and YARN. Capture the dashboards before restarting Docker, since YARN history may disappear.

1. Capture the four Java services and one running worker. The ResourceManager allocates resources and NodeManager runs tasks.

~~~bat
docker exec int312-yarn jps
docker exec int312-yarn bash yarn.sh yarn node -list
~~~

2. Capture the HDFS input and the first two records. The mapper reads ID, section, title and description.

~~~bat
docker exec int312-yarn bash yarn.sh hdfs dfs -ls /int312/input
docker exec int312-yarn head -2 news.tsv
~~~

3. Capture [YARN application details](http://127.0.0.1:18088/cluster/app/application_1798127931784_0001) with the job name, MAPREDUCE type, application ID, FINISHED and SUCCEEDED. The [cluster overview](http://127.0.0.1:18088/cluster) shows the worker and completed job.

4. Capture the saved job log from the successful run. The mapper chooses a category. The reducer writes every article and counts articles per category.

~~~bat
cd /d C:\INT312Lab
findstr /C:"Submitted application" /C:"map 0%" /C:"map 100%" /C:"completed successfully" /C:"Map input records" /C:"Reduce output records" yarn-success.log
more +68 yarn-success.log
~~~

5. Capture _SUCCESS, part-r-00000 and the first two categorized records. The first field is the reducer key.

~~~bat
docker exec int312-yarn bash yarn.sh hdfs dfs -ls /int312/output
docker exec int312-yarn head -2 yarn-result.tsv
~~~

6. Capture the public [Dispatch](https://dispatch-int312.streamlit.app/) homepage with the snapshot on, 138 stories and four publishers. Capture Analytics separately, showing nine categories. About shows the application ID. The website reads saved output and can switch to live RSS.

## Optional repeat demonstration

Run only with the original container running. Use a new output path every time. This creates a new application ID. Preserve the original evidence.

~~~bat
docker exec int312-yarn bash yarn.sh hadoop jar news.jar News /int312/input /int312/demo2
~~~

If Docker restarted, run docker start int312-yarn and check jps. Only if all four services are absent, run docker exec -d int312-yarn bash yarn.sh to restart them. Do not format HDFS.
