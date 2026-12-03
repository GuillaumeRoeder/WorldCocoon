"""Moteur de recherche/remplacement 100 % local (v1.6) : positions dans un texte brut, recherche dans les
documents du manuscrit (nodes) et les contenus des wikinodes, remplacement dans le HTML d'un document
sans toucher aux balises (via QTextDocument). Testable hors UI."""

import re
from typing import Iterator

from PySide6.QtGui import QTextCursor, QTextDocument

from .manuscript import iter_nodes
from .stats import html_to_text

EXCERPT_RADIUS = 48


def find_positions(text: str, query: str, case_sensitive: bool = False) -> list:
    """Retourne la liste des (start, end) des occurrences de `query` dans `text` (insensible à la casse par défaut)."""
    if not query or not text:
        return []
    flags = 0 if case_sensitive else re.IGNORECASE
    return [(m.start(), m.end()) for m in re.finditer(re.escape(query), text, flags)]


def excerpt_around(text: str, start: int, end: int, radius: int = EXCERPT_RADIUS) -> str:
    """Extrait un aperçu autour d'un match : `radius` caractères de contexte, sauts de ligne aplatis, « … » aux bords."""
    lo = max(0, start - radius)
    hi = min(len(text), end + radius)
    snippet = text[lo:hi].replace("\n", " ").strip()
    prefix = "…" if lo > 0 else ""
    suffix = "…" if hi < len(text) else ""
    return f"{prefix}{snippet}{suffix}"


def _iter_wiki(nodes: list) -> Iterator[dict]:
    """Itère sur tous les wikinodes de l'arborescence en profondeur d'abord."""
    for node in nodes:
        yield node
        yield from _iter_wiki(node.get("children", []))


def search_nodes(project, query: str, pending: dict | None = None, case_sensitive: bool = False) -> list:
    """Cherche `query` dans tous les documents du manuscrit (hors corbeille).

    `pending` = documents non encore écrits (mode manuel). Retourne une liste de dicts
    {id, title, count, excerpt} (extrait autour de la première occurrence), un par node touché.
    """
    results = []
    pending = pending or {}
    for node in iter_nodes(project.data.get("tree", [])):
        html = pending.get(node["id"])
        if html is None:
            html = project.load_document(node["id"])
        text = html_to_text(html)
        positions = find_positions(text, query, case_sensitive)
        if positions:
            start, end = positions[0]
            results.append(
                {
                    "id": node["id"],
                    "title": node.get("title") or "",
                    "count": len(positions),
                    "excerpt": excerpt_around(text, start, end),
                }
            )
    return results


def search_wiki_nodes(project, query: str, case_sensitive: bool = False) -> list:
    """Cherche `query` dans les contenus (rich text) de tous les wikinodes (hors corbeille wiki).

    Retourne une liste de dicts {id, title, count, excerpt}, un par wikinode touché.
    """
    results = []
    for node in _iter_wiki(project.data.get("wiki", [])):
        text = html_to_text(node.get("content") or "")
        positions = find_positions(text, query, case_sensitive)
        if positions:
            start, end = positions[0]
            results.append(
                {
                    "id": node["id"],
                    "title": node.get("title") or "",
                    "count": len(positions),
                    "excerpt": excerpt_around(text, start, end),
                }
            )
    return results


def replace_in_html(html_text: str, query: str, replacement: str, case_sensitive: bool = False) -> tuple:
    """Remplace toutes les occurrences de `query` par `replacement` dans un fragment HTML.

    Le remplacement passe par QTextDocument (texte uniquement, jamais les balises/attributs).
    Retourne (nouveau_html, nombre de remplacements).
    """
    if not query:
        return html_text or "", 0
    doc = QTextDocument()
    doc.setHtml(html_text or "")
    flags = QTextDocument.FindFlag(0)
    if case_sensitive:
        flags |= QTextDocument.FindFlag.FindCaseSensitively
    count = 0
    cursor = doc.find(query, 0, flags)
    while not cursor.isNull():
        cursor.insertText(replacement)
        count += 1
        cursor = doc.find(query, cursor, flags)
    return doc.toHtml(), count


def replace_in_documents(project, query: str, replacement: str, pending: dict | None = None, case_sensitive: bool = False) -> dict:
    """Remplace `query` par `replacement` dans tous les documents du manuscrit (hors corbeille).

    `pending` = documents non encore écrits (mode manuel). Retourne {doc_id: (nouveau_html, count)}
    pour les documents effectivement modifiés.
    """
    pending = pending or {}
    changed = {}
    for node in iter_nodes(project.data.get("tree", [])):
        html = pending.get(node["id"])
        if html is None:
            html = project.load_document(node["id"])
        new_html, count = replace_in_html(html, query, replacement, case_sensitive)
        if count:
            changed[node["id"]] = (new_html, count)
    return changed


def word_at_cursor(cursor: QTextCursor) -> str:
    """Retourne le mot sous le curseur (sélection « WordUnderCursor »), ou une chaîne vide."""
    clone = QTextCursor(cursor)
    clone.select(QTextCursor.SelectionType.WordUnderCursor)
    return clone.selectedText().strip()
