"""Tests de l'axe 4 (tâches déléguées à l'IA) : logique pure sur un mini-jeu, puis la page.

Les réponses reprennent les libellés exacts de l'enquête 2026 ; aucun téléchargement requis.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from so_survey.delegation import (
    ARCHITECT_MANAGER,
    CODE,
    DELEGATES_COLUMN,
    DEVELOPER,
    EXP_GROUPS,
    N_TASKS_COLUMN,
    NONE_ANSWER,
    OTHER_ROLE,
    STAGES,
    TEST,
    add_delegation_columns,
    delegators,
    exp_group,
    median_tasks,
    none_share,
    role_group,
    stage_shares,
    translate_tasks,
)

CODE_TASK = "Writing, editing, or generating code"
TEST_TASK = "Writing or maintaining tests"
DEBUG_TASK = "Debugging or troubleshooting"
GROUPS = ("France", "Europe")


@pytest.fixture
def mini() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Region": ["France", "France", "France", "Europe", "Europe", "Europe"],
            "KnowAgentDelegate": [
                f"{CODE_TASK};{TEST_TASK}",
                NONE_ANSWER,
                None,
                f"{CODE_TASK};{DEBUG_TASK};{TEST_TASK}",
                CODE_TASK,
                NONE_ANSWER,
            ],
            "Role": [
                "Developer, back-end",
                "Engineering manager",
                "Student",
                "Software engineer",
                None,
                "Data engineer",
            ],
            "WorkExp": [3, 12, None, 25, "abc", 9],
        }
    )


def test_counts_tasks_and_none(mini: pd.DataFrame) -> None:
    out = add_delegation_columns(mini)
    assert out[N_TASKS_COLUMN].tolist()[:2] == [2.0, 0.0]  # « None of the above » = 0 tâche
    assert pd.isna(out[N_TASKS_COLUMN].iloc[2])  # sans réponse
    assert out[DELEGATES_COLUMN].tolist()[:2] == [1.0, 0.0]
    assert pd.isna(out[DELEGATES_COLUMN].iloc[2])
    assert "DelegatesAny" not in mini.columns  # l'entrée n'est pas modifiée


def test_delegators_keep_only_people_with_a_task(mini: pd.DataFrame) -> None:
    assert len(delegators(add_delegation_columns(mini))) == 3


def test_none_share_uses_respondents_as_denominator(mini: pd.DataFrame) -> None:
    table = none_share(add_delegation_columns(mini), "Region", GROUPS).set_index("group")
    assert table.loc["France", "n"] == 2  # la ligne sans réponse est exclue
    assert table.loc["France", "share"] == pytest.approx(0.5)
    assert table.loc["Europe", "share"] == pytest.approx(1 / 3)


def test_median_tasks_among_delegators(mini: pd.DataFrame) -> None:
    table = median_tasks(add_delegation_columns(mini), "Region", GROUPS).set_index("group")
    assert table.loc["France", "median"] == 2
    assert table.loc["Europe", "median"] == pytest.approx(2.0)  # médiane de 3 et 1


def test_stage_shares_count_people_not_tasks(mini: pd.DataFrame) -> None:
    table = stage_shares(add_delegation_columns(mini), "Region", GROUPS)
    assert table["option"].drop_duplicates().tolist() == list(STAGES)
    europe = table.loc[table["group"] == "Europe"].set_index("option")
    assert europe.loc[CODE, "share"] == pytest.approx(2 / 3)
    assert europe.loc[TEST, "share"] == pytest.approx(1 / 3)


def test_role_and_experience_groups() -> None:
    assert role_group("Developer, full-stack") == DEVELOPER
    assert role_group("Software engineer") == DEVELOPER
    assert role_group("Architect, software or solutions") == ARCHITECT_MANAGER
    assert role_group("Student") == OTHER_ROLE
    assert role_group(None) is None
    assert [exp_group(v) for v in (3, 10, 25)] == list(EXP_GROUPS)
    assert exp_group("abc") is None
    assert exp_group(float("nan")) is None


def test_translation_keeps_unknown_labels() -> None:
    table = pd.DataFrame({"option": [CODE_TASK, "Option A"]})
    assert translate_tasks(table)["option"].tolist() == ["Écrire ou générer du code", "Option A"]


def test_missing_columns_do_not_crash() -> None:
    out = add_delegation_columns(pd.DataFrame({"Region": ["France"]}))
    assert pd.isna(out[DELEGATES_COLUMN].iloc[0])


# --- La page de l'axe sur un jeu synthétique réaliste ------------------------------------------
APP_DIR = Path(__file__).resolve().parents[1] / "app"


def realistic_survey(n_france: int, seed: int = 4) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    countries = ["France"] * n_france + list(rng.choice(["Germany", "Italy"], 600))
    n = len(countries)
    answers = [f"{CODE_TASK};{TEST_TASK}", CODE_TASK, NONE_ANSWER, DEBUG_TASK]
    return pd.DataFrame(
        {
            "ResponseId": range(1, n + 1),
            "Country": countries,
            "Employment": rng.choice(["Employed", "Student"], n),
            "KnowAgentDelegate": rng.choice(answers, n),
            "AIWorkCurrentlyUse": rng.choice(["Writing or improving tests", "Code;Docs"], n),
            "AIDaily": rng.choice(["1-2 hours/day", "4+ hours/day"], n),
            "Role": rng.choice(["Developer, back-end", "Engineering manager"], n),
            "WorkExp": rng.integers(1, 30, n),
        }
    )


@pytest.fixture
def patch_realistic(monkeypatch: pytest.MonkeyPatch):
    import components
    from so_survey.regions import add_region, in_scope

    def _patch(n_france: int) -> None:
        df = in_scope(add_region(realistic_survey(n_france)))
        monkeypatch.setattr(components, "is_available", lambda year: True)
        monkeypatch.setattr(components, "get_survey", lambda year: df)

    return _patch


def test_axis_page_shows_message_and_kpis(patch_realistic) -> None:
    patch_realistic(600)
    at = AppTest.from_file(str(APP_DIR / "views" / "axe_4.py"), default_timeout=30).run()
    assert not at.exception, at.exception
    assert "délègue" in at.title[0].value  # message sur la vue par défaut
    assert all(m.value != "–" for m in at.metric)
    assert sum("Population" in c.value for c in at.caption) >= 3


def test_delegators_view_and_role_filter(patch_realistic) -> None:
    patch_realistic(600)
    at = AppTest.from_file(str(APP_DIR / "views" / "axe_4.py"), default_timeout=30).run()
    at.radio[0].set_value("Seulement ceux qui délèguent").run()
    assert not at.exception, at.exception
    assert any("Seulement ceux qui délèguent" in c.value for c in at.caption)
    at.multiselect[0].select(DEVELOPER).run()
    assert at.title[0].value.startswith("Axe 4")  # filtre actif : titre descriptif
    assert any(f"Rôle : {DEVELOPER}" in c.value for c in at.caption)
