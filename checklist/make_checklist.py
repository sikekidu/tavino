#!/usr/bin/env python3
"""1688 Bait-Price Checklist PDF v2 — table-first, report standard.
Data: Tavino KB, 1,301 sampled shops / 2,684 listings, 16 categories in depth (Jan 2027); price-band table shows original 7."""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit

NAVY = HexColor("#0B2447"); RED = HexColor("#D92632"); INK = HexColor("#1A1A2E")
GREY = HexColor("#5A6472"); LIGHT = HexColor("#EEF2F7"); GOLD = HexColor("#F5A623")
AMBER = HexColor("#E8A13A"); AMBER_BG = HexColor("#FDF3E3"); RED_BG = HexColor("#FDECEC")
GREEN = HexColor("#1E7D46")
W, H = A4
OUT = "/tmp/1688-bait-price-checklist.pdf"
MX = 15*mm; CW = W - 2*MX

def wrap(c, text, font, size, width):
    return simpleSplit(text, font, size, width)

def cell_text(c, text, x, y_top, width, font="Helvetica", size=9.5, leading=12.5, color=INK):
    c.setFont(font, size); c.setFillColor(color)
    y = y_top
    for line in wrap(c, text, font, size, width):
        c.drawString(x, y, line); y -= leading
    return y

def header(c, kicker, title, sub):
    c.setFillColor(NAVY); c.rect(0, H-34*mm, W, 34*mm, fill=1, stroke=0)
    c.setFillColor(RED); c.rect(0, H-36*mm, W, 2*mm, fill=1, stroke=0)
    c.setFillColor(GOLD); c.setFont("Helvetica-Bold", 9)
    c.drawString(MX, H-11*mm, kicker)
    c.setFillColor(white); c.setFont("Helvetica-Bold", 21)
    c.drawString(MX, H-20*mm, title)
    c.setFont("Helvetica", 10); c.setFillColor(HexColor("#B9C6D8"))
    c.drawString(MX, H-27*mm, sub)
    return H-46*mm

def footer(c, page):
    c.setFillColor(GREY); c.setFont("Helvetica", 8)
    c.drawString(MX, 12*mm, "Tavino · tavinosourcing.com · Sampled listing prices, not transaction prices. Claimed is not verified.")
    c.drawRightString(W-MX, 12*mm, str(page))

def table_header(c, y, cols):
    c.setFillColor(NAVY); c.roundRect(MX, y-7*mm, CW, 8*mm, 1.5*mm, fill=1, stroke=0)
    c.setFillColor(white); c.setFont("Helvetica-Bold", 9.5)
    x = MX
    for label, w in cols:
        c.drawString(x+3*mm, y-4.2*mm, label); x += w
    return y-7*mm

c = canvas.Canvas(OUT, pagesize=A4)
c.setTitle("1688 Bait-Price Checklist: 7 Signs a Quote Is Fake — Tavino")
c.setAuthor("Tavino")

y = header(c, "TAVINO · CHINA SOURCING INTELLIGENCE",
           "1688 Bait-Price Checklist",
           "7 signs a quote is fake — built from 1,301 sampled shops / 2,684 listings, 16 categories in depth (table: original 7)")
c.setFillColor(RED); c.roundRect(MX, y-11*mm, CW, 12*mm, 2*mm, fill=1, stroke=0)
c.setFillColor(white); c.setFont("Helvetica-Bold", 11.5)
c.drawString(MX+4*mm, y-7.5*mm, "Verdict first: in equipment categories, most quotes are bait. Check before you chat.")
y -= 18*mm

cols = [("Signal", 52*mm), ("Fail threshold", 62*mm), ("Evidence in our sample", 52*mm), ("Risk", 14*mm)]
y = table_header(c, y, cols)
rows = [
 ("1. Price far below\nthe category band",
  "Under half the credible\nmedian (page 2)",
  "Bait: coffee trailers 97.1%,\nvending 90.2%, claw 89.4%", "HIGH"),
 ("2. Young shop",
  "Under 3 years old +\nbelow-band price",
  "Bait 49.4% (1-2y) vs 31.5%\nonly at 11+ years", "HIGH"),
 ("3. \"Factory direct\"\nis the pitch",
  "No licence entity name\nthat matches the shop",
  "Factory claimants bait\n55.6% vs traders 42.4%", "HIGH"),
 ("4. MOQ = 1",
  "Sticker price quoted at\nMOQ 1, no volume tier",
  "MOQ 1 on 80.6-97.9% of\nsampled listings", "MED"),
 ("5. Repeat-buyer rate\nmissing or perfect",
  "No rate shown, or rate\nwith no history behind it",
  "Rate captured for 92.5%\nof sampled shops", "MED"),
 ("6. Certificates\nclaimed, not shown",
  "\"We have CE\" with no\ncertificate number",
  "Only 18.0% of shops show\na verifiable cert number", "HIGH"),
 ("7. Spec shrinks\nwhen you ask",
  "No single all-in price\nagainst a written spec",
  "Vagueness is how bait\nquotes survive", "MED"),
]
for i, (sig, thr, ev, risk) in enumerate(rows):
    rh = 25*mm
    if i % 2 == 0:
        c.setFillColor(LIGHT); c.rect(MX, y-rh, CW, rh, fill=1, stroke=0)
    x = MX
    for j, txt in enumerate([sig, thr, ev]):
        font = "Helvetica-Bold" if j == 0 else "Helvetica"
        col = NAVY if j == 0 else INK
        cell_text(c, txt, x+3*mm, y-6*mm, cols[j][1]-5*mm, font=font, size=9.5, leading=12.5, color=col)
        x += cols[j][1]
    badge = RED if risk == "HIGH" else AMBER
    c.setFillColor(badge); c.roundRect(x+1*mm, y-13*mm, 12*mm, 6.5*mm, 1.5*mm, fill=1, stroke=0)
    c.setFillColor(white); c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(x+7*mm, y-10.8*mm, risk)
    y -= rh
y -= 6*mm
c.setFillColor(AMBER_BG); c.roundRect(MX, y-16*mm, CW, 17*mm, 2*mm, fill=1, stroke=0)
cell_text(c, "How to use: score the quote. Two HIGH flags = do not wire a deposit. "
             "One HIGH + any MED = get the written spec, licence name and cert number first (page 3).",
          MX+4*mm, y-6*mm, CW-8*mm, font="Helvetica-Bold", size=10, leading=13.5, color=NAVY)
footer(c, 1); c.showPage()

y = header(c, "PRICE BANDS · SAMPLED DEC 2026",
           "What a credible quote looks like",
           "Compare your quote with the credible median — never with the cheapest listing")
cols2 = [("Category", 56*mm), ("Listings", 28*mm), ("Bait rate", 32*mm), ("Credible median", 40*mm), ("Read", 24*mm)]
y = table_header(c, y, cols2)
cats = [
 ("Coffee trailers", "140", "97.1%", "CNY 50,000 *", "HIGH"),
 ("Vending machines", "146", "90.2%", "CNY 4,100", "HIGH"),
 ("Claw machines", "165", "89.4%", "CNY 1,800", "HIGH"),
 ("Ice-cream machines", "158", "39.0%", "CNY 3,079", "MED"),
 ("Massage chairs", "166", "29.4%", "CNY 1,986", "MED"),
 ("Baby strollers", "172", "22.7%", "CNY 242", "LOW"),
 ("Collectible toys", "162", "19.8%", "CNY 23.3", "LOW"),
]
for i, (name, n, bait, med, read) in enumerate(cats):
    rh = 20*mm
    if i % 2 == 0:
        c.setFillColor(LIGHT); c.rect(MX, y-rh, CW, rh, fill=1, stroke=0)
    vals = [name, n, bait, med]
    x = MX
    for j, v in enumerate(vals):
        font = "Helvetica-Bold" if j in (0, 3) else "Helvetica"
        col = NAVY if j == 0 else (RED if j == 2 and read == "HIGH" else INK)
        c.setFont(font, 11); c.setFillColor(col)
        c.drawString(x+3*mm, y-10*mm, v)
        x += cols2[j][1]
    badge = RED if read == "HIGH" else (AMBER if read == "MED" else GREEN)
    c.setFillColor(badge); c.roundRect(x+1*mm, y-12.5*mm, 12*mm, 6.5*mm, 1.5*mm, fill=1, stroke=0)
    c.setFillColor(white); c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(x+7*mm, y-10.3*mm, read)
    y -= rh
y -= 7*mm
y = cell_text(c, "* Coffee trailers: only 1 of 140 sampled listings sat above the credible floor, so the "
                 "median rests on a single listing — treat it as indicative, not a band. "
                 "Bait rate = share of sampled listings priced below the category's credible floor. "
                 "Medians are computed on credible listings only (wide definition).",
              MX, y, CW, size=9.5, leading=13, color=GREY)
y -= 5*mm
c.setFillColor(RED_BG); c.roundRect(MX, y-22*mm, CW, 23*mm, 2*mm, fill=1, stroke=0)
cell_text(c, "The pattern: the bigger the machine, the faker the sticker. Equipment categories bait at "
             "89-97%; small goods at 20-23%. A quote under half the credible median is not a deal — "
             "the real price appears later, in the chat, the MOQ, or the spec.",
          MX+4*mm, y-6*mm, CW-8*mm, font="Helvetica-Bold", size=10.5, leading=14, color=NAVY)
footer(c, 2); c.showPage()

y = header(c, "BEFORE YOU WIRE A DEPOSIT",
           "5 questions, in writing",
           "A real supplier answers all five in one message. Evasion is the answer.")
qs = [
 ("All-in price?", "Against this exact written spec, at my quantity — one number."),
 ("Licence entity?", "Registered business name on the licence — does it match the shop?"),
 ("Certificate number?", "The number and issuing body, not a photo of a badge."),
 ("What's included?", "Accessories, packaging, spare parts, warranty terms."),
 ("Terms if QC fails?", "Payment terms, production time, and the failure remedy."),
]
for n, (q, a) in enumerate(qs, 1):
    rh = 21*mm
    if n % 2 == 1:
        c.setFillColor(LIGHT); c.rect(MX, y-rh, CW, rh, fill=1, stroke=0)
    c.setFillColor(RED); c.circle(MX+7*mm, y-8.5*mm, 5*mm, fill=1, stroke=0)
    c.setFillColor(white); c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(MX+7*mm, y-10*mm, str(n))
    c.setFont("Helvetica-Bold", 12); c.setFillColor(NAVY)
    c.drawString(MX+16*mm, y-7*mm, q)
    c.setFont("Helvetica", 10.5); c.setFillColor(INK)
    c.drawString(MX+16*mm, y-12.5*mm, a)
    y -= rh
y -= 10*mm
c.setFillColor(NAVY); c.roundRect(MX, y-54*mm, CW, 58*mm, 3*mm, fill=1, stroke=0)
yy = y-13*mm
c.setFillColor(white); c.setFont("Helvetica-Bold", 17)
c.drawString(MX+6*mm, yy, "Check your supplier before you pay"); yy -= 10*mm
yy = cell_text(c, "Run any 1688 quote through 2 free full checks — shop age, factory-vs-trader signals, "
                  "price band vs our trusted reference, red flags. No registration.",
               MX+6*mm, yy, CW-12*mm, size=11, leading=15, color=white)
yy -= 7*mm
c.setFillColor(GOLD); c.setFont("Helvetica-Bold", 14)
c.drawString(MX+6*mm, yy, "tavinosourcing.com/verify/")
c.linkURL("https://tavinosourcing.com/verify/", (MX+6*mm, yy-2*mm, MX+90*mm, yy+5*mm))
footer(c, 3); c.showPage()
c.save()
print("written", OUT)
