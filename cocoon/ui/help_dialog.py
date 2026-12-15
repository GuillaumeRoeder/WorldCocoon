"""Dialogue « Manuel utilisateur » : affiche le guide embarqué (resources/user_guide*.md) avec un rendu Markdown minimal."""

import re
from pathlib import Path

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QTextBrowser, QVBoxLayout

from ..core.i18n import current_language, tr

RESOURCES_DIR = Path(__file__).resolve().parent.parent / "resources"


def guide_path() -> Path:
    """Retourne le chemin du guide utilisateur embarqué selon la langue courante (FR par défaut)."""
    name = "user_guide_en.md" if current_language() == "en" else "user_guide.md"
    path = RESOURCES_DIR / name
    return path if path.exists() else RESOURCES_DIR / "user_guide.md"


def _inline(text: str) -> str:
    """Échappe le HTML puis applique le gras/italique/code en ligne."""
    text = re.sub(r"&", "&amp;", text)
    text = re.sub(r"<", "&lt;", text)
    text = re.sub(r">", "&gt;", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\w)\*([^*]+)\*(?!\w)", r"<i>\1</i>", text)
    return text


def markdown_to_html(md: str, fragment: bool = False) -> str:
    """Convertit un Markdown simple (titres, listes, tableaux, paragraphes) en HTML pour QTextBrowser.
    fragment=True : retourne seulement le contenu interne (sans <html><body>), pour inclusion dans une bulle de chat."""
    lines = md.splitlines()
    out = []
    in_list = False
    in_table = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue  # ligne de séparation du tableau
            if not in_table:
                out.append("<table border='1' cellspacing='0' cellpadding='4'>")
                in_table = True
            out.append("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in cells) + "</tr>")
            continue
        if in_table:
            out.append("</table>")
            in_table = False
        if stripped.startswith("### "):
            out.append(f"<h3>{_inline(stripped[4:])}</h3>")
        elif stripped.startswith("## "):
            out.append(f"<h2>{_inline(stripped[3:])}</h2>")
        elif stripped.startswith("# "):
            out.append(f"<h1>{_inline(stripped[2:])}</h1>")
        elif stripped.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{_inline(stripped[2:])}</li>")
        elif stripped:
            out.append(f"<p>{_inline(stripped)}</p>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append("")
    if in_list:
        out.append("</ul>")
    if in_table:
        out.append("</table>")
    body = "\n".join(out)
    return body if fragment else "<html><body>" + body + "</body></html>"


class HelpDialog(QDialog):
    """Boîte de dialogue du manuel utilisateur : guide embarqué rendu en HTML dans un QTextBrowser."""

    def __init__(self, parent=None):
        """Construit le dialogue et charge le guide de la langue courante."""
        super().__init__(parent)
        self.setWindowTitle(tr("help_guide"))
        self.resize(760, 640)
        layout = QVBoxLayout(self)
        self.browser = QTextBrowser(self)
        self.browser.setOpenLinks(False)
        path = guide_path()
        md = path.read_text(encoding="utf-8") if path.exists() else ""
        self.browser.setHtml(markdown_to_html(md))
        layout.addWidget(self.browser)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)
