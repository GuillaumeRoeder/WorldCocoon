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
    """Extrait le contenu du <body> d'un fragment HTML Qt (nettoie les commentaires StartFragment/EndFragment).
    Les tabulations (indentations de dialogues/paragraphes) sont converties en espaces insécables AVANT le
    round-trip QTextDocument, sinon setHtml les collapse et elles disparaissent de l'export."""
    doc = QTextDocument()
    doc.setHtml((html or "<p></p>").replace("\t", "&nbsp;" * 4))
    fragment = QTextDocumentFragment(doc).toHtml()
    match = re.search(r"<body[^>]*>(.*)</body>", fragment, re.DOTALL)
    body = match.group(1) if match else fragment
    return body.replace("<!--StartFragment-->", "").replace("<!--EndFragment-->", "")


def delimiter_html(node: dict, delimiter: dict | None = None) -> str:
    """Retourne le HTML du délimiteur inséré avant le contenu d'un node lors de la compilation :
    « title » = titre du node en Heading 1 (défaut), « space » = N espaces insécables (count),
    « custom » = texte libre avec espaces avant/après optionnels, « none » = aucun délimiteur."""
    kind = (delimiter or {}).get("type", "title")
    if kind == "none":
        return ""
    if kind == "space":
        count = max(1, int(delimiter.get("count", 3)))
        return f"<p>{'&nbsp;' * count}</p>"
    if kind == "custom":
        text = escape(str(delimiter.get("text", "")))
        if delimiter.get("space_before"):
            text = "&nbsp;" + text
        if delimiter.get("space_after"):
            text = text + "&nbsp;"
        return f"<p>{text}</p>"
    return f"<h1>{escape(node.get('title') or '')}</h1>"


def build_manuscript(project, overrides: dict | None = None, delimiter: dict | None = None) -> QTextDocument:
    """Construit le QTextDocument du manuscrit : un délimiteur par node (titre en Heading 1 par défaut), puis son contenu HTML.

    `overrides` permet d'injecter des contenus non encore écrits sur disque (ex. pending_docs en mode manuel).
    `delimiter` choisit ce qui sépare les nodes (voir `delimiter_html`) : type « title », « space », « custom » ou « none ».
    """
    overrides = overrides or {}
    parts = []
    for node in iter_nodes(project.data["tree"]):
        parts.append(delimiter_html(node, delimiter))
        html = overrides.get(node["id"])
        if html is None:
            html = project.load_document(node["id"])
        parts.append(body_html(html))
    manuscript = QTextDocument()
    # setHtml collapse les espaces : on protège les tabulations (indentations de paragraphes et dialogues)
    # en espaces insécables pour qu'elles survivent à l'export et à l'aperçu
    manuscript.setHtml("".join(parts).replace("\t", "&nbsp;" * 4))
    return manuscript


def apply_uniform_format(manuscript: QTextDocument, family: str | None = None, point_size: float | None = None, alignment=None) -> None:
    """Applique une police uniforme (famille et/ou taille) à tous les caractères et un alignement à tous les blocs."""
    cursor = QTextCursor(manuscript)
    if family or point_size:
        cursor.select(QTextCursor.SelectionType.Document)
        char_format = cursor.charFormat()
        font = char_format.font()
        if family:
            font.setFamily(family)
        if point_size:
            font.setPointSizeF(point_size)
        char_format.setFont(font)
        cursor.setCharFormat(char_format)
    if alignment is not None:
        block = manuscript.begin()
        while block.isValid():
            block_format = block.blockFormat()
            block_format.setAlignment(alignment)
            cursor.setPosition(block.position())
            cursor.setBlockFormat(block_format)
            block = block.next()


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
