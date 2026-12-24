#!/bin/bash
set -eu
cd /lab
export HADOOP_HOME=/opt/hadoop
export HADOOP_CONF_DIR=/lab/conf
export HADOOP_COMMON_HOME=$HADOOP_HOME HADOOP_HDFS_HOME=$HADOOP_HOME
export HADOOP_MAPRED_HOME=$HADOOP_HOME HADOOP_YARN_HOME=$HADOOP_HOME
export PATH=$HADOOP_HOME/bin:$PATH
export HADOOP_HEAPSIZE_MAX=512
if [ "$#" -gt 0 ]; then exec "$@"; fi
mkdir -p conf
cat > conf/core-site.xml <<'EOF'
<configuration>
<property><name>fs.defaultFS</name><value>hdfs://localhost:9000</value></property>
<property><name>hadoop.tmp.dir</name><value>/lab/storage</value></property>
</configuration>
EOF
echo '<configuration><property><name>dfs.replication</name><value>1</value></property></configuration>' > conf/hdfs-site.xml
cat > conf/yarn-site.xml <<'EOF'
<configuration>
<property><name>yarn.resourcemanager.hostname</name><value>localhost</value></property>
<property><name>yarn.resourcemanager.webapp.address</name><value>0.0.0.0:8088</value></property>
<property><name>yarn.nodemanager.aux-services</name><value>mapreduce_shuffle</value></property>
<property><name>yarn.nodemanager.env-whitelist</name><value>JAVA_HOME,PATH,HADOOP_HOME,HADOOP_COMMON_HOME,HADOOP_HDFS_HOME,HADOOP_CONF_DIR,HADOOP_YARN_HOME,HADOOP_MAPRED_HOME</value></property>
<property><name>yarn.nodemanager.resource.memory-mb</name><value>4096</value></property>
<property><name>yarn.scheduler.minimum-allocation-mb</name><value>512</value></property>
</configuration>
EOF
cat > conf/mapred-site.xml <<'EOF'
<configuration>
<property><name>mapreduce.framework.name</name><value>yarn</value></property>
<property><name>mapreduce.application.classpath</name><value>/opt/hadoop/share/hadoop/mapreduce/*:/opt/hadoop/share/hadoop/mapreduce/lib/*</value></property>
<property><name>yarn.app.mapreduce.am.resource.mb</name><value>1024</value></property>
<property><name>yarn.app.mapreduce.am.command-opts</name><value>-Xmx512m</value></property>
</configuration>
EOF
if [ ! -d storage/dfs/name ]; then hdfs namenode -format -nonInteractive >format.log 2>&1; fi
hdfs namenode >nn.log 2>&1 &
hdfs datanode >dn.log 2>&1 &
yarn resourcemanager >rm.log 2>&1 &
yarn nodemanager >nm.log 2>&1 &
wait
