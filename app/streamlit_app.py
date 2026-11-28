"""Point d'entrée Streamlit : configuration, données, filtres communs, navigation.

Lancement (depuis la racine du projet) : uv run streamlit run app/streamlit_app.py
"""

import streamlit as st

from components import require_data, sidebar_common_filters

# Premier appel Streamlit du script, sinon erreur (cours, partie V, activité 2).
st.set_page_config(page_title="Stack Overflow 2026 · Analyse", layout="wide")

# Filtres communs dessinés ici, une seule fois : leur valeur survit au changement de page.
sidebar_common_filters(require_data())

# Un axe = une page = un membre du groupe = une branche Git (axe/<n>-<slug>).
# Titres des axes : propositions, à valider en groupe (DECISIONS.md, section 0).
TITLES: dict[int, str] = {
    1: "1 · Adoption et compétences",
    2: "2 · Réticences et confiance",
    3: "3 · Outils et souveraineté",
    4: "4 · Impact sur le travail",
    5: "5 · Organisation et gouvernance",
}
dashboard = st.Page(
    "views/dashboard.py", title="Tableau de bord", icon=":material/dashboard:", default=True
)
axes = [
    st.Page(f"views/axe_{i}.py", title=TITLES[i], icon=":material/insights:", url_path=f"axe-{i}")
    for i in range(1, 6)
]

st.navigation({"Synthèse": [dashboard], "Approfondissements": axes}).run()
