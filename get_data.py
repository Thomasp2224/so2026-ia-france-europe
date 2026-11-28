"""Télécharge les données de l'enquête Stack Overflow et les convertit en Parquet.

Usage (depuis la racine du projet) :
    uv run python get_data.py             # 2026 uniquement
    uv run python get_data.py --with-2025 # 2026 + 2025 (comparaison optionnelle)

Le CSV brut (~120 Mo) est gardé dans data/raw/, le Parquet (lecture ~10x plus rapide) dans
data/processed/. Aucun de ces fichiers n'est versionné.
"""

import argparse
import shutil
import sys
import urllib.request
from pathlib import Path

from so_survey.config import SURVEYS, SurveyFiles
from so_survey.loading import csv_to_parquet

# Un pointeur Git LFS fait ~130 octets : en dessous de ce seuil, le fichier est suspect.
MIN_RESULTS_BYTES = 1_000_000


def download(url: str, dest: Path) -> None:
    """Télécharge `url` vers `dest`, via un .part pour ne jamais laisser de demi-fichier."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"  -> {url}")
    with urllib.request.urlopen(url, timeout=60) as response, tmp.open("wb") as out:
        shutil.copyfileobj(response, out, length=1 << 20)
    tmp.replace(dest)
    print(f"     {dest.relative_to(dest.parents[2])} ({dest.stat().st_size / 1e6:.1f} Mo)")


def fetch_year(files: SurveyFiles, force: bool) -> None:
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Télécharge l'enquête Stack Overflow.")
    parser.add_argument("--with-2025", action="store_true", help="télécharger aussi 2025")
    parser.add_argument("--force", action="store_true", help="re-télécharger même si présent")
    args = parser.parse_args(argv)

    years = [2026, 2025] if args.with_2025 else [2026]
    for year in years:
        fetch_year(SURVEYS[year], force=args.force)
    return 0


if __name__ == "__main__":
    sys.exit(main())
