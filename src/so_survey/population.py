"""Population : qui, quelle année, combien de répondants derrière chaque figure.

Exigence de rigueur n°1 du cahier des charges : chaque figure indique la population sur laquelle
elle repose. Le `n` affiché est celui des répondants qui ont *répondu à la question tracée*,
pas celui de la population filtrée (beaucoup de questions sont facultatives).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import pandas as pd

from so_survey.analysis import column as get_column


def fmt_int(n: int) -> str:
    """Formate un entier à la française : 12 345 (espace fine insécable)."""
    return f"{n:,}".replace(",", " ")


@dataclass(frozen=True)
class Population:
    """Description d'une population de répondants."""

    year: int
    who: str
    n: int

    def label(self) -> str:
        return f"{self.who} · enquête {self.year} · n = {fmt_int(self.n)} répondants"


def filter_population(df: pd.DataFrame, filters: Mapping[str, Sequence[str]]) -> pd.DataFrame:
    """Garde les répondants dont chaque colonne filtrée prend une des valeurs choisies.

    Un filtre vide (aucune valeur sélectionnée) ne restreint pas la population.
    Renvoie une nouvelle vue : le DataFrame d'entrée n'est jamais modifié.
    """
    mask = pd.Series(True, index=df.index)
    for column, values in filters.items():
        if column not in df.columns:
            raise KeyError(f"Colonne de filtre inconnue : {column!r}")
        if values:
            mask &= df[column].isin(list(values))
    return df.loc[mask]


def describe_population(
    df: pd.DataFrame, year: int, who: str, column: str | None = None
) -> Population:
    """Construit la `Population` d'une figure.

    Si `column` est donnée, `n` compte les répondants ayant répondu à cette question
    (valeur non manquante) ; sinon, toutes les lignes de `df`.
    """
    if column is None:
        return Population(year=year, who=who, n=len(df))
    return Population(year=year, who=who, n=int(get_column(df, column).count()))  # sans NaN


def describe_groups(
    df: pd.DataFrame, year: int, group: str, groups: tuple[str, ...], column: str
) -> tuple[Population, ...]:
    """Une `Population` par groupe comparé (ex. France, Europe hors France), pour `column`."""
    group_values = get_column(df, group)
    return tuple(
        describe_population(df.loc[group_values == label], year, label, column) for label in groups
    )


def groups_label(populations: tuple[Population, ...]) -> str:
    """Légende d'une comparaison : « France : n = 490 · Europe hors France : n = 5 953 »."""
    if not populations:
        raise ValueError("Aucune population à décrire.")
    parts = " · ".join(f"{p.who} : n = {fmt_int(p.n)}" for p in populations)
    return f"{parts} (enquête {populations[0].year})"


EXPERIENCE_BRACKETS: tuple[str, ...] = (
    "Junior (< 5 ans)",
    "Confirmé (5-14 ans)",
    "Senior (15+ ans)",
)


def add_experience_bracket(df: pd.DataFrame, col: str = "WorkExp") -> pd.DataFrame:
    """Ajoute la colonne 'ExperienceBracket' catégorisant les années d'expérience."""
    if col not in df.columns:
        return df
    years = pd.to_numeric(get_column(df, col), errors="coerce")
    brackets = pd.cut(
        years,
        bins=[-1, 4, 14, 100],
        labels=list(EXPERIENCE_BRACKETS),
    )
    return df.assign(
        ExperienceBracket=brackets.astype(object).where(brackets.notna(), None)
    )

