# Gender Bias in Medical Information Retrieval

DIS18 – Algorithmic Bias in Search & AI (TH Köln, WS 2026/27)

Untersucht, ob Google-Suchergebnisse und AI Overviews bei Medikamentenfragen für
neutrale, frauen- und männerspezifische Anfragen unterschiedliche Quellen und
Themen zeigen, und wie sich das zur klinischen Evidenz verhält.
Forschungskonzept: [`research/research_design.md`](research/research_design.md)

## Pipeline

| Skript | Quelle | Forschungsfrage |
|---|---|---|
| `src/serp_collector.py` | Google SERPs + AI Overviews (SerpApi) | RQ2 |
| `src/clinicaltrials_collector.py` | ClinicalTrials.gov API v2 | RQ1 |
| `src/pubmed_collector.py` | PubMed E-utilities | RQ1, RQ3 |
| `src/webpage_collector.py` | Webseiten aus den SERPs | RQ3 |
| `src/quick_stats.py` | erste Kennzahlen | RQ1, RQ2 |

## Einrichtung in VS Code (einmalig)

1. **Python 3.10 oder neuer** installieren: https://www.python.org/downloads/
   (Windows: beim Installieren „Add Python to PATH“ anhaken.)
2. **VS Code-Erweiterung:** „Python“ von Microsoft (bringt Pylance mit).
   Optional: „Jupyter“ für die Notebooks, „Rainbow CSV“ zum Ansehen der CSVs.
3. Die Dateien in dein GitHub-Repo kopieren und den Ordner in VS Code öffnen.
4. Terminal öffnen (Menü *Terminal → New Terminal*) und eine virtuelle Umgebung anlegen:

   ```bash
   # macOS / Linux
   python3 -m venv .venv
   source .venv/bin/activate

   # Windows (PowerShell)
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

   VS Code fragt dann „Select interpreter“ → `.venv` wählen.
5. Pakete installieren:

   ```bash
   pip install -r requirements.txt
   ```

6. Zugangsdaten: `.env.example` kopieren, die Kopie `.env` nennen und eintragen:
   - `SERPAPI_KEY`: kostenlos unter https://serpapi.com/users/sign_up (250 Suchen/Monat)
   - `NCBI_EMAIL`: deine Hochschul-Mailadresse

## Pilot (Metformin) – für die Zwischenpräsentation

```bash
python src/clinicaltrials_collector.py --pilot   # ~1 Min., kostenlos
python src/pubmed_collector.py --pilot           # einige Minuten, kostenlos
python src/serp_collector.py --pilot             # 6 Anfragen, ~15 SerpApi-Suchen
python src/quick_stats.py                        # erste Zahlen
```

Die Ergebnisse liegen danach als CSV in `data/processed/`.

## Haupterhebung

```bash
python src/clinicaltrials_collector.py
python src/pubmed_collector.py
python src/serp_collector.py                     # 30 Anfragen, ~75 Suchen
python src/webpage_collector.py data/processed/serp_results_<run>.csv --top 10
```

`serp_collector.py` hält das Limit des Free-Plans (50 Suchen/Stunde) selbst ein
und wartet bei Bedarf. Für die zweite Erhebungsrunde etwa eine Woche später
einfach `serp_collector.py` erneut ausführen; jede Runde bekommt einen eigenen Zeitstempel.

## Datenablage

- `data/raw/`: unveränderte API-Antworten, werden nie bearbeitet und nicht auf GitHub hochgeladen
- `data/processed/`: CSVs für die Analyse
- `data/annotated/`: manuell annotierte Daten (Januar)

## Hinweise

- Die PubMed-Spalten `mentions_*`, `reports_*` sind eine **regelbasierte Vorannotation**
  und müssen stichprobenartig manuell geprüft werden.
- Erhebungsbedingungen (Sprache, Land, Gerät) stehen in `config/drugs.yaml` und werden
  pro Runde in `data/raw/google_serp/<run>/run_info.json` dokumentiert.
