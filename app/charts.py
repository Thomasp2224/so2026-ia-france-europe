"""Figures-clés en matplotlib (cours, partie V, activité 6 : maîtrise totale du titre-message,
du gris et de la couleur, pour la figure qui porte l'affirmation).

Ces fonctions dessinent une table déjà calculée par `so_survey` : aucun calcul ici.
"""

import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter

GREY = "#BDB7AC"  # le reste, en gris (palette du cours)
ACCENT = "#C0392B"  # ce qui porte le message, en couleur
BAR_HEIGHT_INCHES = 0.32
GROUP_BAR = 0.38  # épaisseur d'une barre dans une paire France / Europe
LABEL_WIDTH = 45  # caractères par ligne des libellés d'options (réponses souvent longues)


def _style(ax: Axes, title: str, xlabel: str) -> None:
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(axis="y", length=0)


def barh_shares(
    table: pd.DataFrame,
    title: str,
    xlabel: str,
    highlight: set[str] | None = None,
) -> Figure:
    """Barres horizontales triées, options mises en avant en couleur, le reste en gris.

    `table` : colonnes `option` et `share` (parts entre 0 et 1).
    """
    if not {"option", "share"}.issubset(table.columns):
        raise ValueError("Colonnes attendues : 'option' et 'share'")
    highlight = highlight or set()
    ordered = table.sort_values("share")
    colors = [ACCENT if opt in highlight else GREY for opt in ordered["option"]]

    height = max(2.5, BAR_HEIGHT_INCHES * len(ordered) + 1.2)
    fig, ax = plt.subplots(figsize=(10, height), layout="constrained")
    labels = [textwrap.fill(str(o), LABEL_WIDTH) for o in ordered["option"]]
    ax.barh(labels, ordered["share"], color=colors)
    _style(ax, title, xlabel)
    return fig


def barh_compare(
    table: pd.DataFrame,
    groups: tuple[str, str],
    title: str,
    xlabel: str,
    order: list[str] | None = None,
    emphasize: set[str] | None = None,
) -> Figure:
    """Paires de barres par option : le premier groupe en couleur, le second en gris, avec la
    marge d'erreur à 95 % (trait noir) pour que le lecteur juge si l'écart est réel.

    `table` : sortie de `analysis.compare_shares` (option, group, share, margin).
    `order` : ordre des options de haut en bas ; par défaut, part décroissante du 1er groupe.
    `emphasize` : options dont le libellé est mis en gras (celles qui portent le message).
    """
    if not {"option", "group", "share", "margin"}.issubset(table.columns):
        raise ValueError("Table attendue : sortie de analysis.compare_shares")
    if order is None:
        first = table.loc[table["group"] == groups[0]].sort_values("share", ascending=False)
        order = [str(o) for o in first["option"]]
    wide = table.pivot(index="option", columns="group", values=["share", "margin"])
    wide = wide.reindex(order[::-1])  # barh dessine de bas en haut

    y = np.arange(len(wide))
    height = max(2.5, 2 * BAR_HEIGHT_INCHES * len(wide) + 1.4)
    fig, ax = plt.subplots(figsize=(10, height), layout="constrained")
    for offset, label, color in (
        (GROUP_BAR / 2, groups[0], ACCENT),
        (-GROUP_BAR / 2, groups[1], GREY),
    ):
        ax.barh(
            y + offset,
            wide["share"][label],
            height=GROUP_BAR,
            color=color,
            xerr=wide["margin"][label],
            error_kw={"elinewidth": 1, "capsize": 2, "ecolor": "#333333"},
            label=label,
        )
    ax.set_yticks(y, [textwrap.fill(str(o), LABEL_WIDTH) for o in wide.index])
    for tick, option in zip(ax.get_yticklabels(), wide.index, strict=True):
        if option in (emphasize or set()):
            tick.set_fontweight("bold")
    ax.legend(loc="lower right", frameon=False)
    _style(ax, title, xlabel)
    return fig
