"""Axe 1 : Adoption et montée en compétence — responsable : Matthieu LEGRAND (branche axe/1-adoption-formation).

Analyse comparative France vs reste de l'Europe sur l'apprentissage et l'appropriation des outils
d'IA chez les développeurs (Enquête Stack Overflow 2026).
Règles du cours : calculs dans src/so_survey/, affichage ici, choix documentés dans DECISIONS.md.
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
    show_groups_population,
    widget_key,
)
from so_survey.analysis import compare_gaps, compare_shares
from so_survey.config import MAIN_YEAR, MIN_RESPONDENTS, SAMPLE_DISCLAIMER
from so_survey.population import (
    EXPERIENCE_BRACKETS,
    add_experience_bracket,
    describe_groups,
    filter_population,
)
from so_survey.regions import EUROPE, FRANCE, REGION_COLUMN, REGIONS

AXIS_ID = 1
AXIS_TITLE = "Adoption et montée en compétence sur l'IA"
RESPONSIBLE = "Matthieu LEGRAND"
MESSAGE = (
    "32 % des développeurs français se forment à l'IA au travail et seuls, "
    "contre 41 % en Europe"
)
KEY_QUESTION = "LearnAI"
EXPLORE_QUESTIONS: dict[str, str] = {
    "LearnAIHow": "Modalités d'apprentissage de l'IA (outils, collègues, doc, vidéos…)",
    "AIDaily": "Part de la journée de travail passée avec l'IA",
    "AISelect": "Outils et assistants d'IA utilisés au travail",
    "AITrust": "Confiance dans les réponses produites par l'IA",
    "AISentiment": "Attitude générale envers les outils et agents d'IA",
}
TOP_N = 12

survey = require_data(MAIN_YEAR)
survey_with_exp = add_experience_bracket(survey)

# --- Filtre d'axe : Expérience professionnelle (WorkExp) -----------------------------------
with st.sidebar:
    st.subheader("Filtre d'axe · Expérience")
    exp_filter_options = ["Tous niveaux d'expérience", *EXPERIENCE_BRACKETS]
    selected_exp_label = st.selectbox(
        "Niveau d'expérience professionnelle",
        options=exp_filter_options,
        index=0,
        key=widget_key("axe1_experience"),
        help="Filtrer selon l'ancienneté professionnelle (WorkExp).",
    )

# Application des filtres : communs + filtre d'axe
base_selection = common_selection(survey_with_exp)
if selected_exp_label != "Tous niveaux d'expérience" and "ExperienceBracket" in base_selection.columns:
    selection = filter_population(base_selection, {"ExperienceBracket": [selected_exp_label]})
    axis_filter_active = True
else:
    selection = base_selection
    axis_filter_active = False

# Libellé complet de la sélection
current_label = selection_label()
if axis_filter_active:
    current_label = f"{current_label} · Expérience : {selected_exp_label}"

# Titre-message conditionnel : n'affirme le message que sur la vue par défaut
default_view = is_default_selection() and not axis_filter_active
st.title(MESSAGE if default_view else f"Axe {AXIS_ID} · {AXIS_TITLE}")
st.caption(
    f"Enquête Stack Overflow {MAIN_YEAR} · répondants de France et du reste de l'Europe · "
    f"{current_label} · source : survey.stackoverflow.co/{MAIN_YEAR}. {SAMPLE_DISCLAIMER}"
)

# Calculs de la question-clé
key_pops = describe_groups(selection, MAIN_YEAR, REGION_COLUMN, REGIONS, KEY_QUESTION)
key_table = compare_shares(selection, KEY_QUESTION, REGION_COLUMN, REGIONS)
kpis_reliable = all(pop.n >= MIN_RESPONDENTS for pop in key_pops)

# --- Ligne d'indicateurs (KPIs) -----------------------------------------------------------
learn_pivot = key_table.pivot(index="option", columns="group", values="share")
both_fr = float(learn_pivot.loc["Yes, both on my own and at work", FRANCE]) if "Yes, both on my own and at work" in learn_pivot.index else 0.0
both_eu = float(learn_pivot.loc["Yes, both on my own and at work", EUROPE]) if "Yes, both on my own and at work" in learn_pivot.index else 0.0
no_fr = float(learn_pivot.loc["No", FRANCE]) if "No" in learn_pivot.index else 0.0
no_eu = float(learn_pivot.loc["No", EUROPE]) if "No" in learn_pivot.index else 0.0

c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "Formés travail + perso (FR)",
    f"{both_fr:.0%}" if kpis_reliable else "–",
    delta=f"{(both_fr - both_eu) * 100:+.1f} pts vs Europe" if kpis_reliable else None,
    delta_color="normal",
    help="Part des répondants déclarant s'être formés à la fois de leur côté et au travail (LearnAI).",
)
c2.metric(
    "Aucune formation IA (FR)",
    f"{no_fr:.0%}" if kpis_reliable else "–",
    delta=f"{(no_fr - no_eu) * 100:+.1f} pts vs Europe" if kpis_reliable else None,
    delta_color="inverse",
    help="Part des répondants n'ayant suivi aucun apprentissage de l'IA dans l'année (LearnAI).",
)

# KPIs complémentaires sur LearnAIHow si possible
if "LearnAIHow" in selection.columns:
    how_table = compare_shares(selection, "LearnAIHow", REGION_COLUMN, REGIONS)
    how_pivot = how_table.pivot(index="option", columns="group", values="share")
    codegen_fr = float(how_pivot.loc["AI CodeGen tools or AI-enabled apps", FRANCE]) if "AI CodeGen tools or AI-enabled apps" in how_pivot.index else 0.0
    codegen_eu = float(how_pivot.loc["AI CodeGen tools or AI-enabled apps", EUROPE]) if "AI CodeGen tools or AI-enabled apps" in how_pivot.index else 0.0
    colleagues_fr = float(how_pivot.loc["Colleague or on-the-job training", FRANCE]) if "Colleague or on-the-job training" in how_pivot.index else 0.0
    colleagues_eu = float(how_pivot.loc["Colleague or on-the-job training", EUROPE]) if "Colleague or on-the-job training" in how_pivot.index else 0.0
else:
    codegen_fr = codegen_eu = colleagues_fr = colleagues_eu = 0.0

c3.metric(
    "Pratique sur outils CodeGen (FR)",
    f"{codegen_fr:.0%}" if kpis_reliable and codegen_fr > 0 else "–",
    delta=f"{(codegen_fr - codegen_eu) * 100:+.1f} pts vs Europe" if kpis_reliable and codegen_fr > 0 else None,
    delta_color="normal",
    help="Part des apprenants qui montent en compétence directement sur les assistants de code (LearnAIHow).",
)
c4.metric(
    "Apprentissage entre pairs (FR)",
    f"{colleagues_fr:.0%}" if kpis_reliable and colleagues_fr > 0 else "–",
    delta=f"{(colleagues_fr - colleagues_eu) * 100:+.1f} pts vs Europe" if kpis_reliable and colleagues_fr > 0 else None,
    delta_color="normal",
    help="Part des apprenants formés par leurs collègues ou sur le tas (LearnAIHow).",
)

# --- Onglets principaux -------------------------------------------------------------------
finding, explore, data = st.tabs(["Le constat", "Explorer", "Données"])

with finding:
    if enough_in_groups(key_pops):
        show_figure(
            barh_compare(
                key_table,
                REGIONS,
                title="Montée en compétence sur l'IA : retard français sur le double apprentissage",
                xlabel="Part des répondants ayant répondu à la question",
            )
        )
        show_groups_population(key_pops)

        st.subheader("Analyse stratégique pour le commanditaire (ESN)")
        col_left, col_right = st.columns(2)
        with col_left:
            st.markdown(
                """
                **1. Un décrochage marqué sur le double apprentissage**
                * Seuls **32 %** des développeurs français cumulent formation personnelle et formation
                  au travail, contre **41 %** en Europe (**-9,1 points**, écart statistiquement net).
                * Près de **30 %** des répondants français n'ont suivi **aucune formation à l'IA** cette année
                  (contre 24 % en Europe). Chez les salariés en entreprise, ce chiffre atteint **26,5 %**.
                """
            )
        with col_right:
            st.markdown(
                """
                **2. Un déficit d'apprentissage par la pratique outillée**
                * Les développeurs français apprennent nettement moins en manipulant directement
                  des assistants de code IA (**43 %** vs **51 %** en Europe, **-7,6 points**).
                * En contrepartie, ils privilégient l'apprentissage informel entre collègues (**43 %** vs **38 %**).
                * **Recommandation ESN** : Équiper les équipes d'outils agréés et allouer des heures
                  dédiées au travail pour stimuler la pratique et formaliser l'entraide entre pairs.
                """
            )

with explore:
    st.write("Explorez les canaux d'apprentissage, le temps passé et la confiance envers l'IA.")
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

        # Tableau des écarts statistiquement nets
        st.subheader("Écarts mesurés et significativité (seuil 95 %)")
        gaps_df = compare_gaps(explored, REGIONS)
        gaps_display = gaps_df.copy()
        gaps_display["share_France"] = gaps_display["share_France"].apply(lambda v: f"{v:.1%}")
        gaps_display["share_Europe hors France"] = gaps_display["share_Europe hors France"].apply(lambda v: f"{v:.1%}")
        gaps_display["gap"] = gaps_display["gap"].apply(lambda v: f"{v * 100:+.1f} pts")
        gaps_display["gap_margin"] = gaps_display["gap_margin"].apply(lambda v: f"±{v * 100:.1f} pts")
        gaps_display["clear_gap"] = gaps_display["clear_gap"].apply(
            lambda v: "✅ Écart net (> marge)" if v else "🟡 Dans la marge d'erreur"
        )
        gaps_display = gaps_display.rename(
            columns={
                "option": "Modalité / Réponse",
                "share_France": "Part France",
                "share_Europe hors France": "Part Europe",
                "gap": "Écart (FR − UE)",
                "gap_margin": "Marge de l'écart (95 %)",
                "clear_gap": "Robustesse statistique",
            }
        )
        st.dataframe(gaps_display, hide_index=True, use_container_width=True)

with data:
    st.subheader("Données brutes de la question-clé (LearnAI)")
    st.caption("Table issue de `so_survey.analysis.compare_shares` avec marges d'erreur à 95 %.")
    display_table = key_table.copy()
    display_table["share_pct"] = (display_table["share"] * 100).round(1).astype(str) + " %"
    display_table["margin_pct"] = "±" + (display_table["margin"] * 100).round(1).astype(str) + " pts"
    st.dataframe(
        display_table.rename(
            columns={
                "option": "Option",
                "group": "Groupe",
                "n": "Répondants (n)",
                "share_pct": "Part",
                "n_answered": "Total répondants au groupe",
                "margin_pct": "Marge d'erreur",
            }
        )[["Option", "Groupe", "Répondants (n)", "Total répondants au groupe", "Part", "Marge d'erreur"]],
        hide_index=True,
        use_container_width=True,
    )

    csv_data = key_table.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Télécharger les données de l'Axe 1 (CSV)",
        data=csv_data,
        file_name="axe_1_learn_ai_france_europe.csv",
        mime="text/csv",
        key=widget_key("axe1_download_csv"),
    )

    st.markdown(
        r"""
        ---
        **Note méthodologique** :
        * Les parts $p$ sont calculées exclusivement sur les répondants ayant répondu à la question concernée.
        * La demi-largeur de l'intervalle de confiance à 95 % est calculée selon la formule robuste $2 \sqrt{p(1-p)/n}$.
        * Un écart entre la France et l'Europe est qualifié de **net** lorsque $|p_{\text{FR}} - p_{\text{UE}}| > \sqrt{m_{\text{FR}}^2 + m_{\text{UE}}^2}$.
        * Règle de protection d'échantillon : un seuil de **100 répondants minimum** par groupe est appliqué.
        """
    )
