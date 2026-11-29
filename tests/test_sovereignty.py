"""Tests de la logique de l'axe 3 (souveraineté) sur un mini-jeu construit à la main."""

import pandas as pd
import pytest

from so_survey.sovereignty import (
    ORG_SIZE_COLUMN,
    ORIGIN_COLUMN,
    add_org_size_group,
    add_vendor_origins,
    selects,
    vendor_funnel,
)


@pytest.fixture
def llm() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Region": ["FR", "FR", "FR", "FR", "EU", "EU"],
            "LLMHaveWorkedWith": [
                "Mistral AI;OpenAI",  # utilise Mistral, et un fournisseur américain
                "Mistral AI",  # utilise Mistral seul
                "OpenAI",  # non-utilisateur de Mistral
                None,  # n'a pas répondu : hors dénominateurs
                "OpenAI;Anthropic",
                "Mistral AI;Anthropic",
            ],
            "LLMAdmired": ["Mistral AI", "OpenAI", None, None, "OpenAI", "Anthropic"],
            "LLMWantToWorkWith": [
                "Mistral AI",
                "OpenAI",
                "Mistral AI",
                None,
                "OpenAI",
                "Anthropic",
            ],
            "OrgSize": [
                "10,000 or more employees",
                "20 to 99 employees",
                "I don’t know",
                None,
                "Less than 20 employees",
                "1,000 to 4,999 employees",
            ],
        }
    )


def test_selects_keeps_missing_answers_missing(llm: pd.DataFrame) -> None:
    out = selects(llm, "LLMHaveWorkedWith", "Mistral AI")
    assert out.tolist()[:3] == [True, True, False]
    assert pd.isna(out.iloc[3])


def test_vendor_funnel_uses_one_denominator_per_indicator(llm: pd.DataFrame) -> None:
    out = vendor_funnel(llm, "Region", ("FR", "EU")).set_index(["option", "group"])
    reach = out.loc[("Utilisent Mistral AI", "FR")]
    assert (reach["n"], reach["n_answered"]) == (2, 3)  # le non-répondant est exclu
    loyal = out.loc[("Parmi eux : veulent continuer", "FR")]
    assert (loyal["n"], loyal["n_answered"]) == (1, 2)
    complement = out.loc[("Parmi eux : utilisent aussi un fournisseur américain", "FR")]
    assert complement["share"] == pytest.approx(0.5)
    latent = out.loc[("Non-utilisateurs voulant adopter Mistral AI", "FR")]
    assert (latent["n"], latent["n_answered"]) == (1, 1)
    assert out.loc[("Utilisent Mistral AI", "EU"), "share"] == pytest.approx(0.5)


def test_vendor_origins_are_deduplicated_and_sorted(llm: pd.DataFrame) -> None:
    out = add_vendor_origins(llm)[ORIGIN_COLUMN]
    assert out.iloc[0] == "Américain;Européen"
    assert out.iloc[4] == "Américain"  # deux fournisseurs américains : une seule origine
    assert pd.isna(out.iloc[3])
    assert ORIGIN_COLUMN not in llm.columns  # entrée non modifiée


def test_org_size_groups_exclude_unknown(llm: pd.DataFrame) -> None:
    out = add_org_size_group(llm)[ORG_SIZE_COLUMN]
    assert out.iloc[0] == "1 000 salariés et plus"
    assert out.iloc[1] == "20 à 999 salariés"
    assert pd.isna(out.iloc[2])  # « je ne sais pas » n'est pas une taille
