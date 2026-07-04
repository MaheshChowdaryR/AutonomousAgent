import os
import re
from datetime import datetime
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "outputs")


def _slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")[:60] or "document"


def _add_section_content(doc: Document, content: str):
    """
    Parses simple pipe-separated table rows and bullet points out of plain
    text content and renders them appropriately in the docx, otherwise adds
    plain paragraphs.
    """
    lines = [line.rstrip() for line in content.split("\n") if line.strip()]

    table_buffer = []

    def flush_table():
        if not table_buffer:
            return
        rows = [
            [cell.strip() for cell in row.split("|") if cell.strip() != ""]
            for row in table_buffer
        ]
        rows = [r for r in rows if r]
        if not rows:
            table_buffer.clear()
            return
        col_count = max(len(r) for r in rows)
        table = doc.add_table(rows=len(rows), cols=col_count)
        table.style = "Light Grid Accent 1"
        for i, row in enumerate(rows):
            for j, cell_text in enumerate(row):
                table.cell(i, j).text = cell_text
        table_buffer.clear()
        doc.add_paragraph()

    for line in lines:
        if "|" in line:
            table_buffer.append(line)
            continue
        else:
            flush_table()

        if line.strip().startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            p.add_run(line.strip()[2:].strip())
        else:
            p = doc.add_paragraph(line.strip())
            p.paragraph_format.space_after = Pt(6)

    flush_table()


def build_docx(doc_type: str, sections: dict, user_request: str) -> str:
    """
    Renders the final sections dict into a polished .docx file.
    Returns the relative path to the saved file.
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    doc = Document()

    # Base font
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    # Title page
    title_paragraph = doc.add_paragraph()
    title_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_paragraph.add_run(doc_type)
    title_run.bold = True
    title_run.font.size = Pt(28)

    subtitle_paragraph = doc.add_paragraph()
    subtitle_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_run = subtitle_paragraph.add_run(
        f"Generated {datetime.now().strftime('%B %d, %Y')}"
    )
    subtitle_run.italic = True
    subtitle_run.font.size = Pt(12)

    doc.add_page_break()

    # Sections
    for title, content in sections.items():
        heading = doc.add_heading(title, level=1)
        _add_section_content(doc, content)
        doc.add_paragraph()

    filename = f"{_slugify(doc_type)}-{datetime.now().strftime('%Y%m%d%H%M%S')}.docx"
    filepath = os.path.join(OUTPUT_DIR, filename)
    doc.save(filepath)

    return os.path.join("outputs", filename)
