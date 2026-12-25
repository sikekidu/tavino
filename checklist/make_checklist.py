#!/usr/bin/env python3
"""1688 Bait-Price Checklist PDF — Tavino lead magnet. Data: KB 665 shops / 1,109 listings."""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit

NAVY = HexColor("#0B2447"); RED = HexColor("#D92632"); INK = HexColor("#1A1A2E")
GREY = HexColor("#5A6472"); LIGHT = HexColor("#EEF2F7"); GOLD = HexColor("#F5A623")
W, H = A4
OUT = "/tmp/1688-bait-price-checklist.pdf"

def wrap(c, text, font, size, width):
    return simpleSplit(text, font, size, width)

def para(c, text, x, y, width, font="Helvetica", size=10.5, leading=15, color=INK):
    c.setFont(font, size); c.setFillColor(color)
    for line in wrap(c, text, font, size, width):
        c.drawString(x, y, line); y -= leading
    return y

c = canvas.Canvas(OUT, pagesize=A4)
c.setTitle("1688 Bait-Price Checklist: 7 Signs a Quote Is Fake — Tavino")
c.setAuthor("Tavino")

# ---- Cover ----
c.setFillColor(NAVY); c.rect(0, 0, W, H, fill=1, stroke=0)
c.setFillColor(RED); c.rect(0, H-14*mm, W, 14*mm, fill=1, stroke=0)
c.setFillColor(white); c.setFont("Helvetica-Bold", 11)
c.drawString(18*mm, H-9.5*mm, "TAVINO  ·  CHINA SOURCING INTELLIGENCE")
y = H-55*mm
c.setFont("Helvetica-Bold", 34)
for line in ["1688 Bait-Price", "Checklist"]:
    c.drawString(18*mm, y, line); y -= 14*mm
c.setFillColor(GOLD); c.setFont("Helvetica-Bold", 19)
c.drawString(18*mm, y-2*mm, "7 Signs a Quote Is Fake"); y -= 20*mm
c.setFillColor(white)
y = para(c, "Built from 665 sampled 1688 shops and 1,109 listings across 7 categories in depth. "
            "Every number in this checklist comes from that sample — not from a supplier's sales page.",
         18*mm, y, W-36*mm, size=12, leading=17)
y -= 12*mm
for num, label in [("665", "shops sampled"), ("1,109", "listings checked"), ("7", "categories in depth")]:
    c.setFillColor(RED); c.roundRect(18*mm, y-16*mm, 52*mm, 20*mm, 3*mm, fill=1, stroke=0)
    c.setFillColor(white); c.setFont("Helvetica-Bold", 20); c.drawString(23*mm, y-8*mm, num)
    c.setFont("Helvetica", 9.5); c.drawString(23*mm, y-13.5*mm, label)
    y -= 26*mm
c.setFont("Helvetica", 10); c.setFillColor(HexColor("#B9C6D8"))
c.drawString(18*mm, 22*mm, "tavinosourcing.com  ·  Sampled listing data, not transaction prices. Claimed is not verified.")
c.showPage()

SIGNS = [
 ("1", "The price is far below the category band",
  "In our sample, bait pricing is not rare — it is the norm in equipment categories: 97.1% of sampled "
  "coffee-trailer listings, 90.2% of vending-machine listings and 89.4% of claw-machine listings sat below "
  "the credible price floor. Even in calmer categories (massage chairs 29.4%, ice-cream machines 39.0%) "
  "roughly a third of quotes are bait.",
  "Check: compare the quote with the credible median for the category, not with the cheapest listing. "
  "If it is under half the median, assume the real price appears later — in the chat, in the MOQ, or in the spec."),
 ("2", "The shop is young",
  "Shop age is the single clearest risk signal we found. Bait rate by shop age in the full sample: "
  "1-2 years 49.4%, 3-5 years 52.0%, 6-10 years 47.6% — and only shops aged 11+ years drop clearly, to 31.5%.",
  "Check: a shop under 3 years old quoting below the band is two red flags stacked. Age alone does not "
  "clear a shop either — even 11+ year shops bait about a third of the time."),
 ("3", "\"Factory direct\" is doing the selling",
  "Factory identity is not a trust signal. In our sample, listings claiming factory status had a 55.6% bait "
  "rate — higher than traders at 42.4%. The claim is free to make and 1688 does not verify it for you.",
  "Check: ask for the business licence entity name and see whether it matches the shop. A real factory can "
  "answer that in one message; a trader wearing a factory badge usually changes the subject."),
 ("4", "MOQ = 1 on a wholesale platform",
  "Minimum order quantity of 1 is the norm on sampled 1688 listings (80.6%-97.9% depending on category). "
  "That means the listed price is a retail-style hook, not a wholesale tier — the volume price, if any, "
  "is negotiated after you are already talking.",
  "Check: ask for the price at your real quantity, in writing, with the spec attached. Compare that number "
  "across shops, never the MOQ-1 sticker."),
 ("5", "No repeat-buyer rate, or a suspiciously perfect one",
  "Repeat-buyer rate is displayed for most established shops (we captured it for 92.5% of sampled shops). "
  "A missing rate on a shop claiming years of trading, or a rate with no transaction history behind it, "
  "means the storefront is newer than the story.",
  "Check: read shop age, repeat rate and star-supplier badge together. Any one of them can be dressed up; "
  "all three agreeing is harder to fake."),
 ("6", "Certificates are claimed, not shown",
  "Only 18.0% of sampled shops display a verifiable certificate number. The rest show badge images, "
  "\"certified\" in the title, or nothing. A claimed certificate and a checkable certificate are different things.",
  "Check: ask for the certificate number and the issuing body, then verify it. \"We have CE\" with no number "
  "is a claim, not evidence — price it as no certification."),
 ("7", "The spec shrinks when you ask questions",
  "Bait quotes survive by vagueness: capacity, voltage, materials and included accessories are left open, "
  "so the cheap version is always the one you did not mean. The quote only becomes real when the spec is pinned.",
  "Check: send one written spec — model, capacity, voltage, materials, accessories, packaging — and require "
  "a single all-in price against it. Shops that keep answering around the spec are telling you the answer."),
]

for i in range(0, len(SIGNS), 2):
    y = H-22*mm
    c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 15)
    c.drawString(18*mm, y, "The 7 signs" if i == 0 else "The 7 signs (continued)")
    c.setFillColor(RED); c.rect(18*mm, y-3*mm, 22*mm, 1.2*mm, fill=1, stroke=0)
    y -= 14*mm
    for num, title, body, check in SIGNS[i:i+2]:
        c.setFillColor(RED); c.circle(24*mm, y+1.5*mm, 6*mm, fill=1, stroke=0)
        c.setFillColor(white); c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(24*mm, y-0.5*mm, num)
        c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 14.5)
        c.drawString(34*mm, y, title); y -= 9*mm
        y = para(c, body, 18*mm, y, W-36*mm, size=10.5, leading=14.5)
        y -= 3*mm
        c.setFillColor(LIGHT); 
        lines = wrap(c, check, "Helvetica", 10.5, W-44*mm)
        box_h = len(lines)*14.5 + 8
        c.roundRect(18*mm, y-box_h+10, W-36*mm, box_h, 2.5*mm, fill=1, stroke=0)
        para(c, check, 22*mm, y-2, W-44*mm, size=10.5, leading=14.5, color=NAVY)
        y -= box_h + 14*mm
    c.setFillColor(GREY); c.setFont("Helvetica", 8.5)
    c.drawString(18*mm, 14*mm, "Tavino · 1688 Bait-Price Checklist · tavinosourcing.com")
    c.showPage()

# ---- Final page: 5 questions + CTA ----
y = H-22*mm
c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 15)
c.drawString(18*mm, y, "Before you wire a deposit: 5 questions")
c.setFillColor(RED); c.rect(18*mm, y-3*mm, 22*mm, 1.2*mm, fill=1, stroke=0)
y -= 15*mm
qs = [
 "What is the all-in price against this exact written spec, at my quantity?",
 "What is the registered business entity name on the licence — and does it match the shop?",
 "Can you send the certificate number (not a photo of a badge) for me to verify?",
 "What exactly is included: accessories, packaging, spare parts, warranty terms?",
 "What are the payment terms, production time, and what happens if QC fails?",
]
for n, q in enumerate(qs, 1):
    c.setFillColor(RED); c.setFont("Helvetica-Bold", 12); c.drawString(18*mm, y, f"{n}.")
    y = para(c, q, 26*mm, y, W-44*mm, size=11.5, leading=15.5)
    y -= 5*mm
y -= 6*mm
c.setFillColor(NAVY); c.roundRect(18*mm, y-52*mm, W-36*mm, 56*mm, 4*mm, fill=1, stroke=0)
yy = y-12*mm
c.setFillColor(white); c.setFont("Helvetica-Bold", 16)
c.drawString(24*mm, yy, "Check your supplier before you pay"); yy -= 10*mm
yy = para(c, "Run any 1688 quote through 2 free full checks — shop age, factory-vs-trader signals, "
             "price band vs our trusted reference, red flags. No registration.",
          24*mm, yy, W-48*mm, size=11, leading=15, color=white)
yy -= 6*mm
c.setFillColor(GOLD); c.setFont("Helvetica-Bold", 13)
c.drawString(24*mm, yy, "tavinosourcing.com/verify/")
c.linkURL("https://tavinosourcing.com/verify/", (24*mm, yy-2*mm, 120*mm, yy+5*mm))
c.setFillColor(GREY); c.setFont("Helvetica", 8.5)
c.drawString(18*mm, 14*mm, "Data: Tavino sample of 665 shops / 1,109 listings, 7 categories in depth (Dec 2026). "
                           "Sampled listing prices, not transaction prices.")
c.showPage()
c.save()
print("written", OUT)
