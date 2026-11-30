"""Axe 5 · Organisation et gouvernance de l'IA (Antoine, branche axe/5-gouvernance).

Question pour l'ESN : comment encadrer l'usage de l'IA par ses développeurs (outils approuvés,
consignes, critères de choix) ? Les développeurs français sont-ils mieux ou moins bien encadrés
que leurs voisins européens ?

Règle du projet : tous les calculs sont dans `so_survey.governance` (testés, sans Streamlit) ;
ce fichier ne fait que lire les filtres, appeler ces fonctions et afficher.
Choix justifiés dans DECISIONS.md, section « Axe 5 ».
"""

import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter

from charts import ACCENT, GREY, barh_compare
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
from so_survey.governance import (
    AITRY_LABELS_FR,
    APPROACH_COLUMN,
    CATALOGUE_COLUMN,
    FRAMED_COLUMN,
    INDUSTRY_COLUMN,
    LARGE,
    LEVEL_COLUMN,
    ROLE_BUCKET_COLUMN,
    ROLE_BUCKETS,
    SIZE_BUCKET_COLUMN,
    SIZE_BUCKETS,
    add_governance_columns,
    flag_share,
    flag_share_by_segment,
    gap_points,
    level_shares,
    translate_options,
)
from so_survey.population import Population, describe_groups, filter_population, groups_label
from so_survey.regions import EUROPE, FRANCE, REGION_COLUMN, REGIONS

AXIS_ID = 5
AXIS_TITLE = "Organisation et gouvernance de l'IA"
# Message de l'axe, vérifié sur la population complète (notebooks/05_gouvernance_ia.ipynb) :
# France 25,5 % ± 3,9 (n = 490) contre Europe 33,4 % ± 1,3 (n = 5 447), question AITry.
MESSAGE = (
    "Les organisations françaises encadrent l'IA aussi souvent que leurs voisines, "
    "mais s'appuient moins sur un catalogue d'outils approuvés"
)
EXPLORE_QUESTIONS: dict[str, str] = {
    "AITry": "Approche de l'organisation vis-à-vis des outils d'IA",
    "AIUse": "Place de l'IA dans l'organisation",
    "AIAdopt": "Critères qui comptent pour adopter un outil d'IA",
    "AIToken": "Mesures prises par l'organisation sur l'usage de l'IA",
    "AIRetain": "Qui doit contrôler la mémoire des outils d'IA",
    "KnowAgentTrust": "Contrôle sur les informations données à l'IA",
}
INDICATORS: dict[str, tuple[str, str]] = {
    # colonne dérivée : (libellé court, définition affichée sous la figure)
    FRAMED_COLUMN: (
        "Usage encadré",
        "part des répondants dont l'organisation fournit des outils approuvés et des consignes, "
        "attend ou mesure l'usage de l'IA (question AIUse, « Not sure » exclu)",
    ),
    CATALOGUE_COLUMN: (
        "Catalogue d'outils approuvés",
        "part des répondants dont l'organisation utilise « quelques outils ou modèles "
        "approuvés » (question AITry)",
    ),
}

# Titres-messages de l'onglet « taille », vérifiés sur la population complète (notebook 05) :
# usage encadré ≈ 60 % au-delà de 1 000 salariés contre ≈ 35 % sous 100, dans les deux groupes ;
# catalogue, 1 000 salariés et plus : France 30,9 % ± 7,9 (n = 136), Europe 45,2 % ± 2,4.
SEGMENT_MESSAGES: dict[str, str] = {
    FRAMED_COLUMN: "Usage encadré : la taille de l'entreprise compte plus que le pays",
    CATALOGUE_COLUMN: "Catalogue d'outils approuvés : l'écart se creuse au-delà de 1 000 salariés",
}

# --- Données et filtres -----------------------------------------------------------------------
survey = require_data(MAIN_YEAR)
prepared = add_governance_columns(common_selection(survey))

# Le titre dépend des filtres, dessinés juste en dessous : on réserve sa place (st.empty) et on
# le remplit une fois les filtres lus, pour que le lecteur voie le titre en premier.
title_slot = st.empty()
caption_slot = st.empty()

with st.expander("Filtres de l'axe 5", expanded=True, icon=":material/filter_alt:"):
    f1, f2, f3 = st.columns(3)
    sizes = f1.multiselect(
        "Taille de l'entreprise",
        options=list(SIZE_BUCKETS),
        default=[],
        placeholder="Toutes les tailles",
        key=widget_key(f"axe{AXIS_ID}_size"),
        help="Une ESN de 3 000 personnes se compare à la tranche « 1 000 salariés et plus ».",
    )
    roles = f2.multiselect(
        "Rôle",
        options=list(ROLE_BUCKETS),
        default=[],
        placeholder="Tous les rôles",
        key=widget_key(f"axe{AXIS_ID}_role"),
        help="Les managers voient-ils le même cadre que les contributeurs ?",
    )
    industry_options = (
        sorted(prepared[INDUSTRY_COLUMN].dropna().unique().tolist())
        if INDUSTRY_COLUMN in prepared.columns
        else []
    )
    industries = f3.multiselect(
        "Secteur (Industry)",
        options=industry_options,
        default=[],
        placeholder="Tous les secteurs",
        key=widget_key(f"axe{AXIS_ID}_industry"),
        help="Ex. « IT services, consulting… » pour les ESN.",
    )

axis_filters = {SIZE_BUCKET_COLUMN: sizes, ROLE_BUCKET_COLUMN: roles}
if industry_options:
    axis_filters[INDUSTRY_COLUMN] = industries
selection = filter_population(prepared, axis_filters)
default_view = is_default_selection() and not (sizes or roles or industries)


def who_label() -> str:
    """« Qui » : filtres communs + filtres de l'axe, réutilisé dans chaque légende."""
    parts = [selection_label()]
    if sizes:
        parts.append("Taille : " + ", ".join(sizes))
    if roles:
        parts.append("Rôle : " + ", ".join(roles))
    if industries:
        parts.append("Secteur : " + ", ".join(industries))
    return " · ".join(parts)


def show_population(pops: tuple[Population, ...], extra: str = "") -> None:
    """Légende obligatoire : qui, quelle année, combien de répondants (par groupe)."""
    st.caption(
        f"**Population** : {who_label()} · répondants à la question, {groups_label(pops)}. "
        f"{extra}{SAMPLE_DISCLAIMER}"
    )


# --- Figure propre à l'axe : un indicateur par taille d'entreprise ---------------------------
def barh_by_segment(table: pd.DataFrame, title: str, highlight: str | None = None) -> Figure:
    """Paires de barres France / Europe par segment, marge à 95 % en trait noir.

    Les segments sous l'effectif minimal ne sont pas dessinés : la mention « n < 100 »
    remplace la barre (cours, partie V : « en dessous d'un minimum, dites-le »).
    """
    segments = list(dict.fromkeys(table["segment"]))[::-1]  # barh dessine de bas en haut
    y = np.arange(len(segments))
    fig, ax = plt.subplots(figsize=(10, max(2.8, 0.75 * len(segments) + 1.2)), layout="constrained")
    for offset, group, color in ((0.19, REGIONS[0], ACCENT), (-0.19, REGIONS[1], GREY)):
        rows = table.loc[table["group"] == group].set_index("segment").reindex(segments)
        ok = rows["n"] >= MIN_RESPONDENTS
        ax.barh(
            y[ok.to_numpy()] + offset,
            rows.loc[ok, "share"],
            height=0.38,
            color=color,
            xerr=rows.loc[ok, "margin"],
            error_kw={"elinewidth": 1, "capsize": 2, "ecolor": "#333333"},
            label=group,
        )
        for yi, share, margin, n, enough in zip(
            y, rows["share"], rows["margin"], rows["n"], ok, strict=True
        ):
            text = f"{share:.0%}" if enough else f"n = {int(n)} < {MIN_RESPONDENTS}"
            ax.text(
                (share + margin if enough else 0) + 0.012,
                yi + offset,
                text,
                va="center",
                fontsize=9,
                color="#333333" if enough else "#888888",
            )
    labels = [textwrap.fill(s, 22) for s in segments]
    ax.set_yticks(y, labels)
    if highlight in segments:
        ax.get_yticklabels()[segments.index(highlight)].set_fontweight("bold")
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.6, len(segments) - 0.4)  # marge pour les libellés des barres extrêmes
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="lower right", frameon=False)
    return fig


# --- En-tête et indicateurs -------------------------------------------------------------------
title_slot.title(MESSAGE if default_view else f"Axe {AXIS_ID} · {AXIS_TITLE}")
caption_slot.caption(
    f"Axe {AXIS_ID} · {AXIS_TITLE} · enquête Stack Overflow {MAIN_YEAR} · France et reste de "
    f"l'Europe · {who_label()}. {SAMPLE_DISCLAIMER}"
)

catalogue = flag_share(selection, CATALOGUE_COLUMN, REGION_COLUMN, REGIONS)
framed = flag_share(selection, FRAMED_COLUMN, REGION_COLUMN, REGIONS)


def metric_value(table: pd.DataFrame, group: str) -> str:
    """Part affichée seulement si le groupe atteint l'effectif minimal, sinon « – »."""
    row = table.set_index("group").loc[group]
    return f"{row['share']:.0%}" if row["n"] >= MIN_RESPONDENTS else "–"


def metric_delta(table: pd.DataFrame) -> str | None:
    if (table["n"] >= MIN_RESPONDENTS).all():
        return f"{gap_points(table, FRANCE, EUROPE):+.1f} pts vs Europe"
    return None


m1, m2, m3, m4 = st.columns(4)
m1.metric(
    "Catalogue d'outils approuvés · France",
    metric_value(catalogue, FRANCE),
    metric_delta(catalogue),
    delta_color="off",
)
m2.metric("Catalogue d'outils approuvés · Europe", metric_value(catalogue, EUROPE))
m3.metric(
    "Usage encadré · France",
    metric_value(framed, FRANCE),
    metric_delta(framed),
    delta_color="off",
)
m4.metric("Usage encadré · Europe", metric_value(framed, EUROPE))

finding, by_size, explore, data = st.tabs(
    ["Le constat", "Selon la taille de l'entreprise", "Explorer", "Données"]
)

# --- Onglet 1 : le constat --------------------------------------------------------------------
with finding:
    key_pops = describe_groups(selection, MAIN_YEAR, REGION_COLUMN, REGIONS, APPROACH_COLUMN)
    if enough_in_groups(key_pops):
        key_table = translate_options(
            compare_shares(selection, APPROACH_COLUMN, REGION_COLUMN, REGIONS), AITRY_LABELS_FR
        )
        title = (
            "La France utilise moins souvent « quelques outils approuvés »"
            if default_view
            else "Approche de l'organisation vis-à-vis des outils d'IA"
        )
        show_figure(
            barh_compare(
                key_table,
                REGIONS,
                title=title,
                xlabel="Part des répondants ayant répondu à la question (une seule réponse)",
            )
        )
        show_population(key_pops, "Question AITry. Traits noirs : marge d'erreur à 95 %. ")

    st.subheader("Niveau d'encadrement de l'usage")
    levels = level_shares(selection, REGION_COLUMN, REGIONS)
    level_pops = tuple(
        Population(MAIN_YEAR, g, int(levels.loc[levels["group"] == g, "n_answered"].max()))
        for g in REGIONS
    )
    if all(p.n == 0 for p in level_pops):
        st.info("La question AIUse n'a pas de réponse exploitable dans cette sélection.")
    elif enough_in_groups(level_pops):
        show_figure(
            barh_compare(
                levels,
                REGIONS,
                title=(
                    "Le niveau d'encadrement est proche en France et en Europe"
                    if default_view
                    else "Niveau d'encadrement de l'usage de l'IA"
                ),
                xlabel="Part des répondants (réponses à AIUse regroupées en 4 niveaux)",
                order=list(levels["option"].drop_duplicates())[::-1],
            )
        )
        show_population(
            level_pops,
            "Question AIUse regroupée (DECISIONS.md, axe 5), « Not sure » exclu. "
            "Traits noirs : marge d'erreur à 95 %. ",
        )

    if default_view:
        st.info(
            "**Lecture pour l'ESN** : le niveau d'encadrement est proche en France et en "
            "Europe (environ un tiers laissent l'IA au choix de chacun) et dépend surtout de la "
            "taille de l'entreprise. La France se distingue sur la forme du cadre : moins de "
            "catalogues de quelques outils approuvés, surtout dans les grandes entreprises "
            "(31 % contre 45 % au-delà de 1 000 salariés, onglet suivant), et la conformité "
            "légale pèse moins dans le choix d'un outil (17 % contre 24 %, question AIAdopt "
            "dans l'onglet Explorer). Pour l'ESN, la charte d'usage peut donc reposer sur un "
            "petit catalogue d'outils validés (sécurité, conformité), ce qui limite le "
            "*Shadow AI* sans imposer un outil unique."
        )

# --- Onglet 2 : selon la taille de l'entreprise -----------------------------------------------
with by_size:
    indicator = st.radio(
        "Indicateur",
        options=list(INDICATORS),
        format_func=lambda c: INDICATORS[c][0],
        horizontal=True,
        key=widget_key(f"axe{AXIS_ID}_indicator"),
    )
    segments = [s for s in SIZE_BUCKETS if not sizes or s in sizes]
    seg_table = flag_share_by_segment(
        selection, indicator, SIZE_BUCKET_COLUMN, tuple(segments), REGION_COLUMN, REGIONS
    )
    if seg_table["n"].sum() == 0:
        st.info("La taille de l'entreprise (OrgSize) n'est pas renseignée dans cette sélection.")
    else:
        label, definition = INDICATORS[indicator]
        show_figure(
            barh_by_segment(
                seg_table,
                title=SEGMENT_MESSAGES[indicator]
                if default_view
                else (f"{label} selon la taille de l'entreprise"),
                highlight=LARGE,
            )
        )
        seg_pops = tuple(
            Population(MAIN_YEAR, g, int(seg_table.loc[seg_table["group"] == g, "n"].sum()))
            for g in REGIONS
        )
        show_population(
            seg_pops,
            f"Indicateur : {definition}. Taille déclarée (OrgSize), « I don't know » exclu. "
            f"Segments sous {MIN_RESPONDENTS} répondants non dessinés. "
            "Traits noirs : marge d'erreur à 95 %. ",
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
    top_n = e2.slider("Réponses affichées", 3, 18, 10, key=widget_key(f"axe{AXIS_ID}_topn"))
    only_clear = e3.toggle(
        "Écarts nets seulement",
        value=False,
        key=widget_key(f"axe{AXIS_ID}_clear"),
        help="Garde les réponses dont l'écart France − Europe dépasse sa marge d'erreur.",
    )
    pops = describe_groups(selection, MAIN_YEAR, REGION_COLUMN, REGIONS, question)
    if enough_in_groups(pops):
        explored = compare_shares(selection, question, REGION_COLUMN, REGIONS)
        gaps = compare_gaps(explored, REGIONS)
        if only_clear:
            keep = set(gaps.loc[gaps["clear_gap"], "option"])
            explored = explored.loc[explored["option"].isin(keep)]
        if explored.empty:
            st.info("Aucun écart net France / Europe sur cette question pour cette sélection.")
        else:
            show_compare_chart(explored, top_n)
            show_population(pops, f"Question {question}. ")
            with st.expander("Écarts France − Europe, réponse par réponse"):
                st.dataframe(
                    gaps.assign(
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
    st.markdown("**Indicateurs par groupe** (n = répondants avec une réponse exploitable)")
    indicators = pd.concat(
        [
            catalogue.assign(indicateur="Catalogue d'outils approuvés"),
            framed.assign(indicateur="Usage encadré"),
        ],
        ignore_index=True,
    )
    st.dataframe(indicators, hide_index=True)
    st.markdown("**Niveaux d'encadrement (AIUse regroupée)**")
    st.dataframe(levels, hide_index=True)
    st.markdown(
        "**Les deux indicateurs par taille d'entreprise** (table de l'onglet « Selon la "
        "taille » ; segments sous l'effectif minimal inclus, mais non dessinés)"
    )
    by_size_table = pd.concat(
        [
            flag_share_by_segment(
                selection, flag, SIZE_BUCKET_COLUMN, SIZE_BUCKETS, REGION_COLUMN, REGIONS
            ).assign(indicateur=INDICATORS[flag][0])
            for flag in INDICATORS
        ],
        ignore_index=True,
    )
    st.dataframe(
        by_size_table.assign(fiable=by_size_table["n"] >= MIN_RESPONDENTS),
        hide_index=True,
        column_config={
            "segment": st.column_config.TextColumn("Taille de l'entreprise"),
            "fiable": st.column_config.CheckboxColumn(f"n ≥ {MIN_RESPONDENTS} ?"),
        },
    )
    st.download_button(
        "Télécharger les répondants filtrés (colonnes de l'axe, CSV)",
        data=selection[
            [REGION_COLUMN, LEVEL_COLUMN, FRAMED_COLUMN, CATALOGUE_COLUMN, SIZE_BUCKET_COLUMN]
        ]
        .to_csv(index=False)
        .encode("utf-8"),
        file_name="axe5_gouvernance_selection.csv",
        mime="text/csv",
        key=widget_key(f"axe{AXIS_ID}_download"),
    )
