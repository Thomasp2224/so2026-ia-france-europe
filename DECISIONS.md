# Décisions de conception

> Même structure que le `DECISIONS.md` du chapitre Olist (partie V du cours) : chaque choix est
> écrit et justifié ici, avec nos mots. Sections 0 et 7 ajoutées pour le projet de groupe.
> Le jury peut demander de justifier n'importe quelle ligne. ✅ = décidé, 🟡 = proposition.

## 0. Thème, population, commanditaire et répartition

- ✅ **Thème** : IA.
- ✅ **Population** : la France comparée au reste de l'Europe.
  - *Europe* = Union européenne + Royaume-Uni, Suisse, Norvège, Islande (`src/so_survey/regions.py`) :
    les marchés du travail les plus proches du nôtre, et l'espace du RGPD et de l'AI Act.
    Russie, Turquie, Ukraine exclues (contexte trop différent).
  - La France est retirée du groupe européen, pour ne pas être comparée en partie à elle-même.
  - Effectifs 2026 : France 794 répondants, Europe hors France 8 562.
  - Pourquoi comparer : 794 répondants seuls ne permettent pas de découper finement ; l'Europe
    donne un point de référence et rend chaque écart interprétable.
- ✅ **Commanditaire** : la direction d'une ESN française (~3 000 personnes) qui équipe ses
  développeurs d'assistants de code et d'agents d'IA.
  - **Sa décision** : comment généraliser l'IA chez ses développeurs : quels outils déployer,
    quelle formation financer, comment lever les réticences, quel cadre d'usage poser.
  - **Pourquoi la comparaison européenne l'intéresse** : ses clients et ses concurrents sont
    européens ; un retard d'adoption en France est un risque de compétitivité pour ses offres.
- 🟡 **Axes** (pages `app/views/axe_<n>.py`, à confirmer après le notebook d'exploration) :

| Axe | Question d'approfondissement | Question-clé | Écart repéré | Responsable | Branche |
|---|---|---|---|---|---|
| 1 | Qui adopte et se forme à l'IA ? | `LearnAI` | se former au travail et seul : 32 % FR / 41 % UE | | `axe/1-…` |
| 2 | Pourquoi les Français évitent-ils l'IA ? | `AIAvoid` | « n'évite pas » 24 % / 40 % ; écologie 19 % / 9 % | | `axe/2-…` |
| 3 | Quels outils, et quelle souveraineté ? | `LLMHaveWorkedWith` | Mistral AI 33 % / 13 % | | `axe/3-…` |
| 4 | Que délègue-t-on concrètement à l'IA ? | `KnowAgentDelegate` | écrire du code 66 % / 73 % | | `axe/4-…` |
| 5 | Comment les organisations encadrent-elles l'IA ? | `AIUse` | outils approuvés (`AITry`) 26 % / 33 % | | `axe/5-…` |

Écarts calculés par `notebooks/00_exploration_ia.ipynb`, tous au-delà de leur marge d'erreur.
À noter : **pas d'écart net sur la confiance (`AITrust`) ni l'attitude (`AISentiment`)** : les
Français ne font pas moins confiance à l'IA, ils l'évitent pour d'autres raisons.

## 1. Le message du tableau de bord

🟡 Proposition, vérifiable dans les données :

> « Les développeurs français adoptent moins l'IA que leurs voisins européens : un sur quatre ne
> l'utilise pas au travail. »

France : 24,7 % ± 3,4 n'utilisent pas d'outil d'IA au travail (n = 648) ; Europe hors France :
16,8 % ± 0,9 (n = 7 145) ; question `AISelect`, enquête 2026. Écart de 7,9 points, bien au-delà
de la marge de la différence (≈ 3,5 points). Dans `MESSAGE` de `app/views/dashboard.py`.

## 2. Les questions de suite du commanditaire

Celles de la direction de l'ESN après avoir lu le message :

1. « Est-ce pareil chez les salariés, ou est-ce un effet des étudiants et indépendants ? »
   → filtre commun *Statut professionnel*.
2. « Ce retard vient-il d'un manque de formation, de confiance, ou de réticences de principe ? »
   Autrement dit : faut-il former, rassurer ou convaincre ? → axes 1 et 2.
3. « Quels outils déployer, pour quelles tâches, et avec quel cadre ? » → axes 3, 4 et 5.

## 3. Ce qui est mis en cache

- `@st.cache_data` sur `components.get_survey(year)` : une table calculée à partir d'une entrée
  (l'année), donc une donnée, pas une capacité partagée (`@st.cache_resource` servirait pour une
  connexion ou un modèle). Données publiques : le partage entre sessions ne pose pas problème.
- Le cache contient déjà la population de l'application (France + Europe, colonne `Region`).
- Pas de cache sur le filtrage ni sur les parts : quelques millisecondes sur ~9 400 lignes, et
  chaque combinaison de filtres deviendrait une entrée gardée en mémoire.
- Après une modification de `src/so_survey/`, vider le cache (touche **C** dans la page) ; après
  une modification de `app/components.py`, relancer le serveur.

## 4. Les filtres

| Filtre | Où | Question à laquelle il répond | Valeur par défaut |
|---|---|---|---|
| Statut professionnel (`Employment`) | barre latérale, toutes les pages | question de suite n° 1 | vide = tous les statuts (la population du message) |
| Question explorée | onglet Explorer de chaque page | « et sur telle autre question ? » | la première de la liste |
| … | page de l'axe | à définir par chaque responsable | |

Bouton « Réinitialiser les filtres » : compteur `filters_version` dans `st.session_state`, porté
dans la clé de chaque widget (`components.widget_key`).

## 5. Indicateurs, effectif minimal, onglets, titres

- **Indicateurs** : part de non-utilisateurs en France, en Europe, et l'écart en points.
- **Effectif minimal : 100 répondants par groupe** (`MIN_RESPONDENTS`). Une part p estimée sur n
  répondants est connue à environ 2·√(p(1−p)/n) près, au pire 1/√n : ±10 points pour n = 100.
  Sous ce seuil, l'application affiche un avertissement au lieu de la figure.
- **Marges d'erreur affichées** : trait noir sur chaque barre de la figure-clé, pour que le
  lecteur juge lui-même si un écart France / Europe est réel.
- **Onglets** : Le constat (figure-clé matplotlib : France en couleur, Europe en gris) ·
  Explorer (graphique natif, mêmes couleurs) · Données (la table derrière la figure).
- **Titre** : le message n'est affiché que sur la vue par défaut ; dès qu'un filtre commun est
  actif, le titre devient descriptif. Le titre de la figure-clé ne cite que les écarts nets
  (les outils internes, 14 % / 17 %, restent dans la marge et ne sont pas affirmés).

## 6. Écarts avec l'application de référence Olist

| Différence | Notre choix | Pourquoi il sert mieux le lecteur |
|---|---|---|
| Plusieurs pages (`st.navigation`) | un tableau de bord + 5 axes | le cahier des charges impose 5 axes, un par membre |
| `src/so_survey/` au lieu d'un seul `logic.py` | un module par responsabilité | cinq personnes écrivent la logique en parallèle |
| Données en Parquet | conversion une fois dans `get_data.py` | 122 Mo de CSV : lecture beaucoup plus rapide |
| Comparaison avec marges d'erreur | `compare_shares`, `barh_compare` | le lecteur voit si un écart dépasse le bruit |
| Titre adapté à la sélection | voir section 5 | le titre ne ment jamais |

## 7. Harmonisation 2025 → 2026

🟡 Optionnelle. Voir [docs/HARMONISATION.md](docs/HARMONISATION.md). Pas de comparaison sans
règle écrite.
