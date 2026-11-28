"""Logique d'analyse partagée par le tableau de bord et les cinq axes.

Fonctions pures (DataFrame -> DataFrame), testables sans Streamlit.
"""

import pandas as pd

MULTI_SEP = ";"  # les questions à choix multiples sont stockées « A;B;C » dans le CSV


def column(df: pd.DataFrame, name: str) -> pd.Series:
    """Renvoie une colonne en vérifiant qu'elle existe et qu'elle est unique."""
    if name not in df.columns:
        raise KeyError(f"Colonne inconnue : {name!r}")
    values = df[name]
    if not isinstance(values, pd.Series):
        raise ValueError(f"Colonne {name!r} dupliquée dans le DataFrame.")
    return values


def _shares(counts: pd.Series, n_answered: int) -> pd.DataFrame:
    out = counts.rename_axis("option").reset_index(name="n")
    out["share"] = out["n"] / n_answered if n_answered else 0.0
    return out


def single_choice_shares(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """Effectifs et parts d'une question à choix unique, parmi ceux qui y ont répondu.

    Colonnes renvoyées : option, n, share (entre 0 et 1), triées par n décroissant.
    """
    answered = column(df, name).dropna()
    return _shares(answered.value_counts(), len(answered))


def multi_choice_shares(df: pd.DataFrame, name: str, sep: str = MULTI_SEP) -> pd.DataFrame:
    """Part des répondants ayant coché chaque option d'une question à choix multiples.

    Le dénominateur est le nombre de répondants ayant répondu à la question (au moins une
    option) : les parts ne somment donc pas à 1, et c'est voulu.
    """
    answered = column(df, name).dropna().astype(str)
    exploded = answered.str.split(sep).explode().str.strip()
    return _shares(exploded[exploded != ""].value_counts(), len(answered))


def numeric_summary(df: pd.DataFrame, name: str) -> pd.Series:
    """Résumé robuste d'une variable numérique : médiane et quartiles plutôt que moyenne,
    car les salaires et durées déclarés ont des queues très lourdes."""
    values = pd.Series(pd.to_numeric(column(df, name), errors="coerce")).dropna()
    return pd.Series(
        {
            "n": len(values),
            "q1": values.quantile(0.25),
            "median": values.median(),
            "q3": values.quantile(0.75),
        }
    )


def is_multi_choice(df: pd.DataFrame, name: str, sep: str = MULTI_SEP) -> bool:
    """Vrai si au moins une réponse contient le séparateur des choix multiples."""
    return bool(column(df, name).dropna().astype(str).str.contains(sep, regex=False).any())


def question_shares(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """Parts par option, avec le bon dénominateur selon le type de question."""
    if is_multi_choice(df, name):
        return multi_choice_shares(df, name)
    return single_choice_shares(df, name)


def margin_95(share: pd.Series | float, n: pd.Series | int) -> pd.Series | float:
    """Demi-largeur approchée de l'intervalle de confiance à 95 % d'une part : 2·√(p(1−p)/n).

    Même raisonnement que le cours (partie V, activité 6) : l'incertitude décroît en 1/√n.
    Approximation valable pour n assez grand et p pas trop proche de 0 ou 1.
    """
    return 2 * (share * (1 - share) / n) ** 0.5


def compare_shares(
    df: pd.DataFrame, name: str, group: str, groups: tuple[str, ...]
) -> pd.DataFrame:
    """Parts par option pour chaque groupe (format long), avec effectifs et marge d'erreur.

    Colonnes : option, group, n, share, n_answered, margin. Chaque part est calculée parmi les
    répondants du groupe ayant répondu à la question ; une option absente d'un groupe vaut 0.
    """
    is_multi = is_multi_choice(df, name)
    tables = []
    for label in groups:
        subset = df.loc[column(df, group) == label]
        shares = (
            multi_choice_shares(subset, name) if is_multi else single_choice_shares(subset, name)
        )
        n_answered = int(column(subset, name).count())
        tables.append(shares.assign(group=label, n_answered=n_answered))
    out = pd.concat(tables, ignore_index=True)
    # Options présentes dans un groupe et pas dans l'autre : part nulle, explicitement.
    full = pd.MultiIndex.from_product(
        [out["option"].unique(), list(groups)], names=["option", "group"]
    )
    out = out.set_index(["option", "group"]).reindex(full).reset_index()
    out["n"] = out["n"].fillna(0).astype(int)
    out["share"] = out["share"].fillna(0.0)
    out["n_answered"] = out.groupby("group")["n_answered"].transform("max").fillna(0).astype(int)
    out["margin"] = margin_95(out["share"], out["n_answered"].where(out["n_answered"] > 0))
    return out[["option", "group", "n", "share", "n_answered", "margin"]]


def compare_gaps(table: pd.DataFrame, groups: tuple[str, str]) -> pd.DataFrame:
    """Écart de part entre deux groupes, option par option, avec un repère de robustesse.

    `table` : sortie de `compare_shares`. L'écart est jugé net si sa valeur absolue dépasse la
    marge de la différence, √(m₁² + m₂²) (marges à 95 % supposées indépendantes) : repère
    d'exploration, pas un test formel corrigé des comparaisons multiples.
    """
    first, second = groups
    wide = table.pivot(index="option", columns="group", values=["share", "margin"])
    out = pd.DataFrame(
        {
            f"share_{first}": wide["share"][first],
            f"share_{second}": wide["share"][second],
            "gap": wide["share"][first] - wide["share"][second],
            "gap_margin": (wide["margin"][first] ** 2 + wide["margin"][second] ** 2) ** 0.5,
        }
    )
    out["clear_gap"] = out["gap"].abs() > out["gap_margin"]
    return out.sort_values("gap", key=abs, ascending=False).reset_index()
