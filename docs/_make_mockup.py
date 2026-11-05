"""Render a UI mockup PNG of the Niti AI dark chat interface using Pillow.

No external renderer needed — draws the mock directly so PROJECT.md has a
screenshot-style image that embeds everywhere (GitHub, docx, previewers).
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "ui-mockup.png")

W, H = 1200, 760
SCALE = 2  # supersample for crisp text
img = Image.new("RGB", (W * SCALE, H * SCALE), "#0e0e10")
d = ImageDraw.Draw(img)


def font(size, bold=False, mono=False):
    size *= SCALE
    candidates = (
        ["consolab.ttf", "consola.ttf"] if mono
        else (["seguisb.ttf", "segoeuib.ttf"] if bold else ["segoeui.ttf"])
    )
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def s(*vals):
    return tuple(v * SCALE for v in vals)


def rrect(xy, radius, fill=None, outline=None, width=1):
    d.rounded_rectangle(s(*xy), radius=radius * SCALE, fill=fill,
                        outline=outline, width=width * SCALE)


def rect(xy, fill=None, outline=None, width=1):
    d.rectangle(s(*xy), fill=fill, outline=outline, width=width * SCALE)


def text(xy, msg, fill, size, bold=False, mono=False, anchor="la"):
    d.text(s(*xy), msg, fill=fill, font=font(size, bold, mono), anchor=anchor)


# ---- palette ----
FG = "#ededee"; MUTED = "#a0a0a8"; SUBTLE = "#6a6a72"
BORDER = "#26262a"; BORDER2 = "#35353a"; SURFACE = "#161618"
ELEV = "#19191c"; ACTIVE = "#28282c"; ACCENT = "#6366f1"; AMBER = "#fbbf24"

# ================= Sidebar =================
rect((0, 0, 272, H), fill="#141416")
rect((271, 0, 272, H), fill=BORDER)
# brand
rrect((20, 20, 50, 50), 9, fill=ACCENT)
text((35, 35), "N", "#ffffff", 15, bold=True, anchor="mm")
text((60, 27), "Niti AI", FG, 15, bold=True)
text((60, 42), "SQL assistant", SUBTLE, 10)
# new chat
rrect((16, 66, 256, 106), 8, fill=SURFACE, outline=BORDER2)
text((40, 86), "+", FG, 18, bold=True, anchor="mm")
text((56, 86), "New chat", FG, 13, bold=True, anchor="lm")
# search
rrect((16, 120, 256, 156), 8, fill=ELEV, outline=BORDER)
text((40, 138), "Search conversations", SUBTLE, 12, anchor="lm")
# convs
text((26, 178), "TODAY", SUBTLE, 10, bold=True)
rrect((16, 192, 256, 226), 8, fill=ACTIVE)
text((34, 209), "Top 10 product sales", FG, 12, anchor="lm")
for i, t in enumerate(["Receivables outstanding", "Trial balance summary",
                       "Cash vs credit sales"]):
    text((34, 243 + i * 34), t, MUTED, 12, anchor="lm")
rect((0, 690, 272, 691), fill=BORDER)
text((24, 708), "Check training data", MUTED, 12, anchor="lm")
text((24, 732), "Dark mode", MUTED, 12, anchor="lm")
text((248, 732), "on", SUBTLE, 11, anchor="rm")

# ================= Topbar =================
rect((272, 0, W, 52), fill="#121214")
rect((272, 51, W, 52), fill=BORDER)
text((300, 26), "Top 10 product sales", FG, 14, bold=True, anchor="lm")
text((1160, 26), "Classic UI", SUBTLE, 12, anchor="rm")

# ================= Thread =================
# user
rrect((470, 86, 500, 116), 8, fill=ACTIVE, outline=BORDER)
text((485, 101), "You", FG, 11, bold=True, anchor="mm")
text((512, 93), "You", FG, 12, bold=True, anchor="lm")
text((512, 112), "Show me the top 10 products by total sales value.", FG, 14, anchor="lm")
# ai
rrect((470, 156, 500, 186), 8, fill=ACCENT)
text((485, 171), "N", "#ffffff", 12, bold=True, anchor="mm")
text((512, 163), "Niti AI", FG, 12, bold=True, anchor="lm")
text((512, 182), "Here are the top 10 products by sales value.", FG, 14, anchor="lm")

# SQL block
rrect((512, 200, 1112, 308), 12, fill=SURFACE, outline=BORDER)
rect((512, 202, 1112, 234), fill=ELEV)
text((530, 218), "Generated SQL", MUTED, 11, bold=True, anchor="lm")
sqlf = font(12, mono=True)


def sqltok(x, y, parts):
    cx = x * SCALE
    for word, col in parts:
        d.text((cx, y * SCALE), word, fill=col, font=sqlf)
        cx += d.textlength(word, font=sqlf)


sqltok(530, 250, [("SELECT ", ACCENT), ("item, ", FG), ("SUM", AMBER), ("(amount) ", FG), ("AS total", FG)])
sqltok(530, 268, [("FROM ", ACCENT), ("trn_inventory", FG)])
sqltok(530, 286, [("GROUP BY ", ACCENT), ("item ", FG), ("ORDER BY ", ACCENT), ("total ", FG), ("DESC LIMIT ", ACCENT), ("10;", AMBER)])

# results block
rrect((512, 322, 1112, 512), 12, fill=SURFACE, outline=BORDER)
rect((512, 324, 1112, 356), fill=ELEV)
text((530, 340), "Result", MUTED, 11, bold=True, anchor="lm")
text((1094, 340), "10 rows", SUBTLE, 11, mono=True, anchor="rm")
rect((512, 356, 1112, 386), fill=ELEV)
text((530, 371), "ITEM", MUTED, 10, mono=True, anchor="lm")
text((900, 371), "TOTAL", MUTED, 10, mono=True, anchor="lm")
rows = [("Steel Rod 12mm", "4,82,300"), ("Cement OPC 53", "3,91,150"),
        ("PVC Pipe 4in", "2,74,900"), ("Paint Enamel", "1,96,420"),
        ("Tile Vitrified", "1,58,775")]
for i, (a, b) in enumerate(rows):
    yy = 404 + i * 22
    text((530, yy), a, FG, 12, mono=True, anchor="lm")
    text((900, yy), b, FG, 12, mono=True, anchor="lm")
    rect((512, yy + 11, 1112, yy + 12), fill=BORDER)

# ================= Composer =================
rrect((470, 688, 1112, 740), 16, fill=SURFACE, outline=BORDER2)
text((494, 714), "Ask anything about your database…", SUBTLE, 14, anchor="lm")
rrect((1066, 696, 1102, 732), 10, fill=ACCENT)
text((1084, 714), "↑", "#ffffff", 16, bold=True, anchor="mm")

img = img.resize((W, H), Image.LANCZOS)
img.save(OUT)
print("Saved:", OUT)
