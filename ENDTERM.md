# INT312 endterm scope

Source: INT312 Big Data Fundamentals, session 2026–27, pages 1–2.

## What to demonstrate

| Unit | Application to Dispatch |
| --- | --- |
| I – Big Data and Hadoop | RSS is semi-structured. Different publishers illustrate variety, new stories illustrate velocity, and stored articles accumulate in volume. The demo uses a small dataset. |
| II – HDFS and MapReduce | Upload the news file, list it and inspect blocks. The NameNode maintains metadata. The DataNode stores blocks. Replication is set to one on this machine. |
| III – Java MapReduce and YARN | Adapt the word count practical to count stories per category. Show the driver, mapper, reducer and YARN job status. |
| IV – Hive | Optional only if a database demonstration is requested. A GROUP BY query can check category counts. |
| V – HBase and VI – Cassandra | Course topics for revision. Neither database is needed for this file-based project. |

## Verified Java job

1. Store one article per line in HDFS. Include ID, feed section, title and description. Keep the remaining fields in raw.json for the final ID lookup.
2. The mapper counts matches against each category's word list. Give the feed section one extra vote. Choose the highest count, break ties in a fixed order and use General if all counts are zero.
3. Emit the category as key and the article as value. Hadoop groups records with the same key.
4. The reducer writes each article with its category and increments a category counter for each record. Compare the sum of counts with the number of unique input articles.
5. The Java driver sets the input, output, mapper and reducer. YARN ran the Java job with HDFS in a local Linux container. Export the results for Streamlit only after checking them.

## Short viva answers

- **How is this like word count?** Word count groups identical words. Here the key is a category and we count articles in each group.
- **How does personalization work?** Unopened articles come first. Within each group, selected topics come first, then categories opened more often. Ties keep date order.
- **What does trending mean?** The category has more articles in the loaded feed. It does not measure audience popularity.
- **What is the limitation?** A word can have multiple meanings. For example, a headline about a bank sponsoring cricket might match both Business and Sports.
- **What runs today?** Python collects and classifies articles. The local app uses simple category rules. The local Hadoop switch displays 138 Java MapReduce records. The public app reads the exported snapshot.
