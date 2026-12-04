"""Dialogue des statistiques de complexité : radios « Document courant / Projet entier / Par sticker » (camemberts et barres par sticker), plus l'historique (stats.json)."""

from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QRadioButton,
    QStackedWidget,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..core import stats as stats_core
from ..core.i18n import tr
from ..core.project import Project
from .stats_charts import BarChartWidget, PieChartWidget

METRIC_KEYS = [
    "words",
    "chars",
    "sentences",
    "avg_sentence_len",
    "ttr",
    "readability",
    "dialogue_ratio",
]

PIE_KEYS = {"words", "chars", "sentences"}
"""Métriques en compteurs -> camembert ; les autres (indices/ratios) -> barres horizontales."""


def _format_value(key: str, value) -> str:
    """Formate une métrique pour l'affichage (pourcentages pour ttr et dialogue_ratio)."""
    if key in ("ttr", "dialogue_ratio"):
        return f"{value * 100:.1f} %"
    return str(value)


class StatsDialog(QDialog):
    """Affiche les métriques au choix : document courant, projet entier, ou répartition par sticker (un onglet graphique par métrique), plus la table d'historique."""

    def __init__(self, project: Project, current_doc_id: str | None = None, overrides: dict | None = None, parent=None):
        """Construit le dialogue (radios + pages empilées + onglets graphiques par sticker) et calcule les statistiques (refresh)."""
        super().__init__(parent)
        self.project = project
        self.current_doc_id = current_doc_id
        self.overrides = overrides or {}
        self.setWindowTitle(tr("stats_title"))
        layout = QVBoxLayout(self)

        radio_row = QHBoxLayout()
        self.radio_group = QButtonGroup(self)
        self.radio_node = QRadioButton(tr("stats_node"))
        self.radio_project = QRadioButton(tr("stats_project"))
        self.radio_stickers = QRadioButton(tr("stats_stickers"))
        self.radio_group.addButton(self.radio_node, 0)
        self.radio_group.addButton(self.radio_project, 1)
        self.radio_group.addButton(self.radio_stickers, 2)
        self.radio_node.setChecked(True)
        for radio in (self.radio_node, self.radio_project, self.radio_stickers):
            radio_row.addWidget(radio)
        radio_row.addStretch(1)
        layout.addLayout(radio_row)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        self.node_page = QWidget()
        self.node_layout = QVBoxLayout(self.node_page)
        self.node_labels: dict = {}
        self.stack.addWidget(self.node_page)

        self.project_page = QWidget()
        self.project_layout = QVBoxLayout(self.project_page)
        self.project_labels: dict = {}
        self.stack.addWidget(self.project_page)

        self.stickers_page = QWidget()
        stickers_layout = QVBoxLayout(self.stickers_page)
        self.sticker_note = QLabel(tr("stats_sticker_note"))
        stickers_layout.addWidget(self.sticker_note)
        self.sticker_tabs = QTabWidget()
        stickers_layout.addWidget(self.sticker_tabs)
        self.sticker_charts: dict = {}
        for key in METRIC_KEYS:
            page = QWidget()
            page_layout = QVBoxLayout(page)
            chart = PieChartWidget(page) if key in PIE_KEYS else BarChartWidget(page)
            page_layout.addWidget(chart)
            page_layout.addStretch(1)
            self.sticker_tabs.addTab(page, tr("stat_" + key))
            self.sticker_charts[key] = chart
        self.sticker_empty = QLabel(tr("stats_no_stickers"))
        self.sticker_empty.setVisible(False)
        stickers_layout.addWidget(self.sticker_empty)
        self.stack.addWidget(self.stickers_page)

        self.radio_group.idClicked.connect(self.stack.setCurrentIndex)

        layout.addWidget(QLabel(tr("stats_history")))
        self.history_table = QTableWidget(0, 4)
        self.history_table.setHorizontalHeaderLabels(
            [tr("hist_date"), tr("words"), tr("readability"), tr("ttr")]
        )
        self.history_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.history_table)
        self.resize(640, 560)
        self.refresh()

    def _fill(self, layout: QVBoxLayout, labels: dict, values: dict) -> None:
        """Reconstruit les lignes de métriques d'une page à partir du dict de valeurs."""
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

    def _fill_stickers(self) -> None:
        """Recalcule la répartition par sticker et met à jour chaque graphique (camembert pour les compteurs, barres pour les indices)."""
        by_sticker = stats_core.stats_by_sticker(self.project, self.overrides)
        for key, chart in self.sticker_charts.items():
            items = [
                (entry["label"], entry["stats"].get(key, 0), entry["color"], _format_value(key, entry["stats"].get(key, 0)))
                for entry in by_sticker.values()
            ]
            items.sort(key=lambda item: item[1], reverse=True)
            chart.set_data(items)
        has_stickers = bool(by_sticker)
        self.sticker_note.setVisible(has_stickers)
        self.sticker_tabs.setVisible(has_stickers)
        self.sticker_empty.setVisible(not has_stickers)

    def refresh(self) -> None:
        """Recalcule les stats du node courant, du projet et par sticker, et remplit la table d'historique."""
        node_values = stats_core.node_stats(self.project, self.current_doc_id, self.overrides) if self.current_doc_id else {}
        project_values = stats_core.project_stats(self.project, self.overrides)
        self._fill(self.node_layout, self.node_labels, node_values)
        self._fill(self.project_layout, self.project_labels, project_values)
        self._fill_stickers()
        history = stats_core.load_history(self.project.effective_root())
        self.history_table.setRowCount(len(history))
        for row, entry in enumerate(history):
            self.history_table.setItem(row, 0, QTableWidgetItem(str(entry.get("date", ""))))
            self.history_table.setItem(row, 1, QTableWidgetItem(str(entry.get("words", ""))))
            self.history_table.setItem(row, 2, QTableWidgetItem(str(entry.get("readability", ""))))
            self.history_table.setItem(row, 3, QTableWidgetItem(_format_value("ttr", entry.get("ttr", 0))))
