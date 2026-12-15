"""Utilitaires UI partagés entre les widgets."""

from PySide6.QtWidgets import QMenu


def fit_menu_to_actions(menu: QMenu) -> None:
    """Élargit la largeur minimale du menu pour que chaque libellé d'action tienne en entier
    (icônes, raccourcis et marges inclus) : plus aucun titre coupé à la fin."""
    fm = menu.fontMetrics()
    longest = max((fm.horizontalAdvance(a.text()) for a in menu.actions() if not a.isSeparator()), default=0)
    menu.setMinimumWidth(longest + 64)
