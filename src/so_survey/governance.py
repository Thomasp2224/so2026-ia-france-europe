"""Axe 5 · Organisation et gouvernance de l'IA : logique d'analyse (aucun Streamlit ici).

Question de l'axe : comment les organisations encadrent-elles l'usage de l'IA par leurs
développeurs, et la France se distingue-t-elle du reste de l'Europe ?

Questions de l'enquête 2026 utilisées :
- `AIUse`  : « Which of the following best describes how AI tools or agents are used at your
  organization today? » (choix unique) → regroupée en niveaux d'encadrement.
- `AITry`  : « Which of the following best describes how your organization currently approaches
  AI tools or models? » (choix unique) → catalogue d'outils approuvés ou non.
- `AIAdopt`, `AIToken`, `AIRetain`, `KnowAgentTrust` : critères d'adoption, mesures prises,
  contrôle de la mémoire et des données (exploration).
- `OrgSize`, `ICorPM`, `Industry` : filtres de l'axe (taille d'entreprise, rôle, secteur).

Toutes les fonctions sont pures : elles prennent un DataFrame et renvoient un nouvel objet,
sans modifier l'entrée. Les choix de regroupement sont justifiés dans DECISIONS.md (axe 5).
"""

from collections.abc import Mapping

import pandas as pd

from so_survey.analysis import column, margin_95

# --- Colonnes ------------------------------------------------------------------------------
USE_COLUMN = "AIUse"
APPROACH_COLUMN = "AITry"
ORG_SIZE_COLUMN = "OrgSize"
ROLE_COLUMN = "ICorPM"
INDUSTRY_COLUMN = "Industry"

# Colonnes dérivées ajoutées par `add_governance_columns`.
LEVEL_COLUMN = "GovLevel"
SIZE_BUCKET_COLUMN = "OrgSizeBucket"
ROLE_BUCKET_COLUMN = "RoleBucket"
FRAMED_COLUMN = "GovFramed"  # booléen : l'organisation encadre l'usage (NaN si sans réponse)
CATALOGUE_COLUMN = "GovCatalogue"  # booléen : catalogue de quelques outils approuvés (AITry)

# --- Niveaux d'encadrement (AIUse) ---------------------------------------------------------
# Du moins encadré au plus encadré. « Not sure » est exclu (NaN) : il ne dit rien du cadre.
NO_AI = "Pas d'IA dans l'organisation"
LEFT_TO_INDIVIDUALS = "Laissée au choix de chacun"
VARIES_BY_TEAM = "Variable selon les équipes"
FRAMED = "Encadrée : outils approuvés, usage attendu ou mesuré"
GOVERNANCE_LEVELS: tuple[str, ...] = (NO_AI, LEFT_TO_INDIVIDUALS, VARIES_BY_TEAM, FRAMED)

AIUSE_TO_LEVEL: dict[str, str] = {
    "My organization does not currently use AI tools or agents for work": NO_AI,
    "AI use is mostly optional and left up to individuals": LEFT_TO_INDIVIDUALS,
    "Some teams actively encourage AI use, but practices vary across the organization": (
        VARIES_BY_TEAM
    ),
    "My organization provides approved AI tools and guidance for how to use them": FRAMED,
    "My organization expects some employees to use AI tools for certain types of work": FRAMED,
    "My organization measures or evaluates AI use as part of employee or team performance": (
        FRAMED
    ),
}

# --- Outils approuvés (AITry) --------------------------------------------------------------
FEW_APPROVED = "We use a few approved tools or models"
ONE_APPROVED = "We mostly use one approved tool or model"
AITRY_NOT_SURE = "Not sure"

# Traductions des réponses AITry pour l'affichage (l'analyse garde les libellés d'origine).
AITRY_LABELS_FR: dict[str, str] = {
    FEW_APPROVED: "Quelques outils ou modèles approuvés",
    ONE_APPROVED: "Surtout un seul outil ou modèle approuvé",
    "Different teams choose their own tools or models": "Chaque équipe choisit ses outils",
    "We are trying multiple tools or models before deciding what to use longer-term": (
        "Phase de test de plusieurs outils"
    ),
    "We are building internal tools or models": "Développe ses propres outils ou modèles",
    "We are not using AI tools or models in a meaningful way": "Pas d'usage significatif",
    AITRY_NOT_SURE: "Ne sait pas",
}

# --- Taille d'entreprise (OrgSize) ---------------------------------------------------------
# Trois tranches assez peuplées en France (> 100 répondants à AIUse chacune) + indépendants.
# Une ESN de 3 000 personnes se lit dans la tranche « 1 000 salariés et plus ».
INDEPENDENT = "Indépendant"
SMALL = "Moins de 100 salariés"
MEDIUM = "100 à 999 salariés"
LARGE = "1 000 salariés et plus"
SIZE_BUCKETS: tuple[str, ...] = (INDEPENDENT, SMALL, MEDIUM, LARGE)

ORG_SIZE_TO_BUCKET: dict[str, str] = {
    "Just me - I am a freelancer, sole proprietor, etc.": INDEPENDENT,
    "Less than 20 employees": SMALL,
    "20 to 99 employees": SMALL,
    "100 to 499 employees": MEDIUM,
    "500 to 999 employees": MEDIUM,
    "1,000 to 4,999 employees": LARGE,
    "5,000 to 9,999 employees": LARGE,
    "10,000 or more employees": LARGE,
}  # « I don’t know » → NaN

# --- Rôle (ICorPM) -------------------------------------------------------------------------
CONTRIBUTOR = "Contributeur individuel"
MANAGER = "Manager (y compris mixte)"
ROLE_BUCKETS: tuple[str, ...] = (CONTRIBUTOR, MANAGER)
ICORPM_TO_ROLE: dict[str, str] = {
    "Individual contributor": CONTRIBUTOR,
    "Individual contributor in a senior or staff-level role": CONTRIBUTOR,
    "People manager": MANAGER,
    "Both people manager and individual contributor": MANAGER,
}


# --- Préparation ---------------------------------------------------------------------------
def _map_optional(df: pd.DataFrame, name: str, mapping: Mapping[str, str]) -> pd.Series:
    """Applique `mapping` à une colonne ; colonne absente → série vide (NaN partout)."""
    if name not in df.columns:
        return pd.Series(pd.NA, index=df.index, dtype="object")
    return column(df, name).map(mapping)


def framed_flag(levels: pd.Series) -> pd.Series:
    """1.0 si le niveau est « Encadrée », 0.0 pour un autre niveau, NaN sans réponse."""
    return levels.map(lambda v: float(v == FRAMED) if isinstance(v, str) else float("nan"))


def catalogue_flag(approach: pd.Series) -> pd.Series:
    """1.0 si l'organisation utilise « quelques outils ou modèles approuvés » (un catalogue),
    0.0 pour toute autre réponse à AITry (y compris « Not sure »), NaN sans réponse.

    « Not sure » reste au dénominateur pour que l'indicateur soit exactement la part affichée
    sur la figure-clé (sortie de `compare_shares` sur AITry).
    """
    return approach.map(lambda v: float(v == FEW_APPROVED) if isinstance(v, str) else float("nan"))


def add_governance_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Renvoie une copie avec les colonnes dérivées de l'axe 5.

    - `GovLevel` : niveau d'encadrement (regroupement de AIUse) ;
    - `GovFramed` : 1/0/NaN, l'usage est-il encadré par l'organisation ?
    - `GovCatalogue` : 1/0/NaN, l'organisation a-t-elle un catalogue de quelques outils
      approuvés (AITry) ?
    - `OrgSizeBucket`, `RoleBucket` : tranches de taille et rôle, pour les filtres.
    Quelques millisecondes sur ~9 000 lignes : inutile de mettre en cache.
    """
    levels = _map_optional(df, USE_COLUMN, AIUSE_TO_LEVEL)
    approach = (
        column(df, APPROACH_COLUMN)
        if APPROACH_COLUMN in df.columns
        else pd.Series(pd.NA, index=df.index, dtype="object")
    )
    return df.assign(
        **{
            LEVEL_COLUMN: levels,
            FRAMED_COLUMN: framed_flag(levels),
            CATALOGUE_COLUMN: catalogue_flag(approach),
            SIZE_BUCKET_COLUMN: _map_optional(df, ORG_SIZE_COLUMN, ORG_SIZE_TO_BUCKET),
            ROLE_BUCKET_COLUMN: _map_optional(df, ROLE_COLUMN, ICORPM_TO_ROLE),
        }
    )


# --- Calculs --------------------------------------------------------------------------------
def flag_share(df: pd.DataFrame, flag: str, group: str, groups: tuple[str, ...]) -> pd.DataFrame:
    """Part de répondants pour lesquels `flag` vaut 1, par groupe, avec marge à 95 %.

    Colonnes : group, n (répondants avec une valeur 0 ou 1), share, margin.
    """
    rows = []
    for label in groups:
        values = column(df.loc[column(df, group) == label], flag).dropna()
        n = len(values)
        share = float(values.mean()) if n else float("nan")
        rows.append({"group": label, "n": n, "share": share})
    out = pd.DataFrame(rows)
    out["margin"] = margin_95(out["share"], out["n"].where(out["n"] > 0))
    return out


def flag_share_by_segment(
    df: pd.DataFrame,
    flag: str,
    segment: str,
    segments: tuple[str, ...],
    group: str,
    groups: tuple[str, ...],
) -> pd.DataFrame:
    """Part de `flag` par segment (ex. taille d'entreprise) et par groupe (France / Europe).

    Colonnes : segment, group, n, share, margin. Un segment vide garde n = 0 et une part
    manquante : c'est à l'interface de décider de ne pas le dessiner (effectif minimal).
    """
    tables = []
    for seg in segments:
        subset = df.loc[column(df, segment) == seg]
        tables.append(flag_share(subset, flag, group, groups).assign(segment=seg))
    out = pd.concat(tables, ignore_index=True)
    return out[["segment", "group", "n", "share", "margin"]]


def level_shares(df: pd.DataFrame, group: str, groups: tuple[str, ...]) -> pd.DataFrame:
    """Répartition des niveaux d'encadrement par groupe, dans l'ordre de `GOVERNANCE_LEVELS`.

    Colonnes : option, group, n, share, n_answered, margin (même format que
    `analysis.compare_shares`, pour réutiliser les figures du socle commun).
    """
    tables = []
    for label in groups:
        levels = column(df.loc[column(df, group) == label], LEVEL_COLUMN).dropna()
        n_answered = len(levels)
        counts = levels.value_counts().reindex(list(GOVERNANCE_LEVELS), fill_value=0)
        table = counts.rename_axis("option").reset_index(name="n")
        table["share"] = table["n"] / n_answered if n_answered else 0.0
        tables.append(table.assign(group=label, n_answered=n_answered))
    out = pd.concat(tables, ignore_index=True)
    out["margin"] = margin_95(out["share"], out["n_answered"].where(out["n_answered"] > 0))
    return out[["option", "group", "n", "share", "n_answered", "margin"]]


def translate_options(table: pd.DataFrame, labels: Mapping[str, str]) -> pd.DataFrame:
    """Remplace les libellés anglais des options par leur traduction (affichage seulement)."""
    return table.assign(option=table["option"].map(lambda o: labels.get(o, o)))


def gap_points(table: pd.DataFrame, first: str, second: str) -> float:
    """Écart `first − second` en points de pourcentage, à partir d'une sortie de `flag_share`."""
    shares = table.set_index("group")["share"]
    return float((shares[first] - shares[second]) * 100)
