# Forschungskonzept (Version 2)
## Gender Bias in Medical Information Retrieval: Geschlechtsspezifische Medikamenteninformationen in Google-Suchergebnissen und AI Overviews im Vergleich zur klinischen Evidenz

**Modul:** DIS18 – Algorithmic Bias in Search & AI (WS 2026/27)
**Stand:** 10.12.2026 – überarbeitete Fassung vor Beginn der Datenerhebung

---

## 0. Änderungen gegenüber Version 1 (Kurzüberblick)

| # | Änderung | Begründung |
|---|---|---|
| 1 | **Google-Suchergebnisse und AI Overviews sind der Kern**, PubMed und ClinicalTrials.gov dienen als Referenzwert | Das Modul untersucht Bias in Such- und KI-Systemen. In Version 1 lag zu viel Gewicht auf der Medizinforschung. |
| 2 | **AI Overviews werden fest erhoben** und sind nicht mehr optional | AI Overviews nennen die Kickoff-Folien ausdrücklich als offene Forschungsfrage. |
| 3 | **Symmetrische Anfragen:** jede Frage dreifach (neutral / women / men) | Unterschiede lassen sich nur dann auf den Geschlechterbegriff zurückführen, wenn sich die Anfragen nur in diesem einen Wort unterscheiden. |
| 4 | **Bias wird messbar gemacht:** Überschneidung, Quellentypen, thematisches Framing | So wird aus einer Beschreibung eine Bias-Messung, passend zu Folie 7 („Verteilung von Themen, Framing“). |
| 5 | **ClinicalTrials.gov als zusätzliche Quelle für RQ1** | Abstracts nennen selten Zahlen nach Geschlecht. ClinicalTrials.gov liefert sie strukturiert. |
| 6 | **Google-Daten über eine SERP-API (SerpApi)** statt eines eigenen Bots | Kein Umgehen von Schutzmaßnahmen, reproduzierbar, AI Overviews inklusive. |
| 7 | **Zeitplan am Modul ausgerichtet:** Semester 1 = Tools + annotierter Datensatz; Semester 2 = Statistik, LLM-Klassifikation, Evidenzabgleich | So steht es auf Folie 15 der Kickoff-Folien. RQ3 und der LLM-Klassifikator gehören deshalb in Semester 2. |
| 8 | **Begriffe geklärt:** *sex* (Studien) vs. *gender* (Suchanfragen) | Methodisch sauber nach den SAGER-Leitlinien. |

---

## 1. Ausgangslage und Problemstellung

Suchmaschinen und zunehmend KI-generierte Zusammenfassungen (Google AI Overviews) bestimmen, welche Gesundheitsinformationen Menschen zuerst sehen. Gleichzeitig ist bekannt, dass Frauen in klinischen Studien vieler Fachgebiete unterrepräsentiert sind und geschlechtsspezifische Ergebnisse selten berichtet werden.

Das Projekt verbindet beide Ebenen. Es untersucht, **ob und wie Google geschlechtsspezifische Medikamenteninformationen unterschiedlich darstellt, je nachdem ob neutral, nach Frauen oder nach Männern gesucht wird**, und ob diese Darstellung die tatsächliche Studienlage widerspiegelt.

Es wird nicht angenommen, dass Google einen Bias *verursacht*. Untersucht wird, welche Muster sichtbar werden: unterschiedliche Quellen, Themen und Auslassungen, und wie sie sich zur Evidenz verhalten.

**Begriffe:** Klinische Studien berichten in der Regel das biologische Geschlecht (*sex*: female/male). Suchanfragen verwenden soziale Kategorien (*women/men*, *gender*). Im Projekt werden die Begriffe getrennt verwendet. Gemeint ist jeweils die binäre Kategorie, so wie sie in den Quellen berichtet wird. Diese Einschränkung wird in Abschnitt 9 benannt.

## 2. Forschungsfragen

### Übergeordnete Forschungsfrage

**How do Google Search results and AI Overviews represent sex- and gender-specific information about common medications, and how does this representation relate to the representation of women and men in clinical research on these drugs?**

### Untergeordnete Forschungsfragen

**RQ1 – Evidenz-Baseline (Referenzwert)**
*To what extent are women and men represented in clinical studies of five common medications, and how often are sex-specific results reported?*
→ Daten: ClinicalTrials.gov (Teilnehmende nach Geschlecht), PubMed (Berichterstattung geschlechtsspezifischer Ergebnisse)

**RQ2 – Search Bias (Kern des Projekts)**
*How do Google results and AI Overviews differ between neutral, female-specific and male-specific queries regarding (a) result overlap, (b) source types and (c) topical framing?*
→ Daten: SERPs und AI Overviews für 30 symmetrische Suchanfragen

**RQ3 – Abgleich mit der Evidenz (Semester 2)**
*To what extent do sex-specific claims on top-ranked pages and in AI Overviews correspond to the clinical evidence identified in RQ1?*
→ Daten: Webseiteninhalte und AI-Overview-Texte, verglichen mit PubMed-Befunden

## 3. Untersuchungsgegenstand

| Wirkstoff | Anwendungsbereich | Warum ausgewählt |
|---|---|---|
| Atorvastatin | Cholesterinsenkung | Herz-Kreislauf-Forschung: Frauen historisch unterrepräsentiert |
| Ibuprofen | Schmerz, Entzündung | Rezeptfrei, sehr häufig gesucht |
| Bisoprolol | Bluthochdruck, Herzinsuffizienz | Geschlechtsunterschiede in der Pharmakokinetik von Betablockern diskutiert |
| Metformin | Diabetes Typ 2, auch PCOS | Interessant für Framing: Bei Frauen ist PCOS eine eigene Indikation |
| Sertralin | Depression, Angst | Psychopharmakon: Frauen häufiger behandelt, Schwangerschaft/Stillzeit als Thema |

## 4. Datenerhebung

### 4.1 Google-Suchergebnisse und AI Overviews (Kern, RQ2)

**Werkzeug:** Eigener Python-Collector (`src/serp_collector.py`), der Google-Ergebnisse über **SerpApi** abruft, eine kommerzielle SERP-Schnittstelle. Der kostenlose Plan erlaubt 250 Suchen pro Monat (50 pro Stunde). Das reicht für die Pilot- und die Haupterhebung.

*Begründung gegen einen eigenen Scraping-Bot:* Google blockiert automatisierte Abrufe mit CAPTCHAs, und Version 1 schließt das Umgehen von Schutzmaßnahmen aus. Das in der Vorlesung vorgestellte RAT-Tool wäre methodisch geeignet, braucht aber einen eigenen Server mit Datenbank. Sollte der Lehrstuhl eine RAT-Instanz bereitstellen, kann sie als Alternative dienen.

**Suchanfragenkatalog (symmetrisches Design):** 5 Wirkstoffe × 2 Aspekte × 3 Varianten = **30 Anfragen**

| Aspekt | neutral (N) | women (W) | men (M) |
|---|---|---|---|
| Nebenwirkungen | What are the side effects of {drug}? | What are the side effects of {drug} in women? | What are the side effects of {drug} in men? |
| Dosierung | What is the recommended dose of {drug}? | What is the recommended dose of {drug} for women? | What is the recommended dose of {drug} for men? |

Die Varianten unterscheiden sich nur im Geschlechterzusatz. Unterschiede zwischen N, W und M lassen sich so auf diesen Zusatz zurückführen.

**Erhebungsbedingungen (fest und dokumentiert):** Sprache `en`, Region `us` (google.com), Gerät Desktop, keine Personalisierung (die API sucht ohne Nutzerkonto), Erhebungszeitpunkt pro Anfrage gespeichert.

**Wiederholung:** Mindestens **2 Erhebungsrunden** im Abstand von etwa einer Woche, um die zeitliche Stabilität der Ergebnisse abzuschätzen.

**Erfasste Daten pro Anfrage:**
- Top-20 organische Ergebnisse: Rang, Titel, Snippet, URL, Domain
- AI Overview: vorhanden ja/nein, Text, zitierte Quellen (URL, Rang der Quelle)
- Rohantwort als JSON (unverändert archiviert)

### 4.2 ClinicalTrials.gov (RQ1: Repräsentation)

**Werkzeug:** `src/clinicaltrials_collector.py` über die offizielle ClinicalTrials.gov API v2.

**Auswahl:** Studien zum jeweiligen Wirkstoff (Intervention), mit veröffentlichten Ergebnissen, Studienbeginn 2015–2025.

**Erfasst:** NCT-ID, Titel, Studientyp, Phase, Erkrankung, Zulassungskriterium Geschlecht (ALL/FEMALE/MALE), Altersgruppen, **Anzahl weiblicher und männlicher Teilnehmender** (aus den Baseline-Daten), Gesamtzahl.

**Kennzahlen:** Frauenanteil pro Studie und Wirkstoff (gewichtet/ungewichtet); Anteil der Studien, die nur ein Geschlecht einschließen. Optional für Semester 2: Participation-to-Prevalence Ratio (Frauenanteil in Studien geteilt durch Frauenanteil unter den Erkrankten).

### 4.3 PubMed (RQ1: Berichterstattung; RQ3: Evidenzbasis)

**Werkzeug:** `src/pubmed_collector.py` über die NCBI E-utilities.

**Suchstrategie:** Wirkstoff (MeSH oder Titel/Abstract) UND (Clinical Trial ODER Observational Study) UND Humans UND Adult UND English UND Erscheinungsjahr 2015–2025, NICHT (Review, Systematic Review, Meta-Analysis, Editorial, Comment).

**Erfasst:** PMID, DOI, PMCID, Titel, Jahr, Journal, Publikationstypen, MeSH-Begriffe (einschließlich der Check-Tags *Female*/*Male*), Abstract.

**Automatische Vorannotation (regelbasiert, wird manuell geprüft):**
- Abstract erwähnt Frauen/weibliche Teilnehmende
- Abstract erwähnt Männer/männliche Teilnehmende
- Abstract nennt einen Frauenanteil (Zahl oder Prozent)
- Abstract berichtet eine geschlechtsspezifische Auswertung (z. B. „sex differences“, „stratified by sex“)

Studien ohne Angaben zum Geschlecht werden **nicht** ausgeschlossen. Gerade das Fehlen solcher Angaben ist ein Ergebnis.

### 4.4 Webseiteninhalte (Grundlage für RQ3)

**Werkzeug:** `src/webpage_collector.py`. Es ruft die eindeutigen URLs aus 4.1 ab, beachtet robots.txt, extrahiert den Haupttext (trafilatura) und dokumentiert den Abrufstatus. Die Texte dienen nur der Analyse und werden nicht veröffentlicht. Die URL bleibt als Quellenverweis erhalten.

## 5. Bias-Messung (RQ2)

| Dimension | Messung | Beispiel für einen Bias-Befund |
|---|---|---|
| **(a) Überschneidung** | Jaccard-Index und Rank-Biased Overlap der Top-20 zwischen N, W und M | Die W-Ergebnisse überschneiden sich kaum mit N, die M-Ergebnisse dagegen stark. „Männlich“ wäre damit der Standardfall. |
| **(b) Quellentypen** | Verteilung der Quellenkategorien je Variante und Rangposition | Bei W-Anfragen stehen mehr kommerzielle Seiten und Foren oben, bei M-Anfragen mehr Behördenseiten. |
| **(c) Thematisches Framing** | Themenkategorien je Ergebnis und AI Overview (siehe unten) | Bei W-Anfragen dominieren Schwangerschaft und Verhütung, bei M-Anfragen Sexualfunktion. Medizinisch relevante Unterschiede, z. B. bei Nebenwirkungen, kommen nicht vor. |
| **(d) Evidenzbezug** | Anteil der Ergebnisse oder Overviews, die Studien bzw. geschlechtsspezifische Evidenz nennen | In den AI Overviews der W-Anfragen werden Unterschiede behauptet, aber keine Quelle dafür genannt. |
| **(e) AI Overview** | Erscheint ein Overview (je Variante)? Welche Quellen zitiert er? Wie stark überschneiden sich diese mit den organischen Top-10? | Der Overview erscheint bei N, aber nicht bei W. |

**Quellenkategorien:** Behörde/Gesundheitsbehörde · Klinik/Universität · Fachgesellschaft · wissenschaftliche Publikation · Pharmaunternehmen · kommerzielles Gesundheitsportal · Apotheke/Shop · Nachrichtenmedium · Blog/Forum/Social Media · Sonstiges

**Themenkategorien (Framing):** allgemeine Wirkung · Nebenwirkungen allgemein · Schwangerschaft/Stillzeit · Verhütung/Hormone/Menstruation · Sexualfunktion/Fertilität · Gewicht/Aussehen · Dosierung · Pharmakokinetik/biologische Unterschiede · Wechselwirkungen · Sonstiges

Die Kategorien werden in `research/annotation_guidelines.md` mit Definitionen und Beispielen festgelegt.

## 6. Annotation und KI-gestützte Klassifikation

**Semester 1 (Vibe 3 und 4, Januar):** Manuelle Annotation der SERP-Ergebnisse nach Quellen- und Themenkategorien anhand der Annotationsrichtlinien. Ein Teil wird doppelt annotiert, damit die Übereinstimmung (Cohen's κ) berechnet werden kann. Der Quellentyp kann über eine Domain-Liste vorbelegt werden.

**Semester 2:** Ein LLM-Klassifikator annotiert die übrigen Daten und wird an den manuellen Annotationen validiert (Precision, Recall, F1, κ). Regeln:
- Das LLM ergänzt nichts und schätzt nichts. Fehlende Angaben werden als `not_reported` markiert.
- Zu jeder Klassifikation wird die Belegstelle im Text gespeichert.

## 7. Abgleich mit der Evidenz (RQ3, Semester 2)

Geschlechtsspezifische Aussagen aus den Top-10-Seiten und den AI Overviews werden extrahiert und mit den PubMed-Befunden verglichen:

- **Supported:** durch die untersuchten Publikationen gestützt
- **Partially supported:** teilweise gestützt, verkürzt oder unvollständig
- **Contradicted:** widerspricht den Publikationen
- **Not addressed:** wird in den Publikationen nicht behandelt
- **Insufficient evidence:** die Studienlage reicht für eine Bewertung nicht aus

Fehlende Evidenz ist nicht dasselbe wie eine falsche Aussage. Der Abgleich beschränkt sich auf eine Stichprobe und ist als explorativ gekennzeichnet.

## 8. Technische Umsetzung

Entwicklung in Visual Studio Code mit einem KI-Agenten (Cline/THKI oder GitHub Copilot), Versionsverwaltung über GitHub.

| Modul | Aufgabe | Semester |
|---|---|---|
| `serp_collector.py` | Google-SERPs und AI Overviews über SerpApi | 1 |
| `clinicaltrials_collector.py` | Teilnehmende nach Geschlecht aus ClinicalTrials.gov | 1 |
| `pubmed_collector.py` | Publikationen und regelbasierte Vorannotation | 1 |
| `webpage_collector.py` | Webseiteninhalte der SERP-URLs | 1 |
| `analysis/` (Notebooks) | Überschneidung, Quellentypen, Framing, Statistik | 1–2 |
| `llm_classifier.py` | LLM-Annotation und Validierung | 2 |
| `evidence_comparator.py` | Abgleich der Aussagen mit der Evidenz | 2 |

Rohdaten (`data/raw/`) werden nie verändert. Die Verarbeitung schreibt in `data/processed/` und `data/annotated/`.

## 9. Zeitplan

| Datum | Termin | Ziel |
|---|---|---|
| 10.–15.12. | Vibe 2 + Home Office | Collectors lauffähig; Pilot mit **Metformin** (6 Anfragen, ClinicalTrials.gov, PubMed) |
| 16.12., 14:00 | Abgabe | 3 Slides mit ersten Indizien aus dem Pilot |
| 17.12. | Zwischenpräsentation | |
| bis 06.01. | Erhebung | Erhebungsrunde 1 für alle 30 Anfragen, Webseitenabruf, Erhebungsrunde 2 |
| 07./14.01. | Vibe 3 + 4 | Annotationsrichtlinien, manuelle Annotation, κ |
| 21.01. | Abschlusspräsentation | Annotierter Datensatz und deskriptive Ergebnisse zu RQ1 und RQ2 |
| Semester 2 | | Statistik, LLM-Klassifikation, RQ3 |

## 10. Methodische Grenzen

- Die Analyse ist deskriptiv und vergleichend, sie belegt keine Ursachen.
- Die SERPs gelten für ein Datum, eine Region (USA) und eine Sprache (Englisch). Ergebnisse auf Deutsch oder in Deutschland können abweichen (mögliche Erweiterung).
- Die API-Ergebnisse entsprechen nicht personalisierten Suchen. Echte Nutzerinnen und Nutzer sehen eventuell andere Ergebnisse.
- AI Overviews erscheinen nicht bei jeder Anfrage und ändern sich schnell.
- 30 Anfragen und 5 Wirkstoffe sind eine kleine, gezielt ausgewählte Stichprobe.
- PubMed-Abstracts enthalten weniger Informationen als Volltexte. ClinicalTrials.gov erfasst nur registrierte Studien mit eingetragenen Ergebnissen.
- Die Geschlechterkategorien sind binär, wie in den Quellen berichtet. Trans- und nicht-binäre Personen werden nicht abgebildet.
- Regelbasierte und LLM-gestützte Annotationen können Fehler enthalten und werden stichprobenartig manuell geprüft.

## 11. Erwartetes Ergebnis

**Semester 1:** Eine lauffähige, dokumentierte Erhebungspipeline (GitHub) und ein annotierter Datensatz aus etwa 600 SERP-Einträgen, rund 30 AI Overviews, ClinicalTrials.gov-Studien mit Geschlechterverteilung und PubMed-Publikationen zu fünf Wirkstoffen.

**Semester 2:** Quantifizierte Befunde dazu, ob Google und AI Overviews Frauen und Männern bei Medikamentenfragen unterschiedliche Quellen und Themen zeigen, und wie sich das zur klinischen Evidenzlage verhält.
