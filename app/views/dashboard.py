"""Tableau de bord principal : il porte LE message pour le commanditaire (une ESN).

Thème IA, France comparée au reste de l'Europe. Le message ci-dessous est une PROPOSITION
issue de la première exploration (DECISIONS.md, section 1) : à valider par le groupe.
Structure du cours (partie V) : titre-message, légende, indicateurs, onglets.
"""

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
    show_groups_population,
    widget_key,
)
from so_survey.analysis import compare_shares
from so_survey.config import MAIN_YEAR, MIN_RESPONDENTS, SAMPLE_DISCLAIMER
from so_survey.population import describe_groups
from so_survey.regions import EUROPE, FRANCE, REGION_COLUMN, REGIONS

MESSAGE = (
    "Les développeurs français adoptent moins l'IA que leurs voisins européens : "
    "un sur quatre ne l'utilise pas au travail"
)
KEY_QUESTION = "AISelect"  # « Utilisez-vous des outils ou agents d'IA dans votre travail ? »
NON_USER = "I don’t use AI tools"  # apostrophe typographique, comme dans les données
EXPLORE_QUESTIONS: dict[str, str] = {
    "AISentiment": "Attitude envers l'IA au travail",
    "AITrust": "Confiance dans les réponses de l'IA",
    "AIAvoid": "Raisons d'éviter l'IA",
    "AIUse": "Place de l'IA dans l'organisation",
    "LearnAI": "Apprentissage de l'IA dans l'année",
}

survey = require_data(MAIN_YEAR)
selection = common_selection(survey)
key_table = compare_shares(selection, KEY_QUESTION, REGION_COLUMN, REGIONS)
key_pops = describe_groups(selection, MAIN_YEAR, REGION_COLUMN, REGIONS, KEY_QUESTION)

# Un titre n'affirme que ce que la sélection courante permet (fiche mémo, partie V).
st.title(MESSAGE if is_default_selection() else f"Usage de l'IA au travail · {selection_label()}")
st.caption(
    f"Enquête Stack Overflow {MAIN_YEAR} · répondants de France et du reste de l'Europe · "
    f"{selection_label()} · source : survey.stackoverflow.co/{MAIN_YEAR}. {SAMPLE_DISCLAIMER}"
)

# Les indicateurs obéissent au même effectif minimal que les figures : « – » en dessous.
kpis_reliable = all(pop.n >= MIN_RESPONDENTS for pop in key_pops)
non_users = key_table.loc[key_table["option"] == NON_USER].set_index("group")["share"]
fr_share, eu_share = non_users.get(FRANCE, 0.0), non_users.get(EUROPE, 0.0)
c1, c2, c3 = st.columns(3)
c1.metric("N'utilisent pas l'IA · France", f"{fr_share:.0%}" if kpis_reliable else "–")
c2.metric("N'utilisent pas l'IA · Europe", f"{eu_share:.0%}" if kpis_reliable else "–")
c3.metric(
    "Écart France − Europe",
    f"{(fr_share - eu_share) * 100:+.1f} points" if kpis_reliable else "–",
)

finding, explore, data = st.tabs(["Le constat", "Explorer", "Données"])

with finding:
    if enough_in_groups(key_pops):
        show_figure(
            barh_compare(
                key_table,
                REGIONS,
                title="Au travail, la France utilise moins assistants de code, chat et agents d’IA",
                xlabel="Part des répondants ayant répondu (plusieurs choix possibles)",
            )
        )
        show_groups_population(key_pops)
        if is_default_selection():  # constat mesuré sur toute la population
            st.info(
                "**Lecture pour l'ESN** : l'écart ne vient pas d'un manque de confiance dans les "
                "réponses de l'IA (pas d'écart net sur cette question), mais d'usages moins "
                "installés et de réticences plus fréquentes. Les axes détaillent les leviers : "
                "former (axe 1), répondre aux réticences (axe 2), choisir et encadrer les "
                "outils (axes 3 à 5)."
            )

with explore:
    question = st.selectbox(
        "Question",
        options=list(EXPLORE_QUESTIONS),
        format_func=lambda q: EXPLORE_QUESTIONS[q],
        key=widget_key("dashboard_question"),
    )
    pops = describe_groups(selection, MAIN_YEAR, REGION_COLUMN, REGIONS, question)
    if enough_in_groups(pops):
        explored = compare_shares(selection, question, REGION_COLUMN, REGIONS)
        show_compare_chart(explored)
        show_groups_population(pops)

with data:
    st.dataframe(key_table, hide_index=True)
