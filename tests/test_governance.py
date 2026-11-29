"""Tests de l'axe 5 (gouvernance de l'IA) : logique pure sur un mini-jeu, puis la page.

Aucun téléchargement requis : les réponses reprennent les libellés exacts de l'enquête 2026.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from so_survey.governance import (
    CATALOGUE_COLUMN,
    FEW_APPROVED,
    FRAMED,
    FRAMED_COLUMN,
    GOVERNANCE_LEVELS,
    LARGE,
    LEFT_TO_INDIVIDUALS,
    LEVEL_COLUMN,
    SIZE_BUCKET_COLUMN,
    SMALL,
    add_governance_columns,
    flag_share,
    flag_share_by_segment,
    gap_points,
    level_shares,
)

APPROVED_GUIDANCE = "My organization provides approved AI tools and guidance for how to use them"
OPTIONAL = "AI use is mostly optional and left up to individuals"


@pytest.fixture
def mini() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Region": ["France", "France", "France", "Europe", "Europe", "Europe"],
            "AIUse": [APPROVED_GUIDANCE, OPTIONAL, "Not sure", APPROVED_GUIDANCE, None, OPTIONAL],
            "AITry": [FEW_APPROVED, "Not sure", None, FEW_APPROVED, FEW_APPROVED, "Not sure"],
            "OrgSize": [
                "10,000 or more employees",
                "Less than 20 employees",
                "I don’t know",
                "1,000 to 4,999 employees",
                "20 to 99 employees",
                None,
            ],
        }
    )


def test_levels_are_mapped_and_not_sure_excluded(mini: pd.DataFrame) -> None:
    out = add_governance_columns(mini)
    assert out[LEVEL_COLUMN].iloc[0] == FRAMED
    assert out[LEVEL_COLUMN].iloc[1] == LEFT_TO_INDIVIDUALS
    assert pd.isna(out[LEVEL_COLUMN].iloc[2])
    assert out[FRAMED_COLUMN].iloc[0] == 1.0
    assert out[FRAMED_COLUMN].iloc[1] == 0.0
    assert pd.isna(out[FRAMED_COLUMN].iloc[2])  # « Not sure » ne dit rien du cadre
    assert "GovLevel" not in mini.columns  # l'entrée n'est pas modifiée


def test_catalogue_keeps_not_sure_in_denominator(mini: pd.DataFrame) -> None:
    out = add_governance_columns(mini)
    assert out[CATALOGUE_COLUMN].tolist()[:2] == [1.0, 0.0]
    assert pd.isna(out[CATALOGUE_COLUMN].iloc[2])  # sans réponse


def test_org_size_buckets(mini: pd.DataFrame) -> None:
    out = add_governance_columns(mini)
    assert out[SIZE_BUCKET_COLUMN].iloc[0] == LARGE
    assert out[SIZE_BUCKET_COLUMN].iloc[1] == SMALL
    assert pd.isna(out[SIZE_BUCKET_COLUMN].iloc[2])  # « I don’t know » exclu


def test_missing_columns_do_not_crash() -> None:
    out = add_governance_columns(pd.DataFrame({"Region": ["France"]}))
    assert pd.isna(out[FRAMED_COLUMN].iloc[0])
    assert pd.isna(out[SIZE_BUCKET_COLUMN].iloc[0])


def test_flag_share_counts_only_answers(mini: pd.DataFrame) -> None:
    out = add_governance_columns(mini)
    table = flag_share(out, FRAMED_COLUMN, "Region", ("France", "Europe")).set_index("group")
    assert table.loc["France", "n"] == 2  # « Not sure » exclu
    assert table.loc["France", "share"] == pytest.approx(0.5)
    assert table.loc["Europe", "n"] == 2  # réponse manquante exclue
    assert gap_points(table.reset_index(), "France", "Europe") == pytest.approx(0.0)


def test_flag_share_by_segment_keeps_empty_segments(mini: pd.DataFrame) -> None:
    out = add_governance_columns(mini)
    table = flag_share_by_segment(
        out, FRAMED_COLUMN, SIZE_BUCKET_COLUMN, (SMALL, LARGE), "Region", ("France", "Europe")
    )
    assert len(table) == 4
    small_eu = table.query("segment == @SMALL and group == 'Europe'")
    assert small_eu["n"].item() == 0  # segment vide : n = 0, à l'interface de ne pas dessiner


def test_level_shares_sum_to_one_per_group(mini: pd.DataFrame) -> None:
    out = add_governance_columns(mini)
    table = level_shares(out, "Region", ("France", "Europe"))
    assert table["option"].drop_duplicates().tolist() == list(GOVERNANCE_LEVELS)
    sums = table.groupby("group")["share"].sum()
    assert sums.to_numpy() == pytest.approx([1.0, 1.0])


# --- La page de l'axe sur un jeu synthétique réaliste ------------------------------------------
APP_DIR = Path(__file__).resolve().parents[1] / "app"


def realistic_survey(n_france: int, seed: int = 5) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    countries = ["France"] * n_france + list(rng.choice(["Germany", "Spain"], 600))
    n = len(countries)
    return pd.DataFrame(
        {
            "ResponseId": range(1, n + 1),
            "Country": countries,
            "Employment": rng.choice(["Employed", "Student"], n),
            "AIUse": rng.choice([APPROVED_GUIDANCE, OPTIONAL, "Not sure"], n),
            "AITry": rng.choice([FEW_APPROVED, "Not sure", "We are building internal tools"], n),
            "AIAdopt": rng.choice(["Price;Security", "Security"], n),
            "AIToken": rng.choice(["Set limits", "None of the above"], n),
            "AIRetain": rng.choice(["Just me", "My team"], n),
            "KnowAgentTrust": rng.choice(["I decide", "Not sure"], n),
            "OrgSize": rng.choice(["10,000 or more employees", "20 to 99 employees"], n),
            "ICorPM": rng.choice(["Individual contributor", "People manager"], n),
            "Industry": rng.choice(["Fintech", "Software development"], n),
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
    at = AppTest.from_file(str(APP_DIR / "views" / "axe_5.py"), default_timeout=30).run()
    assert not at.exception, at.exception
    assert "catalogue" in at.title[0].value  # message sur la vue par défaut
    assert all(m.value != "–" for m in at.metric)
    assert sum("Population" in c.value for c in at.caption) >= 3  # une légende par figure


def test_axis_filter_changes_title_and_legend(patch_realistic) -> None:
    patch_realistic(600)
    at = AppTest.from_file(str(APP_DIR / "views" / "axe_5.py"), default_timeout=30).run()
    at.multiselect[0].select(LARGE).run()  # filtre « Taille de l'entreprise »
    assert not at.exception, at.exception
    assert at.title[0].value.startswith("Axe 5")  # plus de message : titre descriptif
    assert any(f"Taille : {LARGE}" in c.value for c in at.caption)
