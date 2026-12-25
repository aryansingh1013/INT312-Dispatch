"""Run from Windows CMD with python -m hadoop.batch [--hourly] [--push]."""
from datetime import datetime, timezone
from pathlib import Path
import sys
import subprocess
import time
import json
import re
from pipeline import collect, DATA


def run(*cmd):
    return subprocess.run(cmd, check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, encoding="utf8", errors="replace").stdout


def batch():
    if "--push" in sys.argv:
        if run("git","branch","--show-current").strip() != "main":
            raise ValueError("Publication requires the main branch.")
        run("git","fetch","origin","main")
        if run("git","rev-parse","HEAD") != run("git","rev-parse","origin/main"):
            raise ValueError("Sync main before publishing a batch.")
    rows = collect()
    if len({r["source"] for r in rows}) < 2:
        raise ValueError("Too few publishers. Keeping the last successful export.")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    folder = DATA.parent / ".batches" / stamp
    folder.mkdir(parents=True)
    remote = "/int312/batches/" + stamp
    work = "/lab/batch" + stamp
    docker = ["docker","exec","int312-yarn"]
    dfs = docker + ["bash","yarn.sh","hdfs","dfs"]
    run(*docker,"mkdir",work)
    with (folder/"news.tsv").open("w",encoding="utf8",newline="") as f:
        for r in rows:
            print(r["id"],r["hint"],r["title"],r["description"],sep="\t",file=f)
    run("docker","cp",str(folder/"news.tsv"),"int312-yarn:"+work+"/news.tsv")
    run(*dfs,"-mkdir","-p",remote+"/input")
    run(*dfs,"-put",work+"/news.tsv",remote+"/input/")
    log = run(*docker,"bash","yarn.sh","hadoop","jar","news.jar","News",remote+"/input",remote+"/output")
    (folder/"job.log").write_text(log,encoding="utf8")
    app = re.search(r"application_\d+_\d+",log)
    if not app or "completed successfully" not in log:
        raise ValueError("Unverified YARN run")
    run(*dfs,"-get",remote+"/output/part-r-00000",work+"/result.tsv")
    run("docker","cp","int312-yarn:"+work+"/result.tsv",str(folder/"result.tsv"))
    result = {}
    for line in (folder/"result.tsv").read_text(encoding="utf8").splitlines():
        category,key,*_ = line.split("\t")
        if key in result:
            raise ValueError("Duplicate output ID")
        result[key] = category
    if result != {r["id"]:r["category"] for r in rows}:
        raise ValueError("Output does not match reference rules")
    for r in rows:
        r["category"] = result[r["id"]]
        r["description"] = " ".join(r["description"].split()[:18])
    payload = dict(application=app.group(),time=datetime.now(timezone.utc).isoformat(),rows=rows)
    target = DATA/"latest.json"
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps(payload,ensure_ascii=False),encoding="utf8")
    temp.replace(target)
    print(app.group(),len(rows),"verified",flush=True)
    if "--push" in sys.argv:
        run("git","add","data/latest.json")
        run("git","commit","--only","-m","Publish verified news batch "+stamp,"--","data/latest.json")
        run("git","push","origin","main")


if __name__ == "__main__":
    while True:
        try:
            batch()
        except subprocess.CalledProcessError as e:
            print(e.stdout[-1500:],flush=True)
            if "--hourly" not in sys.argv:
                raise
        except (ValueError,OSError) as e:
            print(e,flush=True)
            if "--hourly" not in sys.argv:
                raise
        if "--hourly" not in sys.argv:
            break
        time.sleep(3600)
