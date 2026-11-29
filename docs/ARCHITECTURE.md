# Architecture technique

> Premier document lu par le jury. Objectif : pouvoir suivre les données **du fichier brut
> jusqu'à chaque figure**. À tenir à jour à chaque fusion d'axe. Les choix eux-mêmes sont
> justifiés dans [DECISIONS.md](../DECISIONS.md).

## 1. Principe : l'analyse est séparée de l'interface

Règle du cours (partie V, activité 3) : pas de Streamlit dans la logique, pas d'analyse dans
l'interface.

| Couche | Fichiers | Importe Streamlit ? | Rôle |
|---|---|---|---|
| Ingestion | `get_data.py`, `src/so_survey/loading.py` | non | télécharger, contrôler, convertir en Parquet, charger |
| Analyse | `src/so_survey/` : `regions.py`, `population.py`, `analysis.py`, `harmonisation.py`, `config.py`, `delegation.py` (axe 4), `governance.py` (axe 5) | non | définir France / Europe, filtrer, compter, comparer des parts avec leur marge, harmoniser 2025 → 2026 |
| Interface | `app/streamlit_app.py`, `app/components.py`, `app/charts.py`, `app/views/` | oui | cache, filtres, garde-fous, mise en page, figures |

Les fonctions de `src/so_survey/` sont pures (DataFrame → DataFrame), vérifiables dans un
terminal (`uv run python`) et testées dans `tests/`.

## 2. Circulation des données

```mermaid
flowchart LR
    A[GitHub StackExchange/Survey<br/>media.githubusercontent.com] -->|get_data.py| B[data/raw/2026/<br/>survey_results_public.csv]
    B -->|loading.csv_to_parquet<br/>contrôle ResponseId| C[data/processed/<br/>survey_2026.parquet]
    C -->|loading.load_survey<br/>regions.add_region + in_scope| D[components.get_survey<br/>st.cache_data<br/>France + Europe]
    D -->|components.common_selection<br/>filtre Statut professionnel| E[Sélection]
    E -->|analysis.compare_shares| F[Table option × groupe :<br/>n, share, margin]
    E -->|population.describe_groups| H[Populations : France n, Europe n]
    H -->|components.enough_in_groups| G{chaque groupe ≥ 100 ?}
    G -->|oui| I[charts.barh_compare → st.pyplot<br/>components.show_compare_chart]
    G -->|non| J[st.warning, pas de figure]
    F --> I
    H -->|components.show_groups_population| K[Légende sous la figure]
```

## 3. Fonctionnalités → fichiers et fonctions

| Fonctionnalité | Fichiers | Fonctions |
|---|---|---|
| Récupération des données | `get_data.py` | `fetch_year`, `download` |
| Chargement contrôlé | `src/so_survey/loading.py` | `read_raw_csv`, `csv_to_parquet`, `load_survey` |
| Population France / Europe | `src/so_survey/regions.py` | `EUROPE_COUNTRIES`, `add_region`, `in_scope` |
| Navigation et filtres communs | `app/streamlit_app.py`, `app/components.py` | `sidebar_common_filters`, `common_selection`, `selection_label` |
| Réinitialisation des filtres | `app/components.py` | `widget_key`, `reset_filters` |
| Légende de population | `src/so_survey/population.py`, `app/components.py` | `describe_groups`, `groups_label`, `show_groups_population` |
| Filtre d'expérience (Axe 1) | `src/so_survey/population.py` | `add_experience_bracket`, `EXPERIENCE_BRACKETS` |
| Effectif minimal | `src/so_survey/config.py`, `app/components.py` | `MIN_RESPONDENTS`, `enough_respondents`, `enough_in_groups` |
| Comparaison France / Europe | `src/so_survey/analysis.py` | `compare_shares`, `margin_95`, `compare_gaps` (criblage du notebook) |
| Figure-clé et exploration | `app/charts.py`, `app/components.py` | `barh_compare`, `show_figure`, `show_compare_chart` |
| Axe 2 · réticences et confiance | `app/views/axe_2.py`, `src/so_survey/analysis.py`, `src/so_survey/population.py` | `compare_shares`, `compare_gaps`, `describe_groups`, `filter_population` |
| Axe 3 : souveraineté | `src/so_survey/sovereignty.py`, `app/views/axe_3.py` | `vendor_funnel`, `origin_shares`, `add_org_size_group`, `selects` |
| Comparaison 2025 (option) | `src/so_survey/harmonisation.py` | `HarmonisationRule`, `harmonise` |
| Tableau de bord principal | `app/views/dashboard.py` | — |
| Axe 4 · délégation : non-délégants, tâches par délégant, étapes du travail | `src/so_survey/delegation.py`, `app/views/axe_4.py` | `add_delegation_columns`, `delegators`, `none_share`, `median_tasks`, `stage_shares`, `translate_tasks`, `role_group`, `exp_group` ; dans la page : `population_for`, `show_population`, `who_label` |
| Axes 1 et 2 | `app/views/axe_<n>.py` | — |
| Axe 5 · gouvernance : niveaux d'encadrement, catalogue d'outils, taille d'entreprise | `src/so_survey/governance.py`, `app/views/axe_5.py` | `add_governance_columns`, `flag_share`, `flag_share_by_segment`, `level_shares`, `translate_options`, `gap_points` ; dans la page : `barh_by_segment`, `show_population`, `who_label` |

## 4. Cache et données de session

| Emplacement | Élément | Durée de vie | Pourquoi |
|---|---|---|---|
| `@st.cache_data` | `components.get_survey(year)` | processus serveur, partagé | lire le Parquet et calculer la population France + Europe une seule fois |
| `st.session_state["filters_version"]` | compteur de réinitialisation | session du navigateur | nouvelles clés = widgets remis à leur valeur par défaut |
| `st.session_state["employment_<v>"]` | statuts professionnels sélectionnés | session du navigateur | filtre commun, dessiné dans le point d'entrée : conservé d'une page à l'autre |
| `st.session_state["axe1_experience_<v>"]` | tranche d'expérience professionnelle sélectionnée | session du navigateur | filtre d'axe spécifique à l'Axe 1 |
| `st.session_state["axe2_org_size_<v>"]` | taille d'organisation sélectionnée | session du navigateur | filtre de l'Axe 2, réinitialisé par le bouton commun |
| `st.session_state["dashboard_question_<v>"]` | question explorée du tableau de bord | session du navigateur | onglet Explorer |
| `st.session_state["axe3_size_<v>"]` | taille d'organisation (axe 3) | session du navigateur | filtre propre à l'axe 3 |
| `st.session_state["axe<n>_question_<v>"]` | question explorée d'un axe | session du navigateur | clés préfixées par axe : pas de collision entre pages |

| `st.session_state["axe4_role_<v>"]`, `["axe4_exp_<v>"]` | filtres de l'axe 4 (rôle, expérience) | session du navigateur | clés versionnées : remises à zéro par le bouton commun |
| `st.session_state["axe4_population_<v>"]`, `["axe4_stage_population_<v>"]`, `["axe4_topn_<v>"]`, `["axe4_clear_<v>"]` | population (tous / délégants), nombre de réponses, écarts nets | session du navigateur | onglets de l'axe 4 |
| `st.session_state["axe5_size_<v>"]`, `["axe5_role_<v>"]`, `["axe5_industry_<v>"]` | filtres de l'axe 5 (taille, rôle, secteur) | session du navigateur | clés versionnées : remises à zéro par le bouton commun |
| `st.session_state["axe5_indicator_<v>"]`, `["axe5_topn_<v>"]`, `["axe5_clear_<v>"]` | indicateur par taille, nombre de réponses, écarts nets | session du navigateur | onglets « Selon la taille » et « Explorer » de l'axe 5 |

> Ajouter ici toute nouvelle clé de session ou fonction mise en cache.

### Axe 2 : circulation des données

```mermaid
flowchart LR
    S[components.get_survey<br/>cache] --> C[common_selection<br/>Statut]
    C --> O[population.filter_population<br/>OrgSize facultatif]
    O --> A[analysis.compare_shares<br/>AIAvoid]
    O --> P[population.describe_groups<br/>AIAvoid]
    P --> G{chaque groupe ≥ 100 ?}
    G -->|oui| F[charts.barh_compare<br/>options d'évitement]
    P --> L[components.show_groups_population<br/>effectifs par groupe]
    O --> E[compare_shares + compare_gaps<br/>question sélectionnée]
```

Le calcul des parts est délégué à la logique partagée : le dénominateur est le nombre de
répondants ayant renseigné la question. La page affiche les effectifs par groupe, protège les
comparaisons sous le seuil minimal et permet de télécharger la table `AIAvoid` en CSV.

### Axe 5 : circulation des données

```mermaid
flowchart LR
    S[components.get_survey<br/>cache] --> C[common_selection<br/>Statut]
    C --> G[governance.add_governance_columns<br/>GovLevel, GovFramed, GovCatalogue,<br/>OrgSizeBucket, RoleBucket]
    G --> F[population.filter_population<br/>filtres de l'axe : taille, rôle, secteur]
    F --> K[flag_share → indicateurs st.metric]
    F --> T[compare_shares AITry → barh_compare]
    F --> L[level_shares → barh_compare]
    F --> Z[flag_share_by_segment → barh_by_segment]
    F --> E[compare_shares + compare_gaps → show_compare_chart]
```

Pas de nouveau cache : les colonnes dérivées se calculent en quelques millisecondes sur la
sélection, et les mettre en cache créerait une entrée par combinaison de filtres.
