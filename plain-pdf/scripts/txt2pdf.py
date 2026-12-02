"""Plain text -> PDF. Courier, A4, page number bottom right, nothing else.

    python txt2pdf.py notes.txt notes.pdf

Rules of the input: max 72 chars per line; the first line is the title (used as PDF metadata);
a line `[[image:/abs/path.png:HEIGHT_PT]]` places a picture at that height, width to scale.
A section header (a line followed by a ---- or ==== line) is never left alone at a page bottom.
"""
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

src, out = sys.argv[1], sys.argv[2]
lines = open(src, encoding="utf-8").read().rstrip("\n").split("\n")
W, H = A4
FONT, SIZE, LEAD = "Courier", 9.2, 12.2
LEFT, TOP, BOTTOM = 56, H - 60, 60
KEEP_WITH_HEADER = 5  # lines that must fit under a header on the same page


def is_image(ln):
    return ln.startswith("[[image:") and ln.endswith("]]")


def height(ln):
    return float(ln[2:-2].split(":")[2]) + 8 if is_image(ln) else LEAD


pages, cur, used = [], [], 0.0
for i, ln in enumerate(lines):
    is_head = i + 1 < len(lines) and lines[i + 1][:3] in ("---", "===") and ln.strip()
    need = height(ln) + (KEEP_WITH_HEADER * LEAD if is_head else 0)
    if cur and used + need > TOP - BOTTOM:
        pages.append(cur)
        cur, used = [], 0.0
    cur.append(ln)
    used += height(ln)
if cur:
    pages.append(cur)

c = canvas.Canvas(out, pagesize=A4)
c.setTitle(lines[0].strip() if lines else out)
for n, page in enumerate(pages, 1):
    y = TOP
    for ln in page:
        if is_image(ln):
            _, path, h = ln[2:-2].split(":")
            h = float(h)
            img = ImageReader(path)
            iw, ih = img.getSize()
            c.drawImage(img, LEFT, y - h + 4, width=h * iw / ih, height=h)
            y -= h + 8
        else:
            c.setFont(FONT, SIZE)
            c.drawString(LEFT, y, ln.replace("\t", "    "))
            y -= LEAD
    c.setFont(FONT, 8)
    c.drawRightString(W - LEFT, 32, f"{n}/{len(pages)}")
    c.showPage()
c.save()
long = [i + 1 for i, ln in enumerate(lines) if not is_image(ln) and len(ln) > 72]
print(out, len(pages), "pages" + (f"; lines over 72 chars: {long}" if long else ""))
