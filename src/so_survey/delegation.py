"""Axe 4 · Tâches déléguées à l'IA : logique d'analyse (aucune dépendance à Streamlit).

Question de l'ESN : quelles étapes du travail de développement cibler en priorité quand elle
équipe ses développeurs d'assistants et d'agents d'IA (écriture de code, tests, revue,
documentation…) ?

Question principale de l'enquête 2026 :
- `KnowAgentDelegate` : « For each job function, which tasks have you delegated to an AI tool or
  agent in the last 30 days? » (choix multiples, 17 tâches + « None of the above »).

Deux lectures complémentaires, chacune avec son dénominateur :
1. **tous les répondants** à la question : une part plus faible en France peut venir de
   développeurs qui ne délèguent rien du tout ;
2. **les seuls délégants** (au moins une tâche cochée) : à usage égal, les Français
   confient-ils les mêmes tâches ?

Filtres de l'axe : rôle (`Role`, regroupé) et expérience professionnelle (`WorkExp`, en tranches).
Toutes les fonctions sont pures : elles renvoient un nouvel objet sans modifier l'entrée.
"""

from collections.abc import Mapping

import pandas as pd

from so_survey.analysis import MULTI_SEP, column, margin_95

DELEGATE_COLUMN = "KnowAgentDelegate"
ROLE_COLUMN = "Role"
WORK_EXP_COLUMN = "WorkExp"
NONE_ANSWER = "None of the above"

# Colonnes dérivées ajoutées par `add_delegation_columns`.
DELEGATES_COLUMN = "DelegatesAny"  # 1.0 si au moins une tâche déléguée, 0.0 si aucune, NaN
N_TASKS_COLUMN = "DelegatedTasks"  # nombre de tâches déléguées (NaN sans réponse)
ROLE_GROUP_COLUMN = "RoleGroup"
EXP_GROUP_COLUMN = "WorkExpGroup"

# --- Les 17 tâches, traduites et rangées par étape du cycle de développement ---------------
TASK_LABELS_FR: dict[str, str] = {
    "Writing, editing, or generating code": "Écrire ou générer du code",
    "Debugging or troubleshooting": "Déboguer",
    "Writing or maintaining tests": "Écrire ou maintenir des tests",
    "Writing or updating documentation": "Rédiger la documentation",
    "Reviewing code, pull requests, or technical changes": "Revoir du code (pull requests)",
    "Making technical design or architecture decisions": "Décisions de conception, architecture",
    "Investigating an incident, outage, or production issue": "Enquêter sur un incident",
    "Planning, scoping, or estimating work": "Planifier, estimer le travail",
    "Answering questions from teammates, customers, users, or stakeholders": (
        "Répondre aux questions (équipe, clients)"
    ),
    "Analyzing data, reports, or business metrics": "Analyser des données, des rapports",
    "Onboarding to a new project, tool, system, or codebase": "Prendre en main un projet",
    "Maintaining dependencies, packages, or development environments": (
        "Maintenir dépendances et environnements"
    ),
    "Changing production code, systems, or infrastructure": "Modifier la production",
    "Finding or fixing security, privacy, or compliance issues": "Sécurité, conformité",
    "Monitoring systems, logs, metrics, or alerts": "Surveiller logs et alertes",
    "Deploying or releasing software": "Déployer, livrer",
    "Coordinating work across teams or functions": "Coordonner les équipes",
    NONE_ANSWER: "Aucune de ces tâches",
}

CODE = "Écrire le code"
TEST = "Tester"
DEBUG = "Déboguer"
REVIEW = "Revoir le code"
DOC = "Documenter"
DESIGN = "Concevoir et planifier"
OPERATE = "Exploiter la production"
ANALYSE = "Analyser et communiquer"
STAGES: tuple[str, ...] = (CODE, TEST, DEBUG, REVIEW, DOC, DESIGN, OPERATE, ANALYSE)

TASK_TO_STAGE: dict[str, str] = {
    "Writing, editing, or generating code": CODE,
    "Writing or maintaining tests": TEST,
    "Debugging or troubleshooting": DEBUG,
    "Reviewing code, pull requests, or technical changes": REVIEW,
    "Writing or updating documentation": DOC,
    "Making technical design or architecture decisions": DESIGN,
    "Planning, scoping, or estimating work": DESIGN,
    "Onboarding to a new project, tool, system, or codebase": DESIGN,
    "Coordinating work across teams or functions": DESIGN,
    "Investigating an incident, outage, or production issue": OPERATE,
    "Maintaining dependencies, packages, or development environments": OPERATE,
    "Changing production code, systems, or infrastructure": OPERATE,
    "Finding or fixing security, privacy, or compliance issues": OPERATE,
    "Monitoring systems, logs, metrics, or alerts": OPERATE,
    "Deploying or releasing software": OPERATE,
    "Analyzing data, reports, or business metrics": ANALYSE,
    "Answering questions from teammates, customers, users, or stakeholders": ANALYSE,
}

# --- Rôle (Role) : 3 groupes, chacun avec assez de répondants français ----------------------
# Détail plus fin impossible : Data/IA (31 Français) et Ops (35) seraient sous le minimum de 100.
DEVELOPER = "Développeur"
ARCHITECT_MANAGER = "Architecte ou manager"
OTHER_ROLE = "Autres rôles (data, ops, recherche…)"
ROLE_GROUPS: tuple[str, ...] = (DEVELOPER, ARCHITECT_MANAGER, OTHER_ROLE)


def role_group(role: object) -> str | None:
    """Regroupe les ~30 libellés de `Role` en 3 familles (valeur manquante → None)."""
    if not isinstance(role, str):
        return None
    lowered = role.lower()
    if lowered.startswith("developer") or lowered == "software engineer":
        return DEVELOPER
    if "architect" in lowered or "manager" in lowered or "executive" in lowered:
        return ARCHITECT_MANAGER
    return OTHER_ROLE


# --- Expérience professionnelle (WorkExp, en années) ----------------------------------------
# 3 tranches : « moins de 5 ans » seul n'aurait que 82 répondants français.
EXP_GROUPS: tuple[str, ...] = ("Moins de 10 ans", "10 à 19 ans", "20 ans et plus")


def exp_group(years: object) -> str | None:
    """Tranche d'expérience professionnelle ; valeur non numérique → None."""
    try:
        value = float(years)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    if value != value:  # NaN
        return None
    if value < 10:
        return EXP_GROUPS[0]
    if value < 20:
        return EXP_GROUPS[1]
    return EXP_GROUPS[2]


# --- Préparation ----------------------------------------------------------------------------
def _tasks(answer: object, sep: str = MULTI_SEP) -> list[str]:
    """Liste des tâches cochées ; « None of the above » → liste vide ; NaN → []."""
    if not isinstance(answer, str):
        return []
    return [t.strip() for t in answer.split(sep) if t.strip() and t.strip() != NONE_ANSWER]


def _optional(df: pd.DataFrame, name: str) -> pd.Series:
    if name not in df.columns:
        return pd.Series(pd.NA, index=df.index, dtype="object")
    return column(df, name)


def add_delegation_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Renvoie une copie avec les colonnes dérivées de l'axe 4.

    - `DelegatedTasks` : nombre de tâches cochées (0 pour « None of the above »), NaN sans réponse ;
    - `DelegatesAny` : 1.0 si au moins une tâche, 0.0 sinon, NaN sans réponse ;
    - `RoleGroup`, `WorkExpGroup` : groupes des filtres.
    """
    answers = _optional(df, DELEGATE_COLUMN)
    answered = answers.notna()
    n_tasks = answers.map(lambda a: float(len(_tasks(a)))).where(answered)
    return df.assign(
        **{
            N_TASKS_COLUMN: n_tasks,
            DELEGATES_COLUMN: (n_tasks > 0).astype(float).where(answered),
            ROLE_GROUP_COLUMN: _optional(df, ROLE_COLUMN).map(role_group),
            EXP_GROUP_COLUMN: _optional(df, WORK_EXP_COLUMN).map(exp_group),
        }
    )


def delegators(df: pd.DataFrame) -> pd.DataFrame:
    """Les répondants qui ont délégué au moins une tâche (après `add_delegation_columns`)."""
    return df.loc[column(df, DELEGATES_COLUMN) == 1.0]


# --- Calculs --------------------------------------------------------------------------------
def none_share(df: pd.DataFrame, group: str, groups: tuple[str, ...]) -> pd.DataFrame:
    """Part de répondants qui n'ont délégué aucune tâche, par groupe, avec marge à 95 %.

    Colonnes : group, n (répondants à KnowAgentDelegate), share, margin.
    """
    rows = []
    for label in groups:
        values = column(df.loc[column(df, group) == label], DELEGATES_COLUMN).dropna()
        n = len(values)
        rows.append({"group": label, "n": n, "share": float(1 - values.mean()) if n else 0.0})
    out = pd.DataFrame(rows)
    out["margin"] = margin_95(out["share"], out["n"].where(out["n"] > 0))
    return out


def median_tasks(df: pd.DataFrame, group: str, groups: tuple[str, ...]) -> pd.DataFrame:
    """Nombre médian de tâches déléguées parmi les délégants, par groupe (avec n)."""
    subset = delegators(df)
    rows = []
    for label in groups:
        values = column(subset.loc[column(subset, group) == label], N_TASKS_COLUMN).dropna()
        rows.append(
            {
                "group": label,
                "n": len(values),
                "median": float(values.median()) if len(values) else 0.0,
            }
        )
    return pd.DataFrame(rows)


def stage_shares(df: pd.DataFrame, group: str, groups: tuple[str, ...]) -> pd.DataFrame:
    """Part des répondants qui délèguent au moins une tâche de chaque étape du cycle.

    Même format que `analysis.compare_shares` (option, group, n, share, n_answered, margin),
    pour réutiliser `charts.barh_compare`. Le dénominateur = répondants à KnowAgentDelegate du
    `df` reçu (tous les répondants, ou les seuls délégants si on lui passe `delegators(df)`).
    Les options d'étape sans aucune tâche reconnue (jeu de test) donnent des parts nulles.
    """
    tables = []
    for label in groups:
        answers = column(df.loc[column(df, group) == label], DELEGATE_COLUMN).dropna()
        n_answered = len(answers)
        stages_per_person = answers.map(
            lambda a: {TASK_TO_STAGE[t] for t in _tasks(a) if t in TASK_TO_STAGE}
        )
        counts = {s: int(stages_per_person.map(lambda st, s=s: s in st).sum()) for s in STAGES}
        table = pd.DataFrame({"option": list(STAGES), "n": [counts[s] for s in STAGES]})
        table["share"] = table["n"] / n_answered if n_answered else 0.0
        tables.append(table.assign(group=label, n_answered=n_answered))
    out = pd.concat(tables, ignore_index=True)
    out["margin"] = margin_95(out["share"], out["n_answered"].where(out["n_answered"] > 0))
    return out[["option", "group", "n", "share", "n_answered", "margin"]]


def translate_tasks(
    table: pd.DataFrame, labels: Mapping[str, str] = TASK_LABELS_FR
) -> pd.DataFrame:
    """Traduit les libellés des tâches pour l'affichage (l'analyse garde l'anglais)."""
    return table.assign(option=table["option"].map(lambda o: labels.get(o, o)))


def share_of(table: pd.DataFrame, option: str, group: str) -> float:
    """Part d'une option pour un groupe dans une sortie de `compare_shares` (0 si absente)."""
    rows = table.loc[(table["option"] == option) & (table["group"] == group), "share"]
    return float(rows.iloc[0]) if len(rows) else 0.0
