"""Téléchargement des données de l'enquête et conversion en Parquet.

Partagé par `get_data.py` (ligne de commande) et par l'application : sur un serveur
d'hébergement (Streamlit Community Cloud), le dépôt est cloné sans `data/`, jamais versionné
(cahier des charges). L'application appelle alors `ensure_survey` au premier lancement.
Aucune dépendance à Streamlit (l'analyse est séparée de l'interface).
"""

import shutil
import urllib.request
from pathlib import Path

from so_survey.config import SURVEYS, SurveyFiles
from so_survey.loading import csv_to_parquet

# Un pointeur Git LFS fait ~130 octets : en dessous de ce seuil, le fichier est suspect.
MIN_RESULTS_BYTES = 1_000_000
TIMEOUT_SECONDS = 60
CHUNK_BYTES = 1 << 20


def download(url: str, dest: Path) -> None:
    """Télécharge `url` vers `dest`, via un .part pour ne jamais laisser de demi-fichier."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"  -> {url}")
    with urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as response, tmp.open("wb") as out:
        shutil.copyfileobj(response, out, length=CHUNK_BYTES)
    tmp.replace(dest)
    print(f"     {dest.name} ({dest.stat().st_size / 1e6:.1f} Mo)")


def fetch_year(files: SurveyFiles, force: bool = False) -> None:
    """Télécharge le CSV et le schéma d'une édition, puis écrit le Parquet."""
    print(f"Enquête {files.year}")
    for url, path in ((files.results_url, files.results_csv), (files.schema_url, files.schema_csv)):
        if path.exists() and not force:
            print(f"  déjà présent : {path.name}")
            continue
        download(url, path)

    size = files.results_csv.stat().st_size
    if size < MIN_RESULTS_BYTES:
        raise ValueError(
            f"{files.results_csv} ne fait que {size} octets : c'est probablement un pointeur "
            "Git LFS et non les données. Vérifiez l'URL media.githubusercontent.com."
        )
    if force or not files.results_parquet.exists():
        n_rows = csv_to_parquet(files.results_csv, files.results_parquet)
        print(f"  Parquet écrit : {files.results_parquet.name} ({n_rows:,} répondants)")


def ensure_survey(year: int) -> Path:
    """Garantit la présence du Parquet de `year` (téléchargement si absent) et renvoie son
    chemin. Idempotent : ne fait rien si le fichier existe déjà."""
    if year not in SURVEYS:
        raise ValueError(f"Année {year} inconnue. Années disponibles : {sorted(SURVEYS)}")
    files = SURVEYS[year]
    if not files.results_parquet.is_file():
        fetch_year(files)
    return files.results_parquet
