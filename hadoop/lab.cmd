@echo off
set "JAVA_HOME=C:\Java\jdk1.8.0_501"
set "HADOOP_HOME=C:\hadoopsetup\hadoop-3.2.4"
set "HADOOP_CONF_DIR=C:\INT312Lab\conf"
set "PATH=%JAVA_HOME%\bin;%HADOOP_HOME%\bin;%PATH%"
set "S=%HADOOP_HOME%\share\hadoop"
set "CLASSPATH=%HADOOP_CONF_DIR%;%S%\common\*;%S%\common\lib\*;%S%\hdfs\*;%S%\hdfs\lib\*;%S%\mapreduce\*;%S%\mapreduce\lib\*;%S%\yarn\*;%S%\yarn\lib\*;%S%\yarn\timelineservice\*"
cd /d C:\INT312Lab
if errorlevel 1 exit /b 1
if not exist conf\hdfs-site.xml exit /b 1
java -Xmx512m -Djava.net.preferIPv4Stack=true -Dhadoop.home.dir=%HADOOP_HOME% %*
