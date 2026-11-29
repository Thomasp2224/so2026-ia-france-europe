"""Axe 2 : réticences et confiance face à l'IA."""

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
    show_groups_population,
    widget_key,
)
from so_survey.analysis import compare_gaps, compare_shares
from so_survey.config import MAIN_YEAR, SAMPLE_DISCLAIMER
from so_survey.population import describe_groups, filter_population
from so_survey.regions import EUROPE, FRANCE, REGION_COLUMN, REGIONS

AXIS_ID = 2
AXIS_TITLE = "Réticences et confiance"
KEY_QUESTION = "AIAvoid"
NO_AVOID_OPTION = "I do not avoid using AI at work or school"
ENVIRONMENT_OPTION = "Environmental concerns"
EXPLORE_QUESTIONS: dict[str, str] = {
    "AIAvoid": "Raisons d'éviter l'IA",
    "AITrust": "Confiance dans les réponses",
    "AISentiment": "Attitude envers l'IA",
    "AIComplex": "IA et tâches complexes",
    "AIWorkNext": "Vérifications avant usage",
    "KnowledgeSourceAI": "Importance des sources citées",
}
TOP_N = 12
ALL_ORG_SIZES = "Toutes les tailles"


def _share_for(table: pd.DataFrame, option: str, group: str) -> float | None:
    """Part d'une option pour un groupe, ou None si l'option n'a pas été observée."""
    match = table.loc[(table["option"] == option) & (table["group"] == group), "share"]
    return float(match.iloc[0]) if not match.empty else None


def _metric_value(share: float | None) -> str:
    return f"{share:.0%}" if share is not None else "–"


survey = require_data(MAIN_YEAR)
base_selection = common_selection(survey)

with st.sidebar:
    st.subheader("Filtre d'axe · Taille de l'organisation")
    if "OrgSize" in base_selection.columns:
        org_size_options = [
            ALL_ORG_SIZES,
            *sorted(base_selection["OrgSize"].dropna().unique().tolist()),
        ]
    else:
        org_size_options = [ALL_ORG_SIZES]
    selected_org_size = st.selectbox(
        "Taille de l'organisation",
        options=org_size_options,
        key=widget_key("axe2_org_size"),
        help="Permet de comparer les réticences selon la taille de l'organisation.",
    )

if selected_org_size != ALL_ORG_SIZES and "OrgSize" in base_selection.columns:
    selection = filter_population(base_selection, {"OrgSize": [selected_org_size]})
    axis_filter_active = True
else:
    selection = base_selection
    axis_filter_active = False

current_label = selection_label()
if axis_filter_active:
    current_label = f"{current_label} · Organisation : {selected_org_size}"

default_view = is_default_selection() and not axis_filter_active
st.title(
    "En France, l'évitement de l'IA tient aussi à l'impact environnemental"
    if default_view
    else f"Axe {AXIS_ID} · {AXIS_TITLE}"
)
st.caption(
    f"Enquête Stack Overflow {MAIN_YEAR} · répondants de France et du reste de l'Europe · "
    f"{current_label}. {SAMPLE_DISCLAIMER}"
)

key_pops = describe_groups(selection, MAIN_YEAR, REGION_COLUMN, REGIONS, KEY_QUESTION)
key_table = compare_shares(selection, KEY_QUESTION, REGION_COLUMN, REGIONS)

finding, explore, data = st.tabs(["Le constat", "Explorer", "Données"])

with finding:
    if enough_in_groups(key_pops):
        no_avoid_fr = _share_for(key_table, NO_AVOID_OPTION, FRANCE)
        no_avoid_eu = _share_for(key_table, NO_AVOID_OPTION, EUROPE)
        environment_fr = _share_for(key_table, ENVIRONMENT_OPTION, FRANCE)
        environment_eu = _share_for(key_table, ENVIRONMENT_OPTION, EUROPE)

        no_avoid_delta = (
            f"{(no_avoid_fr - no_avoid_eu) * 100:+.1f} pts vs Europe"
            if no_avoid_fr is not None and no_avoid_eu is not None
            else None
        )
        environment_delta = (
            f"{(environment_fr - environment_eu) * 100:+.1f} pts vs Europe"
            if environment_fr is not None and environment_eu is not None
            else None
        )

        metric_no_avoid, metric_environment = st.columns(2)
        metric_no_avoid.metric(
            "N'évitent pas l'IA · France",
            _metric_value(no_avoid_fr),
            delta=no_avoid_delta,
            help="Part des répondants à AIAvoid qui déclarent ne pas éviter l'IA.",
        )
        metric_environment.metric(
            "Motif environnemental · France",
            _metric_value(environment_fr),
            delta=environment_delta,
            delta_color="inverse",
            help="Part des répondants à AIAvoid qui citent l'impact environnemental.",
        )

        if environment_fr is not None and environment_eu is not None:
            if environment_fr > environment_eu:
                chart_title = (
                    "Les préoccupations environnementales sont plus citées en France"
                )
            elif environment_fr < environment_eu:
                chart_title = (
                    "Les préoccupations environnementales sont plus citées en Europe"
                )
            else:
                chart_title = "Préoccupations environnementales autour de l'IA"
        else:
            chart_title = "Raisons d'éviter l'IA"

        top_options = key_table.groupby("option")["share"].max().nlargest(TOP_N).index
        show_figure(
            barh_compare(
                key_table.loc[key_table["option"].isin(top_options)],
                REGIONS,
                title=chart_title,
                xlabel="Part des répondants ayant répondu à AIAvoid",
                emphasize={NO_AVOID_OPTION, ENVIRONMENT_OPTION},
            )
        )
        show_groups_population(key_pops)

        st.subheader("Piste pour l'ESN")
        st.write(
            "Rendre explicites les règles de sécurité et les choix d'hébergement, et expliquer "
            "l'empreinte environnementale des outils retenus. Le filtre par taille d'organisation "
            "permet d'adapter ce discours aux répondants des structures comparables."
        )

with explore:
    question = st.selectbox(
        "Question à explorer",
        options=list(EXPLORE_QUESTIONS),
        format_func=lambda q: f"{q} — {EXPLORE_QUESTIONS[q]}",
        key=widget_key(f"axe{AXIS_ID}_question"),
    )
    pops = describe_groups(selection, MAIN_YEAR, REGION_COLUMN, REGIONS, question)
    if enough_in_groups(pops):
        explored = compare_shares(selection, question, REGION_COLUMN, REGIONS)
        show_compare_chart(explored, TOP_N)
        show_groups_population(pops)
        st.subheader("Écarts mesurés (repère à 95 %)")
        st.dataframe(compare_gaps(explored, REGIONS), hide_index=True)

with data:
    st.subheader("Données de la question-clé · AIAvoid")
    st.caption(
        "Parts calculées parmi les répondants ayant répondu à AIAvoid. "
        "Les réponses à choix multiples ne sont pas censées totaliser 100 %."
    )
    st.dataframe(key_table, hide_index=True)
    st.caption(
        f"Population de la table : {current_label} · "
        f"{key_pops[0].who} : n = {key_pops[0].n} · "
        f"{key_pops[1].who} : n = {key_pops[1].n} · enquête {MAIN_YEAR}. "
        f"{SAMPLE_DISCLAIMER}"
    )
    st.download_button(
        label="Télécharger les données de l'Axe 2 (CSV)",
        data=key_table.to_csv(index=False).encode("utf-8"),
        file_name="axe_2_ai_avoid_france_europe.csv",
        mime="text/csv",
        key=widget_key("axe2_download_csv"),
    )
