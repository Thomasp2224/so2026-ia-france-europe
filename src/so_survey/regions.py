"""Groupes comparés : la France face au reste de l'Europe.

Choix du groupe (DECISIONS.md, section 0) : Europe = Union européenne (27) + Royaume-Uni, Suisse,
Norvège, Islande. Ce sont les marchés du travail les plus proches du marché français, et pour
l'IA, l'espace où s'appliquent le RGPD et l'AI Act (ou un cadre aligné). La Russie, la Turquie
et l'Ukraine sont exclues : contexte économique et réglementaire trop différent.

La France est retirée du groupe européen : sinon elle serait comparée en partie à elle-même.
"""

import pandas as pd

from so_survey.analysis import column

COUNTRY_COLUMN = "Country"
REGION_COLUMN = "Region"
FRANCE = "France"
EUROPE = "Europe hors France"
REGIONS: tuple[str, str] = (FRANCE, EUROPE)

# Libellés exacts de la colonne Country de l'enquête 2026 (vérifiés sur les données).
EUROPE_COUNTRIES: frozenset[str] = frozenset(
    {
        # Union européenne, hors France
        "Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czech Republic", "Denmark",
        "Estonia", "Finland", "Germany", "Greece", "Hungary", "Ireland", "Italy", "Latvia",
        "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
        "Slovakia", "Slovenia", "Spain", "Sweden",
        # Hors UE, cadre proche
        "United Kingdom of Great Britain and Northern Ireland", "Switzerland", "Norway",
        "Iceland",
    }
)  # fmt: skip


def region_of(country: object) -> str | None:
    """France, Europe hors France, ou None (hors périmètre)."""
    if country == FRANCE:
        return FRANCE
    if country in EUROPE_COUNTRIES:
        return EUROPE
    return None


def add_region(df: pd.DataFrame) -> pd.DataFrame:
    """Renvoie une copie avec la colonne Region (le DataFrame d'entrée n'est pas modifié)."""
    regions = column(df, COUNTRY_COLUMN).map(region_of)
    return df.assign(**{REGION_COLUMN: regions})


def in_scope(df: pd.DataFrame) -> pd.DataFrame:
    """Garde les répondants de France et d'Europe (la population de toute l'application)."""
    return df.loc[column(df, REGION_COLUMN).notna()]
