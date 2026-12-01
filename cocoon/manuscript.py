import re
from xml.sax.saxutils import escape

from PySide6.QtGui import QTextCursor, QTextDocument, QTextDocumentFragment


def iter_documents(nodes):
    for node in nodes:
        if node.get("type") == "document":
            yield node
        elif node.get("type") == "folder":
            yield from iter_documents(node.get("children", []))


def body_html(html):
    doc = QTextDocument()
    doc.setHtml(html or "<p></p>")
    fragment = QTextDocumentFragment(doc).toHtml()
    match = re.search(r"<body[^>]*>(.*)</body>", fragment, re.DOTALL)
    body = match.group(1) if match else fragment
    return body.replace("<!--StartFragment-->", "").replace("<!--EndFragment-->", "")


def build_manuscript(project):
    parts = []
    for node in iter_documents(project.data["tree"]):
        parts.append(f"<h1>{escape(node.get('title') or '')}</h1>")
        parts.append(body_html(project.load_document(node["id"])))
    manuscript = QTextDocument()
    manuscript.setHtml("".join(parts))
    return manuscript


def iter_blocks(doc):
    block = doc.begin()
    while block.isValid():
        yield block
        block = block.next()


def block_runs(block):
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
