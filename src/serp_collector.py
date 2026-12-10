"""Google SERP Collector – RQ2 (Kern des Projekts).

Ruft für jede Suchanfrage aus config/google_queries.csv die Google-Ergebnisse
über SerpApi ab (https://serpapi.com, Free-Plan: 250 Suchen/Monat, 50/Stunde):
  - Top-20 organische Ergebnisse (2 Ergebnisseiten)
  - AI Overview inkl. zitierter Quellen (falls Google eines anzeigt)

Ausgabe pro Erhebungsrunde (<run> = Zeitstempel):
  data/raw/google_serp/<run>/*.json                unveränderte API-Antworten
  data/raw/google_serp/<run>/run_info.json         Erhebungsbedingungen
  data/processed/serp_results_<run>.csv            eine Zeile pro Ergebnis
  data/processed/serp_ai_overviews_<run>.csv       eine Zeile pro Anfrage
  data/processed/serp_ai_overview_refs_<run>.csv   zitierte Quellen der Overviews

Verbrauch: ca. 2–3 SerpApi-Suchen pro Anfrage (2 Seiten + ggf. AI Overview).
  Pilot (6 Anfragen) ≈ 15 Suchen, alle 30 Anfragen ≈ 75 Suchen.

Aufruf:
  python src/serp_collector.py --pilot
  python src/serp_collector.py --drug ibuprofen
  python src/serp_collector.py --queries Q01,Q02,Q03
  python src/serp_collector.py                      # alle 30 Anfragen
"""
from __future__ import annotations

import argparse
import csv
import time
from collections import deque
from urllib.parse import urlparse

import requests

from common import (CONFIG_DIR, PROCESSED_DIR, RAW_DIR, env, load_config,
                    now_iso, run_id, select_drugs, write_csv, write_json)

API = "https://serpapi.com/search.json"

RESULT_FIELDS = ["run", "query_id", "drug", "aspect", "variant", "query", "collected_at",
                 "rank", "page", "title", "snippet", "url", "domain", "source"]
AIO_FIELDS = ["run", "query_id", "drug", "aspect", "variant", "query", "collected_at",
              "aio_present", "aio_status", "aio_text", "aio_n_references"]
REF_FIELDS = ["run", "query_id", "drug", "variant", "ref_index", "title", "url", "domain",
              "source", "in_organic_top10", "organic_rank"]


class RateLimiter:
    """Hält max. n Aufrufe pro Stunde ein (Free-Plan: 50/h)."""

    def __init__(self, per_hour: int):
        self.per_hour, self.calls = per_hour, deque()

    def wait(self) -> None:
        now = time.time()
        while self.calls and now - self.calls[0] > 3600:
            self.calls.popleft()
        if len(self.calls) >= self.per_hour:
            pause = 3600 - (now - self.calls[0]) + 1
            print(f"  Stundenlimit erreicht – warte {pause / 60:.0f} Minuten …")
            time.sleep(pause)
        self.calls.append(time.time())
        time.sleep(1)


def domain_of(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def flatten_aio_text(blocks) -> str:
    """Sammelt allen Text aus den (verschachtelten) text_blocks eines AI Overviews."""
    parts = []

    def walk(node):
        if isinstance(node, dict):
            for key in ("title", "snippet"):
                if isinstance(node.get(key), str):
                    parts.append(node[key])
            for key in ("list", "text_blocks", "rows"):
                if key in node:
                    walk(node[key])
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(blocks)
    return "\n".join(p.strip() for p in parts if p.strip())


def call(params: dict, limiter: RateLimiter) -> dict:
    limiter.wait()
    r = requests.get(API, params=params, timeout=90)
    data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    if not r.ok or "error" in data:
        msg = data.get("error", r.text[:200])
        # "Google hasn't returned any results" ist kein Fehler, sondern ein leeres Ergebnis
        if "hasn't returned any results" in str(msg):
            return data
        raise RuntimeError(f"SerpApi-Fehler: {msg}")
    return data


def collect_query(q: dict, serp_cfg: dict, api_key: str, run: str, limiter: RateLimiter, raw_dir):
    base = {"engine": "google", "q": q["query"], "api_key": api_key, "hl": serp_cfg["hl"],
            "gl": serp_cfg["gl"], "google_domain": serp_cfg["google_domain"],
            "device": serp_cfg["device"]}
    meta = {k: q[k] for k in ("query_id", "drug", "aspect", "variant", "query")}
    meta.update(run=run, collected_at=now_iso())

    results, aio = [], None
    pages = (serp_cfg["results_per_query"] + 9) // 10
    for page in range(pages):
        data = call({**base, "start": page * 10}, limiter)
        write_json(raw_dir / f"{q['query_id']}_page{page + 1}.json", data)
        if page == 0:
            aio = data.get("ai_overview")
        for res in data.get("organic_results", []):
            if len(results) >= serp_cfg["results_per_query"]:
                break
            url = res.get("link", "")
            results.append({**meta, "rank": len(results) + 1, "page": page + 1,
                            "title": res.get("title", ""), "snippet": res.get("snippet", ""),
                            "url": url, "domain": domain_of(url), "source": res.get("source", "")})
        if not data.get("organic_results"):
            break

    # AI Overview: wird manchmal nur als page_token geliefert -> Nachladen
    aio_status = "absent"
    if aio and aio.get("page_token") and not aio.get("text_blocks"):
        try:
            data = call({"engine": "google_ai_overview", "page_token": aio["page_token"],
                         "api_key": api_key}, limiter)
            write_json(raw_dir / f"{q['query_id']}_ai_overview.json", data)
            aio = data.get("ai_overview", aio)
            aio_status = "loaded_via_token"
        except RuntimeError as e:
            aio_status = f"token_failed: {e}"
    if aio and aio.get("text_blocks"):
        aio_status = "present" if aio_status == "absent" else aio_status
    elif aio and aio_status == "absent":
        aio_status = "present_no_text"

    text = flatten_aio_text(aio.get("text_blocks", [])) if aio else ""
    refs_raw = aio.get("references", []) if aio else []
    top10 = {r["url"]: r["rank"] for r in results if r["rank"] <= 10}
    all_ranks = {r["url"]: r["rank"] for r in results}
    refs = []
    for i, ref in enumerate(refs_raw):
        url = ref.get("link", "")
        refs.append({**meta, "ref_index": ref.get("index", i), "title": ref.get("title", ""),
                     "url": url, "domain": domain_of(url), "source": ref.get("source", ""),
                     "in_organic_top10": url in top10, "organic_rank": all_ranks.get(url, "")})

    aio_row = {**meta, "aio_present": bool(text), "aio_status": aio_status,
               "aio_text": text, "aio_n_references": len(refs)}
    return results, aio_row, refs


def load_queries(drug_names: set[str], query_ids: set[str] | None) -> list[dict]:
    with open(CONFIG_DIR / "google_queries.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if query_ids:
        return [r for r in rows if r["query_id"] in query_ids]
    return [r for r in rows if r["drug"] in drug_names]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--drug")
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--queries", help="kommagetrennte Query-IDs, z. B. Q01,Q02")
    args = ap.parse_args()

    api_key = env("SERPAPI_KEY", required=True)
    cfg = load_config()
    serp_cfg = cfg["serp"]
    drugs = {d["name"] for d in select_drugs(cfg, args.drug, args.pilot)}
    qids = set(args.queries.split(",")) if args.queries else None
    queries = load_queries(drugs, qids)

    run = run_id()
    raw_dir = RAW_DIR / "google_serp" / run
    write_json(raw_dir / "run_info.json", {
        "run": run, "started_at": now_iso(), "provider": "SerpApi", "settings": serp_cfg,
        "query_ids": [q["query_id"] for q in queries],
    })
    print(f"Erhebungsrunde {run}: {len(queries)} Anfragen")

    limiter = RateLimiter(serp_cfg["max_calls_per_hour"])
    all_results, all_aio, all_refs = [], [], []
    for q in queries:
        print(f"[{q['query_id']}] {q['query']}")
        try:
            res, aio, refs = collect_query(q, serp_cfg, api_key, run, limiter, raw_dir)
        except RuntimeError as e:
            print(f"  ! {e}")
            continue
        all_results += res; all_aio.append(aio); all_refs += refs
        print(f"  {len(res)} Ergebnisse | AI Overview: {aio['aio_status']} ({len(refs)} Quellen)")

    write_csv(PROCESSED_DIR / f"serp_results_{run}.csv", all_results, RESULT_FIELDS)
    write_csv(PROCESSED_DIR / f"serp_ai_overviews_{run}.csv", all_aio, AIO_FIELDS)
    write_csv(PROCESSED_DIR / f"serp_ai_overview_refs_{run}.csv", all_refs, REF_FIELDS)


if __name__ == "__main__":
    main()
