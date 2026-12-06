"""Dựng bài báo Word từ paper/noi_dung.md.

Cú pháp hỗ trợ (tối giản):
  % TITLE: / % SUBTITLE: / % AUTHOR: / % DATE:   khối tiêu đề
  # , ##                                          Heading 1, 2
  - / "  - "                                      gạch đầu dòng cấp 1, 2
  TABLE: <chú thích>  + các dòng | ... |          bảng (dòng 2 là |---|)
  IMAGE: <đường dẫn từ paper/> | <chú thích>      hình rộng 16 cm, chú thích dưới hình
  **đậm**, *nghiêng*, `code`, [CẦN BỔ SUNG...]    định dạng trong dòng
Trong mục "Tài liệu tham khảo", dòng "- [n] ..." thành đoạn thụt treo.

Chạy: D:/venvs/anm-pi/Scripts/python code/build_paper.py [đầu_vào.md] [đầu_ra.docx]
"""
import os
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT, MONO = "Times New Roman", "Consolas"
BODY_PT = 13
INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\[CẦN BỔ SUNG[^\]]*\]|(?<![\w*])\*[^*\s][^*]*?\*(?![\w*]))")


def set_font(run_or_style, name, size=None, bold=None, color=RGBColor(0, 0, 0)):
    f = run_or_style.font
    f.name = name
    if size:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if color is not None:
        f.color.rgb = color
    el = run_or_style.element if hasattr(run_or_style, "element") else run_or_style._element
    rpr = el.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(a), name)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rfonts.attrib.pop(qn(a), None)


def add_inline(par, text, size=None, bold_all=False):
    for tok in INLINE.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            r = par.add_run(tok[2:-2]); set_font(r, FONT, size, True)
        elif tok.startswith("`"):
            r = par.add_run(tok[1:-1]); set_font(r, MONO, (size or BODY_PT) - 2, bold_all or None)
        elif tok.startswith("[CẦN BỔ SUNG"):
            r = par.add_run(tok); set_font(r, FONT, size, True, RGBColor(0xC0, 0x00, 0x00))
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            r = par.add_run(tok[1:-1]); set_font(r, FONT, size, bold_all or None); r.italic = True
        else:
            r = par.add_run(tok); set_font(r, FONT, size, bold_all or None)


def shade(cell, hex_fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_fill)
    tcpr.append(shd)


def add_page_number(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), tag); run._r.append(fc)
        else:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = text; run._r.append(it)
    set_font(run, FONT, 11)


def setup(doc):
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin, sec.right_margin = Cm(3), Cm(2)
    sec.top_margin, sec.bottom_margin = Cm(2), Cm(2)
    st = doc.styles
    normal = st["Normal"]
    set_font(normal, FONT, BODY_PT)
    pf = normal.paragraph_format
    pf.space_before, pf.space_after, pf.line_spacing = Pt(0), Pt(6), 1.3
    for name, size, before in (("Heading 1", 15, 18), ("Heading 2", 13.5, 12)):
        s = st[name]
        set_font(s, FONT, size, True)
        s.font.italic = False
        s.paragraph_format.space_before, s.paragraph_format.space_after = Pt(before), Pt(6)
        s.paragraph_format.keep_with_next = True
        s.paragraph_format.line_spacing = 1.15
    for name in ("List Bullet", "List Bullet 2"):
        set_font(st[name], FONT, BODY_PT)
        st[name].paragraph_format.space_after = Pt(3)
        st[name].paragraph_format.line_spacing = 1.3
    add_page_number(sec)


def add_table(doc, caption, rows):
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.keep_with_next = True
    cap.paragraph_format.space_before = Pt(6)
    m = re.match(r"(Bảng \d+:)(.*)", caption)
    if m:
        r = cap.add_run(m.group(1)); set_font(r, FONT, 12, True)
        add_inline(cap, m.group(2), 12)
    else:
        add_inline(cap, caption, 12)
    def split_row(r):  # tách theo '|' chưa escape; '\|' là ký tự '|' trong ô
        r = r.strip()
        r = r[1:] if r.startswith("|") else r
        r = r[:-1] if r.endswith("|") and not r.endswith("\\|") else r
        return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", r)]

    cells = [split_row(r) for r in rows if not re.match(r"^\|\s*-", r)]
    ncol = len(cells[0])
    size = 11 if ncol <= 4 else (10 if ncol <= 6 else 8.5)
    t = doc.add_table(rows=len(cells), cols=ncol)
    t.style = doc.styles["Table Grid"]
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    usable = Cm(16)
    # độ rộng cột tỷ lệ với độ dài nội dung (căn bậc hai để cột dài không lấn hết)
    weights = [max(6, max(len(r[j]) for r in cells)) ** 0.5 for j in range(ncol)]
    widths = [int(usable * w / sum(weights)) for w in weights]
    # mỗi cột ít nhất đủ chứa từ dài nhất của phần thân bảng (tiêu đề được ngắt ở dấu '-'; không ngắt giữa tên phòng thủ); phần thiếu lấy bớt từ các cột rộng
    char_w = Cm(0.019 * size)
    need = [int(char_w * max(len(w) for r in cells[1:] for w in (r[j].replace("**", "").split() or [""])) + Cm(0.35))
            for j in range(ncol)]
    need = [min(n, int(usable * 0.3)) for n in need]  # từ quá dài (tên file) thì cho ngắt
    short = sum(max(0, need[j] - widths[j]) for j in range(ncol))
    spare = sum(max(0, widths[j] - need[j]) for j in range(ncol))
    take = min(short, spare)  # nếu không đủ chỗ thì chia phần có được
    if take:
        widths = [widths[j] + int((need[j] - widths[j]) * take / short) if widths[j] < need[j]
                  else widths[j] - int((widths[j] - need[j]) * take / spare) for j in range(ncol)]
    for row in t.rows:  # không cắt đôi một hàng khi sang trang
        trpr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true"); trpr.append(cs)
    for i, row in enumerate(cells):
        for j, txt in enumerate(row):
            c = t.cell(i, j)
            c.width = widths[j]
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.1
            p.paragraph_format.keep_with_next = i < len(cells) - 1  # giữ bảng liền một khối nếu vừa trang
            if i == 0:
                shade(c, "D9E2F3")
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                add_inline(p, txt, size, bold_all=True)
            else:
                if re.fullmatch(r"[\d.,–\-−+†‡% ]+", txt.replace("**", "")):
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                add_inline(p, txt, size)
    # lặp hàng tiêu đề khi bảng sang trang
    trpr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trpr.append(th)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_image(doc, rel_path, caption=""):
    """Chèn hình rộng bằng vùng chữ, chú thích đặt dưới hình."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(os.path.join(PROJECT, "paper", rel_path), width=Cm(16))
    if caption:
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_after = Pt(8)
        m = re.match(r"(Hình \d+:)(.*)", caption)
        if m:
            r = cap.add_run(m.group(1)); set_font(r, FONT, 12, True)
            add_inline(cap, m.group(2), 12)
        else:
            add_inline(cap, caption, 12)


def build(src, dst):
    doc = Document()
    setup(doc)
    meta, lines = {}, open(src, encoding="utf-8").read().splitlines()
    i, in_refs = 0, False
    while i < len(lines) and lines[i].startswith("%"):
        k, v = lines[i][1:].split(":", 1)
        meta[k.strip()] = v.strip()
        i += 1
    for key, size, bold, after in (("TITLE", 17, True, 10), ("SUBTITLE", 13, False, 4),
                                   ("AUTHOR", 13, False, 2), ("DATE", 12, False, 14)):
        if key in meta:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(after)
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(meta[key]); set_font(r, FONT, size, bold)
            if key == "SUBTITLE":
                r.italic = True
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1; continue
        if line.startswith("# "):
            in_refs = "Tài liệu tham khảo" in line
            doc.add_heading(line[2:].strip(), level=1)
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=2)
        elif line.startswith("TABLE:"):
            caption, rows = line[6:].strip(), []
            i += 1
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i]); i += 1
            add_table(doc, caption, rows)
            continue
        elif line.startswith("IMAGE:"):
            add_image(doc, *[x.strip() for x in line[6:].split("|", 1)])
        elif in_refs and line.startswith("- ["):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.9)
            p.paragraph_format.first_line_indent = Cm(-0.9)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.15
            add_inline(p, line[2:], 11.5)
        elif line.startswith("  - "):
            add_inline(doc.add_paragraph(style="List Bullet 2"), line[4:])
        elif line.startswith("- "):
            add_inline(doc.add_paragraph(style="List Bullet"), line[2:])
        elif line.startswith("  ") and line.strip().startswith("`"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1.6)
            add_inline(p, line.strip())
        else:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            if line.strip().startswith("`") and line.strip().endswith("`"):
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_inline(p, line.strip())
        i += 1
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    doc.save(dst)
    return dst


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PROJECT, "paper", "noi_dung.md")
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(PROJECT, "paper", "BaiBao_TaiLap_v1.docx")
    print(build(src, dst))
