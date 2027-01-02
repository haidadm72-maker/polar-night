"""Run inside gh-pages after deployment. Submit changed public documents only."""
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

BASE = "https://pollarnight.com/"


def git(*args):
    return subprocess.check_output(["git", *args], encoding="utf8")


def urls(xml):
    result = {item.text for item in ElementTree.fromstring(xml).findall(".//{*}loc")}
    if not result or not all(re.fullmatch(r"https://pollarnight[.]com/(?:[a-z0-9.-]+[.]html|android/)?", u) for u in result):
        raise ValueError("Invalid sitemap URL")
    return result


def content(html):
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S)
    html = re.sub(r"<strong data-\w+>.*?</strong>", "", html)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def changed(ref):
    old = urls(git("show", ref + ":sitemap.xml"))
    new = urls(Path("sitemap.xml").read_text(encoding="utf8"))
    changes = old ^ new
    for url in old & new:
        name = url[len(BASE):]
        if not name or name.endswith("/"):
            name += "index.html"
        if content(git("show", ref + ":" + name)) != content(Path(name).read_text(encoding="utf8")):
            changes.add(url)
    return sorted(changes)


def notify(items):
    if not items:
        print("No public text changes")
        return
    key = Path("indexnow.txt").read_text(encoding="utf8").strip()
    if not re.fullmatch("[a-zA-Z0-9-]{8,128}", key):
        raise ValueError("Invalid public IndexNow verification file")
    location = BASE + "indexnow.txt"
    agent = "PolarNight-Publisher/1.0 (+https://pollarnight.com/)"
    with urlopen(Request(location, headers={"User-Agent": agent}), timeout=20) as response:
        if response.read().decode().strip() != key:
            raise ValueError("Verification file mismatch")
    data = dict(host="pollarnight.com", key=key, keyLocation=location, urlList=items)
    request = Request("https://api.indexnow.org/indexnow", data=json.dumps(data).encode(),
                      headers={"User-Agent": agent, "Content-Type": "application/json; charset=utf-8"})
    with urlopen(request, timeout=25) as response:
        print("IndexNow HTTP", response.status, "URLs", len(items))
        if response.status not in (200, 202):
            raise RuntimeError("Submission was not accepted")


if __name__ == "__main__":
    items = changed(sys.argv[1])
    if "--preview" in sys.argv:
        print(*items, sep="\n")
    else:
        notify(items)
