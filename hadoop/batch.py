"""Run from Windows CMD with python -m hadoop.batch [--hourly] [--push]."""
from datetime import datetime, timezone
from pathlib import Path
import sys
import subprocess
import time
import json
import re
from pipeline import collect, DATA


def status(message):
    print(datetime.now().isoformat(timespec="seconds"), message, flush=True)


def run(*cmd, timeout=90):
    return subprocess.run(cmd, check=True, timeout=timeout, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, encoding="utf8", errors="replace").stdout


def prepare_lab():
    status("Checking Docker engine")
    try:
        run("docker","version","--format","{{.Server.Version}}", timeout=20)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        status("Requesting Docker Desktop startup")
        run("docker","desktop","start", timeout=180)
    container = "int312-yarn"
    status("Checking int312-yarn")
    if run("docker","inspect","-f","{{.State.Running}}",container).strip() != "true":
        run("docker","start",container)
    docker = ["docker","exec",container]
    services = {"NameNode","DataNode","ResourceManager","NodeManager"}
    for attempt in range(15):
        listing = run(*docker,"jps",timeout=20)
        (DATA.parent/"hourly-services.log").write_text(listing, encoding="utf8")
        present = services.intersection(listing.split())
        if not present and attempt == 0:
            status("Starting the existing Hadoop lab")
            run(*docker,"test","-d","/lab/storage/dfs/name")
            run("docker","exec","-d",container,"bash","yarn.sh")
        elif present == services:
            try:
                lab = docker + ["bash","yarn.sh"]
                safe = run(*lab,"hdfs","dfsadmin","-safemode","get",timeout=20)
                nodes = run(*lab,"yarn","node","-list",timeout=20)
                if "Safe mode is OFF" in safe and "RUNNING" in nodes:
                    status("HDFS writable and YARN worker running")
                    return
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                status(str(exc))
        else:
            status("Waiting for " + ", ".join(sorted(services-present)))
        time.sleep(5)
    raise RuntimeError("Hadoop not ready. See hourly-services.log")


def batch():
    if "--scheduled" in sys.argv:
        prepare_lab()
    pending = DATA.parent / ".batches" / "pending.txt"
    if "--push" in sys.argv:
        if run("git","branch","--show-current").strip() != "main":
            raise ValueError("Publication requires the main branch.")
        status("Checking GitHub main")
        run("git","fetch","origin","main")
        head = run("git","rev-parse","HEAD").strip()
        remote_head = run("git","rev-parse","origin/main").strip()
        # Retry only our own verified commit after a network interruption.
        if pending.exists() and pending.read_text().strip() == head and head != remote_head:
            run("git","push","origin",head+":refs/heads/main")
            remote_head = head
        if head != remote_head:
            raise ValueError("Sync main before publishing a batch.")
        pending.unlink(missing_ok=True)
    status("Collecting RSS feeds")
    rows = collect()
    status(f"Collected {len(rows)} records")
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
    status("Submitting YARN job " + stamp)
    log = run(*docker,"bash","yarn.sh","hadoop","jar","news.jar","News",remote+"/input",remote+"/output",timeout=600)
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
        if run("git","rev-parse","HEAD").strip() != head or run("git","branch","--show-current").strip() != "main":
            raise ValueError("Branch changed during processing. Skipping publication.")
        status("Publishing verified data/latest.json")
        run("git","commit","--only","-m","Publish verified news batch "+stamp,"--","data/latest.json")
        commit = run("git","rev-parse","HEAD").strip()
        pending.write_text(commit)
        run("git","push","origin",commit+":refs/heads/main")
        pending.unlink()
        status("Published to GitHub " + commit[:10])


if __name__ == "__main__":
    while True:
        try:
            batch()
        except subprocess.CalledProcessError as e:
            print(e.stdout[-1500:],flush=True)
            if "--hourly" not in sys.argv:
                raise
        except (ValueError,OSError,RuntimeError,subprocess.TimeoutExpired) as e:
            print(e,flush=True)
            if "--hourly" not in sys.argv:
                raise
        if "--hourly" not in sys.argv:
            break
        time.sleep(3600)
