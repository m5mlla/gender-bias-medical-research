"""Webpage Collector – Grundlage für RQ3.

Liest eine serp_results_<run>.csv, ruft jede eindeutige URL einmal ab
(robots.txt wird beachtet), extrahiert den Haupttext mit trafilatura und
dokumentiert den Abrufstatus.

Ausgabe:
  data/raw/webpages/<run>/<id>.html          unverändertes HTML
  data/processed/webpages_<run>.csv          eine Zeile pro eindeutiger URL

Aufruf:
  python src/webpage_collector.py data/processed/serp_results_20261212T1830Z.csv
  python src/webpage_collector.py <csv> --top 10     # nur Ränge 1–10
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import time
from pathlib import Path
from urllib import robotparser
from urllib.parse import urlparse

import requests
import trafilatura

from common import PROCESSED_DIR, RAW_DIR, now_iso, write_csv

UA = "DIS18-research-bot/0.1 (TH Koeln student project; non-commercial)"
FIELDS = ["page_id", "url", "domain", "min_rank", "query_ids", "fetched_at", "status",
          "http_status", "title", "date", "text_chars", "text"]

_robots: dict[str, robotparser.RobotFileParser | None] = {}


def allowed(url: str) -> bool:
    p = urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        rp = robotparser.RobotFileParser()
        try:
            r = requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=15)
            rp.parse(r.text.splitlines() if r.ok else [])
            _robots[base] = rp
        except requests.RequestException:
            _robots[base] = None
    rp = _robots[base]
    return True if rp is None else rp.can_fetch(UA, url)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("serp_csv", type=Path)
    ap.add_argument("--top", type=int, default=20, help="nur Ergebnisse bis zu diesem Rang")
    args = ap.parse_args()

    with open(args.serp_csv, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if int(r["rank"]) <= args.top]
    run = rows[0]["run"] if rows else "unknown"

    urls: dict[str, dict] = {}
    for r in rows:
        u = urls.setdefault(r["url"], {"url": r["url"], "domain": r["domain"],
                                       "min_rank": int(r["rank"]), "query_ids": set()})
        u["min_rank"] = min(u["min_rank"], int(r["rank"]))
        u["query_ids"].add(r["query_id"])
    print(f"{len(rows)} Ergebnisse -> {len(urls)} eindeutige URLs")

    raw_dir = RAW_DIR / "webpages" / run
    raw_dir.mkdir(parents=True, exist_ok=True)
    out = []
    for i, u in enumerate(urls.values(), 1):
        page_id = hashlib.sha1(u["url"].encode()).hexdigest()[:12]
        rec = {**u, "page_id": page_id, "query_ids": ";".join(sorted(u["query_ids"])),
               "fetched_at": now_iso(), "status": "", "http_status": "", "title": "",
               "date": "", "text_chars": 0, "text": ""}
        try:
            if not allowed(u["url"]):
                rec["status"] = "blocked_by_robots"
            else:
                r = requests.get(u["url"], headers={"User-Agent": UA}, timeout=30)
                rec["http_status"] = r.status_code
                if not r.ok:
                    rec["status"] = "http_error"
                elif "html" not in r.headers.get("content-type", ""):
                    rec["status"] = "not_html"
                else:
                    (raw_dir / f"{page_id}.html").write_text(r.text, encoding="utf-8")
                    meta = trafilatura.extract_metadata(r.text)
                    text = trafilatura.extract(r.text, include_comments=False) or ""
                    rec.update(status="ok" if text else "no_text", text=text,
                               text_chars=len(text),
                               title=(meta.title if meta and meta.title else ""),
                               date=(meta.date if meta and meta.date else ""))
        except requests.RequestException as e:
            rec["status"] = f"request_error: {type(e).__name__}"
        print(f"  [{i}/{len(urls)}] {rec['status']:<18} {u['url'][:80]}")
        out.append(rec)
        time.sleep(1)

    write_csv(PROCESSED_DIR / f"webpages_{run}.csv", out, FIELDS)


if __name__ == "__main__":
    main()
