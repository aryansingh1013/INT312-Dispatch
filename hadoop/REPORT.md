# INT312 practical — Windows CMD

This lab uses Hadoop 3.2.4 and JDK 8. lab.cmd sets the paths and runs the named Hadoop class using only the project configuration. The existing installation's NameNode is separate. Never format either NameNode for this exercise.

## 1. Installation and storage evidence

Open a fresh ordinary CMD window and run the following. Screenshot the versions and both XML files to document the Java runtime, HDFS address, storage directories and replication factor of one.

~~~bat
cd /d C:\INT312Lab
C:\Java\jdk1.8.0_501\bin\java -version
lab.cmd org.apache.hadoop.util.VersionInfo
type conf\core-site.xml
type conf\hdfs-site.xml
findstr /i "successfully formatted" format.log
jps
~~~

After a reboot only, if both lab services are stopped, run these commands once. Keep the windows open. Stop only those two foreground windows with Ctrl+C when finished, DataNode first. Never use stop-all against the original cluster.

~~~bat
start "INT312 NameNode" cmd /k lab.cmd org.apache.hadoop.hdfs.server.namenode.NameNode
start "INT312 DataNode" cmd /k lab.cmd org.apache.hadoop.hdfs.server.datanode.DataNode
~~~

Screenshot jps and the report showing one live DataNode. Open http://127.0.0.1:19870/ for the NameNode dashboard.

~~~bat
jps
lab.cmd org.apache.hadoop.hdfs.tools.DFSAdmin -report
~~~

## 2. HDFS practical

Screenshot directory creation, upload, listing and a preview. Use a new directory on each repeat. The original job input is /int312/input/news.tsv. This example uses another path to preserve it.

~~~bat
lab.cmd org.apache.hadoop.fs.FsShell -mkdir -p /int312/demo1
lab.cmd org.apache.hadoop.fs.FsShell -put news.tsv /int312/demo1/
lab.cmd org.apache.hadoop.fs.FsShell -ls /int312/demo1
lab.cmd org.apache.hadoop.fs.FsShell -cat /int312/demo1/news.tsv | more
~~~

Press Q to exit more. Input fields are ID, feed section, title and summary. The feed section gives one vote. Each matching word adds another vote. The first highest score wins. The reducer writes the winning category and article and counts records per category.

## 3. Actual job evidence

Screenshot each group. The first shows successful completion and record counts. The second shows the output file, success marker and category column. Use the original log for this run.

~~~bat
findstr /i /c:"map 100" /c:"completed successfully" /c:"Map input records" /c:"Reduce output records" run1.log
more +175 run1.log
~~~

~~~bat
lab.cmd org.apache.hadoop.fs.FsShell -ls /int312/jobs/run1
lab.cmd org.apache.hadoop.fs.FsShell -cat /int312/jobs/run1/part-r-00000 | more
~~~

To demonstrate the job again, capture compilation, submission and completion. Use a new output name each time. The short username prevents Windows path encoding problems and owns only the lab jobs directory.

~~~bat
set "S=C:\hadoopsetup\hadoop-3.2.4\share\hadoop"
C:\Java\jdk1.8.0_501\bin\javac.exe -cp "%S%\common\*;%S%\mapreduce\*;%S%\common\lib\*" News.java
C:\Java\jdk1.8.0_501\bin\jar.exe cf news.jar News*.class
set "HADOOP_USER_NAME=int312"
lab.cmd org.apache.hadoop.util.RunJar news.jar News /int312/demo1 /int312/jobs/run2
set "HADOOP_USER_NAME="
~~~

## 4. Export and website

The original output was downloaded to result.tsv. Verify the ID and category of every record against the reference data and screenshot the totals. Run from the project folder.

~~~bat
cd /d "%USERPROFILE%\OneDrive\Desktop\INT312"
.venv\Scripts\python.exe -m hadoop.news verify
.venv\Scripts\python.exe -m streamlit run app.py
~~~

Enable Use Hadoop snapshot. Capture the active mode, 138 stories and Analytics. Agreement with the Python rules checks implementation consistency. It does not establish human classification accuracy. The job ID begins with job_local. Do not label this a YARN job.
