# Stack Overflow 2026 : application d'analyse

Projet final du module **Data Visualisation** (ECE Paris ING4, DataScientist.fr) : une
application Streamlit d'analyse de l'enquête Stack Overflow 2026 pour un commanditaire du marché
français. **Thème : l'IA, la France comparée au reste de l'Europe.**

Décisions : [DECISIONS.md](DECISIONS.md) · Architecture : [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
La structure suit l'application Olist de la partie V du cours (Streamlit, pandas, matplotlib,
projet uv).

> Les répondants sont des volontaires qui ont répondu à une enquête en ligne : les parts
> affichées décrivent ces répondants, pas l'ensemble des développeurs.

## Lancer l'application depuis un clone frais

Prérequis : [uv](https://docs.astral.sh/uv/getting-started/installation/) (il installe lui-même
Python 3.12 si besoin) et Git.

```bash
git clone <url-du-depot> && cd <dossier>
uv sync                                   # crée .venv à partir de uv.lock (versions figées)
uv run python get_data.py                 # ~120 Mo : CSV 2026 -> data/raw, Parquet -> data/processed
uv run streamlit run app/streamlit_app.py # http://localhost:8501
```

Comparaison avec 2025 (optionnelle) : `uv run python get_data.py --with-2025`.

Sans uv : `python -m venv .venv`, activer, puis `pip install -r requirements.txt -e .`.

## Déployer (Streamlit Community Cloud)

Fichier principal : `app/streamlit_app.py`, Python 3.12. Les données n'étant pas versionnées,
l'application les télécharge elle-même au premier lancement si `data/` est vide
(`so_survey.download.ensure_survey`, ~1 min), puis les garde pour la durée de vie du serveur.

## Vérifier

```bash
uv run pytest        # analyse, chaque page et le garde-fou d'effectif (sans les vraies données)
uv run ruff check .
```

## Organisation

```text
app/                  interface Streamlit (seul code qui importe streamlit)
  streamlit_app.py    point d'entrée et navigation
  components.py       cache, filtres communs, réinitialisation, garde-fous, légendes
  charts.py           figures-clés matplotlib (gris + couleur sur le message)
  views/              dashboard.py + axe_1.py … axe_5.py (un fichier par membre)
src/so_survey/        analyse pure, testée : chargement, population, parts, harmonisation
notebooks/            explorations : 00_exploration_ia.ipynb (criblage France / Europe),
                      puis <axe>_<prenom>_<sujet>.ipynb
docs/                 architecture, harmonisation 2025-2026
get_data.py           téléchargement et conversion des données
DECISIONS.md          choix de conception justifiés (format du cours)
data/                 jamais versionné, rempli par get_data.py
```

## Travailler en groupe

- Le socle commun (`src/`, `components.py`, `charts.py`, `dashboard.py`) se construit sur `main`.
- Chaque axe vit sur sa branche `axe/<n>-<slug>`, portée par son responsable, puis fusionnée
  par pull request. Un axe ne modifie que `app/views/axe_<n>.py`, ses fonctions dans `src/` et
  ses tests : pas de conflits.
- Messages de commit explicites (`feat(axe-2): salaire médian par expérience`) : l'historique
  est lu pendant la notation.

## Sources

- Données : [StackExchange/Survey](https://github.com/StackExchange/Survey/tree/main/packages/archive/2026)
  (`survey_results_public.csv`, `survey_results_schema.csv`).
- Restitution officielle : [survey.stackoverflow.co/2026](https://survey.stackoverflow.co/2026).
