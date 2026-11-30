"""Télécharge les données de l'enquête Stack Overflow et les convertit en Parquet.

Usage (depuis la racine du projet) :
    uv run python get_data.py             # 2026 uniquement
    uv run python get_data.py --with-2025 # 2026 + 2025 (comparaison optionnelle)

Le CSV brut (~120 Mo) est gardé dans data/raw/, le Parquet (lecture ~10x plus rapide) dans
data/processed/. Aucun de ces fichiers n'est versionné. La logique vit dans
`so_survey.download`, partagée avec l'application (téléchargement automatique au déploiement).
"""

import argparse
import sys

from so_survey.config import SURVEYS
from so_survey.download import fetch_year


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
