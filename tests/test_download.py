"""Téléchargement automatique des données : sans réseau, `download` est remplacé par une
fonction qui écrit un faux CSV, et les dossiers de données pointent vers `tmp_path`."""

from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from so_survey import config, download

APP_DIR = Path(__file__).resolve().parents[1] / "app"
N_ROWS = 50_000  # assez de lignes pour dépasser MIN_RESULTS_BYTES


@pytest.fixture
def data_dirs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(config, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(config, "PROCESSED_DIR", tmp_path / "processed")
    return tmp_path


def fake_download(calls: list[str], n_rows: int = N_ROWS):
    def _download(url: str, dest: Path) -> None:
        calls.append(url)
        dest.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(
            {"ResponseId": range(1, n_rows + 1), "Country": ["France — réponse"] * n_rows}
        ).to_csv(dest, index=False)

    return _download


def test_ensure_survey_downloads_when_missing(
    data_dirs: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(download, "download", fake_download(calls))
    parquet = download.ensure_survey(2026)
    assert parquet.is_file()
    assert len(pd.read_parquet(parquet)) == N_ROWS
    assert len(calls) == 2  # résultats + schéma


def test_ensure_survey_is_idempotent(data_dirs: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(download, "download", fake_download(calls))
    download.ensure_survey(2026)
    download.ensure_survey(2026)
    assert len(calls) == 2, "le second appel ne doit rien re-télécharger"


def test_lfs_pointer_is_rejected(data_dirs: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(download, "download", fake_download([], n_rows=3))
    with pytest.raises(ValueError, match="Git LFS"):
        download.ensure_survey(2026)


def test_unknown_year_is_rejected() -> None:
    with pytest.raises(ValueError, match="inconnue"):
        download.ensure_survey(1999)


def test_app_explains_failed_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sans données ni réseau, l'application affiche une erreur lisible au lieu de planter."""
    import components

    def no_network(year: int) -> Path:
        raise OSError("réseau indisponible")

    monkeypatch.setattr(components, "is_available", lambda year: False)
    monkeypatch.setattr(components, "ensure_survey", no_network)
    components.download_survey.clear()
    at = AppTest.from_file(str(APP_DIR / "streamlit_app.py"), default_timeout=30).run()
    assert not at.exception, at.exception
    assert any("téléchargement impossible" in e.value for e in at.error)
