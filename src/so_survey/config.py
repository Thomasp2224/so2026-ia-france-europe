"""Chemins et sources de données : un seul endroit à modifier, jamais de chemin en dur ailleurs.

Conforme au chapitre II du cours (« Chemins portables, chargement des données et export de
figures ») : tout est résolu à partir de la racine du projet, quelle que soit la machine.
"""

from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_DIR: Path = DATA_DIR / "raw"
PROCESSED_DIR: Path = DATA_DIR / "processed"

# Ne jamais utiliser le lien « raw » de GitHub : les CSV sont stockés avec Git LFS et ce lien
# ne renvoie qu'un pointeur de quelques octets (cf. cahier des charges, « Données et ressources »).
_MEDIA_BASE = "https://media.githubusercontent.com/media/StackExchange/Survey/main/packages/archive"


@dataclass(frozen=True)
class SurveyFiles:
    """Fichiers d'une édition de l'enquête (les noms changent entre 2025 et 2026)."""

    year: int
    results_name: str
    schema_name: str

    @property
    def results_url(self) -> str:
        return f"{_MEDIA_BASE}/{self.year}/{self.results_name}"

    @property
    def schema_url(self) -> str:
        return f"{_MEDIA_BASE}/{self.year}/{self.schema_name}"

    @property
    def results_csv(self) -> Path:
        return RAW_DIR / str(self.year) / self.results_name

    @property
    def schema_csv(self) -> Path:
        return RAW_DIR / str(self.year) / self.schema_name

    @property
    def results_parquet(self) -> Path:
        return PROCESSED_DIR / f"survey_{self.year}.parquet"


SURVEYS: dict[int, SurveyFiles] = {
    2026: SurveyFiles(2026, "survey_results_public.csv", "survey_results_schema.csv"),
    2025: SurveyFiles(2025, "results.csv", "schema.csv"),
}
MAIN_YEAR: int = 2026

# Avertissement méthodologique obligatoire : les répondants sont des volontaires.
SAMPLE_DISCLAIMER: str = (
    "Répondants volontaires à une enquête en ligne de Stack Overflow : "
    "les parts décrivent ces répondants, pas l'ensemble des développeurs."
)

# Effectif minimal sous lequel l'application refuse de dessiner une part (cours, partie V,
# activité 6 : « en dessous d'un minimum, dites-le au lieu de dessiner »).
# Raisonnement (DECISIONS.md, section 5) : une part p estimée sur n répondants est connue à
# environ 2·sqrt(p(1-p)/n) près, au pire 1/sqrt(n). Avec n = 100, ±10 points : assez pour
# distinguer 60 % de 30 %, pas 45 % de 40 %.
MIN_RESPONDENTS: int = 100
