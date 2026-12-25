CREATE EXTERNAL TABLE IF NOT EXISTS dispatch_articles (
  category STRING, publisher STRING, article_id STRING
) ROW FORMAT DELIMITED FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE LOCATION '/int312/dispatch_hive';
SELECT 'category', category, COUNT(*) FROM dispatch_articles GROUP BY category;
SELECT 'source', publisher, COUNT(*) FROM dispatch_articles GROUP BY publisher;
