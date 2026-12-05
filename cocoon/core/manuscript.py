"""Assemblage du manuscrit complet (QTextDocument) à partir de l'arborescence de nodes, et parcours des blocs/runs."""

import re
from typing import Iterator
from xml.sax.saxutils import escape

from PySide6.QtGui import QTextCursor, QTextDocument, QTextDocumentFragment


def iter_nodes(nodes: list) -> Iterator[dict]:
    """Itère sur tous les nodes de l'arborescence en profondeur d'abord."""
    for node in nodes:
        yield node
        yield from iter_nodes(node.get("children", []))


def body_html(html: str) -> str:
    """Extrait le contenu du <body> d'un fragment HTML Qt (nettoie les commentaires StartFragment/EndFragment)."""
    doc = QTextDocument()
    doc.setHtml(html or "<p></p>")
    fragment = QTextDocumentFragment(doc).toHtml()
    match = re.search(r"<body[^>]*>(.*)</body>", fragment, re.DOTALL)
    body = match.group(1) if match else fragment
    return body.replace("<!--StartFragment-->", "").replace("<!--EndFragment-->", "")


def build_manuscript(project, overrides: dict | None = None) -> QTextDocument:
    """Construit le QTextDocument du manuscrit : titre de chaque node en Heading 1, puis son contenu HTML.

    `overrides` permet d'injecter des contenus non encore écrits sur disque (ex. pending_docs en mode manuel).
    """
    overrides = overrides or {}
    parts = []
    for node in iter_nodes(project.data["tree"]):
        parts.append(f"<h1>{escape(node.get('title') or '')}</h1>")
        html = overrides.get(node["id"])
        if html is None:
            html = project.load_document(node["id"])
        parts.append(body_html(html))
    manuscript = QTextDocument()
    manuscript.setHtml("".join(parts))
    return manuscript


def iter_blocks(doc: QTextDocument) -> Iterator:
    """Itère sur tous les blocs (paragraphes) d'un QTextDocument."""
    block = doc.begin()
    while block.isValid():
        yield block
        block = block.next()


def block_runs(block) -> list:
    """Retourne la liste des runs (texte, QTextCharFormat) d'un bloc, formats identiques fusionnés."""
    text = block.text()
    runs = []
    cursor = QTextCursor(block)
    for pos in range(len(text)):
        cursor.setPosition(block.position() + pos)
        cursor.setPosition(block.position() + pos + 1, QTextCursor.MoveMode.KeepAnchor)
        runs.append((cursor.selectedText(), cursor.charFormat()))
    merged = []
    for chunk, char_format in runs:
        if merged and merged[-1][1] == char_format:
            merged[-1] = (merged[-1][0] + chunk, char_format)
        else:
            merged.append((chunk, char_format))
    return merged


def clean_text_for_editor(text: str, enter_indent: bool = True, remove_blank_lines: bool = False) -> str:
    """Nettoie un texte collé pour correspondre aux réglages de l'éditeur :
    fins de ligne normalisées, espaces de fin de ligne retirés, 3+ sauts de ligne ramenés à un
    paragraphe vide (ou TOUTES les lignes vides retirées si `remove_blank_lines`, pour l'action « nettoyer »),
    et tabulation de retrait en début de chaque paragraphe si `enter_indent`."""
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    out = []
    blank_run = 0
    for line in lines:
        if line == "":
            if remove_blank_lines:
                continue  # ligne vide retirée complètement
            blank_run += 1
            if blank_run <= 1:
                out.append("")
        else:
            blank_run = 0
            if enter_indent and not line.startswith("\t") and out and out[-1] == "":
                line = "\t" + line
            out.append(line)
    return "\n".join(out)
