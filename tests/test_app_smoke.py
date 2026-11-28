"""Tests de fumée de l'application : chaque page s'exécute sans exception sur un jeu synthétique.

Utilise streamlit.testing (AppTest) et remplace le chargement réel par un jeu généré
(graine 42), pour que les tests tournent sur un clone frais, sans les 120 Mo de données.
"""

from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parents[1] / "app"
PAGES = ["dashboard.py", *(f"axe_{i}.py" for i in range(1, 6))]


# Toutes les questions lues par le tableau de bord et les axes (clé + exploration).
QUESTIONS = [
    "AISelect", "AISentiment", "AITrust", "AIAvoid", "AIUse", "LearnAI", "LearnAIHow", "AIDaily",
    "AIComplex", "AIWorkNext", "KnowledgeSourceAI", "AICodeAgentHaveWorkedWith",
    "AICodeAgentWantToUseNext6Months", "LLMHaveWorkedWith", "AIToolSwitch", "KnowAgentDelegate",
    "AIWorkCurrentlyUse", "JobEase", "JobDifficulty", "AITry", "AIAdopt", "AIToken", "AIRetain",
    "KnowAgentTrust",
]  # fmt: skip


def make_survey(n_france: int, seed: int = 42) -> Callable[[int], pd.DataFrame]:
    """Fabrique un faux chargeur : `n_france` répondants en France, 400 ailleurs en Europe,
    100 hors Europe (exclus par la population de l'application)."""
    rng = np.random.default_rng(seed)
    countries = (
        ["France"] * n_france
        + list(rng.choice(["Germany", "Spain", "Switzerland"], 400))
        + ["India"] * 100
    )
    n = len(countries)
    answers = ["Option A", "Option B;Option C", "Option C", "I don’t use AI tools"]
    df = pd.DataFrame(
        {
            "ResponseId": range(1, n + 1),
            "Country": countries,
            "Employment": rng.choice(["Employed", "Student", "Independent contractor"], n),
            **{q: rng.choice(answers, n) for q in QUESTIONS},
        }
    )
    return lambda year: df


@pytest.fixture
def patch_data(monkeypatch: pytest.MonkeyPatch) -> Callable[[int], None]:
    import components
    from so_survey.regions import add_region, in_scope

    def _patch(n_france: int) -> None:
        loader = make_survey(n_france)
        monkeypatch.setattr(components, "is_available", lambda year: True)
        monkeypatch.setattr(
            components, "get_survey", lambda year: in_scope(add_region(loader(year)))
        )

    return _patch


def run(path: Path) -> AppTest:
    return AppTest.from_file(str(path), default_timeout=30).run()


@pytest.mark.parametrize("page", PAGES)
def test_page_shows_population(page: str, patch_data: Callable[[int], None]) -> None:
    patch_data(250)
    at = run(APP_DIR / "views" / page)
    assert not at.exception, at.exception
    assert any("Population" in c.value for c in at.caption), "légende de population absente"
    assert not at.warning, "aucun garde-fou attendu au-dessus du minimum"


@pytest.mark.parametrize("page", PAGES)
def test_small_selection_triggers_guard(page: str, patch_data: Callable[[int], None]) -> None:
    patch_data(30)  # 30 en France, sous MIN_RESPONDENTS : l'application doit le dire
    at = run(APP_DIR / "views" / page)
    assert not at.exception, at.exception
    assert at.warning, "le garde-fou d'effectif minimal ne s'est pas déclenché"


def test_entrypoint_runs(patch_data: Callable[[int], None]) -> None:
    patch_data(250)
    at = run(APP_DIR / "streamlit_app.py")
    assert not at.exception, at.exception
    assert at.button[0].label == "Réinitialiser les filtres"


def test_dashboard_kpis_hidden_below_minimum(patch_data: Callable[[int], None]) -> None:
    patch_data(30)
    at = run(APP_DIR / "views" / "dashboard.py")
    assert not at.exception, at.exception
    assert all(m.value == "–" for m in at.metric), "indicateur affiché sous l'effectif minimal"
