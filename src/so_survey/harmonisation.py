"""Harmonisation 2025 -> 2026 (optionnelle).

Exigence de rigueur n°2 : toute comparaison entre années s'appuie sur une harmonisation
*explicite* des questions et des réponses, écrite dans le dépôt. Chaque règle ci-dessous doit
avoir sa ligne justifiée dans docs/HARMONISATION.md.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field

import pandas as pd

from so_survey.analysis import column


@dataclass(frozen=True)
class HarmonisationRule:
    """Rend une question 2025 comparable à la question 2026 correspondante."""

    column_2026: str
    column_2025: str
    # Réponse 2025 -> réponse 2026. Une réponse 2025 absente du dictionnaire est exclue (NaN),
    # pour ne jamais comparer des modalités qui ne se correspondent pas.
    value_map: Mapping[str, str] = field(default_factory=dict)
    identical_values: bool = False  # True si les modalités sont strictement les mêmes


def harmonise(df_2025: pd.DataFrame, rule: HarmonisationRule) -> pd.Series:
    """Renvoie la colonne 2025 exprimée dans les modalités 2026, nommée comme en 2026."""
    source = column(df_2025, rule.column_2025)
    lookup = dict(rule.value_map)
    mapped = source.copy() if rule.identical_values else source.map(lambda v: lookup.get(v))
    mapped.name = rule.column_2026
    return mapped


# Règles validées par le groupe (à compléter axe par axe, voir docs/HARMONISATION.md).
RULES: dict[str, HarmonisationRule] = {}
