"""ClinicalTrials.gov Collector – RQ1 (Repräsentation von Frauen und Männern).

Nutzt die offizielle ClinicalTrials.gov API v2 (kein Key nötig). Erhoben werden
Studien zum Wirkstoff (Intervention) mit veröffentlichten Ergebnissen und
Studienbeginn im konfigurierten Zeitraum. Aus den Baseline-Daten werden die
Teilnehmenden nach Geschlecht ausgelesen.

Ausgabe:
  data/raw/clinicaltrials/<drug>_<run>.json       Rohdaten
  data/processed/clinicaltrials_<drug>_<run>.csv  eine Zeile pro Studie

Aufruf:
  python src/clinicaltrials_collector.py --pilot
  python src/clinicaltrials_collector.py --drug bisoprolol
  python src/clinicaltrials_collector.py
"""
from __future__ import annotations

import argparse
import time

import requests

from common import (PROCESSED_DIR, RAW_DIR, load_config, run_id, select_drugs,
                    write_csv, write_json)

API = "https://clinicaltrials.gov/api/v2/studies"

FIELDS = [
    "nct_id", "drug", "title", "study_type", "phases", "conditions", "start_date",
    "eligible_sex", "std_ages", "n_total", "n_female", "n_male", "female_share",
    "sex_reported", "sex_measure_title",
]


def _get(d: dict, *path, default=None):
    for p in path:
        if not isinstance(d, dict):
            return default
        d = d.get(p)
        if d is None:
            return default
    return d


def _to_int(v) -> int | None:
    try:
        return int(float(str(v).replace(",", "")))
    except (TypeError, ValueError):
        return None


def extract_sex_counts(study: dict) -> dict:
    """Liest Frauen/Männer aus dem Baseline-Modul. Gibt None-Werte zurück,
    wenn nichts berichtet ist (das ist selbst ein Befund!)."""
    base = _get(study, "resultsSection", "baselineCharacteristicsModule", default={})
    groups = base.get("groups", [])
    total_ids = [g["id"] for g in groups if g.get("title", "").strip().lower() == "total"]
    use_ids = set(total_ids) if total_ids else {g["id"] for g in groups}

    # Gesamtzahl aus den denoms (Teilnehmende)
    n_total = None
    for denom in base.get("denoms", []):
        if denom.get("units", "").lower() == "participants":
            vals = [_to_int(c.get("value")) for c in denom.get("counts", []) if c.get("groupId") in use_ids]
            vals = [v for v in vals if v is not None]
            if vals:
                n_total = sum(vals)

    result = {"n_total": n_total, "n_female": None, "n_male": None,
              "sex_reported": False, "sex_measure_title": ""}
    for measure in base.get("measures", []):
        title = measure.get("title", "")
        if not any(k in title.lower() for k in ("sex", "gender")):
            continue
        female = male = 0
        found = False
        for cls in measure.get("classes", []):
            for cat in cls.get("categories", []):
                cat_title = cat.get("title", "").strip().lower()
                vals = [_to_int(m.get("value")) for m in cat.get("measurements", []) if m.get("groupId") in use_ids]
                count = sum(v for v in vals if v is not None)
                if cat_title in ("female", "females", "women", "woman"):
                    female += count; found = True
                elif cat_title in ("male", "males", "men", "man"):
                    male += count; found = True
        if found:
            result.update(n_female=female, n_male=male, sex_reported=True, sex_measure_title=title)
            break
    return result


def study_row(study: dict, drug: str) -> dict:
    ps = study.get("protocolSection", {})
    row = {
        "nct_id": _get(ps, "identificationModule", "nctId", default=""),
        "drug": drug,
        "title": _get(ps, "identificationModule", "briefTitle", default=""),
        "study_type": _get(ps, "designModule", "studyType", default=""),
        "phases": "; ".join(_get(ps, "designModule", "phases", default=[]) or []),
        "conditions": "; ".join(_get(ps, "conditionsModule", "conditions", default=[]) or []),
        "start_date": _get(ps, "statusModule", "startDateStruct", "date", default=""),
        "eligible_sex": _get(ps, "eligibilityModule", "sex", default=""),
        "std_ages": "; ".join(_get(ps, "eligibilityModule", "stdAges", default=[]) or []),
    }
    row.update(extract_sex_counts(study))
    f, m = row["n_female"], row["n_male"]
    row["female_share"] = round(f / (f + m), 4) if row["sex_reported"] and (f + m) > 0 else None
    return row


def collect(drug: dict, year_from: int, year_to: int, run: str) -> None:
    name = drug["name"]
    # Nur nach dem Wirkstoff suchen; Zeitraum und "mit Ergebnissen" werden
    # danach lokal gefiltert (robuster als die Filter-Syntax der API).
    params = {"query.intr": drug["ct_term"], "pageSize": 200, "countTotal": "true", "format": "json"}
    studies, token, total = [], None, "?"
    while True:
        if token:
            params["pageToken"] = token
        r = requests.get(API, params=params, timeout=60)
        if not r.ok:
            raise SystemExit(f"ClinicalTrials.gov-Fehler {r.status_code}: {r.text[:500]}\nURL: {r.url}")
        data = r.json()
        studies.extend(data.get("studies", []))
        total = data.get("totalCount", total)
        print(f"[{name}] {len(studies)}/{total} Studien geladen")
        token = data.get("nextPageToken")
        if not token:
            break
        time.sleep(0.5)

    write_json(RAW_DIR / "clinicaltrials" / f"{name}_{run}.json", studies)

    def in_scope(s: dict) -> bool:
        start = _get(s, "protocolSection", "statusModule", "startDateStruct", "date", default="")
        year = _to_int(start[:4]) if start else None
        return bool(s.get("hasResults")) and year is not None and year_from <= year <= year_to

    selected = [s for s in studies if in_scope(s)]
    print(f"  davon mit Ergebnissen und Studienbeginn {year_from}–{year_to}: {len(selected)}")
    rows = [study_row(s, name) for s in selected]
    write_csv(PROCESSED_DIR / f"clinicaltrials_{name}_{run}.csv", rows, FIELDS)

    rep = [r for r in rows if r["sex_reported"]]
    if rep:
        f = sum(r["n_female"] for r in rep); m = sum(r["n_male"] for r in rep)
        print(f"  {len(rep)}/{len(rows)} Studien mit Geschlechterangabe | "
              f"Frauenanteil gesamt {f / (f + m) * 100:.1f} % ({f} F / {m} M)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--drug")
    ap.add_argument("--pilot", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    run = run_id()
    for drug in select_drugs(cfg, args.drug, args.pilot):
        collect(drug, cfg["year_from"], cfg["year_to"], run)


if __name__ == "__main__":
    main()
