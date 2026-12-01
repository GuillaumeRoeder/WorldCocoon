"""Dialogue des statistiques de complexité : document courant, projet entier, et historique (stats.json)."""

from PySide6.QtWidgets import (
    QDialog,
    QHeaderView,
    QLabel,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..core import stats as stats_core
from ..core.i18n import tr
from ..core.project import Project

METRIC_KEYS = [
    "words",
    "chars",
    "sentences",
    "avg_sentence_len",
    "ttr",
    "readability",
    "dialogue_ratio",
]


def _format_value(key: str, value) -> str:
    """Formate une métrique pour l'affichage (pourcentages pour ttr et dialogue_ratio)."""
    if key in ("ttr", "dialogue_ratio"):
        return f"{value * 100:.1f} %"
    return str(value)


class StatsDialog(QDialog):
    """Affiche les métriques du document courant et du projet, plus la table d'historique des snapshots."""

    def __init__(self, project: Project, current_doc_id: str | None = None, overrides: dict | None = None, parent=None):
        """Construit le dialogue et calcule les statistiques (refresh)."""
        super().__init__(parent)
        self.project = project
        self.current_doc_id = current_doc_id
        self.overrides = overrides or {}
        self.setWindowTitle(tr("stats_title"))
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        self.node_page = QWidget()
        self.node_layout = QVBoxLayout(self.node_page)
        self.node_labels: dict = {}
        self.tabs.addTab(self.node_page, tr("stats_node"))
        self.project_page = QWidget()
        self.project_layout = QVBoxLayout(self.project_page)
        self.project_labels: dict = {}
        self.tabs.addTab(self.project_page, tr("stats_project"))
        self.history_table = QTableWidget(0, 4)
        self.history_table.setHorizontalHeaderLabels(
            [tr("hist_date"), tr("words"), tr("readability"), tr("ttr")]
        )
        self.history_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(QLabel(tr("stats_history")))
        layout.addWidget(self.history_table)
        self.resize(520, 480)
        self.refresh()

    def _fill(self, layout: QVBoxLayout, labels: dict, values: dict) -> None:
        """Reconstruit les lignes de métriques d'un onglet à partir du dict de valeurs."""
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        for key in METRIC_KEYS:
            label = QLabel(f"{tr('stat_' + key)} : {_format_value(key, values.get(key, 0))}")
            layout.addWidget(label)
            labels[key] = label
        layout.addStretch(1)

    def refresh(self) -> None:
        """Recalcule les stats du node courant et du projet, et remplit la table d'historique."""
        node_values = stats_core.node_stats(self.project, self.current_doc_id, self.overrides) if self.current_doc_id else {}
        project_values = stats_core.project_stats(self.project, self.overrides)
        self._fill(self.node_layout, self.node_labels, node_values)
        self._fill(self.project_layout, self.project_labels, project_values)
        history = stats_core.load_history(self.project.root)
        self.history_table.setRowCount(len(history))
        for row, entry in enumerate(history):
            self.history_table.setItem(row, 0, QTableWidgetItem(str(entry.get("date", ""))))
            self.history_table.setItem(row, 1, QTableWidgetItem(str(entry.get("words", ""))))
            self.history_table.setItem(row, 2, QTableWidgetItem(str(entry.get("readability", ""))))
            self.history_table.setItem(row, 3, QTableWidgetItem(_format_value("ttr", entry.get("ttr", 0))))
