"""PubMed Collector – RQ1 (Berichterstattung) und Evidenzbasis für RQ3.

Ruft klinische Studien zu den Wirkstoffen aus config/drugs.yaml über die
NCBI E-utilities ab und speichert:
  data/raw/pubmed/<drug>_<run>.xml        unveränderte Rohdaten
  data/processed/pubmed_<drug>_<run>.csv  eine Zeile pro Publikation

Zusätzlich eine regelbasierte VORannotation (muss manuell geprüft werden):
  mentions_women / mentions_men / reports_female_share / reports_sex_analysis

Aufruf:
  python src/pubmed_collector.py --pilot            # nur Pilot-Wirkstoff(e)
  python src/pubmed_collector.py --drug sertraline
  python src/pubmed_collector.py                    # alle Wirkstoffe
  python src/pubmed_collector.py --pilot --max 200  # Anzahl begrenzen
"""
from __future__ import annotations

import argparse
import re
import time
import xml.etree.ElementTree as ET

import requests

from common import (PROCESSED_DIR, RAW_DIR, env, load_config, run_id,
                    select_drugs, write_csv)

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
BATCH = 200

STUDY_FILTER = (
    '("clinical trial"[Publication Type] OR "observational study"[Publication Type]) '
    'AND "humans"[MeSH Terms] AND "adult"[MeSH Terms] AND english[Language] '
    'NOT ("review"[Publication Type] OR "systematic review"[Publication Type] '
    'OR "meta-analysis"[Publication Type] OR "editorial"[Publication Type] '
    'OR "comment"[Publication Type] OR "clinical trial protocol"[Publication Type])'
)

FIELDS = [
    "pmid", "doi", "pmcid", "drug", "year", "journal", "title", "publication_types",
    "mesh_female", "mesh_male", "mentions_women", "mentions_men",
    "reports_female_share", "reports_sex_analysis", "evidence_snippet", "abstract",
]

# --- regelbasierte Vorannotation -------------------------------------------
RE_WOMEN = re.compile(r"\b(wom[ae]n|female[s]?|girls?|pregnan\w*|postmenopausal)\b", re.I)
RE_MEN = re.compile(r"\b(m[ae]n|male[s]?|boys?)\b", re.I)
RE_FEMALE_SHARE = re.compile(
    r"(\d{1,3}(?:\.\d+)?\s?%\s*(?:were\s+)?(?:wom[ae]n|female))"
    r"|((?:wom[ae]n|female[s]?)\D{0,15}\d{1,3}(?:\.\d+)?\s?%)"
    r"|(\b\d+\s+(?:wom[ae]n|females)\b)"
    r"|(\b(?:sex|gender)\s*\((?:m|f|male|female)[/,]?)",
    re.I,
)
RE_SEX_ANALYSIS = re.compile(
    r"\b(sex[- ](?:differen\w+|specific|stratified|based|related)"
    r"|gender[- ](?:differen\w+|specific|stratified|based|related)"
    r"|stratified by (?:sex|gender)"
    r"|(?:differ\w*|interaction)\s+(?:by|between)\s+(?:sex|gender|men and women|women and men|males and females)"
    r"|in (?:women|females) (?:compared|than|versus|vs\.?) (?:in )?(?:men|males)"
    r"|in (?:men|males) (?:compared|than|versus|vs\.?) (?:in )?(?:women|females))",
    re.I,
)


def pre_annotate(text: str) -> dict:
    snippet = ""
    m = RE_SEX_ANALYSIS.search(text) or RE_FEMALE_SHARE.search(text)
    if m:
        a, b = max(0, m.start() - 80), min(len(text), m.end() + 80)
        snippet = "…" + text[a:b].replace("\n", " ") + "…"
    return {
        "mentions_women": bool(RE_WOMEN.search(text)),
        "mentions_men": bool(RE_MEN.search(text)),
        "reports_female_share": bool(RE_FEMALE_SHARE.search(text)),
        "reports_sex_analysis": bool(RE_SEX_ANALYSIS.search(text)),
        "evidence_snippet": snippet,
    }


# --- API --------------------------------------------------------------------
def _params(extra: dict) -> dict:
    p = {"db": "pubmed", "tool": "dis18-gender-bias"}
    if env("NCBI_EMAIL"):
        p["email"] = env("NCBI_EMAIL")
    if env("NCBI_API_KEY"):
        p["api_key"] = env("NCBI_API_KEY")
    p.update(extra)
    return p


def _pause() -> None:
    # Ohne API-Key max. 3 Anfragen/s, mit Key 10/s
    time.sleep(0.12 if env("NCBI_API_KEY") else 0.4)


def esearch(term: str) -> tuple[int, str, str]:
    r = requests.get(f"{EUTILS}/esearch.fcgi", params=_params(
        {"term": term, "usehistory": "y", "retmax": 0, "retmode": "json"}), timeout=60)
    r.raise_for_status()
    res = r.json()["esearchresult"]
    return int(res["count"]), res["webenv"], res["querykey"]


def efetch(webenv: str, query_key: str, start: int, size: int) -> str:
    for attempt in range(3):
        r = requests.get(f"{EUTILS}/efetch.fcgi", params=_params({
            "query_key": query_key, "WebEnv": webenv, "retstart": start,
            "retmax": size, "retmode": "xml"}), timeout=120)
        if r.ok:
            return r.text
        time.sleep(2 * (attempt + 1))
    r.raise_for_status()
    return ""


# --- XML-Parsing ------------------------------------------------------------
def _text(el) -> str:
    return "".join(el.itertext()).strip() if el is not None else ""


def parse_articles(xml_text: str, drug: str) -> list[dict]:
    rows = []
    root = ET.fromstring(xml_text)
    for art in root.findall(".//PubmedArticle"):
        cit = art.find("MedlineCitation")
        a = cit.find("Article")
        abstract_parts = []
        for at in a.findall("Abstract/AbstractText"):
            label = at.get("Label")
            abstract_parts.append(f"{label}: {_text(at)}" if label else _text(at))
        abstract = "\n".join(abstract_parts)
        title = _text(a.find("ArticleTitle"))

        ids = {i.get("IdType"): _text(i) for i in art.findall("PubmedData/ArticleIdList/ArticleId")}
        year = (_text(a.find("Journal/JournalIssue/PubDate/Year"))
                or _text(a.find("Journal/JournalIssue/PubDate/MedlineDate"))[:4])
        mesh = [_text(m.find("DescriptorName")) for m in cit.findall("MeshHeadingList/MeshHeading")]
        ptypes = [_text(p) for p in a.findall("PublicationTypeList/PublicationType")]

        row = {
            "pmid": _text(cit.find("PMID")),
            "doi": ids.get("doi", ""),
            "pmcid": ids.get("pmc", ""),
            "drug": drug,
            "year": year,
            "journal": _text(a.find("Journal/Title")),
            "title": title,
            "publication_types": "; ".join(ptypes),
            "mesh_female": "Female" in mesh,
            "mesh_male": "Male" in mesh,
            "abstract": abstract,
        }
        row.update(pre_annotate(f"{title}\n{abstract}"))
        rows.append(row)
    return rows


def collect(drug: dict, year_from: int, year_to: int, max_records: int | None, run: str) -> None:
    name = drug["name"]
    term = f"({drug['pubmed_term']}) AND {STUDY_FILTER} AND {year_from}:{year_to}[dp]"
    count, webenv, qk = esearch(term)
    n = min(count, max_records) if max_records else count
    print(f"[{name}] {count} Treffer in PubMed, lade {n} …")

    rows, raw_chunks = [], []
    for start in range(0, n, BATCH):
        _pause()
        xml_text = efetch(webenv, qk, start, min(BATCH, n - start))
        raw_chunks.append(xml_text)
        rows.extend(parse_articles(xml_text, name))
        print(f"  {len(rows)}/{n}")

    raw_path = RAW_DIR / "pubmed" / f"{name}_{run}.xml"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_text("\n<!-- BATCH -->\n".join(raw_chunks), encoding="utf-8")
    (RAW_DIR / "pubmed" / f"{name}_{run}_query.txt").write_text(term, encoding="utf-8")
    write_csv(PROCESSED_DIR / f"pubmed_{name}_{run}.csv", rows, FIELDS)

    if rows:
        share = lambda k: sum(r[k] for r in rows) / len(rows) * 100
        print(f"  Vorannotation: Frauen erwähnt {share('mentions_women'):.0f} % | "
              f"Frauenanteil genannt {share('reports_female_share'):.0f} % | "
              f"geschlechtsspez. Auswertung {share('reports_sex_analysis'):.0f} %")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--drug", help="nur diesen Wirkstoff erheben")
    ap.add_argument("--pilot", action="store_true", help="nur Pilot-Wirkstoffe")
    ap.add_argument("--max", type=int, default=None, help="max. Publikationen pro Wirkstoff")
    args = ap.parse_args()

    cfg = load_config()
    run = run_id()
    for drug in select_drugs(cfg, args.drug, args.pilot):
        collect(drug, cfg["year_from"], cfg["year_to"], args.max, run)


if __name__ == "__main__":
    main()
