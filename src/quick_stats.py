"""Erste Kennzahlen für die Zwischenpräsentation.

Liest die neuesten CSVs aus data/processed/ und gibt aus:
  RQ1: Frauenanteil in ClinicalTrials.gov-Studien, Vorannotation PubMed
  RQ2: Überschneidung der Top-20 zwischen N/W/M (Jaccard), AI-Overview-Quote,
       häufigste Domains je Variante

Aufruf:
  python src/quick_stats.py
"""
from __future__ import annotations

from collections import Counter
from itertools import combinations

import pandas as pd

from common import PROCESSED_DIR


def latest(prefix: str) -> list:
    return sorted(PROCESSED_DIR.glob(f"{prefix}*.csv"))


def rq1() -> None:
    print("\n=== RQ1: ClinicalTrials.gov ===")
    files = latest("clinicaltrials_")
    if not files:
        print("keine Daten"); return
    df = pd.concat(pd.read_csv(f) for f in files).drop_duplicates("nct_id")
    for drug, g in df.groupby("drug"):
        rep = g[g["sex_reported"] == True]
        f, m = rep["n_female"].sum(), rep["n_male"].sum()
        share = f / (f + m) * 100 if f + m else float("nan")
        print(f"{drug:<13} Studien: {len(g):>4} | mit Geschlechterangabe: {len(rep):>4} | "
              f"Frauenanteil gesamt: {share:5.1f} % | Median pro Studie: "
              f"{rep['female_share'].median() * 100:5.1f} % | nur ein Geschlecht: "
              f"{(g['eligible_sex'] != 'ALL').sum()}")

    print("\n=== RQ1: PubMed (Vorannotation – manuell prüfen!) ===")
    files = latest("pubmed_")
    if not files:
        print("keine Daten"); return
    df = pd.concat(pd.read_csv(f) for f in files).drop_duplicates("pmid")
    for drug, g in df.groupby("drug"):
        print(f"{drug:<13} Publikationen: {len(g):>5} | Frauenanteil genannt: "
              f"{g['reports_female_share'].mean() * 100:4.0f} % | geschlechtsspez. Auswertung: "
              f"{g['reports_sex_analysis'].mean() * 100:4.0f} %")


def rq2() -> None:
    print("\n=== RQ2: Google SERPs ===")
    files = latest("serp_results_")
    if not files:
        print("keine Daten"); return
    df = pd.read_csv(files[-1])
    print(f"Datei: {files[-1].name}")
    for (drug, aspect), g in df.groupby(["drug", "aspect"]):
        sets = {v: set(gg["url"]) for v, gg in g.groupby("variant")}
        pairs = []
        for a, b in combinations(sorted(sets), 2):
            j = len(sets[a] & sets[b]) / len(sets[a] | sets[b]) if sets[a] | sets[b] else 0
            pairs.append(f"{a}-{b}: {j:.2f}")
        print(f"{drug:<13} {aspect:<13} Jaccard  " + " | ".join(pairs))

    print("\nHäufigste Domains je Variante (Top-20):")
    for v, g in df.groupby("variant"):
        top = Counter(g["domain"]).most_common(6)
        print(f"  {v}: " + ", ".join(f"{d} ({n})" for d, n in top))

    aio_files = latest("serp_ai_overviews_")
    if aio_files:
        a = pd.read_csv(aio_files[-1])
        print("\nAI Overview angezeigt:")
        for v, g in a.groupby("variant"):
            print(f"  {v}: {g['aio_present'].sum()}/{len(g)}")


if __name__ == "__main__":
    rq1()
    rq2()
