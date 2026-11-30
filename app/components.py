"""Briques d'interface partagées : cache, filtres communs, garde-fous et légendes.

Seul module (avec les vues) à importer Streamlit. Toute la logique de calcul vit dans
`so_survey` ; ici on ne fait qu'appeler, mettre en cache et afficher (cours, partie V,
activité 3 : « pas de Streamlit dans la logique, pas d'analyse dans l'interface »).
"""

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.figure import Figure

from charts import ACCENT, GREY
from so_survey.config import MAIN_YEAR, MIN_RESPONDENTS, SAMPLE_DISCLAIMER
from so_survey.download import ensure_survey
from so_survey.loading import is_available, load_survey
from so_survey.population import Population, filter_population, fmt_int, groups_label
from so_survey.regions import REGION_COLUMN, REGIONS, add_region, in_scope

# Clés de st.session_state (documentées dans docs/ARCHITECTURE.md).
STATE_VERSION = "filters_version"
EMPLOYMENT_COLUMN = "Employment"


# --- Données ------------------------------------------------------------------------------
@st.cache_data(show_spinner="Chargement de l'enquête…")
def get_survey(year: int) -> pd.DataFrame:
    """Répondants de France et d'Europe, chargés une seule fois pour tout le serveur.

    Seul le chargement est mis en cache (cours, partie V, activité 4) : filtrer ~9 000 lignes
    prend quelques millisecondes, et chaque combinaison de filtres serait une entrée en mémoire.
    """
    return in_scope(add_region(load_survey(year)))


@st.cache_resource(show_spinner="Premier lancement : téléchargement de l'enquête (~120 Mo)…")
def download_survey(year: int) -> None:
    """Télécharge les données une seule fois par serveur. Sur un hébergement (Streamlit
    Community Cloud), le dépôt est cloné sans `data/`, jamais versionné. Une exception n'est
    pas mise en cache : la réexécution suivante retente le téléchargement."""
    ensure_survey(year)


def require_data(year: int = MAIN_YEAR) -> pd.DataFrame:
    """Renvoie les données de `year`, téléchargées si absentes, ou arrête la page en
    expliquant pourquoi et comment les obtenir à la main."""
    if not is_available(year):
        try:
            download_survey(year)
        except (OSError, ValueError) as exc:  # réseau (URLError hérite d'OSError), fichier LFS
            st.error(f"Données {year} absentes et téléchargement impossible : {exc}")
            st.code("uv run python get_data.py", language="bash")
            st.stop()
    return get_survey(year)


# --- Filtres communs et réinitialisation ----------------------------------------------------
def widget_key(name: str) -> str:
    """Clé versionnée : changer la version redessine le widget avec sa valeur par défaut."""
    return f"{name}_{st.session_state.get(STATE_VERSION, 0)}"


def reset_filters() -> None:
    """Callback du bouton : s'exécute avant la réexécution suivante, qui dessine donc les
    widgets avec des clés neuves, donc avec leurs valeurs par défaut."""
    st.session_state[STATE_VERSION] = st.session_state.get(STATE_VERSION, 0) + 1


def sidebar_common_filters(survey: pd.DataFrame) -> None:
    """Filtres communs à toutes les pages, dessinés une fois dans le point d'entrée."""
    if STATE_VERSION not in st.session_state:  # initialisation sous condition, une seule fois
        st.session_state[STATE_VERSION] = 0
    with st.sidebar:
        st.subheader("À propos")
        st.write(
            "Pour la direction d'une ESN qui équipe ses développeurs d'outils d'IA : "
            "où en sont les développeurs français face à leurs voisins européens ?"
        )
        st.subheader("Population comparée")
        regions = survey[REGION_COLUMN]
        st.caption(
            " · ".join(f"{r} : {fmt_int(int(regions.eq(r).to_numpy().sum()))}" for r in REGIONS)
            + " répondants. Europe = UE + Royaume-Uni, Suisse, Norvège, Islande."
        )
        st.subheader("Filtres communs")
        if EMPLOYMENT_COLUMN in survey.columns:
            st.multiselect(
                "Statut professionnel",
                options=sorted(survey[EMPLOYMENT_COLUMN].dropna().unique().tolist()),
                default=[],
                placeholder="Tous les statuts",
                key=widget_key("employment"),
                help="« Et chez les salariés ? » Vide = tous les répondants.",
            )
        st.button("Réinitialiser les filtres", on_click=reset_filters)


def selected_employment() -> list[str]:
    return list(st.session_state.get(widget_key("employment"), []))


def is_default_selection() -> bool:
    """Vrai si le lecteur n'a touché à aucun filtre commun (vue du message)."""
    return not selected_employment()


def common_selection(survey: pd.DataFrame) -> pd.DataFrame:
    """La population choisie par les filtres communs."""
    if EMPLOYMENT_COLUMN not in survey.columns:
        return survey
    return filter_population(survey, {EMPLOYMENT_COLUMN: selected_employment()})


def selection_label() -> str:
    """Libellé « qui » de la sélection, réutilisé dans les légendes."""
    selected = selected_employment()
    if not selected:
        return "Tous statuts professionnels"
    return "Statut : " + ", ".join(selected)


# --- Rigueur : population et effectif minimal -----------------------------------------------
def show_population(pop: Population) -> None:
    """Légende obligatoire sous chaque figure : qui, quelle année, combien de répondants."""
    st.caption(f"**Population** : {pop.label()}. {SAMPLE_DISCLAIMER}")


def show_groups_population(pops: tuple[Population, ...]) -> None:
    """Légende d'une figure comparative : l'effectif de chaque groupe."""
    st.caption(
        f"**Population** : {selection_label()} · répondants à la question, "
        f"{groups_label(pops)}. Traits noirs : marge d'erreur à 95 %. {SAMPLE_DISCLAIMER}"
    )


def enough_respondents(pop: Population, minimum: int = MIN_RESPONDENTS) -> bool:
    """Garde-fou : sous le minimum, l'application le dit au lieu de dessiner."""
    if pop.n >= minimum:
        return True
    st.warning(
        f"Seulement {fmt_int(pop.n)} répondants ({pop.who}, {pop.year}) : trop peu pour "
        f"comparer des parts (minimum {minimum}, voir DECISIONS.md)."
    )
    return False


def enough_in_groups(pops: tuple[Population, ...], minimum: int = MIN_RESPONDENTS) -> bool:
    """Garde-fou d'une comparaison : chaque groupe doit atteindre le minimum."""
    return all([enough_respondents(pop, minimum) for pop in pops])  # list : tous les avertissements


def show_figure(fig: Figure) -> None:
    """Affiche une figure matplotlib puis la ferme (sinon elles s'accumulent en mémoire,
    puisque le script est réexécuté à chaque interaction)."""
    st.pyplot(fig)
    plt.close(fig)


def show_compare_chart(table: pd.DataFrame, top_n: int | None = None) -> None:
    """Graphique natif d'exploration (cours : rapide, interactif) pour une table de
    `analysis.compare_shares`, avec les couleurs de la figure-clé : France en couleur,
    Europe en gris. `top_n` garde les options les plus fréquentes dans l'un des groupes."""
    wide = table.pivot(index="option", columns="group", values="share")[list(REGIONS)] * 100
    if top_n is not None:
        wide = wide.loc[wide.max(axis=1).nlargest(top_n).index]
    wide = wide.sort_values(REGIONS[0], ascending=False)  # ordre gardé grâce à sort=False
    st.bar_chart(
        wide.reset_index(),
        x="option",
        y=list(REGIONS),
        color=[ACCENT, GREY],
        horizontal=True,
        stack=False,
        sort=False,
        x_label="",
        y_label="Part des répondants (%)",
    )
