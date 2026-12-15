"""Exports du manuscrit assemblé (QTextDocument) : PDF (QPrinter natif), DOCX (python-docx), ODT (XML zippé généré).
Inclut aussi l'export du glossaire en document dictionnaire (mêmes formats)."""

import zipfile
from xml.sax.saxutils import escape

from PySide6.QtCore import QMarginsF, Qt
from PySide6.QtGui import QFont, QPageLayout, QPageSize, QTextCharFormat, QTextCursor, QTextDocument
from PySide6.QtPrintSupport import QPrinter

from .i18n import tr
from .manuscript import block_runs, iter_blocks


def build_glossary_document(entries: list) -> QTextDocument:
    """Construit le document « dictionnaire » du glossaire : titre en vedette, puis un paragraphe par entrée
    (terme en gras, « : description » si la description n'est pas vide). Les entrées sont supposées triées par l'appelant."""
    doc = QTextDocument()
    cursor = QTextCursor(doc)
    title_format = cursor.blockFormat()
    title_format.setHeadingLevel(1)
    cursor.setBlockFormat(title_format)
    title_char = QTextCharFormat()
    title_char.setFontWeight(QFont.Weight.Bold)
    title_char.setFontPointSize(18)
    cursor.insertText(tr("tab_glossary"), title_char)
    term_char = QTextCharFormat()
    term_char.setFontWeight(QFont.Weight.Bold)
    plain_char = QTextCharFormat()
    avec_description = []
    sans_description = []
    for entry in entries:
        term = str(entry.get("term") or "").strip()
        if not term:
            continue
        description = str(entry.get("description") or "").strip()
        (avec_description if description else sans_description).append((term, description))
    for term, description in avec_description:  # liste des définitions
        cursor.insertBlock()
        block_format = cursor.blockFormat()
        block_format.setHeadingLevel(0)  # seul le titre est une vedette de niveau 1
        cursor.setBlockFormat(block_format)
        cursor.setCharFormat(plain_char)
        cursor.insertText(term, term_char)
        cursor.setCharFormat(plain_char)
        cursor.insertText(f" : {description}")
    if sans_description:  # séparés : une ligne vide, puis la liste des termes sans définition
        cursor.insertBlock()  # ligne vide de séparation
        cursor.insertBlock()
        section_format = cursor.blockFormat()
        section_format.setHeadingLevel(2)
        cursor.setBlockFormat(section_format)
        cursor.setCharFormat(term_char)
        cursor.insertText(tr("glossary_no_description_title"))
        for term, _description in sans_description:
            cursor.insertBlock()
            block_format = cursor.blockFormat()
            block_format.setHeadingLevel(0)
            cursor.setBlockFormat(block_format)
            cursor.setCharFormat(plain_char)
            cursor.insertText(f"• {term}")
    return doc


def export_pdf(manuscript, path: str) -> None:
    """Exporte le manuscrit en PDF A4 via QPrinter (Qt natif)."""
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(path)
    printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    printer.setPageMargins(QMarginsF(20, 20, 20, 20), QPageLayout.Unit.Millimeter)
    manuscript.print_(printer)


def _is_bold(char_format: QTextCharFormat) -> bool:
    """True si le format de caractère est en gras (poids >= Bold)."""
    return int(char_format.font().weight()) >= int(QFont.Weight.Bold)


def _alignment_value(alignment) -> str | None:
    """Traduit l'alignement Qt en valeur ODT/DOCX (« end », « center », « justify ») ou None."""
    if alignment & Qt.AlignmentFlag.AlignRight:
        return "end"
    if alignment & Qt.AlignmentFlag.AlignHCenter:
        return "center"
    if alignment & Qt.AlignmentFlag.AlignJustify:
        return "justify"
    return None


def export_docx(manuscript, path: str) -> None:
    """Exporte le manuscrit en DOCX via python-docx (titres, alignements, gras/italique/souligné, police, taille)."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt

    doc = Document()
    for block in iter_blocks(manuscript):
        paragraph = doc.add_paragraph()
        heading = block.blockFormat().headingLevel()
        if heading:
            paragraph.style = doc.styles[f"Heading {heading}"]
        align = _alignment_value(block.blockFormat().alignment())
        if align == "end":
            paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        elif align == "center":
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif align == "justify":
            paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for text, char_format in block_runs(block):
            if not text:
                continue
            run = paragraph.add_run(text)
            font = char_format.font()
            run.bold = _is_bold(char_format)
            run.italic = font.italic()
            run.underline = font.underline()
            if font.family():
                run.font.name = font.family()
            if font.pointSizeF():
                run.font.size = Pt(font.pointSizeF())
    doc.save(path)


ODT_MIMETYPE = "application/vnd.oasis.opendocument.text"

ODT_STYLES = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<office:document-styles xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"'
    ' xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"'
    ' xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" office:version="1.2">'
    "<office:styles>"
    '<style:default-style style:family="paragraph"><style:text-properties/></style:default-style>'
    '<style:style style:name="Standard" style:family="paragraph"><style:paragraph-properties/></style:style>'
    "</office:styles></office:document-styles>"
)

ODT_MANIFEST = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">'
    '<manifest:file-entry manifest:full-path="/" manifest:media-type="' + ODT_MIMETYPE + '"/>'
    '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
    '<manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/>'
    "</manifest:manifest>"
)


def export_odt(manuscript, path: str) -> None:
    """Exporte le manuscrit en ODT : archive zip générée à la main (mimetype, manifest, content.xml, styles.xml)."""
    auto_styles = []
    body_parts = []
    paragraph_count = 0
    text_count = 0
    for block in iter_blocks(manuscript):
        block_format = block.blockFormat()
        paragraph_count += 1
        style_name = f"P{paragraph_count}"
        align = _alignment_value(block_format.alignment())
        if align:
            auto_styles.append(
                f'<style:style style:name="{style_name}" style:family="paragraph"'
                f' style:parent-style-name="Standard">'
                f'<style:paragraph-properties fo:text-align="{align}"/></style:style>'
            )
        heading = block_format.headingLevel()
        if heading:
            body_parts.append(
                f'<text:h text:outline-level="{heading}" text:style-name="{style_name}">'
                f"{escape(block.text())}</text:h>"
            )
            continue
        spans = []
        for text, char_format in block_runs(block):
            if not text:
                continue
            if char_format is None:
                spans.append(escape(text))
                continue
            text_count += 1
            text_style = f"T{text_count}"
            font = char_format.font()
            properties = []
            if _is_bold(char_format):
                properties.append('fo:font-weight="bold"')
            if font.italic():
                properties.append('fo:font-style="italic"')
            if font.underline():
                properties.append('text:underline-style="solid"')
            if font.family():
                family = font.family().replace('"', "&quot;")
                properties.append(f'fo:font-family="{family}"')
            if font.pointSizeF():
                properties.append(f'fo:font-size="{font.pointSizeF():g}pt"')
            auto_styles.append(
                f'<style:style style:name="{text_style}" style:family="text">'
                f'<style:text-properties {" ".join(properties)}/></style:style>'
            )
            spans.append(f'<text:span text:style-name="{text_style}">{escape(text)}</text:span>')
        body_parts.append(f'<text:p text:style-name="{style_name}">{"".join(spans)}</text:p>')

    content = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"'
        ' xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"'
        ' xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"'
        ' xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" office:version="1.2">'
        f'<office:automatic-styles>{"".join(auto_styles)}</office:automatic-styles>'
        f'<office:body><office:text>{"".join(body_parts)}</office:text></office:body>'
        "</office:document-content>"
    )

    with zipfile.ZipFile(path, "w") as archive:
        info = zipfile.ZipInfo("mimetype")
        info.compress_type = zipfile.ZIP_STORED
        archive.writestr(info, ODT_MIMETYPE)
        archive.writestr("META-INF/manifest.xml", ODT_MANIFEST)
        archive.writestr("content.xml", content)
        archive.writestr("styles.xml", ODT_STYLES)
