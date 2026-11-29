"""Axe 3 · Outils et souveraineté : logique d'analyse (aucune dépendance à Streamlit).

Question de l'ESN : faut-il bâtir une offre souveraine, avec des modèles français ou européens ?
Trois mesures y répondent :

1. la **portée** d'un fournisseur : part des répondants qui l'ont utilisé au travail ;
2. la **demande latente** : part des non-utilisateurs qui veulent l'adopter l'an prochain ;
3. la **substitution** : un utilisateur de Mistral a-t-il quitté les fournisseurs américains,
   ou les utilise-t-il en complément ?

Chaque indicateur a son propre dénominateur (ceux qui pouvaient répondre) : c'est la règle du
cours, une part se calcule parmi ceux qui ont répondu à la question.
"""

import pandas as pd

from so_survey.analysis import MULTI_SEP, column, compare_shares, margin_95

USED = "LLMHaveWorkedWith"  # fournisseurs de LLM utilisés au travail l'an passé
WANT = "LLMWantToWorkWith"  # fournisseurs souhaités pour l'an prochain
ADMIRED = "LLMAdmired"  # utilisés ET souhaités à nouveau (définition de Stack Overflow)
SOVEREIGN_VENDOR = "Mistral AI"
ORIGIN_COLUMN = "LLMVendorOrigin"
ORG_SIZE_COLUMN = "OrgSizeGroup"

# Pays du siège de chaque fournisseur (choix documenté dans DECISIONS.md, axe 3). L'enquête
# demande des *fournisseurs*, pas des modèles : on ne peut donc pas distinguer un modèle à poids
# ouverts d'une API fermée du même fournisseur. Les fournisseurs incertains restent non classés.
VENDOR_ORIGIN: dict[str, str] = {
    "Mistral AI": "Européen",
    "Black Forest Labs": "Européen",
    "Stability AI": "Européen",
    "OpenAI": "Américain",
    "Anthropic": "Américain",
    "Google AI": "Américain",
    "Microsoft": "Américain",
    "Meta AI": "Américain",
    "xAI": "Américain",
    "Snowflake": "Américain",
    "Databricks (DBRX)": "Américain",
    "Voyage AI (MongoDB)": "Américain",
    "DeepSeek": "Chinois",
    "Alibaba Qwen": "Chinois",
    "Moonshot AI": "Chinois",
    "Zhipu AI": "Chinois",
    "01.AI": "Chinois",
}
UNCLASSIFIED = "Autre ou non classé"
US_VENDORS: frozenset[str] = frozenset(v for v, o in VENDOR_ORIGIN.items() if o == "Américain")

# Tailles regroupées pour garder des effectifs exploitables en France (≥ 100 par groupe).
ORG_SIZE_GROUPS: dict[str, str] = {
    "Just me - I am a freelancer, sole proprietor, etc.": "Indépendant ou moins de 20",
    "Less than 20 employees": "Indépendant ou moins de 20",
    "20 to 99 employees": "20 à 999 salariés",
    "100 to 499 employees": "20 à 999 salariés",
    "500 to 999 employees": "20 à 999 salariés",
    "1,000 to 4,999 employees": "1 000 salariés et plus",
    "5,000 to 9,999 employees": "1 000 salariés et plus",
    "10,000 or more employees": "1 000 salariés et plus",
}
ORG_SIZE_ORDER: tuple[str, ...] = (
    "Indépendant ou moins de 20",
    "20 à 999 salariés",
    "1 000 salariés et plus",
)


def selects(df: pd.DataFrame, name: str, option: str) -> pd.Series:
    """True/False si le répondant a coché `option` dans `name`, NA s'il n'a pas répondu."""
    answers = column(df, name)
    ticked = answers.fillna("").astype(str).str.split(MULTI_SEP).apply(lambda opts: option in opts)
    return ticked.astype("boolean").where(answers.notna())


def selects_any(df: pd.DataFrame, name: str, options: frozenset[str]) -> pd.Series:
    """True si au moins une des `options` est cochée, NA sans réponse."""
    answers = column(df, name)
    ticked = (
        answers.fillna("")
        .astype(str)
        .str.split(MULTI_SEP)
        .apply(lambda opts: bool(options.intersection(opts)))
    )
    return ticked.astype("boolean").where(answers.notna())


def add_org_size_group(df: pd.DataFrame) -> pd.DataFrame:
    """Copie avec la taille d'organisation regroupée (NA si « je ne sais pas » ou sans réponse)."""
    return df.assign(**{ORG_SIZE_COLUMN: column(df, "OrgSize").map(ORG_SIZE_GROUPS)})


def add_vendor_origins(df: pd.DataFrame, name: str = USED) -> pd.DataFrame:
    """Copie avec, pour chaque répondant, les origines des fournisseurs cochés (« A;B »)."""

    def origins(answer: object) -> str | None:
        if not isinstance(answer, str):
            return None
        found = {VENDOR_ORIGIN.get(v.strip(), UNCLASSIFIED) for v in answer.split(MULTI_SEP)}
        return MULTI_SEP.join(sorted(found))

    return df.assign(**{ORIGIN_COLUMN: column(df, name).map(origins)})


def _rate(numerator: pd.Series, eligible: pd.Series) -> tuple[float, int]:
    """Part de `numerator` parmi les lignes `eligible` (masques booléens sans NA)."""
    n = int(eligible.sum())
    return (float((numerator & eligible).sum() / n) if n else float("nan")), n


def vendor_funnel(
    df: pd.DataFrame,
    group: str,
    groups: tuple[str, ...],
    vendor: str = SOVEREIGN_VENDOR,
) -> pd.DataFrame:
    """Portée, fidélité, demande latente et complémentarité d'un fournisseur, par groupe.

    Même format que `analysis.compare_shares` (option, group, n, share, n_answered, margin)
    pour être dessiné par les mêmes figures ; ici `option` est le nom de l'indicateur, et
    `n_answered` son dénominateur propre.
    """
    used = selects(df, USED, vendor)
    answered_used = used.notna()
    used_mask = used.fillna(False).astype(bool)
    admired = selects(df, ADMIRED, vendor).fillna(False).astype(bool)
    want = selects(df, WANT, vendor).fillna(False).astype(bool)
    answered_admired = column(df, ADMIRED).notna()
    answered_want = column(df, WANT).notna()
    also_us = selects_any(df, USED, US_VENDORS).fillna(False).astype(bool)

    indicators = {
        f"Utilisent {vendor}": (used_mask, answered_used),
        "Parmi eux : veulent continuer": (admired, used_mask & answered_admired),
        "Parmi eux : utilisent aussi un fournisseur américain": (also_us, used_mask),
        f"Non-utilisateurs voulant adopter {vendor}": (
            want,
            answered_used & ~used_mask & answered_want,
        ),
    }
    rows = []
    in_group = column(df, group)
    for label in groups:
        member = (in_group == label).fillna(False).astype(bool)
        for indicator, (hit, eligible) in indicators.items():
            share, n = _rate(hit, eligible & member)
            rows.append(
                {
                    "option": indicator,
                    "group": label,
                    "n": int((hit & eligible & member).sum()),
                    "share": share,
                    "n_answered": n,
                }
            )
    out = pd.DataFrame(rows)
    n_answered = column(out, "n_answered")
    out["margin"] = margin_95(column(out, "share"), n_answered.where(n_answered > 0))
    return out


def origin_shares(df: pd.DataFrame, group: str, groups: tuple[str, ...]) -> pd.DataFrame:
    """Part des répondants ayant utilisé au moins un fournisseur de chaque origine."""
    return compare_shares(add_vendor_origins(df), ORIGIN_COLUMN, group, groups)
