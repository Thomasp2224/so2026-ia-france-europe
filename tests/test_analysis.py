"""Tests de la couche d'analyse sur un mini-jeu synthétique (aucun téléchargement requis)."""

import pandas as pd
import pytest

from so_survey.analysis import multi_choice_shares, numeric_summary, single_choice_shares
from so_survey.harmonisation import HarmonisationRule, harmonise
from so_survey.population import describe_population, filter_population


@pytest.fixture
def survey() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ResponseId": [1, 2, 3, 4, 5],
            "Country": ["France", "France", "Germany", "France", None],
            "LanguageHaveWorkedWith": ["Python;SQL", "Python", None, "SQL;Rust", "Python"],
            "ConvertedCompYearly": [40_000, 55_000, None, 70_000, 1_000_000],
        }
    )


def test_filter_population_keeps_selected_values(survey: pd.DataFrame) -> None:
    out = filter_population(survey, {"Country": ["France"]})
    assert out["ResponseId"].tolist() == [1, 2, 4]
    assert len(survey) == 5  # l'entrée n'est pas modifiée


def test_empty_filter_does_not_restrict(survey: pd.DataFrame) -> None:
    assert len(filter_population(survey, {"Country": []})) == len(survey)


def test_unknown_filter_column_raises(survey: pd.DataFrame) -> None:
    with pytest.raises(KeyError):
        filter_population(survey, {"Pays": ["France"]})


def test_population_counts_only_respondents_to_the_question(survey: pd.DataFrame) -> None:
    pop = describe_population(survey, 2026, "Tous", "LanguageHaveWorkedWith")
    assert pop.n == 4
    assert "enquête 2026" in pop.label()
    assert "n = 4" in pop.label()


def test_single_choice_shares_use_answered_denominator(survey: pd.DataFrame) -> None:
    out = single_choice_shares(survey, "Country").set_index("option")
    assert out.loc["France", "n"] == 3
    assert out.loc["France", "share"] == pytest.approx(3 / 4)
    assert out["share"].sum() == pytest.approx(1.0)


def test_multi_choice_shares_do_not_sum_to_one(survey: pd.DataFrame) -> None:
    out = multi_choice_shares(survey, "LanguageHaveWorkedWith").set_index("option")
    assert out.loc["Python", "share"] == pytest.approx(3 / 4)
    assert out.loc["SQL", "share"] == pytest.approx(2 / 4)
    assert out["share"].sum() > 1


def test_numeric_summary_is_robust_to_outliers(survey: pd.DataFrame) -> None:
    summary = numeric_summary(survey, "ConvertedCompYearly")
    assert summary["n"] == 4
    assert summary["median"] == pytest.approx(62_500)


def test_harmonise_excludes_unmapped_answers() -> None:
    df_2025 = pd.DataFrame({"RemoteWork": ["Remote", "In-person", "Other"]})
    rule = HarmonisationRule(
        column_2026="RemoteWork",
        column_2025="RemoteWork",
        value_map={"Remote": "Fully remote", "In-person": "In-person"},
    )
    out = harmonise(df_2025, rule)
    assert out.name == "RemoteWork"
    assert out.tolist()[:2] == ["Fully remote", "In-person"]
    assert pd.isna(out.iloc[2])


def test_question_shares_detects_multi_choice(survey: pd.DataFrame) -> None:
    from so_survey.analysis import is_multi_choice, question_shares

    assert is_multi_choice(survey, "LanguageHaveWorkedWith")
    assert not is_multi_choice(survey, "Country")
    assert question_shares(survey, "LanguageHaveWorkedWith")["share"].sum() > 1


def test_region_split_excludes_france_from_europe() -> None:
    from so_survey.regions import EUROPE, FRANCE, REGION_COLUMN, add_region, in_scope

    df = pd.DataFrame({"Country": ["France", "Germany", "India", None]})
    out = add_region(df)
    assert out[REGION_COLUMN].tolist()[:2] == [FRANCE, EUROPE]
    assert pd.isna(out[REGION_COLUMN].iloc[2])  # hors périmètre
    assert REGION_COLUMN not in df.columns  # entrée non modifiée
    assert len(in_scope(out)) == 2


def test_compare_shares_fills_missing_options_and_margins() -> None:
    from so_survey.analysis import compare_shares, margin_95

    df = pd.DataFrame(
        {
            "Region": ["FR"] * 4 + ["EU"] * 4,
            "Q": ["a", "a", "b", None, "a", "c", "c", "c"],
        }
    )
    out = compare_shares(df, "Q", "Region", ("FR", "EU")).set_index(["option", "group"])
    assert out.loc[("a", "FR"), "share"] == pytest.approx(2 / 3)
    assert out.loc[("c", "FR"), "share"] == 0.0  # option absente en France : 0, pas NaN
    assert out.loc[("a", "FR"), "n_answered"] == 3
    assert out.loc[("a", "FR"), "margin"] == pytest.approx(margin_95(2 / 3, 3))


def test_describe_groups_counts_each_group() -> None:
    from so_survey.population import describe_groups, groups_label

    df = pd.DataFrame({"Region": ["FR", "FR", "EU"], "Q": ["x", None, "y"]})
    pops = describe_groups(df, 2026, "Region", ("FR", "EU"), "Q")
    assert [p.n for p in pops] == [1, 1]
    assert "FR : n = 1" in groups_label(pops)


def test_compare_gaps_flags_only_gaps_beyond_margin() -> None:
    from so_survey.analysis import compare_gaps

    table = pd.DataFrame(
        {
            "option": ["x", "x", "y", "y"],
            "group": ["FR", "EU", "FR", "EU"],
            "share": [0.30, 0.10, 0.20, 0.19],
            "margin": [0.03, 0.01, 0.03, 0.01],
        }
    )
    out = compare_gaps(table, ("FR", "EU")).set_index("option")
    assert out.loc["x", "gap"] == pytest.approx(0.20)
    assert out.loc["x", "clear_gap"]
    assert not out.loc["y", "clear_gap"]
    assert out.index[0] == "x"  # trié par écart absolu décroissant


def test_add_experience_bracket_categorises_properly() -> None:
    from so_survey.population import add_experience_bracket

    df = pd.DataFrame({"WorkExp": [2, 10, 25, None]})
    out = add_experience_bracket(df)
    assert out["ExperienceBracket"].tolist() == [
        "Junior (< 5 ans)",
        "Confirmé (5-14 ans)",
        "Senior (15+ ans)",
        None,
    ]

