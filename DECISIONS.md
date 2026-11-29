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
| 1 | Qui adopte et se forme à l'IA ? | `LearnAI` | se former au travail et seul : 32 % FR / 41 % UE | Matthieu LEGRAND | `axe/1-adoption-formation` |
| 2 | Pourquoi les répondants évitent-ils l'IA ? | `AIAvoid` | « n'évite pas » 24 % / 40 % ; écologie 19 % / 9 % | | `axe/2-reticences-confiance` |
| 3 | Faut-il une offre souveraine (modèles français ou européens) ? | `LLMHaveWorkedWith` | Mistral AI 33 % / 13 % | Thomas | `axe/3-souverainete` |
| 4 | Que délègue-t-on concrètement à l'IA ? | `KnowAgentDelegate` | aucune tâche déléguée 23 % / 17 % ; parmi les délégants, 5 tâches en médiane des deux côtés | Marwa | `axe/4-delegation` |
| 5 | Comment les organisations encadrent-elles l'IA ? | `AITry` (+ `AIUse`) | « quelques outils approuvés » 26 % / 33 % ; 31 % / 45 % au-delà de 1 000 salariés | Antoine | `axe/5-gouvernance` |

Écarts calculés par `notebooks/00_exploration_ia.ipynb`, tous au-delà de leur marge d'erreur.
À noter : **pas d'écart net sur la confiance (`AITrust`) ni l'attitude (`AISentiment`)** : les
répondants de France ne font pas moins confiance à l'IA, ils l'évitent pour d'autres raisons.

### Axe 2 · Réticences et confiance

- **Question clé** : `AIAvoid`, choix déclarés par les répondants qui essaient d'éviter l'IA au
  travail ou à l'école.
- **Constat exploratoire 2026** : 24 % des répondants français déclarent ne pas éviter l'IA,
  contre 40 % en Europe hors France. Les préoccupations environnementales sont citées par 19 %
  des répondants français, contre 9 % en Europe hors France (écart de 9,6 points dans le
  notebook d'exploration).
- **Dénominateur** : répondants ayant renseigné `AIAvoid` dans chaque groupe ; les choix multiples
  peuvent faire dépasser 100 % au total. Ces parts ne décrivent pas tous les développeurs.
- **Exploration** : `AITrust`, `AISentiment`, `AIComplex`, `AIWorkNext` et `KnowledgeSourceAI`.
  Le filtre `OrgSize` sert à comparer les résultats selon la taille de l'organisation ; il ne
  modifie pas les données sous-jacentes.
- **Piste pour l'ESN** : rendre transparents les choix de sécurité, d'hébergement et d'empreinte
  environnementale des outils déployés. Les parts et écarts de l'application sont recalculés pour
  la sélection active ; le titre-message n'est affiché que sur la vue par défaut.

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

## Axe 3 · Outils et souveraineté (Thomas)

**Question de l'ESN** : faut-il déployer une offre souveraine, avec des modèles français ou
européens ? Logique : `src/so_survey/sovereignty.py` ; page : `app/views/axe_3.py`.

**Affirmation** (vue par défaut seulement) : « Les développeurs français plébiscitent Mistral AI,
mais en complément des modèles américains, pas à leur place. »

| Indicateur (Mistral AI) | Dénominateur | France | Europe hors France |
|---|---|---|---|
| Portée : l'ont utilisé au travail | répondants à `LLMHaveWorkedWith` | 32,7 % ± 4,6 (n = 419) | 12,5 % ± 0,9 (n = 4 935) |
| Fidélité : veulent continuer | utilisateurs ayant répondu à `LLMAdmired` | 67,6 % ± 9,0 (n = 108) | 66,9 % ± 4,5 (n = 444) |
| Complémentarité : utilisent aussi un fournisseur américain | utilisateurs de Mistral AI | 97,1 % ± 2,9 (n = 137) | 95,9 % ± 1,6 (n = 617) |
| Demande latente : non-utilisateurs voulant l'adopter | non-utilisateurs ayant répondu à `LLMWantToWorkWith` | 28,3 % ± 6,6 (n = 184) | 10,9 % ± 1,2 (n = 2 858) |

**Pourquoi ces quatre indicateurs** : la portée seule (33 %) ne dit pas si l'ESN doit *remplacer*
ou *compléter* son offre. La fidélité égale à l'Europe montre que l'écart ne vient pas d'une
meilleure satisfaction, mais d'une plus grande diffusion ; la demande latente montre qu'il reste
de la place ; la complémentarité tranche : presque personne n'utilise Mistral seul.
**Conclusion pour l'ESN** : une offre multi-modèles incluant Mistral AI, différenciante en France.

**Choix et limites**

- *Fidélité* = définition « admired » de Stack Overflow : utilisé et souhaité à nouveau. On ne
  la calcule que parmi les utilisateurs qui ont répondu à la question `LLMAdmired`.
- *Fournisseur américain* = OpenAI, Anthropic, Google AI, Microsoft, Meta AI, xAI, Snowflake,
  Databricks, Voyage AI (pays du siège). Liste dans `VENDOR_ORIGIN` ; les fournisseurs dont
  l'origine est incertaine (Cascade, Guide Labs, Luel, Reka, Cohere…) restent non classés.
- *Open source* : l'enquête porte sur des **fournisseurs**, pas des modèles. Impossible de
  distinguer un modèle à poids ouverts d'une API fermée du même fournisseur : l'axe parle donc
  de souveraineté (origine), pas d'ouverture des modèles. L'onglet Explorer montre l'origine.
- *Filtre de l'axe* : taille de l'organisation, regroupée en trois classes (indépendant ou moins
  de 20, 20 à 999, 1 000 et plus) pour garder ~100 répondants français par classe. Il répond à
  « est-ce pareil chez nos clients grands comptes ? ». La classe « indépendant ou moins de 20 »
  (87 répondants français) déclenche le garde-fou : l'application le dit au lieu de dessiner.
- *Écarts nets seulement dans les titres* : « seul grand fournisseur nettement plus utilisé en
  France » est vrai pour Mistral AI (+20 points, marge ±4,7) ; Anthropic (+2,8) reste dans la
  marge et n'est pas affirmé. Google AI (−12) et Microsoft (−9) sont nettement moins utilisés.

## 7. Harmonisation 2025 → 2026

🟡 Optionnelle. Voir [docs/HARMONISATION.md](docs/HARMONISATION.md). Pas de comparaison sans
règle écrite.

## 8. Décisions de l'Axe 1 : Adoption et montée en compétence sur l'IA

- ✅ **Responsable** : Matthieu LEGRAND (branche `axe/1-adoption-formation`).
- ✅ **Question-clé** : `LearnAI` (*« In the last year, did you spend time learning AI programming or AI-enabled tooling on your own or at work? »*).
- ✅ **Message de la vue par défaut** :
  > « 32 % des développeurs français se forment à l'IA au travail et seuls, contre 41 % en Europe »
- ✅ **Justification statistique des écarts mesurés** (calculs vérifiés par `notebooks/01_axe1_formation.ipynb`) :
  - **Déficit du double apprentissage** : 32,4 % en France vs 41,4 % en Europe hors France, soit un écart net de **-9,1 points** (marge de l'écart : ±3,5 points ; écart supérieur au seuil de significativité à 95 %).
  - **Non-apprenants** : 29,5 % des répondants français ne se sont pas formés du tout à l'IA cette année, contre 23,7 % en Europe (**+5,8 points**, marge ±3,4 points).
  - **Chez les salariés en entreprise (`Employment == 'Employed'`)** : l'écart s'accentue encore avec **-11,4 points** sur le double apprentissage (35,8 % vs 47,1 %) et 26,5 % de non-formés en France.
  - **Canaux d'apprentissage (`LearnAIHow`)** : les développeurs français apprennent beaucoup moins en pratiquant directement sur des outils de génération de code IA (43,0 % vs 50,6 %, **-7,6 points**, net) et boudent les formations/certifications en ligne (9,2 % vs 13,8 %, **-4,7 points**). En revanche, ils sollicitent davantage l'entraide de collègues / la formation sur le tas (43,0 % vs 38,2 %, **+4,8 points**).
- ✅ **Filtre spécifique d'axe** :
  - Tranches d'ancienneté professionnelle issues de `WorkExp` : `Junior (< 5 ans)`, `Confirmé (5-14 ans)`, `Senior (15+ ans)` (fonction pure `add_experience_bracket` dans `src/so_survey/population.py`).
  - *Pourquoi ce filtre* : pour la direction de l'ESN, savoir qui former en priorité est un arbitrage budgétaire capital. L'analyse démontre que le décrochage est maximal chez les **développeurs confirmés (5-14 ans)** avec -12,3 points sur le double apprentissage, alors qu'ils portent l'architecture technique des missions clients.
- ✅ **Indicateurs (KPIs)** :
  - 4 métriques avec écarts comparés : Double formation (32 % vs 41 %), Aucune formation (29 % vs 24 %), Pratique sur CodeGen (43 % vs 51 %), Apprentissage entre pairs (43 % vs 38 %).
- ✅ **Règles d'honnêteté et de rigueur** :
  - Titre dynamique : le message assertif ne s'affiche que sur la sélection par défaut. Dès qu'un filtre (statut ou expérience) est appliqué, le titre devient neutre et descriptif.
  - Garde-fou des petits échantillons : avertissement jaune et arrêt du rendu si l'un des groupes compte moins de 100 répondants (`MIN_RESPONDENTS`).
  - Légende de population sous chaque figure précisant la question, l'année et les effectifs $N$.

## Axe 4 · Tâches déléguées à l'IA (Marwa)

Page `app/views/axe_4.py`, logique `src/so_survey/delegation.py`, tests
`tests/test_delegation.py`, exploration `notebooks/04_axe4_delegation.ipynb`.

- ✅ **Question** : quelles étapes du travail l'ESN doit-elle cibler en priorité en équipant ses
  développeurs d'assistants et d'agents d'IA ? Le retard français vient-il de développeurs qui
  délèguent moins de tâches, ou de développeurs qui ne délèguent rien ?
- ✅ **Message de l'axe** : « Un développeur français sur quatre ne délègue rien à l'IA ; ceux
  qui délèguent confient presque les mêmes tâches que leurs voisins. »
  - Aucune tâche déléguée (« None of the above ») : France 23,2 % ± 3,7 (n = 525), Europe
    16,9 % ± 1,0 (n = 5 882) : écart de 6,3 points, au-delà de la marge (≈ 3,8 points).
  - Parmi les délégants (au moins une tâche) : 5 tâches en médiane dans les deux groupes
    (n = 403 et 4 887) ; écrire du code 85,6 % contre 88,0 %, déboguer 74,4 % contre 73,8 %,
    tests 60,0 % contre 61,2 % : écarts dans la marge, **non affirmés**.
  - Restent en retrait chez les délégants : l'analyse de données (17,7 % contre 22,4 %) et, à la
    limite de la marge, la revue de code (48,1 % contre 53,4 %).
- ✅ **Deux dénominateurs, un bouton** : « Tous les répondants » (parts parmi les répondants à
  `KnowAgentDelegate`) ou « Seulement ceux qui délèguent » (on retire ceux qui ont coché « None of
  the above »). Le lecteur voit lui-même que l'écart vient surtout des non-délégants.
- ✅ **Regroupement des 17 tâches en 8 étapes** (`TASK_TO_STAGE`) : écrire le code, tester,
  déboguer, revoir le code, documenter, concevoir et planifier, exploiter la production, analyser
  et communiquer. C'est la question de l'ESN (« quelles étapes cibler ? ») ; une personne compte
  une fois par étape même si elle y délègue plusieurs tâches.
- ✅ **Filtres de l'axe** (clés `axe4_*`, remis à zéro par le bouton commun) :
  - rôle (`Role` en 3 groupes : développeur, architecte ou manager, autres rôles) : « les
    développeurs délèguent-ils comme leurs managers ? ». Plus fin, Data/IA (31 Français) et Ops
    (35) seraient sous le minimum ;
  - expérience (`WorkExp` en 3 tranches : moins de 10 ans, 10 à 19, 20 et plus) : « les juniors
    délèguent-ils plus ? ». Les tranches de l'axe 1 ne sont pas reprises : « moins de 5 ans »
    n'aurait que 82 répondants français à cette question.
- ✅ **Onglets** : Le constat (17 tâches, bouton de population) · Par étape du travail (8 étapes,
  bouton de population) · Explorer (7 questions dont `AIWorkCurrentlyUse`, `AIWorkExpectMore`,
  `AIWorkDoNotPlanToUse`, filtre « écarts nets seulement ») · Données (export CSV).
- ✅ **Indicateurs** : part de non-délégants et nombre médian de tâches par délégant, France et
  Europe ; « – » sous 100 répondants.

## Axe 5 · Organisation et gouvernance de l'IA (Antoine)

Page `app/views/axe_5.py`, logique `src/so_survey/governance.py`, tests
`tests/test_governance.py`, exploration `notebooks/05_gouvernance_ia.ipynb`.

- ✅ **Question** : comment les organisations encadrent-elles l'usage de l'IA, et la France se
  distingue-t-elle ? Décision de l'ESN : comment structurer sa charte d'usage pour éviter le
  *Shadow AI* (usage d'outils non validés).
- ✅ **Message de l'axe** : « Les organisations françaises encadrent l'IA aussi souvent que
  leurs voisines, mais s'appuient moins sur un catalogue d'outils approuvés. »
  - Usage encadré (`AIUse`) : France 44,4 % ± 4,4 (n = 500), Europe 46,0 % ± 1,3 (n = 5 537) :
    écart dans la marge, **non affirmé**.
  - Catalogue de quelques outils approuvés (`AITry`) : France 25,5 % ± 3,9 (n = 490), Europe
    33,4 % ± 1,3 (n = 5 447) : écart de 7,9 points, au-delà de la marge (≈ 4,1 points).
  - Dans les entreprises de 1 000 salariés et plus (le cas de l'ESN) : 30,9 % ± 7,9 (n = 136)
    contre 45,2 % ± 2,4 (n = 1 685).
  - La conformité légale compte dans le choix d'un outil (`AIAdopt`) pour 17 % contre 24 %.
- ✅ **Regroupement de `AIUse` en 4 niveaux** (`AIUSE_TO_LEVEL`) : pas d'IA · laissée au choix
  de chacun · variable selon les équipes · encadrée (outils approuvés et consignes, usage
  attendu, ou usage mesuré). Les trois dernières réponses de l'enquête décrivent toutes une
  organisation qui pose un cadre explicite : séparées, elles feraient des parts de 8 à 25 %
  sur 500 répondants français, trop fines pour être comparées. « Not sure » est exclu : il ne
  dit rien du cadre de l'organisation.
- ✅ **Indicateur « catalogue »** = réponse `AITry` « We use a few approved tools or models ».
  « Not sure » reste au dénominateur pour que le chiffre soit exactement celui de la figure.
  « Surtout un seul outil approuvé » n'est pas compté : c'est un autre choix (outil unique),
  plus fréquent en France (23 % contre 20 %, dans la marge).
- ✅ **Filtres de l'axe** (dans la page, clés `axe5_*`, remis à zéro par le bouton commun) :
  - taille d'entreprise (`OrgSize` en 4 tranches : indépendant, < 100, 100-999, 1 000 +) :
    « et dans une entreprise de notre taille ? ». Tranches choisies pour avoir plus de 100
    répondants français dans chacune, sauf les indépendants (≈ 45), non dessinés ;
  - rôle (`ICorPM` : contributeur individuel / manager, y compris mixte) : « les managers
    voient-ils le même cadre ? » ;
  - secteur (`Industry`) : « et dans le conseil et les services IT ? ».
- ✅ **Onglets** : Le constat (figure AITry + niveaux d'encadrement) · Selon la taille de
  l'entreprise (indicateur au choix, segments sous 100 répondants non dessinés) · Explorer
  (6 questions, nombre de réponses, filtre « écarts nets seulement », table des écarts) ·
  Données (indicateurs, niveaux, export CSV de la sélection).
- ✅ **Titres** : message et titres-messages seulement sur la vue par défaut ; titres
  descriptifs dès qu'un filtre commun ou d'axe est actif.
