"""Axe 2 : Réticences et confiance — responsable : <prénom NOM> (branche axe/2-<slug>).

Gabarit de départ (thème IA, France face au reste de l'Europe). La question-clé et les questions
à explorer sont des PROPOSITIONS : le responsable les remplace par son affirmation, écrit le
titre-message et ajoute ses filtres d'axe. Règles : calculs dans src/so_survey/, affichage ici ;
chaque choix justifié dans DECISIONS.md.
"""

import streamlit as st

from charts import barh_compare
from components import (
    common_selection,
    enough_in_groups,
    require_data,
    selection_label,
    show_compare_chart,
    show_figure,
    show_groups_population,
    widget_key,
)
from so_survey.analysis import compare_shares
from so_survey.config import MAIN_YEAR
from so_survey.population import describe_groups
from so_survey.regions import REGION_COLUMN, REGIONS

AXIS_ID = 2
AXIS_TITLE = "Réticences et confiance"
KEY_QUESTION = "AIAvoid"
EXPLORE_QUESTIONS: dict[str, str] = {
    "AIAvoid": "Raisons d'éviter l'IA",
    "AITrust": "Confiance dans les réponses",
    "AISentiment": "Attitude envers l'IA",
    "AIComplex": "IA et tâches complexes",
    "AIWorkNext": "Vérifications avant usage",
    "KnowledgeSourceAI": "Importance des sources citées",
}
TOP_N = 12

st.title(f"Axe {AXIS_ID} · {AXIS_TITLE}")
st.caption(
    f"Enquête Stack Overflow {MAIN_YEAR} · France et reste de l'Europe · {selection_label()}"
)

survey = require_data(MAIN_YEAR)
selection = common_selection(survey)
key_pops = describe_groups(selection, MAIN_YEAR, REGION_COLUMN, REGIONS, KEY_QUESTION)
key_table = compare_shares(selection, KEY_QUESTION, REGION_COLUMN, REGIONS)

finding, explore, data = st.tabs(["Le constat", "Explorer", "Données"])

with finding:
    if enough_in_groups(key_pops):
        top = key_table.groupby("option")["share"].max().nlargest(TOP_N).index
        show_figure(
            barh_compare(
                key_table.loc[key_table["option"].isin(top)],
                REGIONS,
                title=f"{EXPLORE_QUESTIONS[KEY_QUESTION]} : titre-message à écrire",
                xlabel="Part des répondants ayant répondu à la question",
            )
        )
        show_groups_population(key_pops)

with explore:
    question = st.selectbox(
        "Question",
        options=list(EXPLORE_QUESTIONS),
        format_func=lambda q: EXPLORE_QUESTIONS[q],
        key=widget_key(f"axe{AXIS_ID}_question"),
    )
    pops = describe_groups(selection, MAIN_YEAR, REGION_COLUMN, REGIONS, question)
    if enough_in_groups(pops):
        explored = compare_shares(selection, question, REGION_COLUMN, REGIONS)
        show_compare_chart(explored, TOP_N)
        show_groups_population(pops)

with data:
    st.dataframe(key_table, hide_index=True)
