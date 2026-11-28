# Harmonisation 2025 → 2026 (optionnelle)

> Exigence : toute comparaison entre 2026 et 2025 s'appuie sur une harmonisation explicite des
> questions **et** des réponses. Une ligne ici = une règle dans `src/so_survey/harmonisation.py`
> (`RULES`). Sans règle, pas de comparaison.

| Colonne 2026 | Colonne 2025 | Libellé identique ? | Modalités identiques ? | Correspondance des réponses | Réponses exclues | Justification |
|---|---|---|---|---|---|---|
| | | | | | | |

Méthode :

1. Comparer `survey_results_schema.csv` (2026) et `schema.csv` (2025) : texte de la question.
2. Lister les modalités de chaque année (`df[col].value_counts()`, en éclatant les choix multiples).
3. Écrire la correspondance ; exclure (NaN) les réponses sans équivalent plutôt que de les forcer.
4. Afficher sur chaque figure comparative les deux populations (n 2025 et n 2026).
