#!/bin/bash
set -eu
cd /lab
export HIVE_HOME=/opt/hive HIVE_CONF_DIR=/lab/hiveconf
mkdir -p hiveconf
if [ ! -d metastore_db ]; then
  bash yarn.sh /opt/hive/bin/schematool -dbType derby -initSchema >schema.log 2>&1
fi
bash yarn.sh /opt/hive/bin/hive -S --hiveconf hive.execution.engine=mr --hiveconf hive.exec.mode.local.auto=true -f analytics.hql
