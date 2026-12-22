"""Fetch the raw files listed in data/SOURCES.json and check each against its sha256. Run with: make data"""
import hashlib
import json
import time
from pathlib import Path

import requests

API = "https://api-open.data.gov.sg/v1/public/api/datasets"


def raw_get(url):
    r = requests.get(url, timeout=600)
    r.raise_for_status()
    return r.content


def http_get(url, raw=raw_get, sleep=time.sleep):
    if not url.startswith("data.gov.sg:"):
        return raw(url)
    # the API makes the file first and hands out a link when it is ready; without a key it allows few requests
    dataset = url.split(":")[1]
    for _ in range(10):
        sleep(6)
        link = (json.loads(raw(f"{API}/{dataset}/poll-download")).get("data") or {}).get("url")
        if link:
            return raw(link)
        raw(f"{API}/{dataset}/initiate-download")
    raise SystemExit(f"data.gov.sg never prepared {dataset}. Try again later.")


def fetch(folder, get=http_get):
    for f in json.loads((folder / "SOURCES.json").read_text())["files"]:
        path = folder / "raw" / f["path"]
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == f["sha256"]:
            continue
        body = get(f["url"])
        if hashlib.sha256(body).hexdigest() != f["sha256"]:
            raise SystemExit(f"{path.name} is not the version used here. data.gov.sg replaces its files every month and keeps no old ones. "
                             "The tables in data/ still give all the results: use make all.")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        print(path, len(body))


if __name__ == "__main__":
    fetch(Path("data"))
