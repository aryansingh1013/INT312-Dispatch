import java.io.IOException;
import java.util.Locale;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.*;
import org.apache.hadoop.mapreduce.*;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;
import org.apache.hadoop.mapreduce.lib.output.FileOutputFormat;

public class News {
    public static class NewsMapper extends Mapper<LongWritable, Text, Text, Text> {
        public void map(LongWritable key, Text value, Context context)
                throws IOException, InterruptedException {
            String[] row = value.toString().split("\t", 4);
            String[] words = (row[2] + " " + row[3]).toLowerCase(Locale.ROOT).split("[^\\p{L}]+");
            String best = "General";
            int highest = 0;
            for (String rule : context.getConfiguration().getStrings("news.rules")) {
                String[] terms = rule.split(" ");
                int score = terms[0].equals(row[1]) ? 1 : 0;
                for (String word : words) {
                    for (int i = 1; i < terms.length; i++) {
                        if (word.equals(terms[i])) score++;
                    }
                }
                if (score > highest) {
                    highest = score;
                    best = terms[0];
                }
            }
            context.write(new Text(best), value);
        }
    }

    public static class NewsReducer extends Reducer<Text, Text, Text, Text> {
        public void reduce(Text category, Iterable<Text> articles, Context context)
                throws IOException, InterruptedException {
            for (Text article : articles) {
                context.write(category, article);
                context.getCounter("Articles", category.toString()).increment(1);
            }
        }
    }

    public static void main(String[] args) throws Exception {
        Configuration conf = new Configuration();
        conf.setStrings("news.rules", java.nio.file.Files.readAllLines(
                java.nio.file.Paths.get("rules.txt")).toArray(new String[0]));
        Job job = Job.getInstance(conf, "INT312 News Categorization");
        job.setJarByClass(News.class);
        job.setMapperClass(NewsMapper.class);
        job.setReducerClass(NewsReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        job.setNumReduceTasks(1);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        FileOutputFormat.setOutputPath(job, new Path(args[1]));
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}
