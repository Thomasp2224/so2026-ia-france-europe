"""Axe 4 · Tâches déléguées à l'IA (Marwa, branche axe/4-delegation).

Question pour l'ESN : quelles étapes du travail cibler en priorité en équipant ses développeurs
d'assistants et d'agents d'IA ? Les Français délèguent-ils moins de tâches, ou sont-ils
seulement plus nombreux à ne rien déléguer ?

Règle du projet : tous les calculs sont dans `so_survey.delegation` (testés, sans Streamlit) ;
ce fichier ne fait que lire les filtres, appeler ces fonctions et afficher.
Choix justifiés dans DECISIONS.md, section « Axe 4 ».
"""

import pandas as pd
import streamlit as st

from charts import barh_compare
from components import (
    common_selection,
    enough_in_groups,
    is_default_selection,
    require_data,
    selection_label,
    show_compare_chart,
    show_figure,
    widget_key,
)
from so_survey.analysis import compare_gaps, compare_shares
from so_survey.config import MAIN_YEAR, MIN_RESPONDENTS, SAMPLE_DISCLAIMER
from so_survey.delegation import (
    DELEGATE_COLUMN,
    DELEGATES_COLUMN,
    EXP_GROUP_COLUMN,
    EXP_GROUPS,
    N_TASKS_COLUMN,
    NONE_ANSWER,
    ROLE_GROUP_COLUMN,
    ROLE_GROUPS,
    add_delegation_columns,
    delegators,
    median_tasks,
    none_share,
    stage_shares,
    translate_tasks,
)
from so_survey.population import Population, describe_groups, filter_population, groups_label
from so_survey.regions import EUROPE, FRANCE, REGION_COLUMN, REGIONS

AXIS_ID = 4
AXIS_TITLE = "Tâches déléguées à l'IA"
# Message vérifié sur la population complète (notebooks/04_axe4_delegation.ipynb) :
# aucune tâche déléguée, France 23,2 % ± 3,7 (n = 525) contre Europe 16,9 % ± 1,0 (n = 5 882) ;
# parmi les délégants, 5 tâches en médiane dans les deux groupes (n = 403 et 4 887).
MESSAGE = (
    "Un développeur français sur quatre ne délègue rien à l'IA ; "
    "ceux qui délèguent confient presque les mêmes tâches que leurs voisins"
)
ALL = "Tous les répondants"
DELEGATORS = "Seulement ceux qui délèguent"
POPULATIONS: tuple[str, str] = (ALL, DELEGATORS)
EXPLORE_QUESTIONS: dict[str, str] = {
    "KnowAgentDelegate": "Tâches déléguées à l'IA (30 derniers jours)",
    "AIWorkCurrentlyUse": "Étapes déjà confiées à l'IA",
    "AIWorkExpectMore": "Étapes à confier davantage l'an prochain",
    "AIWorkDoNotPlanToUse": "Étapes qu'on ne compte pas confier à l'IA",
    "AIDaily": "Temps passé chaque jour avec l'IA",
    "AIComplex": "L'IA gère-t-elle les tâches complexes ?",
    "AIWorkNext": "Ce qu'on fait avant d'utiliser une réponse de l'IA",
}

# --- Données et filtres -----------------------------------------------------------------------
survey = require_data(MAIN_YEAR)
prepared = add_delegation_columns(common_selection(survey))

# Le titre dépend des filtres dessinés juste en dessous : sa place est réservée (st.empty).
title_slot = st.empty()
caption_slot = st.empty()

with st.expander("Filtres de l'axe 4", expanded=True, icon=":material/filter_alt:"):
    f1, f2 = st.columns(2)
    roles = f1.multiselect(
        "Rôle",
        options=list(ROLE_GROUPS),
        default=[],
        placeholder="Tous les rôles",
        key=widget_key(f"axe{AXIS_ID}_role"),
        help="Les développeurs délèguent-ils les mêmes tâches que les architectes et managers ?",
    )
    experience = f2.multiselect(
        "Expérience professionnelle",
        options=list(EXP_GROUPS),
        default=[],
        placeholder="Toutes les expériences",
        key=widget_key(f"axe{AXIS_ID}_exp"),
        help="Les juniors délèguent-ils plus que les seniors ?",
    )

selection = filter_population(prepared, {ROLE_GROUP_COLUMN: roles, EXP_GROUP_COLUMN: experience})
default_view = is_default_selection() and not (roles or experience)


def who_label() -> str:
    """« Qui » : filtres communs + filtres de l'axe, repris dans chaque légende."""
    parts = [selection_label()]
    if roles:
        parts.append("Rôle : " + ", ".join(roles))
    if experience:
        parts.append("Expérience : " + ", ".join(experience))
    return " · ".join(parts)


def show_population(pops: tuple[Population, ...], extra: str = "") -> None:
    """Légende obligatoire : qui, quelle année, combien de répondants (par groupe)."""
    st.caption(f"**Population** : {who_label()} · {groups_label(pops)}. {extra}{SAMPLE_DISCLAIMER}")


def population_for(choice: str) -> pd.DataFrame:
    """Tous les répondants à la question, ou seulement ceux qui ont délégué une tâche."""
    return delegators(selection) if choice == DELEGATORS else selection


# --- En-tête et indicateurs -------------------------------------------------------------------
title_slot.title(MESSAGE if default_view else f"Axe {AXIS_ID} · {AXIS_TITLE}")
caption_slot.caption(
    f"Axe {AXIS_ID} · {AXIS_TITLE} · enquête Stack Overflow {MAIN_YEAR} · France et reste de "
    f"l'Europe · {who_label()}. {SAMPLE_DISCLAIMER}"
)

nothing = none_share(selection, REGION_COLUMN, REGIONS).set_index("group")
medians = median_tasks(selection, REGION_COLUMN, REGIONS).set_index("group")
none_ok = (nothing["n"] >= MIN_RESPONDENTS).all()
median_ok = (medians["n"] >= MIN_RESPONDENTS).all()

m1, m2, m3, m4 = st.columns(4)
m1.metric(
    "Ne délèguent rien · France",
    f"{nothing.loc[FRANCE, 'share']:.0%}" if none_ok else "–",
    f"{(nothing.loc[FRANCE, 'share'] - nothing.loc[EUROPE, 'share']) * 100:+.1f} pts vs Europe"
    if none_ok
    else None,
    delta_color="off",
)
m2.metric("Ne délèguent rien · Europe", f"{nothing.loc[EUROPE, 'share']:.0%}" if none_ok else "–")
m3.metric(
    "Tâches par délégant (médiane) · France",
    f"{medians.loc[FRANCE, 'median']:.0f}" if median_ok else "–",
)
m4.metric(
    "Tâches par délégant (médiane) · Europe",
    f"{medians.loc[EUROPE, 'median']:.0f}" if median_ok else "–",
)

finding, stages, explore, data = st.tabs(
    ["Le constat", "Par étape du travail", "Explorer", "Données"]
)

# --- Onglet 1 : le constat --------------------------------------------------------------------
with finding:
    choice = st.radio(
        "Population",
        options=list(POPULATIONS),
        horizontal=True,
        key=widget_key(f"axe{AXIS_ID}_population"),
        help="Ceux qui délèguent : au moins une tâche cochée. L'écart vient-il des non-délégants ?",
    )
    base = population_for(choice)
    pops = describe_groups(base, MAIN_YEAR, REGION_COLUMN, REGIONS, DELEGATE_COLUMN)
    if enough_in_groups(pops):
        table = compare_shares(base, DELEGATE_COLUMN, REGION_COLUMN, REGIONS)
        if choice == DELEGATORS:
            table = table.loc[table["option"] != NONE_ANSWER]
        if default_view:
            title = (
                "La France est en retrait sur presque chaque tâche, et 23 % ne délèguent rien"
                if choice == ALL
                else "Parmi ceux qui délèguent, l'écart avec l'Europe presque disparaît"
            )
        else:
            title = f"Tâches déléguées à l'IA · {choice.lower()}"
        show_figure(
            barh_compare(
                translate_tasks(table),
                REGIONS,
                title=title,
                xlabel="Part des répondants (plusieurs tâches possibles, 30 derniers jours)",
            )
        )
        show_population(
            pops,
            f"{choice} à la question KnowAgentDelegate. Traits noirs : marge d'erreur à 95 %. ",
        )
    if default_view:
        st.info(
            "**Lecture pour l'ESN** : le retard français ne vient pas d'usages plus étroits. "
            "Un Français sur quatre ne délègue aucune tâche (23 % contre 17 %), mais ceux qui "
            "délèguent en confient autant que leurs voisins (5 tâches en médiane) et presque "
            "les mêmes. Le levier prioritaire est donc d'amener les non-utilisateurs à une "
            "première délégation sur les tâches les plus courantes (écrire du code, déboguer, "
            "écrire des tests), plutôt que d'ouvrir de nouveaux usages. Seules la revue de code "
            "et l'analyse de données restent un peu en retrait chez les délégants."
        )

# --- Onglet 2 : par étape du cycle de développement ------------------------------------------
with stages:
    stage_choice = st.radio(
        "Population",
        options=list(POPULATIONS),
        horizontal=True,
        key=widget_key(f"axe{AXIS_ID}_stage_population"),
    )
    stage_base = population_for(stage_choice)
    stage_pops = describe_groups(stage_base, MAIN_YEAR, REGION_COLUMN, REGIONS, DELEGATE_COLUMN)
    if enough_in_groups(stage_pops):
        stage_table = stage_shares(stage_base, REGION_COLUMN, REGIONS)
        show_figure(
            barh_compare(
                stage_table,
                REGIONS,
                title=(
                    "Écrire le code, déboguer, tester : les étapes les plus confiées à l'IA"
                    if default_view
                    else "Délégation par étape du travail de développement"
                ),
                xlabel="Part des répondants qui délèguent au moins une tâche de l'étape",
            )
        )
        show_population(
            stage_pops,
            f"{stage_choice}. Les 17 tâches de KnowAgentDelegate sont regroupées en 8 étapes "
            "(DECISIONS.md, axe 4). Traits noirs : marge d'erreur à 95 %. ",
        )

# --- Onglet 3 : explorer ----------------------------------------------------------------------
with explore:
    e1, e2, e3 = st.columns([3, 1, 1])
    question = e1.selectbox(
        "Question",
        options=list(EXPLORE_QUESTIONS),
        format_func=lambda q: EXPLORE_QUESTIONS[q],
        key=widget_key(f"axe{AXIS_ID}_question"),
    )
    top_n = e2.slider("Réponses affichées", 3, 19, 10, key=widget_key(f"axe{AXIS_ID}_topn"))
    only_clear = e3.toggle(
        "Écarts nets seulement",
        value=False,
        key=widget_key(f"axe{AXIS_ID}_clear"),
        help="Garde les réponses dont l'écart France − Europe dépasse sa marge d'erreur.",
    )
    explore_pops = describe_groups(selection, MAIN_YEAR, REGION_COLUMN, REGIONS, question)
    if enough_in_groups(explore_pops):
        explored = compare_shares(selection, question, REGION_COLUMN, REGIONS)
        gaps = compare_gaps(explored, REGIONS)
        if only_clear:
            explored = explored.loc[
                explored["option"].isin(set(gaps.loc[gaps["clear_gap"], "option"]))
            ]
        if explored.empty:
            st.info("Aucun écart net France / Europe sur cette question pour cette sélection.")
        else:
            show_compare_chart(translate_tasks(explored), top_n)
            show_population(explore_pops, f"Répondants à la question {question}. ")
            with st.expander("Écarts France − Europe, réponse par réponse"):
                st.dataframe(
                    translate_tasks(gaps).assign(
                        gap=(gaps["gap"] * 100).round(1),
                        gap_margin=(gaps["gap_margin"] * 100).round(1),
                    ),
                    hide_index=True,
                    column_config={
                        "gap": st.column_config.NumberColumn("Écart (pts)"),
                        "gap_margin": st.column_config.NumberColumn("Marge de l'écart (pts)"),
                        "clear_gap": st.column_config.CheckboxColumn("Écart net ?"),
                    },
                )

# --- Onglet 4 : données -----------------------------------------------------------------------
with data:
    st.markdown("**Part de répondants qui ne délèguent aucune tâche**")
    st.dataframe(nothing.reset_index(), hide_index=True)
    st.markdown("**Nombre médian de tâches par délégant**")
    st.dataframe(medians.reset_index(), hide_index=True)
    st.download_button(
        "Télécharger les répondants filtrés (colonnes de l'axe, CSV)",
        data=selection[
            [REGION_COLUMN, DELEGATES_COLUMN, N_TASKS_COLUMN, ROLE_GROUP_COLUMN, EXP_GROUP_COLUMN]
        ]
        .to_csv(index=False)
        .encode("utf-8"),
        file_name="axe4_delegation_selection.csv",
        mime="text/csv",
        key=widget_key(f"axe{AXIS_ID}_download"),
    )
