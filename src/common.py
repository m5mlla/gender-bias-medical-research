"""Gemeinsame Hilfsfunktionen für alle Collector-Skripte."""
from __future__ import annotations

import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

load_dotenv(ROOT / ".env")


def load_config() -> dict:
    with open(CONFIG_DIR / "drugs.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def select_drugs(config: dict, drug: str | None = None, pilot: bool = False) -> list[dict]:
    drugs = config["drugs"]
    if drug:
        drugs = [d for d in drugs if d["name"] == drug.lower()]
        if not drugs:
            raise SystemExit(f"Wirkstoff '{drug}' nicht in config/drugs.yaml gefunden.")
    elif pilot:
        drugs = [d for d in drugs if d.get("pilot")]
    return drugs


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_id() -> str:
    """Kennung einer Erhebungsrunde, z. B. 20261212T1830Z."""
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%MZ")


def env(name: str, required: bool = False) -> str | None:
    value = os.getenv(name) or None
    if required and not value:
        raise SystemExit(
            f"Umgebungsvariable {name} fehlt. Trage sie in die Datei .env ein "
            f"(Vorlage: .env.example)."
        )
    return value


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(f"  -> {len(rows)} Zeilen gespeichert: {path.relative_to(ROOT)}")


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
