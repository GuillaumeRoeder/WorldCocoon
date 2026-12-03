#!/usr/bin/env python3
"""Génère le diagramme de classes SVG de Cocoon (cocoon/resources/diagrams/architecture.svg).

Pure stdlib : lit la structure des classes décrite ci-dessous (CLASSES) et émet un SVG
deux colonnes (core/ à gauche, ui/ à droite) avec les relations principales.
Usage : python3 tools/generate_class_diagram.py
"""

import html
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "cocoon" / "resources" / "diagrams" / "architecture.svg"

# (package, classe, stéréotype, membres)
CLASSES = [
    ("core", "Project", "", ["root, data", "add_node / find / rename", "load_document / save_document", "wiki, characters, glossary", "board: images/frames/texts"]),
    ("core", "storage", "", ["project_file()", "read_document / write_document", "create_project()"]),
    ("core", "manuscript", "", ["iter_nodes()", "build_manuscript()"]),
    ("core", "search", "", ["find_positions()", "search_nodes / search_wiki_nodes", "replace_in_html / replace_in_documents"]),
    ("core", "board", "", ["list_images / add_image / remove_image", "frames: add_frame / set_frame_geom", "texts: add_text / set_text_content"]),
    ("core", "grammar", "", ["grammar_suggestions()"]),
    ("core", "spell", "", ["SpellChecker: check / suggest", "user.dic + glossaire"]),
    ("core", "stats / backup / i18n / recents / prefs / sound / exporters", "modules", ["stats, historique, backups, FR/EN, r\u00e9cents, QSettings, sons, PDF/ODT/DOCX"]),
    ("ui", "MainWindow", "QMainWindow + SearchMixin + BoardMixin", ["tree, editor, side, characters_panel", "find_bar, project_search, btn_board", "menus, barre de statut, Ctrl+S/F/Ctrl+Maj+F"]),
    ("ui", "SearchMixin", "mixin", ["open_find_bar (Ctrl+F)", "toggle_project_search (Ctrl+Maj+F)", "_replace_all_in_project"]),
    ("ui", "BoardMixin", "mixin", ["_open_board (bouton coin droit)"]),
    ("ui", "Editor", "QTextEdit", ["--- \u2192 \u2014, Entr\u00e9e = paragraphe", "autocompl\u00e9tion (glossaire)", "sons de machine"]),
    ("ui", "WordAutocompleter", "", ["popup enfant du viewport", "filtrage dynamique, G n'ins\u00e8re que si visible"]),
    ("ui", "FindBar", "", ["surlignage occurrences + x/y", "remplacer / tout remplacer"]),
    ("ui", "SearchPanel", "", ["r\u00e9sultats cliquables", "tout remplacer (projet)"]),
    ("ui", "BoardDialog", "QDialog", ["BoardView: pan Alt+drag, zoom molette", "BoardItem / BoardFrame / BoardTextItem", "poign\u00e9es resize, G = grouper, cadres titr\u00e9s"]),
    ("ui", "HomePage / SidePanel / CharacterPanel", "QWidget", ["accueil + r\u00e9cents + d\u00e9cor (couche basse)", "notes + wiki + glossaire", "personnages + pastilles"]),
    ("ui", "BaseTree / ProjectTree / WikiTree", "QTreeWidget", ["nodes + corbeille, drag&drop", "pastilles de couleur"]),
    ("ui", "dialogues divers", "", ["CharacterDialog, StickerDialog, BackupDialog, StatsDialog, ProjectOptionsDialog, FormatBar, SpellHighlighter"]),
]

# relations (de, vers, label)
RELATIONS = [
    ("MainWindow", "Editor", ""),
    ("MainWindow", "BaseTree / ProjectTree / WikiTree", ""),
    ("MainWindow", "HomePage / SidePanel / CharacterPanel", ""),
    ("MainWindow", "FindBar", ""),
    ("MainWindow", "SearchPanel", ""),
    ("MainWindow", "BoardDialog", ""),
    ("MainWindow", "SearchMixin", "h\u00e9rite"),
    ("MainWindow", "BoardMixin", "h\u00e9rite"),
    ("SearchMixin", "Project", "core/search"),
    ("BoardDialog", "Project", "core/board"),
    ("Project", "storage", "persistance"),
    ("Project", "search", ""),
    ("Project", "board", ""),
    ("Editor", "WordAutocompleter", ""),
]

CLASS_W = 300
CLASS_TITLE_H = 22
LINE_H = 15
PACK_PAD = 14
PACK_TITLE_H = 26
GAP_X = 80
TOP = 40


def class_height(members):
    return CLASS_TITLE_H + LINE_H * len(members) + 8


def main() -> None:
    # disposition : deux colonnes de packages
    core = [c for c in CLASSES if c[0] == "core"]
    ui = [c for c in CLASSES if c[0] == "ui"]
    col_w = CLASS_W + 2 * PACK_PAD
    x_core = PACK_PAD
    x_ui = x_core + col_w + GAP_X

    def layout(classes, x):
        y = TOP + PACK_TITLE_H
        boxes = {}
        for _pkg, name, stereo, members in classes:
            h = class_height(members)
            boxes[name] = (x + PACK_PAD, y, CLASS_W, h)
            y += h + 12
        return boxes, y

    boxes, y_core = layout(core, x_core)
    boxes.update({})
    boxes_ui, y_ui = layout(ui, x_ui)
    all_boxes = dict(boxes)
    all_boxes.update(boxes_ui)
    height = max(y_core, y_ui) + PACK_PAD + 10
    width = x_ui + col_w + PACK_PAD

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="Helvetica, Arial, sans-serif">',
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="{width/2}" y="24" text-anchor="middle" font-size="18" font-weight="bold" fill="#2a4f7a">Cocoon — diagramme de classes (core = backend sans widgets, ui = widgets Qt)</text>',
        # cadres de packages
        f'<rect x="{PACK_PAD/2}" y="{TOP}" width="{col_w}" height="{y_core - TOP + PACK_PAD}" fill="#f4f7fb" stroke="#3a6ea5" stroke-width="1.5" rx="10"/>',
        f'<text x="{PACK_PAD/2 + 10}" y="{TOP + 18}" font-size="14" font-weight="bold" fill="#3a6ea5">core/ — logique métier, testable hors UI</text>',
        f'<rect x="{x_ui - PACK_PAD/2}" y="{TOP}" width="{col_w}" height="{y_ui - TOP + PACK_PAD}" fill="#fdf6ef" stroke="#e8862e" stroke-width="1.5" rx="10"/>',
        f'<text x="{x_ui - PACK_PAD/2 + 10}" y="{TOP + 18}" font-size="14" font-weight="bold" fill="#e8862e">ui/ — widgets Qt (PySide6)</text>',
    ]
    for _pkg, name, stereo, members in CLASSES:
        x, y, w, h = all_boxes[name]
        title = name + (f"  «{stereo}»" if stereo else "")
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#ffffff" stroke="#555" stroke-width="1.2" rx="6"/>')
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{CLASS_TITLE_H}" fill="#e8eef7" rx="6"/>')
        parts.append(f'<text x="{x + 8}" y="{y + 16}" font-size="12.5" font-weight="bold" fill="#222">{html.escape(title)}</text>')
        for i, m in enumerate(members):
            parts.append(f'<text x="{x + 8}" y="{y + CLASS_TITLE_H + 6 + LINE_H * (i + 1)}" font-size="10.5" fill="#444">{html.escape(m)}</text>')

    def center(name):
        x, y, w, h = all_boxes[name]
        return x + w / 2, y + h / 2

    parts.append('<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#666"/></marker></defs>')
    for a, b, label in RELATIONS:
        if a not in all_boxes or b not in all_boxes:
            continue
        x1, y1 = center(a)
        x2, y2 = center(b)
        parts.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="#666" stroke-width="1.1" marker-end="url(#arr)"/>')
        if label:
            parts.append(f'<text x="{(x1+x2)/2:.0f}" y="{(y1+y2)/2 - 4:.0f}" text-anchor="middle" font-size="9.5" fill="#666" font-style="italic">{html.escape(label)}</text>')
    parts.append("</svg>")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(parts), encoding="utf-8")
    print(f"SVG généré : {OUT} ({width}x{height})")


if __name__ == "__main__":
    main()
