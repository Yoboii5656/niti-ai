"""Build PROJECT.docx from PROJECT.md, embedding the architecture PNG inline."""
import os
import re
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, "PROJECT.md")
PNG = os.path.join(ROOT, "docs", "architecture.png")
OUT = os.path.join(ROOT, "PROJECT.docx")

doc = Document()

# Base style
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(11)

MONO = "Consolas"
ACCENT = RGBColor(0x4F, 0x46, 0xE5)


def add_code_block(lines):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.2)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run("\n".join(lines))
    run.font.name = MONO
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)


def add_table_rows(rows):
    # rows: list of list[str]; first row is header
    cols = len(rows[0])
    t = doc.add_table(rows=0, cols=cols)
    t.style = "Light Grid Accent 1"
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j in range(cols):
            text = row[j] if j < len(row) else ""
            text = re.sub(r"`([^`]*)`", r"\1", text)
            text = re.sub(r"\*\*([^*]*)\*\*", r"\1", text)
            cells[j].text = text
            for par in cells[j].paragraphs:
                for r in par.runs:
                    r.font.size = Pt(9.5)
                    if i == 0:
                        r.font.bold = True


def add_inline(paragraph, text):
    # handle **bold**, `code`, [label](url) and plain
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)  # drop image md (handled separately)
    tokens = re.split(r"(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            r = paragraph.add_run(tok[2:-2])
            r.font.bold = True
        elif tok.startswith("`") and tok.endswith("`"):
            r = paragraph.add_run(tok[1:-1])
            r.font.name = MONO
            r.font.size = Pt(10)
        elif tok.startswith("[") and "](" in tok:
            m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", tok)
            r = paragraph.add_run(m.group(1))
            r.font.color.rgb = ACCENT
        else:
            paragraph.add_run(tok)


with open(MD, "r", encoding="utf-8") as f:
    raw = f.read()

lines = raw.split("\n")
i = 0
in_code = False
code_lines = []
table_buf = []


def flush_table():
    global table_buf
    if table_buf:
        rows = []
        for r in table_buf:
            cells = [c.strip() for c in r.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-+:?", c.strip()) for c in cells):
                continue  # separator row
            rows.append(cells)
        if rows:
            add_table_rows(rows)
        table_buf = []


while i < len(lines):
    line = lines[i]

    # code fences
    if line.strip().startswith("```"):
        if in_code:
            add_code_block(code_lines)
            code_lines = []
            in_code = False
        else:
            flush_table()
            in_code = True
        i += 1
        continue
    if in_code:
        code_lines.append(line)
        i += 1
        continue

    # tables
    if line.strip().startswith("|") and line.strip().endswith("|"):
        table_buf.append(line)
        i += 1
        continue
    else:
        flush_table()

    # image -> embed PNG
    if re.match(r"!\[[^\]]*\]\([^)]*architecture\.svg\)", line.strip()) or \
       re.match(r"!\[[^\]]*\]\([^)]*architecture\.png\)", line.strip()):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(PNG, width=Inches(6.3))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cr = cap.add_run("Figure: Niti AI high-level architecture")
        cr.font.italic = True
        cr.font.size = Pt(9)
        i += 1
        continue

    # headings
    if line.startswith("# "):
        doc.add_heading(line[2:].strip(), level=0)
    elif line.startswith("## "):
        doc.add_heading(re.sub(r"^\d+\.\s*", "", line[3:].strip()), level=1)
    elif line.startswith("### "):
        doc.add_heading(line[4:].strip(), level=2)
    elif line.strip() == "---":
        pass
    elif line.strip().startswith(">"):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.3)
        r = p.add_run(line.strip().lstrip(">").strip())
        r.font.italic = True
        r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    elif re.match(r"^\s*[-*]\s+", line):
        content = re.sub(r"^\s*[-*]\s+", "", line)
        p = doc.add_paragraph(style="List Bullet")
        add_inline(p, content)
    elif re.match(r"^\s*\d+\.\s+", line):
        content = re.sub(r"^\s*\d+\.\s+", "", line)
        p = doc.add_paragraph(style="List Number")
        add_inline(p, content)
    elif line.strip() == "":
        pass
    else:
        p = doc.add_paragraph()
        add_inline(p, line)

    i += 1

flush_table()
if code_lines:
    add_code_block(code_lines)

doc.save(OUT)
print("Saved:", OUT)
