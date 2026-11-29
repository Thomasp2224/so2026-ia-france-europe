"""Axe 3 : Outils et souveraineté — responsable : Thomas (branche axe/3-souverainete).

Question de l'ESN : faut-il déployer une offre souveraine, avec des modèles français ou
européens ? Le constat : Mistral AI touche bien plus de développeurs en France qu'en Europe,
avec une forte demande latente, mais presque toujours en complément d'un fournisseur américain.
Logique dans `src/so_survey/sovereignty.py` ; choix justifiés dans DECISIONS.md (axe 3).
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
from so_survey.analysis import compare_shares
from so_survey.config import MAIN_YEAR, MIN_RESPONDENTS, SAMPLE_DISCLAIMER
from so_survey.population import describe_groups, fmt_int
from so_survey.regions import EUROPE, FRANCE, REGION_COLUMN, REGIONS
from so_survey.sovereignty import (
    ORG_SIZE_COLUMN,
    ORG_SIZE_ORDER,
    SOVEREIGN_VENDOR,
    USED,
    add_org_size_group,
    origin_shares,
    vendor_funnel,
)

MESSAGE = (
    "Les développeurs français plébiscitent Mistral AI, "
    "mais en complément des modèles américains, pas à leur place"
)
ALL_SIZES = "Toutes tailles"
TOP_VENDORS = 8
EXPLORE: dict[str, str] = {
    "LLMHaveWorkedWith": "Fournisseurs de LLM utilisés au travail",
    "LLMWantToWorkWith": "Fournisseurs souhaités l'an prochain",
    "LLMAdmired": "Fournisseurs « admirés » (utilisés et souhaités à nouveau)",
    "LLMUsedInAgents": "Fournisseurs utilisés dans des agents",
    "AICodeAgentHaveWorkedWith": "Agents et assistants de code utilisés",
    "origin": "Origine des fournisseurs utilisés (au moins un)",
}


def pct(value: float) -> str:
    return f"{value:.0%}".replace("%", " %")


# --- Données et filtres -------------------------------------------------------------------
survey = require_data(MAIN_YEAR)
selection = add_org_size_group(common_selection(survey))

with st.sidebar:
    st.subheader("Filtre de l'axe 3")
    size = st.radio(
        "Taille de l'organisation",
        options=[ALL_SIZES, *ORG_SIZE_ORDER],
        index=0,
        key=widget_key("axe3_size"),
        help="« Est-ce pareil chez nos clients grands comptes ? » Tailles regroupées pour "
        "garder assez de répondants français dans chaque groupe.",
    )
if size != ALL_SIZES:
    selection = selection.loc[selection[ORG_SIZE_COLUMN] == size]
who = selection_label() if size == ALL_SIZES else f"{selection_label()} · {size}"
default_view = is_default_selection() and size == ALL_SIZES

vendors = compare_shares(selection, USED, REGION_COLUMN, REGIONS)
vendor_pops = describe_groups(selection, MAIN_YEAR, REGION_COLUMN, REGIONS, USED)
funnel = vendor_funnel(selection, REGION_COLUMN, REGIONS)
funnel_ok = funnel.groupby("option")["n_answered"].transform("min") >= MIN_RESPONDENTS

# --- En-tête : le message n'est affirmé que sur la vue par défaut ---------------------------
st.title(MESSAGE if default_view else f"Fournisseurs d'IA et souveraineté · {who}")
st.caption(
    f"Axe 3 · Enquête Stack Overflow {MAIN_YEAR} · répondants de France et du reste de l'Europe "
    f"ayant indiqué les fournisseurs de LLM utilisés au travail · {who}. {SAMPLE_DISCLAIMER}"
)

kpi = funnel.set_index(["option", "group"])
st.caption("Indicateurs pour la France ; écart en points avec l'Europe hors France.")
kpi_specs = [
    ("Utilisent Mistral AI", f"Utilisent {SOVEREIGN_VENDOR}"),
    ("Veulent l'adopter", f"Non-utilisateurs voulant adopter {SOVEREIGN_VENDOR}"),
    ("Aussi un fournisseur US", "Parmi eux : utilisent aussi un fournisseur américain"),
]
kpi_help = {
    "Veulent l'adopter": "Parmi les non-utilisateurs de Mistral AI ayant indiqué leurs souhaits.",
    "Aussi un fournisseur US": "Parmi les utilisateurs de Mistral AI.",
}
for col, (label, indicator) in zip(st.columns(3), kpi_specs, strict=True):
    fr, eu = kpi.loc[(indicator, FRANCE)], kpi.loc[(indicator, EUROPE)]
    if min(fr["n_answered"], eu["n_answered"]) < MIN_RESPONDENTS:
        col.metric(label, "–", help="Moins de 100 répondants : non affiché.")
        continue
    col.metric(
        label,
        pct(fr["share"]),
        delta=f"{(fr['share'] - eu['share']) * 100:+.0f} pts vs Europe",
        delta_color="off",  # un écart n'est ni bon ni mauvais en soi pour le lecteur
        help=f"Europe hors France : {pct(eu['share'])}. {kpi_help.get(label, '')}",
    )

finding, explore, data = st.tabs(["Le constat", "Explorer", "Données"])

# --- Le constat ---------------------------------------------------------------------------
with finding:
    if enough_in_groups(vendor_pops):
        top = vendors.groupby("option")["share"].max().nlargest(TOP_VENDORS).index
        show_figure(
            barh_compare(
                vendors.loc[vendors["option"].isin(top)],
                REGIONS,
                title=(
                    "Mistral AI, seul grand fournisseur nettement plus utilisé en France"
                    if default_view
                    else f"Fournisseurs de LLM utilisés au travail · {who}"
                ),
                xlabel="Part des répondants ayant indiqué leurs fournisseurs (plusieurs choix)",
                emphasize={SOVEREIGN_VENDOR},
            )
        )
        show_groups_population(vendor_pops)

    st.subheader(f"{SOVEREIGN_VENDOR} : portée, fidélité, demande latente, complémentarité")
    dropped = sorted(funnel.loc[~funnel_ok, "option"].unique())
    if dropped:
        st.warning(
            "Indicateurs masqués, moins de 100 répondants dans un des groupes : "
            + " ; ".join(dropped)
        )
    if funnel_ok.any():
        order = [o for o in funnel["option"].unique() if o not in dropped]
        show_figure(
            barh_compare(
                funnel.loc[funnel_ok],
                REGIONS,
                title=(
                    "Fidélité égale à l'Europe, demande latente bien plus forte"
                    if default_view
                    else f"{SOVEREIGN_VENDOR} · {who}"
                ),
                xlabel="Part (chaque indicateur a son propre dénominateur, voir Données)",
                order=order,
            )
        )
        st.caption(
            f"**Population** : {who}. Dénominateurs : répondants à la question des fournisseurs "
            f"(portée), utilisateurs de {SOVEREIGN_VENDOR} (fidélité, complémentarité), "
            f"non-utilisateurs ayant indiqué leurs souhaits (demande latente). Effectifs dans "
            f"l'onglet Données. Traits noirs : marge d'erreur à 95 %. {SAMPLE_DISCLAIMER}"
        )
    if default_view:
        also_us = kpi.loc[("Parmi eux : utilisent aussi un fournisseur américain", FRANCE), "share"]
        st.info(
            "**Lecture pour l'ESN** : une offre « 100 % souveraine » ne correspond pas aux usages "
            f"({pct(also_us)} des utilisateurs français de {SOVEREIGN_VENDOR} utilisent aussi un "
            "fournisseur américain). La demande porte sur une offre **multi-modèles incluant "
            f"{SOVEREIGN_VENDOR}** : un argument différenciant en France, beaucoup moins ailleurs "
            "en Europe."
        )

# --- Explorer -----------------------------------------------------------------------------
with explore:
    question = st.selectbox(
        "Question",
        options=list(EXPLORE),
        format_func=lambda q: EXPLORE[q],
        key=widget_key("axe3_question"),
    )
    source = "LLMHaveWorkedWith" if question == "origin" else question
    pops = describe_groups(selection, MAIN_YEAR, REGION_COLUMN, REGIONS, source)
    if enough_in_groups(pops):
        if question == "origin":
            explored = origin_shares(selection, REGION_COLUMN, REGIONS)
            st.caption(
                "Origine = pays du siège du fournisseur. L'enquête porte sur des fournisseurs, "
                "pas des modèles : impossible de distinguer modèles ouverts et API fermées."
            )
        else:
            explored = compare_shares(selection, question, REGION_COLUMN, REGIONS)
        show_compare_chart(explored, TOP_VENDORS + 4)
        show_groups_population(pops)

# --- Données ------------------------------------------------------------------------------
with data:
    st.write(
        f"**Indicateurs {SOVEREIGN_VENDOR}** (n = répondants concernés, n_answered = dénominateur)"
    )
    st.dataframe(
        funnel.assign(fiable=funnel_ok).style.format({"share": "{:.1%}", "margin": "±{:.1%}"}),
        hide_index=True,
    )
    st.write("**Fournisseurs de LLM utilisés au travail**")
    st.dataframe(
        pd.DataFrame(vendors).style.format({"share": "{:.1%}", "margin": "±{:.1%}"}),
        hide_index=True,
    )
    st.caption(
        f"Effectifs : {' · '.join(f'{p.who} {fmt_int(p.n)}' for p in vendor_pops)} répondants "
        "à la question des fournisseurs."
    )
