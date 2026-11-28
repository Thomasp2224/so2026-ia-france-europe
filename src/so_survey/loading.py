"""Ingestion : du CSV brut au DataFrame. Aucune dépendance à Streamlit (l'analyse est séparée de
l'interface, exigence non négociable du cahier des charges)."""

from pathlib import Path

import pandas as pd

from so_survey.config import SURVEYS

ID_COLUMN = "ResponseId"


def read_raw_csv(csv_path: Path) -> pd.DataFrame:
    """Lit un CSV de l'enquête et vérifie sa structure minimale."""
    if not csv_path.is_file():
        raise FileNotFoundError(
            f"{csv_path} introuvable. Lancez d'abord : uv run python get_data.py"
        )
    df = pd.read_csv(csv_path, low_memory=False)
    if ID_COLUMN not in df.columns:
        raise ValueError(f"Colonne {ID_COLUMN!r} absente de {csv_path.name} : fichier inattendu.")
    if not df[ID_COLUMN].is_unique:
        raise ValueError(f"{ID_COLUMN} n'est pas unique dans {csv_path.name}.")
    return df


def csv_to_parquet(csv_path: Path, parquet_path: Path) -> int:
    """Convertit le CSV brut en Parquet (typage conservé, lecture bien plus rapide).

    Retourne le nombre de répondants écrits.
    """
    df = read_raw_csv(csv_path)
    parquet_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(parquet_path, index=False)
    return len(df)


def load_survey(year: int) -> pd.DataFrame:
    """Charge une édition de l'enquête : Parquet si disponible, CSV brut sinon."""
    if year not in SURVEYS:
        raise ValueError(f"Année {year} inconnue. Années disponibles : {sorted(SURVEYS)}")
    files = SURVEYS[year]
    if files.results_parquet.is_file():
        return pd.read_parquet(files.results_parquet)
    return read_raw_csv(files.results_csv)


def load_schema(year: int) -> pd.DataFrame:
    """Charge la documentation des colonnes (questions) d'une édition."""
    files = SURVEYS[year]
    if not files.schema_csv.is_file():
        raise FileNotFoundError(f"{files.schema_csv} introuvable : lancez get_data.py")
    return pd.read_csv(files.schema_csv)


def is_available(year: int) -> bool:
    """Indique si les données d'une année ont été téléchargées."""
    files = SURVEYS[year]
    return files.results_parquet.is_file() or files.results_csv.is_file()
