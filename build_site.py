#!/usr/bin/env python3
"""Build the Tavino static site (GitHub Pages) from the定版 article sources."""
import base64, hashlib, html, os, re, shutil, sys

sys.path.insert(0, '/tmp/sitevenv/lib/python3.12/site-packages')
import glob
for p in glob.glob('/tmp/sitevenv/lib/python*/site-packages'):
    sys.path.insert(0, p)
import markdown
def _safe_copy(src,dst):
    if os.path.exists(src):
        os.makedirs(os.path.dirname(dst),exist_ok=True); shutil.copy(src,dst)

ROOT = os.path.dirname(os.path.abspath(__file__))  # 2027-01-02: build in place (clone-safe)
VA = os.path.expanduser('~/workspace/tavino-verify-agent')
CE = os.path.expanduser('~/workspace/tavino-car-export')
AF = os.path.expanduser('~/workspace/tavino-air-freshener')
BRAND = os.path.expanduser('~/workspace/tavino-brand')
BASE = 'https://tavinosourcing.com'
# 2026-12-22 silva: email-gate (transcript) + playable/games offline but NOT deleted.
# Pages stay live at their URLs; restore = empty this set + re-add nav/footer/home entries.
# 2026-12-25 silva: automation/templates/podcast offline (noindex, out of sitemap/nav), files kept.
OFFLINE_PATHS = {'/youtube-transcript/', '/studio/', '/automation/', '/templates/', '/podcast/'}
# Import-cost guide pages total: 60 sampled categories + 3 equipment guides (2026-12-18). Update when adding guide pages; hub meta uses len(CATEGORIES)+len(EQUIPMENT).
GUIDE_COUNT = 74  # 2027-01-02: +6 KB-expansion equipment guides
BEEHIIV_FORM = '555f4204-f902-49b1-97fd-2a1af6e33046'
# 2026-12-22 silva: email gate incl. weekly-brief Beehiiv form offline, NOT deleted.
# Restore = set True (form id/embed code kept below; Beehiiv account untouched).
BEEHIIV_ENABLED = False
CLARITY_ID = 'zjh5mut81j'
STRIPE_VERIFY_79 = 'https://tavinosourcing.com/deep/'
# Keyword Audit ($59 one-off): Stripe Payment Link NOT yet created (2026-12-27).
# Create in Stripe dashboard (Product: "Keyword Audit Report", $59.00 one-time) and paste the
# buy.stripe.com URL here, then rebuild. While empty, the /keyword-audit/ CTA falls back to email ordering.
STRIPE_KW_AUDIT_59 = 'https://buy.stripe.com/7sY3cubfBco8foofT90kE04'
# Keyword Audit Mini Verdict ($9 one-off): Stripe Payment Link (2026-12-28).
STRIPE_KW_MINI_9 = 'https://buy.stripe.com/aFa5kCgzVfAk0tu36n0kE03'
STRIPE_PLAYBOOK_19 = 'https://buy.stripe.com/7sYfZg4Rd0Fq5NOdL10kE01'
# 2026-12-22 silva: $19 Playbook delisted from site (Kindle/Kobo keep selling).
# CTA links stripped at build end; restore = set True and rebuild. Link kept above.
PLAYBOOK_ENABLED = False
# Book stays on Amazon Kindle/Kobo; ASIN not yet read back (2026-12-22) — no URL invented.
# When silva provides ASIN, set AMAZON_KINDLE_URL and the verify-page line gains its href.
AMAZON_KINDLE_URL = 'https://www.amazon.com/dp/B0HWW7BGSM'
CLARITY = f'''<script type="text/javascript">
    (function(c,l,a,r,i,t,y){{
        c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};
        t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;
        y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);
    }})(window, document, "clarity", "script", "{CLARITY_ID}");
</script>'''

GA4_ID = 'G-N4RMV23P31'
# 2026-12-23 GA4 + funnel events were injected into generated HTML only;
# synced into template 2026-12-24 so a full rebuild cannot drop them.
GA4 = f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA4_ID}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{GA4_ID}")</script>'
FUNNEL_JS = '<script>document.addEventListener("click",function(e){var t=e.target.closest("button,a");if(!t||typeof gtag!=="function")return;var x=(t.id||"")+" "+(t.textContent||"");var ev=null;if(/check/i.test(x)&&!/deep/i.test(x))ev="check_click";else if(/deep/i.test(x))ev="deep_click";else if(/buy|pay|\|\/i.test(x))ev="buy_click";else if(/download.*pdf/i.test(x))ev="pdf_download";if(ev)gtag("event",ev,{page:location.pathname})});new MutationObserver(function(){if(typeof gtag!=="function")return;var p=document.getElementById("paywall");if(p&&p.style.display==="flex"&&!p.dataset.ga){p.dataset.ga=1;gtag("event","paywall_shown")}var r=document.querySelector(".report-modal,.modal-report");if(r&&r.offsetParent&&!r.dataset.ga){r.dataset.ga=1;gtag("event","report_shown")}}).observe(document.body,{subtree:true,attributes:true,attributeFilter:["style","class"]});</script>'
def inject_ga_funnel(txt):
    if GA4_ID not in txt:
        txt = txt.replace('</head>', GA4 + '</head>', 1)
    if 'check_click' not in txt:
        txt = txt.replace('</body>', FUNNEL_JS + '</body>', 1)
    return txt


os.makedirs(ROOT, exist_ok=True)
for d in ['assets/img/a1', 'assets/img/a2', 'assets/img/a3', 'assets/img/a4', 'assets/img/a5', 'assets/img/a6', 'assets/brand', 'assets/img/reports',
          'assets/downloads',
          'verify-1688-supplier', 'us-import-data-buyers', 'chinese-suv-landed-cost', 'custom-car-air-freshener-cost',
          '1688-supplier-red-flags', 'aql-pre-shipment-inspection',
          'who-supplies-americas-plastics', 'who-supplies-americas-furniture',
          'who-supplies-americas-auto-parts', 'who-supplies-americas-lighting', 'thanks']:
    os.makedirs(os.path.join(ROOT, d), exist_ok=True)

# ---------- brand assets ----------
for f in ['avatar.png', 'favicon.ico', 'favicon-32.png']:
    _safe_copy(os.path.join(BRAND, f), os.path.join(ROOT, 'assets/brand', f))

# ---------- shared template pieces ----------

# Critical nav styles inlined into every page <head> (2026-12-15 cache fix):
# external style.css ?v= query strings can be served stale per-page by
# browser/CDN cache, which made the active pill render in three different
# styles on three pages. Inline rules with !important always win over any
# cached external sheet, so a plain refresh is guaranteed unified.
NAV_CRITICAL = """<style id="nav-critical">
.site-nav>a{margin-left:6px!important;font-size:15px!important;font-weight:600!important;line-height:1.2!important;padding:8px 14px!important;border-radius:999px!important;color:#0A2E5F!important;background:transparent!important;text-decoration:none!important;white-space:nowrap!important;box-shadow:none!important;border:none!important}
.site-nav>a:hover{background:rgba(10,46,95,.08)!important;color:#0A2E5F!important;text-decoration:none!important}
.site-nav>a.nav-active{background:#0A2E5F!important;color:#fff!important;font-weight:700!important;text-decoration:none!important;box-shadow:none!important}
.site-nav>a.nav-active:hover{background:#0A2E5F!important;color:#fff!important}
.site-nav>a.nav-verify{background:#F5A623!important;color:#231a00!important;font-weight:700!important;padding:8px 16px!important;border:1.5px solid transparent!important;border-radius:999px!important;margin-left:10px!important}
.site-nav>a.nav-verify:hover{background:#ffb93e!important;color:#231a00!important;text-decoration:none!important}
.site-nav>a.nav-verify.nav-active{background:#0A2E5F!important;color:#fff!important}
.site-nav>a.nav-verify.nav-active:hover{background:#0A2E5F!important;color:#fff!important}
@media (max-width:860px){.site-nav>a{margin:2px 0!important;padding:11px 14px!important;font-size:16px!important;border-radius:12px!important}.site-nav>a.nav-active{background:#0A2E5F!important;color:#fff!important}.site-nav>a.nav-verify{margin:8px 0!important;text-align:center!important}.site-nav>a.nav-verify.nav-active{background:#0A2E5F!important;color:#fff!important}}
</style>"""
def head(title, desc, path, og_img, article=None):
    url = f'{BASE}{path}'
    ld = ''
    if article:
        import json
        ld_obj = {"@context": "https://schema.org", "@type": "Article",
                  "headline": article['headline'], "description": desc,
                  "image": f"{BASE}/{og_img}", "datePublished": article['date'],
                  "dateModified": article.get('modified', article['date']),
                  "author": {"@type": "Organization", "name": "Tavino LLC", "url": f"{BASE}/"},
                  "publisher": {"@type": "Organization", "name": "Tavino LLC", "url": f"{BASE}/"}}
        ld = f'<script type="application/ld+json">{json.dumps(ld_obj)}</script>'
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
{'<meta name="robots" content="noindex,nofollow">' if path in OFFLINE_PATHS else ''}
<link rel="canonical" href="{url}">
<meta property="og:type" content="{'article' if article else 'website'}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/{og_img}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{BASE}/assets/brand/favicon.ico">
<link rel="stylesheet" href="{BASE}/style-20261222c.css">
{NAV_CRITICAL}
{ld}
{CLARITY}
{GA4}
</head>'''

HEADER = f'''<header class="site-header">
<a class="brand" href="{BASE}/"><img src="{BASE}/assets/brand/avatar.png" alt="Tavino logo" width="36" height="36"><span>Tavino</span></a>
<button class="nav-toggle" aria-label="Menu" aria-expanded="false" onclick="var n=document.getElementById('site-nav');var o=n.classList.toggle('open');this.setAttribute('aria-expanded',o)">&#9776;</button>
<nav id="site-nav" class="site-nav">
<a class="nav-link" data-pillar="sourcing" href="{BASE}/topics/">Sourcing</a>
<a class="nav-link" data-pillar="pricing" href="{BASE}/pricing/">Pricing</a>
<a class="nav-verify" data-pillar="verify" href="{BASE}/verify/">Check a quote</a>
<span class="search-wrap"><input id="site-search" class="site-search-input" type="search" placeholder="Search categories, guides, tools…" aria-label="Search Tavino" autocomplete="off"><span id="search-results" class="search-results" hidden></span></span>
</nav>
</header>'''

SUBSCRIBE = f'''<section class="subscribe-quiet">
<p>If this was useful — one free China brief a week: trends, prices, policy and the new research:</p>
<script async src="https://subscribe-forms.beehiiv.com/v3/loader.js" data-beehiiv-form="{BEEHIIV_FORM}"></script>
</section>''' if BEEHIIV_ENABLED else ''

def datapack_block(pack_file, pack_desc):
    if not BEEHIIV_ENABLED:
        return ''
    return f'''<section class="subscribe-quiet">
<h2 style="color:var(--navy);font-size:20px;margin:0 0 8px">Get the data pack</h2>
<p>{pack_desc}</p>
<p class="small">Subscribe to the free weekly brief and the pack is sent to your inbox automatically. Already subscribed? It is in your welcome email.</p>
<script async src="https://subscribe-forms.beehiiv.com/v3/loader.js" data-beehiiv-form="{BEEHIIV_FORM}"></script>
</section>'''

def clarity_track_script(ep):
    """Clarity custom event for the data-pack claim block on report pages.
    Fires datapack_click_epN on: a click anywhere inside the claim block, a
    click on any direct ZIP download link, and focus entering the embedded
    Beehiiv form (cross-origin iframe — its submit cannot be hooked directly,
    so iframe focus is the closest reliable intent signal)."""
    return f'''<script>
(function(){{
  function fire(){{ if (window.clarity) clarity("event", "datapack_click_{ep}"); }}
  document.addEventListener("click", function(e){{
    if (!e.target.closest) return;
    if (e.target.closest('a[href*="/assets/downloads/"]')) {{ fire(); return; }}
    if (e.target.closest("section.subscribe-quiet")) fire();
  }});
  window.addEventListener("blur", function(){{
    setTimeout(function(){{
      var el = document.activeElement;
      if (el && el.tagName === "IFRAME") fire();
    }}, 0);
  }});
}})();
</script>'''


SEARCH_JS = """
<script>
(function(){
  var ALIAS={"香片":"car air freshener","车载香薰":"car air freshener","灯带":"led strip","手机壳":"phone case","宠物":"pet","厨房":"kitchen","瑜伽":"yoga","水杯":"water bottle","背包":"backpack","太阳镜":"sunglasses","墨镜":"sunglasses","手表":"watch","马克杯":"ceramic mug","硅胶":"silicone","发饰":"hair","美甲":"nail","玩具":"toy","渔具":"fishing","露营":"camping","汽配":"car accessories","美容":"beauty","家居":"home decor","蜡烛":"candle","帆布包":"tote bag","充电":"charger power bank","母婴":"baby","圣诞":"christmas","派对":"party","文具":"stationery office","园艺":"gardening","刀具":"knife","厨刀":"knife","炊具":"cookware","床品":"bedding","毛巾":"towel","地毯":"rug","台灯":"lamp","行李箱":"luggage suitcase","钱包":"wallet","帽子":"hat cap","袜子":"socks","运动服":"activewear leggings","瑜伽裤":"leggings","运动鞋":"sneakers shoes","首饰":"jewelry necklace","项链":"necklace jewelry","贴纸":"stickers","包装盒":"packaging boxes mailer","办公":"office","美术":"art paint","自行车":"bicycle","咖啡":"coffee","桌游":"board game","毛绒":"plush","电脑":"computer keyboard mouse","键盘":"keyboard computer","电竞":"gaming controller","手柄":"controller gaming","智能家居":"smart home plug","太阳能":"solar","充电宝":"power bank","耳机":"earbuds","音箱":"speaker bluetooth","按摩":"massage gun","健身":"fitness resistance bands","化妆刷":"makeup brushes","宠物玩具":"pet toys","关税":"tariff duty","验货":"inspection aql","供应商":"supplier verify","计算器":"calculator landed cost"};
  var index=null,loading=false,cbs=[];
  function load(cb){ if(index){cb&&cb();return} if(cb)cbs.push(cb); if(loading)return; loading=true;
    fetch("https://tavinosourcing.com/search-index.json").then(function(r){return r.json()}).then(function(d){index=d;loading=false;cbs.forEach(function(f){f()});cbs=[]}).catch(function(){loading=false}); }
  function expand(q){ var out=q; Object.keys(ALIAS).forEach(function(k){ if(q.indexOf(k)>-1) out+=" "+ALIAS[k]; }); return out; }
  function subseq(needle,hay){ var i=0; for(var j=0;j<hay.length&&i<needle.length;j++){ if(hay[j]===needle[i])i++; } return i===needle.length; }
  function search(q){
    q=q.trim().toLowerCase(); if(q.length<1||!index)return[];
    var terms=expand(q).split(/\s+/).filter(Boolean);
    return index.map(function(it){
      var title=it.title.toLowerCase(), hay=(it.title+" "+it.desc+" "+it.keywords+" "+(it.tag||"")+" "+(it.aliases||"")).toLowerCase(), score=0;
      if(title.indexOf(q)>-1)score+=20;
      if((it.aliases||"").toLowerCase().indexOf(q)>-1)score+=18;
      terms.forEach(function(t){
        if(title.indexOf(t)>-1)score+=6;
        else if((it.aliases||"").toLowerCase().indexOf(t)>-1)score+=5;
        else if(hay.indexOf(t)>-1)score+=2;
        else if(t.length>=3&&subseq(t,title))score+=1;
      });
      if(it.tag==="Category")score+=1;
      return {it:it,score:score};
    }).filter(function(h){return h.score>2}).sort(function(a,b){return b.score-a.score});
  }
  function esc(x){return String(x).replace(/&/g,"&amp;").replace(/</g,"&lt;")}
  document.querySelectorAll(".search-wrap").forEach(function(wrap){
    var input=wrap.querySelector("input"), box=wrap.querySelector(".search-results");
    if(!input||!box)return;
    function render(){
      var q=input.value.trim();
      if(q.length<1){box.hidden=true;box.innerHTML="";return}
      if(!index){load(render);return}
      var hits=search(q).slice(0,8);
      if(!hits.length){box.innerHTML='<a class="sr-item" href="https://tavinosourcing.com/search/?q='+encodeURIComponent(q)+'"><strong>No direct match — see all results</strong><small>Try a category like yoga, earbuds, pet toys, 香片</small></a>';box.hidden=false;return}
      box.innerHTML=hits.map(function(h){return '<a class="sr-item" href="'+h.it.url+'"><span class="sr-tag">'+esc(h.it.tag||"Page")+'</span><strong>'+esc(h.it.title)+'</strong><small>'+esc(h.it.desc)+'</small></a>'}).join("");
      box.hidden=false;
    }
    input.addEventListener("input",render);
    input.addEventListener("focus",function(){load(render)});
    input.addEventListener("keydown",function(e){
      if(e.key==="Enter"){ e.preventDefault();
        var go=function(){ var hits=search(input.value); if(hits.length)window.location.href=hits[0].it.url; else window.location.href="https://tavinosourcing.com/search/?q="+encodeURIComponent(input.value.trim()); };
        if(index)go(); else load(go);
      }
      if(e.key==="Escape")box.hidden=true;
    });
  });
  document.addEventListener("click",function(e){ if(!e.target.closest(".search-wrap")) document.querySelectorAll(".search-results").forEach(function(b){b.hidden=true}); });
  var resultsEl=document.getElementById("search-page-results");
  if(resultsEl){
    var q=new URLSearchParams(location.search).get("q")||"";
    var big=document.getElementById("search-page-input"); if(big)big.value=q;
    load(function(){
      var hits=q?search(q):index.map(function(it){return{it:it,score:0}});
      resultsEl.innerHTML=(q?'<p class="meta">'+hits.length+' result(s) for "'+esc(q)+'"</p>':"")+hits.map(function(h){return '<a class="hub-item" href="'+h.it.url+'"><span class="hub-tag">'+esc(h.it.tag||"Page")+'</span><h3>'+esc(h.it.title)+'</h3><p>'+esc(h.it.desc)+'</p></a>'}).join("");
      if(big)big.addEventListener("input",function(){ var h2=search(big.value); resultsEl.innerHTML=h2.map(function(h){return '<a class="hub-item" href="'+h.it.url+'"><span class="hub-tag">'+esc(h.it.tag||"Page")+'</span><h3>'+esc(h.it.title)+'</h3><p>'+esc(h.it.desc)+'</p></a>'}).join("")||'<p>No matches.</p>'; });
    });
  }
})();
</script>"""


VERIFY_CARD = f'''<section class="verify-card">
<h2>Ordering from a supplier you have never paid?</h2>
<p>Start with 2 free instant checks — shop age, factory-or-trader signal and price band against our sampled library. Need the named shortlist and full report? The deep check is $79, priced against the deposit it protects.</p>
<p><a class="btn btn-amber" href="{BASE}/verify/">Check a supplier — 2 free checks</a></p>
<p style="font-size:14.5px;margin:0"><a href="{STRIPE_VERIFY_79}" style="color:#fff;text-decoration:underline">Deep check with report — $79</a> &middot; <a href="{BASE}/sourcing-service/" style="color:#fff;text-decoration:underline">Full-service sourcing</a> &middot; <a href="mailto:tavinosourcing@proton.me" style="color:#fff;text-decoration:underline">Questions first? Email us</a></p>
</section>'''

CTA_STRIP = f'''<aside class="cta-strip"><span>About to pay a Chinese supplier you have never paid before?</span><span><a href="{BASE}/verify/">2 free supplier checks &rarr;</a> &middot; <a href="{STRIPE_VERIFY_79}">Deep check &mdash; $79</a> &middot; <a href="{BASE}/checklist/">Free bait-price checklist</a></span></aside>'''

def wrap_tables(body_html):
    # Wrap every table in a scroll container; right-align numeric columns.
    def cell_text(c):
        return re.sub(r'<[^>]+>', '', c).strip()
    def is_num(t):
        return bool(re.fullmatch(r'[¥$€]?\s?-?[\d,]+(\.\d+)?\s?(%|x|×)?', t))
    def process(m):
        table = m.group(0)
        rows = re.findall(r'<tr[^>]*>.*?</tr>', table, flags=re.S)
        grid = []
        for r in rows:
            cells = re.findall(r'<t[hd][^>]*>.*?</t[hd]>', r, flags=re.S)
            grid.append(cells)
        if not grid:
            return '<div class="table-wrap">' + table + '</div>'
        ncols = max(len(g) for g in grid)
        num_cols = set()
        for ci in range(ncols):
            vals = [cell_text(g[ci]) for g in grid if ci < len(g)
                    and g[ci].startswith('<td')]
            vals = [v for v in vals if v]
            if len(vals) >= 2 and sum(is_num(v) for v in vals) >= 0.6 * len(vals):
                num_cols.add(ci)
        if num_cols:
            out_rows = []
            for cells in grid:
                new_cells = []
                for ci, c in enumerate(cells):
                    if ci in num_cols and 'class=' not in c.split('>', 1)[0]:
                        c = re.sub(r'^(<t[hd])', r'\1 class="num"', c, count=1)
                    new_cells.append(c)
                out_rows.append(new_cells)
            # rebuild rows in place, preserving thead/tbody structure
            idx = [0]
            def row_repl(rm):
                cells = out_rows[idx[0]]
                idx[0] += 1
                open_tag = re.match(r'<tr[^>]*>', rm.group(0)).group(0)
                return open_tag + ''.join(cells) + '</tr>'
            table = re.sub(r'<tr[^>]*>.*?</tr>', row_repl, table, flags=re.S)
        return '<div class="table-wrap">' + table + '</div>'
    return re.sub(r'<table[^>]*>.*?</table>', process, body_html, flags=re.S)

def with_toc_and_cta(body_html):
    # add ids to h2s, build TOC, insert mid CTA strip
    heads=[]
    def slugify(t):
        t=re.sub(r'<[^>]+>','',t).lower()
        t=re.sub(r'[^a-z0-9]+','-',t).strip('-')
        return t[:60] or 'section'
    seen={}
    def repl(m):
        inner=m.group(1); slug=slugify(inner)
        if slug in seen:
            seen[slug]+=1; slug=slug+'-'+str(seen[slug])
        else:
            seen[slug]=1
        heads.append((slug,re.sub(r'<[^>]+>','',inner).strip()))
        return f'<h2 id="{slug}">{inner}</h2>'
    body=re.sub(r'<h2>(.*?)</h2>',repl,body_html,flags=re.S)
    toc=''
    if len(heads)>=3:
        items=''.join(f'<li><a href="#{slug}">{html.escape(t)}</a></li>' for slug,t in heads)
        toc=f'<nav class="toc"><p class="toc-title">On this page</p><ol>{items}</ol></nav>\n'
    # mid CTA: insert before the h2 closest to the middle
    positions=[m.start() for m in re.finditer(r'<h2 id=',body)]
    if len(positions)>=2:
        pos=positions[len(positions)//2]
        body=body[:pos]+CTA_STRIP+'\n'+body[pos:]
    return toc+wrap_tables(body)

# ---------- Tariff worksheet: fillable tables (2026-12-10) ----------
WS_JS = '''<script>
(function(){
  var tbl=document.getElementById("ws-cost"); if(!tbl)return;
  function num(v){ if(!v)return 0; var n=parseFloat(String(v).replace(/[$,\\s%]/g,"")); return isNaN(n)?0:n; }
  function fmt(n){ return n.toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2}); }
  function calc(){
    [1,2].forEach(function(col){
      var sum=0, any=false;
      tbl.querySelectorAll('input[data-row="cost"][data-col="'+col+'"]').forEach(function(i){
        if(i.value.trim()!=="")any=true; sum+=num(i.value);
      });
      var landed=tbl.querySelector('[data-out="landed"][data-col="'+col+'"]');
      var priceIn=tbl.querySelector('input[data-row="price"][data-col="'+col+'"]');
      var margin=tbl.querySelector('[data-out="margin"][data-col="'+col+'"]');
      var price=priceIn?num(priceIn.value):0;
      if(priceIn&&priceIn.value.trim()!=="")any=true;
      landed.textContent=any?fmt(sum):"\\u2014";
      if(any&&price>0){ var m=price-sum; margin.textContent=fmt(m)+" ("+(m/price*100).toFixed(1)+"%)"; }
      else margin.textContent="\\u2014";
    });
  }
  tbl.addEventListener("input",calc); calc();
})();
</script>'''

def _ws_toolbar(lead, rest):
    return (f'<div class="ws-toolbar"><p><strong>{lead}</strong> {rest}</p>'
            '<button type="button" class="ws-print" onclick="window.print()">Print / Save as PDF</button></div>\n')

def make_worksheet(body_html):
    # Turn the tariff page's two blank tables into fillable inputs.
    # Landed cost = FOB + freight + duty/fee lines (customs value is the
    # duty basis, not an additive line, so it is excluded from the sum).
    sku_ph = ['e.g. SKU-001', '10-digit code', 'A / B / neither',
              'Ex / none', '20% / 10% / exempt', 'date / notice']
    def cell_text(c):
        return re.sub(r'<[^>]+>', '', c).strip()
    def process(m):
        wrap = m.group(0)
        if '<th>SKU</th>' in wrap:
            heads = [cell_text(h) for h in re.findall(r'<th[^>]*>.*?</th>', wrap, flags=re.S)]
            def row_repl(rm):
                cells = re.findall(r'<td[^>]*>.*?</td>', rm.group(0), flags=re.S)
                if not cells:
                    return rm.group(0)
                out = []
                for ci, c in enumerate(cells):
                    if cell_text(c):
                        out.append(c)
                    else:
                        ph = sku_ph[ci] if ci < len(sku_ph) else ''
                        label = heads[ci] if ci < len(heads) else 'worksheet field'
                        out.append(f'<td class="ws-cell"><input class="ws-input" type="text" '
                                   f'placeholder="{ph}" aria-label="{html.escape(label)}"></td>')
                return '<tr>' + ''.join(out) + '</tr>'
            wrap = re.sub(r'<tr[^>]*>.*?</tr>', row_repl, wrap, flags=re.S)
            wrap = wrap.replace('<div class="table-wrap">', '<div class="table-wrap ws-sku">', 1)
            return _ws_toolbar('Fill in your SKUs',
                               '— one row per product, then print or save as PDF.') + wrap
        if 'Scenario 1: Current' in wrap:
            def row_repl(rm):
                row = rm.group(0)
                cells = re.findall(r'<td[^>]*>.*?</td>', row, flags=re.S)
                if len(cells) < 4:
                    return row
                label = cell_text(cells[0]).lower()
                if 'landed cost' in label:
                    kind = 'landed'
                elif 'gross margin' in label:
                    kind = 'margin'
                elif 'selling price' in label:
                    kind = 'price'
                elif label.startswith('customs value'):
                    kind = 'basis'
                else:
                    kind = 'cost'
                out = [cells[0]]
                for ci in (1, 2):
                    c = cells[ci]
                    if cell_text(c) in ('—', '-'):
                        out.append('<td class="ws-dash">—</td>')
                    elif kind in ('landed', 'margin'):
                        out.append(f'<td class="ws-calc" data-out="{kind}" data-col="{ci}">—</td>')
                    else:
                        out.append(f'<td class="ws-cell"><input class="ws-input ws-num" type="text" '
                                   f'inputmode="decimal" placeholder="0.00" data-row="{kind}" '
                                   f'data-col="{ci}" aria-label="{html.escape(cell_text(cells[0]))}, scenario {ci}"></td>')
                out.append(cells[3])
                return '<tr>' + ''.join(out) + '</tr>'
            wrap = re.sub(r'<tr[^>]*>.*?</tr>', row_repl, wrap, flags=re.S)
            wrap = wrap.replace('<table>', '<table id="ws-cost">', 1)
            return _ws_toolbar('Fill in your numbers',
                               '— landed cost and gross margin calculate as you type '
                               '(customs value is the duty basis, not added into landed cost). '
                               'Print or save as PDF when done.') + wrap
        return wrap
    body_html = re.sub(r'<div class="table-wrap">.*?</table></div>', process, body_html, flags=re.S)
    return body_html + '\n' + WS_JS


# ---------- IOR checklist: tickable checks + fillable shipment table (2026-12-10) ----------
IOR_JS = """<script>
(function(){
  var boxes=document.querySelectorAll(".chk-box");
  var count=document.getElementById("chk-count");
  function upd(){
    var done=0; boxes.forEach(function(b){ if(b.checked)done++; });
    if(count)count.textContent=done+"/"+boxes.length+" done";
  }
  boxes.forEach(function(b){ b.addEventListener("change",upd); }); upd();
  var add=document.getElementById("ws-add-shipment");
  var tbl=document.getElementById("ws-shipments");
  if(add&&tbl)add.addEventListener("click",function(){
    var rows=tbl.querySelectorAll("tbody tr");
    var clone=rows[rows.length-1].cloneNode(true);
    clone.querySelectorAll("input").forEach(function(i){ i.value=""; });
    rows[rows.length-1].parentNode.appendChild(clone);
  });
})();
</script>"""

def make_ior_checklist(body_html):
    # 15 markdown task items -> real checkboxes with a done counter.
    n = [0]
    def chk_repl(m):
        n[0] += 1
        return (f'<li class="chk-item"><label class="chk-label">'
                f'<input type="checkbox" class="chk-box" aria-label="Checklist item {n[0]}">'
                f'<span>{m.group(1)}</span></label></li>')
    body_html = re.sub(r'<li>\[ \] (.*?)</li>', chk_repl, body_html, flags=re.S)
    toolbar = ('<div class="ws-toolbar"><p><strong>Tick off each check</strong> '
               f'— <span id="chk-count">0/{n[0]} done</span>. '
               'Print or save as PDF to keep the record with your entry file.</p>'
               '<button type="button" class="ws-print" onclick="window.print()">Print / Save as PDF</button></div>\n')
    body_html = body_html.replace('<ul>\n<li class="chk-item">', toolbar + '<ul>\n<li class="chk-item">', 1)
    # Blank shipment table -> fillable inputs (+ add-row button).
    ship_ph = ['e.g. PO-1042 / B/L no.', 'supplier / PO no.', 'YYYY-MM-DD', 'YYYY-MM-DD',
               'legal entity name', 'Foreign / U.S.', 'own / broker / no', 'legal entity name']
    def cell_text(c):
        return re.sub(r'<[^>]+>', '', c).strip()
    def process(m):
        wrap = m.group(0)
        if '<th>Shipment</th>' not in wrap:
            return wrap
        heads = [cell_text(h) for h in re.findall(r'<th[^>]*>.*?</th>', wrap, flags=re.S)]
        def row_repl(rm):
            cells = re.findall(r'<td[^>]*>.*?</td>', rm.group(0), flags=re.S)
            if not cells:
                return rm.group(0)
            out = []
            for ci, c in enumerate(cells):
                if cell_text(c):
                    out.append(c)
                else:
                    ph = ship_ph[ci] if ci < len(ship_ph) else ''
                    label = heads[ci] if ci < len(heads) else 'shipment field'
                    out.append(f'<td class="ws-cell"><input class="ws-input" type="text" '
                               f'placeholder="{ph}" aria-label="{html.escape(label)}"></td>')
            return '<tr>' + ''.join(out) + '</tr>'
        wrap = re.sub(r'<tr[^>]*>.*?</tr>', row_repl, wrap, flags=re.S)
        wrap = wrap.replace('<div class="table-wrap">', '<div class="table-wrap ws-ship">', 1)
        wrap = wrap.replace('<table>', '<table id="ws-shipments">', 1)
        return (_ws_toolbar('Fill in your open shipments',
                            '— one row per shipment, then print or save as PDF.') + wrap +
                '<button type="button" class="ws-addrow" id="ws-add-shipment">+ Add shipment row</button>\n')
    body_html = re.sub(r'<div class="table-wrap">.*?</table></div>', process, body_html, flags=re.S)
    return body_html + '\n' + IOR_JS

FOOTER = f'''<footer class="site-footer">
<div class="footer-grid">
<div class="footer-col">
<p class="footer-brand">Tavino</p>
<p>China sourcing intelligence — check a 1688 supplier quote before you pay.</p>
<p><button type="button" class="footer-copy copy-email" data-email="tavinosourcing@proton.me" title="Click to copy">tavinosourcing@proton.me \u29c9</button> <a class="cta-mailto" href="mailto:tavinosourcing@proton.me">(mail app)</a></p>
</div>
<div class="footer-col">
<p class="footer-head">Sourcing</p>
<ul>
<li><a href="{BASE}/topics/">Sourcing overview</a></li>
<li><a href="{BASE}/import-cost-guides/">{GUIDE_COUNT} import-cost category guides</a></li>
<li><a href="{BASE}/guides/">Guides &amp; checklists</a></li>
<li><a href="{BASE}/landed-cost-calculator/">Landed cost calculator</a></li>
<li><a href="{BASE}/verify/">Check a supplier quote</a></li>
<li><a href="{BASE}/sourcing-service/">Full-service sourcing — we buy for you</a></li>
<li><a href="{BASE}/1688-supplier-red-flags/">1688 supplier red flags</a></li>
</ul>
</div>
<div class="footer-col">
<p class="footer-head">Tools</p>
<ul>
<li><a href="{BASE}/tools/">Free tools</a></li>
<li><a href="{BASE}/landed-cost-calculator/">Landed cost calculator</a></li>
<li><a href="{BASE}/pricing/">Pricing</a></li>
</ul>
</div>
<div class="footer-col">
<p class="footer-head">Research</p>
<ul>
<li><a href="{BASE}/china-trends/">China trends archive</a></li>
<li><a href="{BASE}/who-supplies-americas-lighting/">The Two-Sided Dossier</a></li>
<li><a href="{BASE}/us-import-data-buyers/">Reading US import data</a></li>
{'<li><a href="#subscribe">Free weekly China brief</a></li>' if BEEHIIV_ENABLED else ''}
</ul>
</div>
</div>
{'''<section class="footer-subscribe" id="subscribe">
<p><strong>One free China brief a week</strong> — trends, prices, policy and new research, in your inbox.</p>
<script async src="https://subscribe-forms.beehiiv.com/v3/loader.js" data-beehiiv-form="''' + BEEHIIV_FORM + '''"></script>
</section>''' if BEEHIIV_ENABLED else ''}
<p class="footer-base">© 2026 Tavino LLC · <a href="{BASE}/support/">Support</a> · <a href="{BASE}/privacy/">Privacy</a> · <a href="{BASE}/terms/">Terms</a> · <a href="https://medium.com/@TavinoLLC">Medium</a> · <a href="https://x.com/Nathonni">X</a> · <a href="https://www.linkedin.com/company/tavinosourcing/">LinkedIn</a></p>
</footer>
{'<script type="text/javascript" async src="https://subscribe-forms.beehiiv.com/attribution.js"></script>' if BEEHIIV_ENABLED else ''}
<script>
document.addEventListener('click',function(e){{var b=e.target.closest('.copy-email');if(!b)return;var email=b.getAttribute('data-email')||'tavinosourcing@proton.me';var done=function(){{var old=b.getAttribute('data-label')||b.textContent;b.setAttribute('data-label',old);b.textContent='Copied \u2713';setTimeout(function(){{b.textContent=old;}},2000);}};if(navigator.clipboard&&navigator.clipboard.writeText){{navigator.clipboard.writeText(email).then(done,function(){{fallback();}});}}else{{fallback();}}function fallback(){{var t=document.createElement('textarea');t.value=email;document.body.appendChild(t);t.select();try{{document.execCommand('copy');}}catch(_){{}}document.body.removeChild(t);done();}}}});
</script>
{SEARCH_JS}
{FUNNEL_JS}
</body>
</html>'''


def cross_doors(current):
    doors = [
        ('sourcing', 'SOURCING', 'China sourcing intelligence',
         'What things cost, who really makes them \u2014 checked before deposits move.', '/topics/'),
    ]
    cards = ''.join(
        f'<a class="cdoor cdoor-{k}" href="{BASE}{u}"><span class="cd-num">{num}</span>'
        f'<h3>{t}</h3><p>{d}</p><span class="cd-go">Enter <span class="cd-arrow">\u2192</span></span></a>'
        for k, num, t, d, u in doors if k != current)
    if not cards:
        return ''
    return ('<section class="bsec cross-sec"><h2>Start with sourcing</h2>'
            '<p class="bsub">Supplier checks and sampled price evidence, before deposits move.</p>'
            f'<div class="crossdoors">{cards}</div></section>')

CSS = '''
:root{--navy:#0A2E5F;--amber:#F5A623;--ink:#1c2733;--paper:#FAF8F5;--mut:#5b6a78;--line:#e5e0d8}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--paper);line-height:1.65}
.site-header{display:flex;justify-content:space-between;align-items:center;max-width:1060px;margin:0 auto;padding:18px 20px}
.brand{display:flex;gap:10px;align-items:center;font-weight:700;font-size:20px;color:var(--navy);text-decoration:none}
.brand img{border-radius:8px}
nav a{margin-left:18px;color:var(--navy);text-decoration:none;font-size:15px}
main{max-width:1060px;margin:0 auto;padding:0 20px 40px}
.hero{text-align:center;padding:38px 10px 8px}
.hero h1{font-size:42px;color:var(--navy);margin:0 0 10px;line-height:1.15}
.hero p.lede{font-size:19px;color:var(--mut);max-width:640px;margin:0 auto 8px}
.subscribe-quiet{max-width:520px;margin:36px auto 0;border-top:1px solid var(--line);padding-top:16px;font-family:system-ui,sans-serif}
.subscribe-quiet p{color:var(--mut);font-size:14px;margin:0 0 6px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:20px;margin:34px 0}
.card{background:#fff;border:1px solid var(--line);border-radius:14px;overflow:hidden;text-decoration:none;color:var(--ink);display:block}
.card img{width:100%;height:170px;object-fit:cover;display:block}
.card div{padding:16px 18px}
.card h3{margin:0 0 6px;color:var(--navy);font-size:18px;line-height:1.35}
.card p{margin:0;color:var(--mut);font-size:14.5px}
.about{max-width:720px;margin:10px auto 0;color:var(--mut);font-size:15.5px}
.about h2{color:var(--navy)}
article{max-width:720px;margin:0 auto;font-family:Georgia,"Times New Roman",serif;font-size:19px}
article h1{font-family:system-ui,sans-serif;font-size:34px;line-height:1.25;color:var(--navy);margin:18px 0 8px}
article .lede{font-size:20px;color:var(--mut);font-style:italic;margin:0 0 20px}
article h2{font-family:system-ui,sans-serif;font-size:24px;color:var(--navy);margin:34px 0 10px;line-height:1.3}
article img{max-width:100%;height:auto;border-radius:10px;margin:14px 0}
article .cover{width:100%;margin:6px 0 18px}
article a{color:var(--navy)}
.meta{font-family:system-ui,sans-serif;font-size:14px;color:var(--mut);margin-bottom:6px}
.more{max-width:720px;margin:30px auto 0;font-family:system-ui,sans-serif}
.more h2{color:var(--navy);font-size:20px}
.more li{margin:6px 0}
.sec-head{display:flex;align-items:baseline;justify-content:space-between;gap:14px;margin:42px 0 2px;border-bottom:3px solid var(--amber);padding-bottom:6px}
.sec-head h2{color:var(--navy);margin:0;font-size:24px}
.sec-head .sec-note{color:var(--mut);font-size:13.5px;white-space:nowrap}
.card .cover-art{background:var(--navy);color:var(--paper);height:170px;display:flex;flex-direction:column;justify-content:center;padding:18px 20px 18px 26px;position:relative;overflow:hidden}
.card .cover-art:before{content:"";position:absolute;left:0;top:0;bottom:0;width:6px;background:var(--amber)}
.cover-art .ca-kicker{display:block;font-size:11.5px;letter-spacing:2.2px;font-weight:700;color:var(--amber);text-transform:uppercase;margin-bottom:6px}
.cover-art .ca-big{display:block;font-size:44px;font-weight:800;line-height:1.05;color:#fff}
.cover-art .ca-line{display:block;font-size:13.5px;color:#c9d4e2;margin-top:7px;line-height:1.45}
.card .ep-tag{display:inline-block;background:var(--amber);color:#231a00;font-size:11.5px;font-weight:700;border-radius:20px;padding:2px 10px;margin-bottom:8px;letter-spacing:.4px}
.card.featured{margin-top:28px}
.card.featured .cover-art{height:250px;padding:26px 32px 26px 38px}
.card.featured .cover-art .ca-big{font-size:66px}
.card.featured .cover-art .ca-line{font-size:15.5px}
.card.featured h3{font-size:25px}
.card.featured p{font-size:15.5px}
@media (max-width:640px){.card.featured .cover-art{height:210px;padding:22px 24px 22px 30px}.card.featured .cover-art .ca-big{font-size:48px}.cover-art .ca-big{font-size:38px}.sec-head .sec-note{white-space:normal}}
.site-footer{border-top:1px solid var(--line);margin-top:44px;padding:22px 20px;text-align:center;color:var(--mut);font-size:14px}
.site-footer a{color:var(--navy)}
@media (max-width:640px){.hero h1{font-size:32px}article{font-size:18px}}
article.report{max-width:880px}
.dossier{font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;font-size:16.5px;line-height:1.65}
.dossier .headline{background:var(--navy);color:#fff;border-radius:14px;padding:22px 24px;margin:24px 0}
.dossier .headline b{color:var(--amber)}
.dossier .headline .big{font-size:21px;line-height:1.5}
.dossier h2{border-bottom:3px solid var(--amber);display:inline-block;padding-bottom:2px}
.dossier table{width:100%;border-collapse:collapse;margin:14px 0;font-size:14.5px;background:#fff}
.dossier th{background:var(--navy);color:#fff;text-align:left;padding:9px 10px}
.dossier td{padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:top}
.dossier .v-bad{color:#b3402a;font-weight:700}
.dossier .v-mid{color:#9a6a00;font-weight:700}
.dossier .v-good{color:#1e7a46;font-weight:700}
.dossier .card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:18px 20px;margin:16px 0}
.dossier .card h3{margin:0 0 6px;color:var(--navy);font-size:18px}
.dossier .tag{display:inline-block;background:var(--amber);color:#231a00;font-size:12px;font-weight:700;border-radius:20px;padding:2px 10px;margin-left:8px;vertical-align:middle}
.dossier .method{background:#fff;border-left:5px solid var(--amber);padding:14px 18px;margin:16px 0;border-radius:0 12px 12px 0}
.dossier .foot{margin-top:40px;color:var(--mut);font-size:13px;border-top:1px solid var(--line);padding-top:14px}
.dossier .muted{color:var(--mut)}
.dossier .small{font-size:13.5px}
@media (max-width:640px){.dossier table{font-size:13px}.dossier td,.dossier th{padding:7px 6px}.dossier .headline .big{font-size:18px}}

/* --- 2026-12-10 redesign phase 1: nav, search, CTA, footer --- */
.site-header{max-width:1180px;gap:16px;position:relative;flex-wrap:wrap}
.site-nav{display:flex;align-items:center;gap:4px;margin-left:auto}
.site-nav>a{margin-left:6px;font-size:15px;font-weight:600;line-height:1.2;padding:8px 14px;border-radius:999px;color:var(--navy);text-decoration:none;white-space:nowrap}
.site-nav>a:hover{background:rgba(10,46,95,.08);color:#0A2E5F;text-decoration:none}
/* current section (2026-12-15 unified): one style for all four pillars — navy pill, white text */
.site-nav>a.nav-active{background:#0A2E5F;color:#fff;font-weight:700;text-decoration:none;box-shadow:none}
.site-nav>a.nav-active:hover{background:#0A2E5F;color:#fff;text-decoration:none}
.nav-verify{background:#F5A623;color:#231a00!important;font-weight:700;padding:8px 16px;border:1.5px solid transparent;border-radius:999px;margin-left:10px!important}
.nav-verify:hover{background:#ffb93e;color:#231a00!important;text-decoration:none!important}
.site-nav>a.nav-verify.nav-active{background:#0A2E5F;color:#fff!important}
.site-nav>a.nav-verify.nav-active:hover{background:#0A2E5F;color:#fff!important}
.nav-toggle{display:none;background:none;border:1px solid var(--line);border-radius:8px;font-size:20px;line-height:1;padding:6px 12px;color:var(--navy);cursor:pointer;margin-left:auto}
.search-wrap{position:relative;margin-left:16px}
#site-search{width:210px;padding:8px 14px;border:1px solid var(--line);border-radius:999px;background:#fff;font-size:14px;color:var(--ink);outline:none}
#site-search:focus{border-color:var(--navy);width:250px;transition:width .2s}
.search-results{position:absolute;right:0;top:calc(100% + 8px);width:min(380px,90vw);background:#fff;border:1px solid var(--line);border-radius:12px;box-shadow:0 16px 40px rgba(10,46,95,.18);z-index:60;overflow:hidden;text-align:left}
.sr-item{display:block;padding:11px 16px;text-decoration:none;border-bottom:1px solid var(--line)}
.sr-item:last-child{border-bottom:none}
.sr-item strong{display:block;color:var(--navy);font-size:14.5px;line-height:1.35}
.sr-item small{display:block;color:var(--mut);font-size:12.5px;line-height:1.4;margin-top:2px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.sr-item:hover{background:#f4f0e8}
.sr-tag{display:inline-block;background:var(--amber);color:#231a00;font-size:10px;font-weight:700;border-radius:20px;padding:1px 8px;margin-bottom:4px;text-transform:uppercase;letter-spacing:.4px}
.big-search{max-width:720px;margin:18px auto 6px}
.big-search input{width:100%;padding:16px 22px;font-size:18px;border:2px solid var(--navy);border-radius:999px;outline:none;background:#fff;color:var(--ink)}
.big-search .search-results{width:100%;left:0;right:auto}
.sr-none{display:block;padding:12px 16px;color:var(--mut);font-size:13.5px}
.hero{padding:56px 10px 18px}
.hero-btns{display:flex;gap:14px;justify-content:flex-start;flex-wrap:wrap;margin-top:26px}
.btn{display:inline-block;padding:13px 28px;border-radius:999px;font-weight:700;font-size:16px;text-decoration:none}
.btn-navy{background:var(--navy);color:#fff}
.btn-navy:hover{background:#0d4a94}
.btn-amber{background:var(--amber);color:#231a00}
.btn-amber:hover{background:#ffb93e}
.cta-strip{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;background:#fff;border:1px solid var(--line);border-left:5px solid var(--amber);border-radius:0 12px 12px 0;padding:16px 20px;margin:30px 0;font-family:system-ui,sans-serif;font-size:15.5px}
.cta-strip a{font-weight:700;white-space:nowrap}
.verify-card{max-width:720px;margin:36px auto 0;background:var(--navy);color:#e8eef6;border-radius:16px;padding:30px 32px;font-family:system-ui,sans-serif}
.verify-card h2{color:#fff;margin:0 0 10px;font-size:23px;line-height:1.3}
.verify-card p{margin:0 0 14px;font-size:15.5px;line-height:1.6}
.verify-card .btn{margin-top:4px}
.summary-box{background:#fff;border:1px solid var(--line);border-left:5px solid var(--navy);border-radius:0 12px 12px 0;padding:18px 22px;margin:0 0 24px}
article .lede.summary-box{font-style:normal;font-size:18px;color:var(--ink);font-family:system-ui,sans-serif;line-height:1.6}
.toc{background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px 22px;margin:0 0 28px;font-family:system-ui,sans-serif}
.toc-title{margin:0 0 8px;font-size:12px;font-weight:700;letter-spacing:2px;text-transform:uppercase;color:var(--amber);color:#9a6a00}
.toc ol{margin:0;padding-left:20px}
.toc li{margin:5px 0;font-size:15px}
.toc a{color:var(--navy);text-decoration:none}
.toc a:hover{text-decoration:underline}
.site-footer{text-align:left;padding:44px 20px 26px}
.footer-grid{display:grid;grid-template-columns:1.7fr 1fr 1fr 1fr;gap:28px;max-width:1060px;margin:0 auto}
.topic-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:18px;margin:26px 0;align-items:stretch}
.topic-card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:20px 22px;text-decoration:none;color:var(--ink);display:flex;flex-direction:column;height:100%;box-sizing:border-box;box-shadow:0 1px 3px rgba(10,46,95,.05)}
.topic-card:hover{border-color:var(--navy);box-shadow:0 10px 26px rgba(10,46,95,.12);transform:translateY(-2px)}
.topic-card h3{margin:0 0 6px;color:var(--navy);font-size:19px;line-height:1.3}
.topic-card p{margin:0;color:var(--mut);font-size:14.5px;line-height:1.55}
.topic-card .topic-meta{display:block;margin-top:auto;padding-top:12px;font-size:13px;font-weight:700;color:#9a6a00}
.footer-brand{font-weight:800;font-size:20px;color:var(--navy);margin:0 0 8px}
.footer-head{font-weight:700;color:var(--navy);margin:0 0 10px;font-size:13px;letter-spacing:1.6px;text-transform:uppercase}
.footer-col ul{list-style:none;margin:0;padding:0}
.footer-col li{margin:7px 0}
.footer-col p{margin:0 0 8px;line-height:1.55}
.footer-subscribe{max-width:560px;margin:36px auto 0;border-top:1px solid var(--line);padding-top:20px;text-align:center}
.footer-subscribe p{margin:0 0 8px;color:var(--ink)}
.footer-base{text-align:center;margin:28px 0 0}
.hub-list{max-width:820px;margin:0 auto}
.hub-list h2{color:var(--navy);margin:38px 0 6px}
.hub-item{display:block;background:#fff;border:1px solid var(--line);border-radius:12px;padding:18px 22px;margin:14px 0;text-decoration:none;color:var(--ink)}
.hub-item:hover{border-color:var(--navy)}
.hub-item h3{margin:0 0 6px;color:var(--navy);font-size:18px;line-height:1.35}
.hub-item p{margin:0;color:var(--mut);font-size:14.5px;line-height:1.55}
.cat-hero{margin:18px 0 8px}.cat-hero img{width:100%;height:auto;border-radius:14px;border:1px solid var(--line);display:block}
.hub-item.has-img{display:flex;gap:18px;align-items:center}.hub-item.has-img img{width:168px;height:112px;object-fit:cover;border-radius:10px;flex:0 0 auto}@media (max-width:620px){.hub-item.has-img{flex-direction:column;align-items:stretch}.hub-item.has-img img{width:100%;height:auto}}
.hub-tag{display:inline-block;background:var(--amber);color:#231a00;font-size:11px;font-weight:700;border-radius:20px;padding:2px 10px;margin-bottom:8px;letter-spacing:.4px;text-transform:uppercase}
@media (max-width:860px){
  .nav-toggle{display:block}
  .site-nav{display:none;width:100%;flex-direction:column;align-items:stretch;padding:10px 0 6px;border-top:1px solid var(--line)}
  .site-nav.open{display:flex}
  .site-nav>a{margin:2px 0;padding:11px 14px;font-size:16px;border-radius:12px}
  .site-nav>a.nav-active{background:#0A2E5F;color:#fff;box-shadow:none}
  .nav-verify{margin:8px 0!important;text-align:center}
  .search-wrap{margin:8px 0 4px}
  #site-search,#site-search:focus{width:100%}
  .search-results{left:0;right:auto;width:100%}
  .footer-grid{grid-template-columns:1fr 1fr}
}
@media (max-width:520px){.footer-grid{grid-template-columns:1fr}.hero{padding-top:36px}}

/* --- 2026-12-10 tables: bordered, navy header, zebra, scroll wrap --- */
.table-wrap{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:22px 0;border:1px solid #d8d2c6;border-radius:12px;background:#fff;box-shadow:0 1px 3px rgba(10,46,95,.07)}
.table-wrap table,article table,.dossier table{width:100%;border-collapse:separate;border-spacing:0;margin:0;background:#fff;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;font-size:15px;line-height:1.55}
.table-wrap th,article th,.dossier th{background:var(--navy);color:#fff;text-align:left;font-weight:700;font-size:14px;letter-spacing:.2px;padding:11px 14px;border-right:1px solid rgba(255,255,255,.18);border-bottom:3px solid var(--amber);vertical-align:bottom}
.table-wrap th:last-child,article th:last-child,.dossier th:last-child{border-right:none}
.table-wrap td,article td,.dossier td{padding:10px 14px;border-bottom:1px solid var(--line);border-right:1px solid var(--line);vertical-align:top}
.table-wrap td:last-child,article td:last-child,.dossier td:last-child{border-right:none}
.table-wrap tbody tr:nth-child(even) td{background:#f7f4ee}
.table-wrap tbody tr:hover td{background:#fdf3df}
.table-wrap tr:last-child td{border-bottom:none}
.table-wrap td:empty{height:40px}
.table-wrap .num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
@media (max-width:640px){
  .table-wrap table{min-width:540px;font-size:13.5px}
  .table-wrap th{padding:9px 10px;font-size:13px}
  .table-wrap td{padding:8px 10px}
}

/* --- 2026-12-10 worksheet: fillable tables + print --- */
.ws-toolbar{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;margin:26px 0 -8px;font-family:system-ui,sans-serif}
.ws-toolbar p{margin:0;font-size:15px;color:var(--mut);max-width:520px}
.ws-toolbar p strong{color:var(--navy)}
.ws-print{background:var(--navy);color:#fff;border:none;border-radius:999px;padding:9px 20px;font-size:14.5px;font-weight:700;cursor:pointer;font-family:system-ui,sans-serif;white-space:nowrap}
.ws-print:hover{background:#0d4a94}
.table-wrap td.ws-cell{padding:6px 8px}
.ws-input{width:100%;min-width:78px;border:1px solid #d8d2c6;border-radius:7px;background:#fffdf6;padding:7px 9px;font:inherit;font-size:14.5px;color:var(--ink);outline:none}
.ws-input:focus{border-color:var(--navy);box-shadow:0 0 0 3px rgba(245,166,35,.35);background:#fff}
.ws-input::placeholder{color:#b6ab97}
.ws-num{text-align:right;font-variant-numeric:tabular-nums}
.ws-calc{text-align:right;font-variant-numeric:tabular-nums;font-weight:700;color:var(--navy);white-space:nowrap}
.ws-dash{text-align:right;color:var(--mut)}
.ws-sku table{min-width:680px}
.ws-ship table{min-width:880px}
.ws-addrow{margin:10px 0 0;background:none;border:1.5px dashed #c9bfa8;color:var(--navy);border-radius:999px;padding:7px 16px;font-size:14px;font-weight:700;cursor:pointer;font-family:system-ui,sans-serif}
.ws-addrow:hover{border-color:var(--navy)}
li.chk-item{list-style:none;margin-left:-1.35em}
.chk-label{display:flex;gap:10px;align-items:flex-start;cursor:pointer}
.chk-box{flex:none;width:19px;height:19px;margin-top:4px;accent-color:var(--navy);cursor:pointer}
.chk-label input:checked+span{color:var(--mut)}
/* --- 2026-12-13 landed cost calculator --- */
.calc-box{background:#fff;border:1px solid var(--line);border-radius:14px;padding:22px 24px;margin:24px 0;font-family:system-ui,sans-serif}
.calc-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px 20px}
.calc-grid label{display:block;font-size:13.5px;font-weight:700;color:var(--navy);margin-bottom:5px}
.calc-grid .hint{font-weight:400;color:var(--mut);font-size:12.5px}
.calc-input{width:100%;border:1px solid #d8d2c6;border-radius:8px;background:#fffdf6;padding:9px 11px;font:inherit;font-size:15.5px;color:var(--ink);outline:none;text-align:right;font-variant-numeric:tabular-nums}
.calc-input:focus{border-color:var(--navy);box-shadow:0 0 0 3px rgba(245,166,35,.35);background:#fff}
.calc-result{background:var(--navy);color:#e8eef6;border-radius:12px;padding:18px 22px;margin:20px 0 4px;display:flex;gap:28px;flex-wrap:wrap}
.calc-result .cr-num{font-size:32px;font-weight:800;color:#fff;line-height:1.15}
.calc-result .cr-lab{font-size:12px;letter-spacing:1.6px;text-transform:uppercase;color:var(--amber);font-weight:700}
.calc-result .cr-sub{font-size:13.5px;color:#c9d4e2}
.calc-bar{display:flex;height:16px;border-radius:8px;overflow:hidden;margin:14px 0 6px;border:1px solid var(--line)}
.calc-bar div{min-width:0}
.calc-legend{font-size:13px;color:var(--mut);font-family:system-ui,sans-serif}
.calc-legend span{display:inline-block;margin:2px 12px 2px 0}
.calc-legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px}
@media (max-width:640px){.calc-grid{grid-template-columns:1fr}.calc-result .cr-num{font-size:26px}}
/* --- 2026-12-14 homepage & guides visual layer --- */
.hero-collage{display:grid;grid-template-columns:repeat(6,1fr);gap:10px;margin:34px auto 6px;max-width:1020px}
.hero-collage a{display:block;border-radius:12px;overflow:hidden;border:1px solid var(--line)}
.hero-collage img{width:100%;height:118px;object-fit:cover;display:block;transition:transform .25s}
.hero-collage a:hover img{transform:scale(1.06)}
@media (max-width:760px){.hero-collage{grid-template-columns:repeat(3,1fr)}.hero-collage img{height:96px}}
.topic-card{padding:0;overflow:hidden}
.topic-card img{width:100%;height:150px;object-fit:cover;display:block}
.topic-card .tc-body{padding:18px 22px 20px;display:flex;flex-direction:column;flex:1}
.topic-card .tc-body p{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.cat-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(220px,100%),1fr));gap:18px;margin:26px 0}
.cat-card{background:#fff;border:1px solid var(--line);border-radius:14px;overflow:hidden;text-decoration:none;color:var(--ink);display:block}
.cat-card:hover{border-color:var(--navy)}
.cat-card img{width:100%;height:150px;object-fit:cover;display:block}
.cat-card div{padding:13px 16px 15px}
.cat-card h3{margin:0 0 4px;color:var(--navy);font-size:16.5px}
.cat-card p{margin:0;color:var(--mut);font-size:13.5px;line-height:1.5}
.guide-hero{margin:16px 0 20px}
.guide-hero img{width:100%;height:auto;max-height:380px;object-fit:cover;border-radius:14px;border:1px solid var(--line);display:block}
.card,.hub-item,.topic-card{transition:border-color .15s,box-shadow .15s,transform .15s}
/* --- 2026-12-15 homepage studio section (LinkedIn alignment) --- */
.studio-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:18px;margin:26px 0;align-items:stretch}
.studio-card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:20px 22px;text-decoration:none;color:var(--ink);display:flex;flex-direction:column;height:100%;box-sizing:border-box;box-shadow:0 1px 3px rgba(10,46,95,.05);transition:border-color .15s,box-shadow .15s,transform .15s}
.studio-card:hover{border-color:var(--navy);box-shadow:0 10px 26px rgba(10,46,95,.12);transform:translateY(-2px)}
.studio-card h3{margin:0 0 6px;color:var(--navy);font-size:19px;line-height:1.3}
.studio-card p{margin:0;color:var(--mut);font-size:14.5px;line-height:1.55}
.studio-card .topic-meta{display:block;margin-top:auto;padding-top:12px;font-size:13px;font-weight:700;color:#9a6a00}
.studio-cta{margin:4px 0 0;color:var(--mut);font-size:15px;line-height:1.6}
.studio-cta a{color:var(--navy);font-weight:700}
@media (max-width:860px){.studio-grid{gap:14px;margin:18px 0}.studio-card{padding:16px 18px}}
.card:hover,.hub-item:hover{box-shadow:0 6px 20px rgba(10,46,95,.10)}
/* --- 2026-12-14 homepage mobile polish (breakpoint 860: covers fold/tablet-narrow; cache-busted css) --- */
@media (max-width:860px){
  main{padding:0 16px 36px}
  main .hero{width:100%;max-width:none;padding:26px 0 4px;text-align:left}
  main .hero h1{font-size:32px;letter-spacing:-.5px;text-align:left}
  main .hero p.lede{width:100%;max-width:none;font-size:16.5px;line-height:1.55;margin:0;text-align:left}
  main .hero-btns{display:flex;gap:10px;margin-top:18px;flex-wrap:nowrap;justify-content:flex-start;width:100%}
  main .hero-btns .btn{flex:1 1 0;padding:13px 6px;font-size:15px;text-align:center;white-space:nowrap}
  main .hero-collage{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin:22px 0 2px;width:100%;max-width:none}
  main .hero-collage a{display:block;overflow:hidden}
  main .hero-collage a:first-child{grid-column:span 2}
  main .hero-collage img{width:100%;height:104px;object-fit:cover;display:block}
  main .hero-collage a:first-child img{height:150px}
  .sec-head{flex-direction:column;align-items:flex-start;gap:2px;margin:34px 0 2px}
  .sec-head h2{font-size:21px}
  .sec-head .sec-note{font-size:12.5px;white-space:normal}
  .topic-grid{gap:14px;margin:18px 0}
  .topic-card{border-left:1px solid var(--line);border-radius:14px}
  .topic-card img{height:112px}
  .topic-card .tc-body{padding:14px 16px 16px}
  .topic-card h3{font-size:17px}
  .cat-strip{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch;gap:12px;margin:18px -16px;padding:2px 16px 10px;scrollbar-width:none}
  .cat-strip::-webkit-scrollbar{display:none}
  .cat-card{flex:0 0 72%;scroll-snap-align:start}
  .cat-card img{height:132px}
  .cat-card div{padding:10px 12px 12px}
  .cat-card h3{font-size:14.5px;line-height:1.3}
  .cat-card p{font-size:12.5px;line-height:1.45}
  .cards{gap:16px;margin:22px 0}
  .card img{height:148px}
  .verify-card{padding:22px 20px}
  .about{font-size:15px}
}


/* --- 2026-12-15 Figma-style homepage: white canvas, four colour doors, motion (brand colours) --- */
.fhero{position:relative;overflow:hidden;text-align:center;padding:72px 24px 40px;margin:6px 0 10px}
.fshape{position:absolute;border-radius:26%;opacity:.9;pointer-events:none;animation:ffloat 7s ease-in-out infinite}
.fshape.s1{width:74px;height:74px;background:#0A2E5F;left:4%;top:16%;transform:rotate(14deg)}
.fshape.s2{width:46px;height:46px;border-radius:50%;background:#F5A623;right:7%;top:12%;animation-delay:-2s}
.fshape.s3{width:34px;height:34px;background:#14665A;left:11%;bottom:14%;animation-delay:-4s}
.fshape.s4{width:56px;height:56px;border-radius:50%;background:#B5502F;right:4%;bottom:20%;animation-delay:-1s}
@keyframes ffloat{0%,100%{margin-top:0}50%{margin-top:-16px}}
.fhero>*{position:relative}
.feyebrow{display:inline-block;background:#fdf0d8;color:#8a5c00;border-radius:999px;padding:6px 16px;font-size:12.5px;font-weight:800;letter-spacing:1.8px;text-transform:uppercase;animation:frise .7s ease both}
.fhero h1{font-size:clamp(44px,7vw,84px);line-height:1.02;letter-spacing:-2px;margin:22px 0 18px;color:var(--navy);font-weight:800;animation:frise .7s .08s ease both}
.fhero h1 .grad{background:linear-gradient(92deg,#F5A623,#B5502F);-webkit-background-clip:text;background-clip:text;color:transparent}
.fhero .flede{font-size:19px;line-height:1.6;color:var(--mut);max-width:640px;margin:0 auto;animation:frise .7s .16s ease both}
.fhero-btns{display:flex;gap:14px;justify-content:center;flex-wrap:wrap;margin-top:30px;animation:frise .7s .24s ease both}
.fbtn{display:inline-block;padding:15px 32px;border-radius:999px;font-weight:800;font-size:16px;text-decoration:none;transition:transform .18s,box-shadow .18s}
.fbtn:hover{transform:translateY(-3px) scale(1.02)}
.fbtn-navy{background:var(--navy);color:#fff;box-shadow:0 10px 28px rgba(10,46,95,.28)}
.fbtn-light{background:#fff;color:var(--navy);border:2px solid var(--navy)}
.fstats{display:flex;gap:44px;justify-content:center;flex-wrap:wrap;margin-top:44px;animation:frise .7s .32s ease both}
.fstats div b{display:block;font-size:28px;color:var(--navy);letter-spacing:-.5px}
.fstats div span{font-size:13px;color:var(--mut)}
@keyframes frise{from{opacity:0;transform:translateY(26px)}to{opacity:1;transform:none}}
.fdoors{display:grid;grid-template-columns:1fr 1fr;gap:22px;margin:26px 0 10px}
.fdoor{position:relative;overflow:hidden;border-radius:30px;min-height:272px;padding:34px 36px 30px;text-decoration:none;color:#fff;display:flex;flex-direction:column;transition:transform .25s cubic-bezier(.2,.8,.2,1),box-shadow .25s;animation:frise .7s ease both}
.fdoor:nth-child(1){background:linear-gradient(150deg,#0d3f7d,#0A2E5F);animation-delay:.35s}
.fdoor:nth-child(2){background:linear-gradient(150deg,#ffb63e,#F5A623);color:#2b1d00;animation-delay:.45s}
.fdoor:nth-child(3){background:linear-gradient(150deg,#1a7a6a,#14665A);animation-delay:.55s}
.fdoor:nth-child(4){background:linear-gradient(150deg,#c65f3a,#B5502F);animation-delay:.65s}
.fdoor:after{content:"";position:absolute;width:230px;height:230px;border-radius:50%;background:rgba(255,255,255,.13);right:-80px;top:-80px;transition:transform .45s cubic-bezier(.2,.8,.2,1)}
.fdoor:hover{transform:translateY(-7px) scale(1.012);box-shadow:0 28px 52px rgba(10,46,95,.28)}
.fdoor:hover:after{transform:scale(1.45)}
.fdoor .fd-num{font-size:14px;font-weight:800;letter-spacing:2.2px;opacity:.75;position:relative;z-index:1}
.fdoor h3{margin:14px 0 10px;font-size:31px;line-height:1.15;letter-spacing:-.6px;position:relative;z-index:1}
.fdoor p{margin:0;font-size:16.5px;line-height:1.55;opacity:.88;max-width:400px;position:relative;z-index:1}
.fdoor .fd-go{margin-top:auto;padding-top:26px;font-weight:800;font-size:16px;display:flex;align-items:center;gap:10px;position:relative;z-index:1}
.fdoor .fd-arrow{display:inline-flex;align-items:center;justify-content:center;width:38px;height:38px;border-radius:50%;background:rgba(255,255,255,.22);font-size:18px;transition:transform .25s,background .25s}
.fdoor:nth-child(2) .fd-arrow{background:rgba(43,29,0,.14)}
.fdoor:hover .fd-arrow{transform:translateX(8px);background:rgba(255,255,255,.4)}
@media (max-width:860px){.fhero{padding:44px 8px 28px}.fdoors{grid-template-columns:1fr;gap:16px}.fdoor{min-height:0;padding:28px 26px 24px}.fdoor h3{font-size:26px}.fshape{opacity:.45}.fshape.s1{width:44px;height:44px}.fshape.s4{width:36px;height:36px}.fstats{gap:24px}}
@media (prefers-reduced-motion:reduce){.fshape,.feyebrow,.fhero h1,.fhero .flede,.fhero-btns,.fstats,.fdoor{animation:none}.fdoor,.fdoor:after,.fdoor .fd-arrow,.fbtn{transition:none}}


/* --- branch pages fill 2026-12-15: light Figma language, four-colour accents --- */
.bhero{padding:54px 0 10px}
.bhero h1{font-size:clamp(38px,5.6vw,62px);line-height:1.05;letter-spacing:-1.5px;color:var(--navy);margin:0 0 16px;font-weight:800}
.bhero h1 .grad{background:linear-gradient(92deg,#F5A623,#B5502F);-webkit-background-clip:text;background-clip:text;color:transparent}
.bhero-green h1 .grad{background:linear-gradient(92deg,#14665A,#0A2E5F);-webkit-background-clip:text;background-clip:text;color:transparent}
.bhero .blede{font-size:19px;line-height:1.6;color:var(--mut);max-width:720px;margin:0}
.bbtns{display:flex;gap:14px;flex-wrap:wrap;margin-top:28px}
.bbtn{display:inline-block;padding:14px 26px;border-radius:999px;font-weight:800;text-decoration:none;font-size:16px;transition:transform .2s,box-shadow .2s;border:0;cursor:pointer;font-family:inherit}
.copy-email{cursor:pointer}
.cta-mailto{align-self:center;font-size:14px;color:var(--mut)}
.footer-copy{background:none;border:0;padding:0;font:inherit;color:var(--navy);font-weight:700;cursor:pointer;text-decoration:underline;text-underline-offset:3px}
button.pod-btn{border:0;cursor:pointer;font-family:inherit}
.bbtn:hover{transform:translateY(-2px);box-shadow:0 12px 26px rgba(10,46,95,.18)}
.bbtn-navy{background:var(--navy);color:#fff}
.bbtn-light{background:#fff;color:var(--navy);border:1.5px solid var(--line)}
.proofstrip{display:flex;gap:44px;flex-wrap:wrap;margin:36px 0 4px;padding:22px 26px;background:#fff;border:1px solid var(--line);border-radius:20px}
.proofstrip div b{display:block;font-size:28px;color:var(--navy);letter-spacing:-.5px}
.proofstrip div span{font-size:13.5px;color:var(--mut)}
.bsec{margin:46px 0 0}
.bsec h2{font-size:30px;color:var(--navy);letter-spacing:-.6px;margin:0 0 8px}
.bsec .bsub{color:var(--mut);font-size:16.5px;margin:0 0 22px;max-width:720px}
.bgrid{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.bcard{background:#fff;border:1px solid var(--line);border-top:6px solid var(--navy);border-radius:20px;padding:26px 28px;transition:transform .25s cubic-bezier(.2,.8,.2,1),box-shadow .25s}
.bcard:hover{transform:translateY(-5px);box-shadow:0 20px 40px rgba(10,46,95,.14)}
.bcard.acc-amber{border-top-color:#F5A623}.bcard.acc-green{border-top-color:#14665A}.bcard.acc-brick{border-top-color:#B5502F}.bcard.acc-navy{border-top-color:#0A2E5F}
.bcard h3{margin:0 0 10px;color:var(--navy);font-size:21px;line-height:1.3}
.bcard p{margin:0 0 10px;color:var(--mut);font-size:15.5px;line-height:1.65}
.bcard ul{margin:0;padding-left:19px;color:var(--mut);font-size:15px;line-height:1.7}
.bcard a{color:var(--navy);font-weight:700}
.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(225px,100%),1fr));gap:18px}
.step{background:#fff;border:1px solid var(--line);border-radius:20px;padding:24px}
.step .snum{display:inline-flex;align-items:center;justify-content:center;width:38px;height:38px;border-radius:50%;background:#fdf0d5;color:#8a5c00;font-weight:800;font-size:17px;margin-bottom:12px}
.steps-green .step .snum{background:#dff0ec;color:#0f4f45}
.step h3{margin:0 0 8px;color:var(--navy);font-size:18px}
.step p{margin:0;color:var(--mut);font-size:15px;line-height:1.65}
.who{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:18px}
.who div{background:#fff;border:1px solid var(--line);border-radius:20px;padding:22px 24px}
.who h3{margin:0 0 8px;color:var(--navy);font-size:17.5px}
.who p{margin:0;color:var(--mut);font-size:15px;line-height:1.65}
.faq details{background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px 22px;margin-bottom:12px}
.faq summary{font-weight:800;color:var(--navy);cursor:pointer;font-size:16.5px}
.faq details p{margin:10px 0 2px;color:var(--mut);font-size:15.5px;line-height:1.7}
.faq details a{color:var(--navy);font-weight:700}
.ctaband{margin:46px 0 0;background:linear-gradient(140deg,#fdf0d5,#fbe3c2);border-radius:26px;padding:36px 38px}
.ctaband-green{background:linear-gradient(140deg,#dff0ec,#cfe8e1)}
.ctaband h2{margin:0 0 10px;color:var(--navy);font-size:28px;letter-spacing:-.5px}
.ctaband p{margin:0;color:#4a4234;font-size:16.5px;line-height:1.65;max-width:700px}
.crossdoors{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:18px}
/* alignment 2026-12-22: CTA block matches the container above it (full-width card row / 820 hub list), article pages keep 720 */
.cross-sec + .verify-card{max-width:none}
.hub-list + .verify-card{max-width:820px}
.cdoor{position:relative;overflow:hidden;border-radius:24px;padding:26px 26px 22px;text-decoration:none;color:#fff;display:flex;flex-direction:column;transition:transform .25s cubic-bezier(.2,.8,.2,1),box-shadow .25s}
.cdoor:hover{transform:translateY(-5px);box-shadow:0 22px 42px rgba(10,46,95,.26)}
.cdoor-sourcing{background:linear-gradient(150deg,#0d3f7d,#0A2E5F)}
.cdoor-studio{background:linear-gradient(150deg,#ffb63e,#F5A623);color:#2b1d00}
.cdoor-automation{background:linear-gradient(150deg,#1a7a6a,#14665A)}
.cdoor-signal{background:linear-gradient(150deg,#c65f3a,#B5502F)}
.cdoor .cd-num{font-size:12.5px;font-weight:800;letter-spacing:2px;opacity:.78}
.cdoor h3{margin:10px 0 8px;font-size:22px;line-height:1.25}
.cdoor p{margin:0;font-size:15px;line-height:1.55;opacity:.9}
.cdoor .cd-go{margin-top:auto;padding-top:20px;font-weight:800;display:flex;align-items:center;gap:9px}
.cdoor .cd-arrow{display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:50%;background:rgba(255,255,255,.22);transition:transform .25s}
.cdoor-studio .cd-arrow{background:rgba(43,29,0,.14)}
.cdoor:hover .cd-arrow{transform:translateX(6px)}
@media (max-width:860px){.bhero{padding:36px 4px 6px}.bgrid{grid-template-columns:1fr}.crossdoors{grid-template-columns:1fr}.proofstrip{gap:24px;padding:18px 20px}.ctaband{padding:28px 24px}}
@media (prefers-reduced-motion:reduce){.bcard,.cdoor,.bbtn,.cdoor .cd-arrow{transition:none}}
/* --- podcast page 2026-12-15 --- */
.pod-hero{display:flex;gap:34px;align-items:center;margin:26px 0 8px}
.pod-hero img{width:260px;height:260px;border-radius:18px;box-shadow:0 14px 34px rgba(10,46,95,.22);flex:0 0 auto}
.pod-kicker{font-size:12px;font-weight:700;letter-spacing:2.2px;text-transform:uppercase;color:#9a6a00;margin:0 0 8px}
.pod-hero h1{font-size:44px;color:var(--navy);margin:0 0 10px;line-height:1.12}
.pod-hero .pod-lede{font-size:18px;color:var(--mut);line-height:1.6;margin:0 0 18px;max-width:560px}
.pod-btns{display:flex;gap:12px;flex-wrap:wrap}
.pod-btn{display:inline-block;background:var(--navy);color:#fff;text-decoration:none;font-weight:700;font-size:15px;border-radius:999px;padding:11px 22px}
.pod-btn:hover{background:#0d4a94}
.pod-btn.alt{background:var(--amber);color:#231a00}
.pod-btn.alt:hover{background:#ffb63e}
.pod-note{font-size:13.5px;color:var(--mut);margin:12px 0 0}
.ep-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:20px;margin:24px 0;align-items:stretch}
.ep-card{background:#fff;border:1px solid var(--line);border-radius:16px;overflow:hidden;display:flex;flex-direction:column;box-shadow:0 1px 3px rgba(10,46,95,.05)}
.ep-card:hover{border-color:var(--navy);box-shadow:0 10px 26px rgba(10,46,95,.12);transform:translateY(-2px)}
.ep-card img{width:100%;height:auto;display:block}
.ep-body{padding:18px 20px;display:flex;flex-direction:column;flex:1}
.ep-meta{font-size:12.5px;font-weight:700;color:#9a6a00;letter-spacing:.4px;text-transform:uppercase;margin:0 0 6px}
.ep-body h3{margin:0 0 8px;color:var(--navy);font-size:18.5px;line-height:1.35}
.ep-body p{margin:0;color:var(--mut);font-size:14.5px;line-height:1.6}
.ep-links{margin-top:auto;padding-top:14px;font-size:14.5px;font-weight:700}
.ep-links a{color:var(--navy);text-decoration:none}
.ep-links a:hover{text-decoration:underline}
.pod-listen{background:#fff;border:1px solid var(--line);border-radius:16px;padding:24px 26px;margin:30px 0}
.pod-listen h2{margin:0 0 6px;color:var(--navy);font-size:22px}
.pod-listen p{color:var(--mut);margin:0 0 16px;font-size:15px;line-height:1.6}
.rss-row{display:flex;gap:10px;flex-wrap:wrap}
.rss-row input{flex:1;min-width:240px;border:1px solid var(--line);border-radius:999px;padding:10px 16px;font-size:13.5px;color:var(--mut);background:var(--paper)}
.rss-row button{background:var(--navy);color:#fff;border:none;border-radius:999px;padding:10px 20px;font-weight:700;font-size:14.5px;cursor:pointer}
.pod-ask{text-align:center;margin:36px auto 6px;max-width:640px}
.pod-ask h2{color:var(--navy);font-size:24px;margin:0 0 8px}
.pod-ask p{color:var(--mut);font-size:15.5px;line-height:1.65;margin:0 0 18px}
@media (max-width:860px){.pod-hero{flex-direction:column;text-align:center;gap:22px}.pod-hero img{width:210px;height:210px}.pod-hero h1{font-size:34px}.pod-hero .pod-lede{margin-left:auto;margin-right:auto}.pod-btns{justify-content:center}}
@media print{
  .site-header,.site-footer,.verify-card,.subscribe-quiet,.cta-strip,.toc,.ws-print,.ws-addrow{display:none!important}
  body{background:#fff}
  main{max-width:none;padding:0}
  article{max-width:none;font-size:12.5pt}
  .table-wrap{overflow:visible;box-shadow:none;border:1px solid #999;border-radius:0;break-inside:avoid}
  .table-wrap table{min-width:0!important;font-size:10.5pt}
  .table-wrap th{background:var(--navy)!important;color:#fff!important;-webkit-print-color-adjust:exact;print-color-adjust:exact}
  .table-wrap td{border-bottom:1px solid #bbb;border-right:1px solid #bbb}
  .ws-input{border:none;background:transparent;padding:2px 4px;min-width:0}
  .ws-input::placeholder{color:transparent}
  .ws-toolbar{margin:18px 0 -4px}
  .chk-box{-webkit-print-color-adjust:exact;print-color-adjust:exact}
  article a{color:#000;text-decoration:none}
}
'''
# Hashed filename: bump the suffix on every CSS change so no browser/CDN
# cache can serve a stale sheet (2026-12-15 nav-style incident). style.css
# is still written for any external/hotlinked references.
for _css_name in ('style.css', 'style-20261222c.css'):
    with open(os.path.join(ROOT, _css_name), 'w') as f:
        f.write(CSS.strip() + '\n')

# ---------- Article 2 & 3 from markdown ----------
ALTS = {
    'chart-forwarders.png': 'Top US importers of HS 3926 plastic articles — freight forwarders Expeditors, Translink, DSV and Hai Wind lead the ranking',
    'chart-vietnam.png': "Vietnam's share of US plastic-parts imports by shipment volume",
    'chart-origins.png': 'Where US plastic-parts shipments originate — top supplier countries by volume',
    'chart-method.png': 'The five-step method for digging real buyers out of US import records',
    'chart-clean.png': 'The cleaned buyer list after removing forwarders, consolidators and notify-party names',
    'chart-fob.png': 'Reference FOB prices in China for the six best-selling export models',
    'chart-domestic-vs-fob.png': 'Domestic China prices vs exporter FOB quotes for the six models',
    'chart-freight.png': 'Freight cost bands to Dubai, Lagos and Almaty by car size',
    'chart-dubai.png': 'Landed cost build-up in Dubai: FOB plus freight plus 5% duty and 5% VAT',
    'chart-lagos.png': 'Landed cost build-up in Lagos: FOB plus freight plus roughly 41% in duties and taxes',
    'chart-almaty.png': 'Landed cost build-up in Almaty: FOB plus rail freight plus 15% EAEU duty and 16% VAT',
    'chart-almaty-stack.png': "Almaty's duty and tax stack — 15% duty, then 16% VAT on the duty-paid value",
    'chart-three-cities.png': 'Port-gate landed cost of the six models in Dubai, Lagos and Almaty, compared',
    'chart-1000.png': 'Price per custom car air freshener card at 1,000 pieces across ten 1688 factories - from 0.10 to 0.88 yuan',
    'chart-languages.png': 'The three prices on one 1688 listing: bulk tier price, single-piece dropship price and newcomer coupon price',
    'chart-ladder.png': 'Bulk price ladder by order quantity for custom air freshener cards at ten 1688 factories',
    'chart-sample.png': 'Sample fees for custom air freshener cards - the price no listing prints, and which factories refund it on a bulk order',
    'chart-addons.png': 'Add-on costs that turn a 0.88-yuan card into a 3.08-yuan card: custom shapes, packaging and extra scents',
    'chart-repeat.png': 'Repeat-order pricing across the ten air freshener factories',
    'chart-retail.png': 'What the same air freshener cards sell for at retail outside China',
    'checklist.png': 'Pre-order checklist for buying custom car air fresheners on 1688',
}

def md_article(md_path, img_src_dir, img_web_dir, img_fs_dir):
    if not os.path.exists(md_path):
        return '', '', ''
    text = open(md_path).read()
    lines = text.split('\n')
    title = lines[0].lstrip('# ').strip()
    rest = '\n'.join(lines[1:]).strip()
    # lede = first paragraph (strip italics markers if present)
    m = re.match(r'(.+?)\n\n', rest, re.S)
    lede_raw = m.group(1).strip()
    lede = lede_raw.strip('*').strip()
    body_md = rest[m.end():]
    # images
    def img_sub(mm):
        fn = mm.group(1)
        if fn == 'cover.png':
            return ''
        _safe_copy(os.path.join(img_src_dir, fn), os.path.join(img_fs_dir, fn))
        alt = ALTS.get(fn, fn.replace('-', ' ').replace('.png', ''))
        return f'\n\n<img src="{img_web_dir}/{fn}" alt="{html.escape(alt)}" loading="lazy">\n\n'
    body_md = re.sub(r'\[IMG: ([^\]]+)\]', img_sub, body_md)
    body_html = markdown.markdown(body_md, extensions=['extra'])
    return title, lede, body_html

def article_page(slug, title, lede, body_html, desc, date, cover_web, others):
    more = '\n'.join(f'<li><a href="{BASE}/{s}/">{t}</a></li>' for s, t in others)
    return f'''{head(title + ' — Tavino', desc, f'/{slug}/', cover_web, {'headline': title, 'date': date, 'modified': '2026-12-22' if slug == '1688-supplier-red-flags' else date})}
<body>
{HEADER}
<main>
<article>
<p class="meta">Tavino research · {date}</p>
<h1>{html.escape(title)}</h1>
<p class="lede">{html.escape(lede)}</p>
<img class="cover" src="{BASE}/{cover_web}" alt="{html.escape(title)} — cover image">
{with_toc_and_cta(body_html)}
</article>
{VERIFY_CARD}
<section class="more"><h2>More Tavino research</h2><ul>{more}</ul></section>
{SUBSCRIBE}
</main>
{FOOTER}'''

# A2
t2, l2, b2 = md_article(os.path.join(VA, 'medium-article2/article-v2.md'),
                        os.path.join(VA, 'medium-article2'),
                        f'{BASE}/assets/img/a2', os.path.join(ROOT, 'assets/img/a2'))
_safe_copy(os.path.join(VA, 'medium-article2/cover.png'), os.path.join(ROOT, 'assets/img/a2/cover.png')) if os.path.exists(os.path.join(VA, 'medium-article2/cover.png')) else None
# A3 (car-export retired 2026-12-22 per silva: skip generation, keep existing page)
if os.path.exists(os.path.join(CE, 'article3/article.md')):
    t3, l3, b3 = md_article(os.path.join(CE, 'article3/article.md'),
                            os.path.join(CE, 'article3'),
                            f'{BASE}/assets/img/a3', os.path.join(ROOT, 'assets/img/a3'))
    _safe_copy(os.path.join(CE, 'article3/cover.png'), os.path.join(ROOT, 'assets/img/a3/cover.png'))
else:
    t3, l3, b3 = 'What a Chinese SUV costs landed in the USA', '', ''
# A4
if os.path.exists(os.path.join(AF, 'article4/article.md')):
    t4, l4, b4 = md_article(os.path.join(AF, 'article4/article.md'),
                            os.path.join(AF, 'article4'),
                            f'{BASE}/assets/img/a4', os.path.join(ROOT, 'assets/img/a4'))
    _safe_copy(os.path.join(AF, 'article4/cover.png'), os.path.join(ROOT, 'assets/img/a4/cover.png'))
else:
    t4, l4, b4 = 'What a custom car air freshener costs from China', '', ''
# A5 (alts overridden first: chart-sample/chart-repeat/checklist filenames are shared with A4)
ALTS.update({
    'chart-shopyears.png': 'Years on the 1688 platform for the ten air freshener shops - from one year to nine',
    'chart-sample.png': 'Sample fees across the ten 1688 shops: none of the ten publishes one, and five refund it on order',
    'chart-blanks.png': 'What the ten 1688 listings leave blank - sample fee, price tiers and minimum order, shop by shop',
    'chart-moq.png': 'Minimum order quantities across the ten shops - from one piece to five hundred',
    'chart-leadtime.png': 'Promised lead times across the ten shops - from 48 hours to fifteen days',
    'chart-repeat.png': 'Repeat-buyer rates across the ten shops - from 87.2 percent down to 32.1 percent',
    'checklist.png': 'The five-question checklist to ask a 1688 supplier before paying',
})
t5, l5, b5 = md_article(os.path.join(VA, 'medium-article5-red-flags/article.md'),
                        os.path.join(VA, 'medium-article5-red-flags'),
                        f'{BASE}/assets/img/a5', os.path.join(ROOT, 'assets/img/a5'))
_safe_copy(os.path.join(VA, 'medium-article5-red-flags/cover.png'), os.path.join(ROOT, 'assets/img/a5/cover.png')) if os.path.exists(os.path.join(VA, 'medium-article5-red-flags/cover.png')) else None
# A6 (checklist.png filename shared with A4/A5: alt overridden first)
ALTS.update({
    'chart-sample-size.png': 'AQL sample sizes at General Inspection Level II - inspect 50 of 500, 200 of 5,000, 315 of 35,000',
    'chart-defect-classes.png': 'The three AQL defect classes - critical 0, major 2.5, minor 4.0 - with examples',
    'chart-accept-numbers.png': 'Accept and reject numbers by sample size at major AQL 2.5 and minor AQL 4.0',
    'chart-random.png': 'Random sampling across cartons versus a factory pre-selected sample',
    'chart-report.png': 'The six items an AQL inspection report must state, and the arithmetic checks to run on it',
    'chart-blindspots.png': 'What sampling misses - rare scattered defects pass through a sample of 200 unseen',
    'checklist.png': 'The five things to prepare before inspection day - specification, defect list, carton marks, PO clause, fail rule',
    'chart-pass-meaning.png': 'What a passed AQL inspection does and does not promise about the shipment',
})
t6, l6, b6 = md_article(os.path.join(VA, 'medium6/article.md'),
                        os.path.join(VA, 'medium6'),
                        f'{BASE}/assets/img/a6', os.path.join(ROOT, 'assets/img/a6'))
_safe_copy(os.path.join(VA, 'medium6/cover.png'), os.path.join(ROOT, 'assets/img/a6/cover.png')) if os.path.exists(os.path.join(VA, 'medium6/cover.png')) else None

# Site headlines (2026-11-26 retitle): conclusion-style titles on the site;
# the markdown sources keep their original Medium headlines.
t2 = 'The Top of the US Import Record Is Freight Forwarders, Not Buyers'
t3 = 'A $8,900 Chery Costs $15,020 Landed in Lagos'
t4 = 'A \u00a50.88 Air Freshener Costs \u00a53.08 Once the Add-Ons Land'
t5 = '1688 Supplier Red Flags: The Nine-Year Factory Was Two Years Old'
t6 = 'A Passed AQL Inspection Can Still Ship 5% Defects \u2014 By Design'

# ---------- Article 1: extract body + images from the exact HTML ----------
_a1p = os.path.join(VA, 'medium-v2-img/article-exact.html')
src = open(_a1p).read() if os.path.exists(_a1p) else '<body><h1>x</h1><p><em>x</em></p></body>'
body = re.search(r'<body[^>]*>(.*)</body>', src, re.S).group(1)
img_n = [0]
last_heading = ['Cover']
def a1_img(mm):
    img_n[0] += 1
    data = base64.b64decode(mm.group(1))
    fn = f'img-{img_n[0]}.jpg'
    with open(os.path.join(ROOT, 'assets/img/a1', fn), 'wb') as f:
        f.write(data)
    alt = f"{t1_title} — chart: {last_heading[0]}" if img_n[0] > 1 else f'{t1_title} — cover image'
    return f'<img src="{BASE}/assets/img/a1/{fn}" alt="{html.escape(alt)}" loading="lazy">'
# track headings while replacing
parts = re.split(r'(<h2[^>]*>.*?</h2>)', body, flags=re.S)
t1_title = 'Verify a 1688 Supplier Before You Pay: A Five-Step Desk Check'
out = []
for part in parts:
    hm = re.match(r'<h2[^>]*>(.*?)</h2>', part, re.S)
    if hm:
        last_heading[0] = re.sub(r'<[^>]+>', '', hm.group(1)).strip()
        out.append(part)
    else:
        out.append(re.sub(r'<img src="data:image/jpeg;base64,([A-Za-z0-9+/=]+)"[^>]*>', a1_img, part))
body1 = '\n'.join(out)
# split title/lede out of body1
m1 = re.search(r'<h1>(.*?)</h1>\s*<p><em>(.*?)</em></p>', body1, re.S)
lede1 = re.sub(r'<[^>]+>', '', m1.group(2)).strip()
body1 = body1[m1.end():]
# the body's first image is the cover, already rendered by the template
body1 = re.sub(r'<img src="' + re.escape(BASE) + r'/assets/img/a1/img-1\.jpg"[^>]*>', '', body1, count=1)

D1 = 'The shop said nine years; the company behind it was two. A five-step desk check on a real Dongguan supplier — registry, tenure, pricing and verdict — before any money moves.'
D2 = 'The top of the US import record is freight forwarders, not buyers. What 12.2 million plastic-parts bills of lading actually show, and the five-step method to dig out the real buyers.'
D3 = 'The same $8,900 Chery costs $10,910 landed in Dubai and $15,020 in Lagos. Six best-selling Chinese export models priced across three markets: FOB plus freight plus the full duty and tax stack.'
D4 = 'Eight of the nine biggest China-side "suppliers" of US plastic goods are logistics shells — forwarders, NVOCCs and parcel fronts. Exactly one is a real factory. Episode 1 of the Two-Sided Dossier: HS 3925/3926.'
D5 = 'Four of the eight biggest China/HK "suppliers" of US furniture are parcel consolidators holding ~86% of the bills — and the #1 averages 2.6 kg per "metal furniture" shipment. Episode 2 of the Two-Sided Dossier: HS 9401/9403.'
D6 = 'Six of the eight biggest China/HK "suppliers" of US auto parts are real factories holding 61% of the bill volume — and the #1 name is Advance Auto Parts\' own offshore buying desk, shipping 19-tonne containers. The only parcel shell holds just 13.7%. Episode 3 of the Two-Sided Dossier: HS 8708.'
D7 = 'The #1 "Chinese supplier" of US lighting is a Thai auto-trim factory. Of the top eight names, the two real factories are in Thailand and Vietnam — and no identified Chinese household-lighting factory appears at all. Episode 4 of the Two-Sided Dossier: HS 9405.'

A1 = ('verify-1688-supplier', t1_title, D1, '2026-11-23')
A2 = ('us-import-data-buyers', t2, D2, '2026-11-25')
A3 = ('chinese-suv-landed-cost', t3, D3, '2026-11-25')
D8 = 'Ten 1688 factories, nineteen locked fields, one scented paper card. At 1,000 pieces it costs \u00a50.10 to \u00a50.88 - and the number that decides the deal, the sample fee, is printed in none of the listings.'
A4 = ('custom-car-air-freshener-cost', t4, D8, '2026-12-01')
D9 = 'Ten 1688 air-freshener shops read in nineteen locked fields, plus one full supplier verification. Five red flags the listings quietly leave out - the registry age that does not match, the borrowed factory, and the sample fee nobody prints.'
A5 = ('1688-supplier-red-flags', t5, D9, '2026-12-04')
D10 = 'AQL 2.5 does not mean at most 2.5 percent of your goods are defective. On a 5,000-unit order the inspector opens 200 - and ten major defects still pass. The actual ISO 2859-1 tables, the three defect classes, and the one-sentence PO clause that makes inspection work.'
A6 = ('aql-pre-shipment-inspection', t6, D10, '2026-12-09')
R1 = ('who-supplies-americas-plastics', 'Eight of America\'s Top Plastic-Goods "Suppliers" Are Logistics Shells', D4, '2026-11-25')
R2 = ('who-supplies-americas-furniture', 'The 2.6-Kilogram Furniture Company', D5, '2026-11-26')
R3 = ('who-supplies-americas-auto-parts', 'The #1 "Chinese Supplier" of US Auto Parts Is Advance Auto Parts Itself', D6, '2026-11-26')
R4 = ('who-supplies-americas-lighting', 'The #1 "Chinese Supplier" of US Lighting Is a Thai Auto-Parts Factory', D7, '2026-11-26')

if body1 and len(body1)>50:
    with open(os.path.join(ROOT, 'verify-1688-supplier/index.html'), 'w') as f:
        f.write(article_page(A1[0], t1_title, lede1, body1, D1, '2026-11-23',
                             'assets/img/a1/img-1.jpg',
                             [(R4[0], R4[1]), (R3[0], R3[1]), (R2[0], R2[1]), (R1[0], R1[1]), (A2[0], t2), (A3[0], t3), (A4[0], t4), (A5[0], t5), (A6[0], t6)]))
if b2 and len(b2)>50:
    with open(os.path.join(ROOT, 'us-import-data-buyers/index.html'), 'w') as f:
        f.write(article_page(A2[0], t2, l2, b2, D2, '2026-11-25',
                             'assets/img/a2/cover.png',
                             [(R4[0], R4[1]), (R3[0], R3[1]), (R2[0], R2[1]), (R1[0], R1[1]), (A1[0], t1_title), (A3[0], t3), (A4[0], t4), (A5[0], t5), (A6[0], t6)]))
if b3:
    with open(os.path.join(ROOT, 'chinese-suv-landed-cost/index.html'), 'w') as f:
        f.write(article_page(A3[0], t3, l3, b3, D3, '2026-11-25',
                             'assets/img/a3/cover.png',
                             [(R4[0], R4[1]), (R3[0], R3[1]), (R2[0], R2[1]), (R1[0], R1[1]), (A1[0], t1_title), (A2[0], t2), (A4[0], t4), (A5[0], t5), (A6[0], t6)]))
if b4 and len(b4)>50:
    with open(os.path.join(ROOT, 'custom-car-air-freshener-cost/index.html'), 'w') as f:
        f.write(article_page(A4[0], t4, l4, b4, D8, '2026-12-01',
                             'assets/img/a4/cover.png',
                             [(R4[0], R4[1]), (R3[0], R3[1]), (R2[0], R2[1]), (R1[0], R1[1]), (A1[0], t1_title), (A2[0], t2), (A3[0], t3), (A5[0], t5), (A6[0], t6)]))
l5 = 'Short answer: the fastest 1688 supplier red flags are a registry age that does not match the shop\u2019s claimed years, a sample fee no listing prints (0 of the 10 shops we read published one), and prices far below the credible band. In the verification behind this guide, a shop presenting nine years of history sat on a company registered two years earlier. Read the five flags below before any deposit moves.'
if b5 and len(b5)>50:
    with open(os.path.join(ROOT, '1688-supplier-red-flags/index.html'), 'w') as f:
        f.write(article_page(A5[0], t5, l5, b5, D9, '2026-12-04',
                             'assets/img/a5/cover.png',
                             [(R4[0], R4[1]), (R3[0], R3[1]), (R2[0], R2[1]), (R1[0], R1[1]), (A1[0], t1_title), (A2[0], t2), (A3[0], t3), (A4[0], t4), (A6[0], t6)]))
if b6 and len(b6)>50:
    with open(os.path.join(ROOT, 'aql-pre-shipment-inspection/index.html'), 'w') as f:
        f.write(article_page(A6[0], t6, l6, b6, D10, '2026-12-09',
                             'assets/img/a6/cover.png',
                             [(R4[0], R4[1]), (R3[0], R3[1]), (R2[0], R2[1]), (R1[0], R1[1]), (A1[0], t1_title), (A2[0], t2), (A3[0], t3), (A4[0], t4), (A5[0], t5)]))

# ---------- Two-Sided Dossier reports (body extracted from the定版 samples) ----------
def dossier_body(path):
    # combined-sample sources live outside this repo (VA); when absent,
    # skip regenerating the dossier pages and keep the committed HTML.
    if not os.path.exists(path):
        print('WARN combined-sample missing, keeping committed page:', path)
        return None
    src = open(path).read()
    content = src.split('<div class="wrap">', 1)[1]
    content = content.rsplit('</div>', 1)[0]
    content = re.sub(r'<div class="kicker">.*?</div>', '', content, flags=re.S)
    content = re.sub(r'<h1>.*?</h1>', '', content, flags=re.S)
    content = re.sub(r'<p class="sub">.*?</p>', '', content, flags=re.S)
    # public-site wording polish (internal file references / "sample" framing)
    content = content.replace('What this sample proves', 'What this episode proves')
    content = content.replace('This sample is a remote desk check', 'This dossier is a remote desk check')
    content = re.sub(r'Full evidence per company:.*?</p>',
                     'Every verdict above is backed by the underlying pull and identity files in our research archive.</p>',
                     content, flags=re.S)
    return content.strip()

def report_page(slug, title, lede, body_html, desc, date, og_img, others, pack_file, pack_desc):
    ep = re.search(r'(ep\d)', pack_file).group(1)
    more = '\n'.join(f'<li><a href="{BASE}/{s}/">{t}</a></li>' for s, t in others)
    return f'''{head(title + ' — Tavino', desc, f'/{slug}/', og_img, {'headline': title, 'date': date})}
<body>
{HEADER}
<main>
<article class="report">
<p class="meta">Tavino research · Two-Sided Dossier · {date}</p>
<h1>{html.escape(title)}</h1>
<p class="lede">{html.escape(lede)}</p>
<div class="dossier">
{with_toc_and_cta(body_html)}
</div>
</article>
{VERIFY_CARD}
<section class="more"><h2>More Tavino research</h2><ul>{more}</ul></section>
{datapack_block(pack_file, pack_desc)}
{clarity_track_script(ep)}
</main>
{FOOTER}'''

CS = os.path.join(VA, 'combined-sample')
_safe_copy(os.path.join(CS, 'chart-kg-test.png'), os.path.join(ROOT, 'assets/img/reports/kg-test.png'))
# data packs (email-gated lead magnets; links go out via the Beehiiv welcome email)
for z in ['tavino-dossier-ep1-plastics-data.zip', 'tavino-dossier-ep2-furniture-data.zip',
          'tavino-dossier-ep3-autoparts-data.zip', 'tavino-dossier-ep4-lighting-data.zip']:
    _safe_copy(os.path.join(ROOT, 'downloads-src', z), os.path.join(ROOT, 'assets/downloads', z))
_safe_copy(os.path.join(ROOT, 'downloads-src', 'tavino-supplier-check-sample.pdf'),
            os.path.join(ROOT, 'assets/downloads', 'tavino-supplier-check-sample.pdf'))
r1_body = dossier_body(os.path.join(CS, 'sample-hs3925-3926.html'))
r2_body = dossier_body(os.path.join(CS, 'sample-hs9401-9403-furniture.html'))
r3_body = dossier_body(os.path.join(CS, 'sample-hs8708-autoparts.html'))
r4_body = dossier_body(os.path.join(CS, 'sample-hs9405-lighting.html'))
R1_LEDE = 'US import records (demand side) × China-side identity check (supply side) — HS 3925 & 3926, US sea bills of lading, Jan 2015 – Nov 2026. Episode 1 of the Two-Sided Dossier series.'
R2_LEDE = 'US import records (demand side) × China-side identity check (supply side) — HS 9401 (seats) & HS 9403 (other furniture). Episode 2 of the Two-Sided Dossier series.'
PACK1 = 'The full data pack for this episode — the 9 identified shippers with verdicts and evidence, the real US buyers, and the PVC-blinds price band — as CSVs with a sources README.'
PACK2 = 'The full data pack for this episode — the 8 identified shippers with verdicts and evidence, the top-10 US importers for HS 9401 and HS 9403, and the Anji chair price band — as CSVs with a sources README.'
R3_LEDE = 'US import records (demand side) × China-side identity check (supply side) — HS 8708 (parts and accessories of motor vehicles). Episode 3 of the Two-Sided Dossier series.'
PACK3 = 'The full data pack for this episode — the 8 identified shippers with verdicts and evidence (plus the names just below the cut), the top-10 US importers for HS 8708, and the brake-disc price band — as CSVs with a sources README.'
R4_LEDE = 'US import records (demand side) × China-side identity check (supply side) — HS 9405 (luminaires and lighting fittings). Episode 4 of the Two-Sided Dossier series.'
PACK4 = 'The full data pack for this episode — the 8 identified shippers with verdicts and evidence (plus the names just below the cut), the top US importers for HS 9405, and the six export-listing price bands — as CSVs with a sources README.'
if r1_body is not None:
    with open(os.path.join(ROOT, 'who-supplies-americas-plastics/index.html'), 'w') as f:
        f.write(report_page(R1[0], R1[1], R1_LEDE, r1_body, D4, '2026-11-25',
                            'assets/img/a2/cover.png',
                            [(R4[0], R4[1]), (R3[0], R3[1]), (R2[0], R2[1]), (A2[0], t2), (A1[0], t1_title), (A3[0], t3), (A4[0], t4), (A5[0], t5), (A6[0], t6)],
                            'tavino-dossier-ep1-plastics-data.zip', PACK1))
if r2_body is not None:
    with open(os.path.join(ROOT, 'who-supplies-americas-furniture/index.html'), 'w') as f:
        f.write(report_page(R2[0], R2[1], R2_LEDE, r2_body, D5, '2026-11-26',
                            'assets/img/reports/kg-test.png',
                            [(R4[0], R4[1]), (R3[0], R3[1]), (R1[0], R1[1]), (A2[0], t2), (A1[0], t1_title), (A3[0], t3), (A4[0], t4), (A5[0], t5), (A6[0], t6)],
                            'tavino-dossier-ep2-furniture-data.zip', PACK2))
if r3_body is not None:
    with open(os.path.join(ROOT, 'who-supplies-americas-auto-parts/index.html'), 'w') as f:
        f.write(report_page(R3[0], R3[1], R3_LEDE, r3_body, D6, '2026-11-26',
                            'assets/img/a2/cover.png',
                            [(R4[0], R4[1]), (R2[0], R2[1]), (R1[0], R1[1]), (A2[0], t2), (A1[0], t1_title), (A3[0], t3), (A4[0], t4), (A5[0], t5), (A6[0], t6)],
                            'tavino-dossier-ep3-autoparts-data.zip', PACK3))
if r4_body is not None:
    with open(os.path.join(ROOT, 'who-supplies-americas-lighting/index.html'), 'w') as f:
        f.write(report_page(R4[0], R4[1], R4_LEDE, r4_body, D7, '2026-11-26',
                            'assets/img/a2/cover.png',
                            [(R3[0], R3[1]), (R2[0], R2[1]), (R1[0], R1[1]), (A2[0], t2), (A1[0], t1_title), (A3[0], t3), (A4[0], t4), (A5[0], t5), (A6[0], t6)],
                            'tavino-dossier-ep4-lighting-data.zip', PACK4))

# ---------- Verify landing page (Supplier Check product; in sitemap) ----------
PAYHIP_BASIC = 'https://payhip.com/b/pAcZb'
PAYHIP_FULL = 'https://payhip.com/b/NvbAY'
PAYHIP_COMPARE = 'https://payhip.com/b/Kw4pP'
os.makedirs(os.path.join(ROOT, 'verify'), exist_ok=True)
verify = f'''{head('Verify a Chinese supplier before you pay — Tavino Supplier Check',
                   'A desk verification of any Chinese supplier: registry cross-check, factory-or-trader determination, red flags and a clear verdict. PDF report in 48 hours.',
                   '/verify/', 'assets/img/reports/kg-test.png')}
<body>
{HEADER}
<main>
<article>
<p class="meta">Tavino Supplier Check</p>
<h1>Before you wire the money, verify the supplier.</h1>
<p class="lede">Send us a Chinese supplier — a company name or a 1688 shop link. Within 48 hours you get a PDF report that says who they really are, what the red flags are, and whether we would pay them. A remote desk check, done from the China side, in English.</p>
<p>The maths is the whole pitch: a first deposit to a new supplier is usually in the thousands, and a wire sent to the wrong company does not come back. The Full check below is $79 — priced against the mistake it prevents, not against the paperwork it produces.</p>
<p><a class="btn btn-amber" href="{STRIPE_VERIFY_79}">Order verification — $79</a></p>
<p><a href="mailto:tavinosourcing@proton.me">Questions first? Email us</a></p>
<p class="small">Prefer to learn the method first? Our book <em>Importing from China: The Supplier Vetting Playbook</em> is also on Amazon Kindle{(' — <a href="' + AMAZON_KINDLE_URL + '">get it there</a>') if AMAZON_KINDLE_URL else ''}.</p>
<section style="background:#0A2E5F;color:#e8eef6;border-radius:16px;padding:24px 28px;margin:28px 0">
<h2 style="color:#fff;margin:0 0 8px;font-size:21px">See exactly what you get — sample report</h2>
<p style="margin:0 0 14px;font-size:15.5px;line-height:1.6">A real Supplier Check on a Dongguan watch-parts manufacturer, supplier details anonymized: verdict first, registry cross-check, factory-or-trader determination, price positioning, graded red flags, and payment terms. Read it before you pay us anything.</p>
<p style="margin:0"><a class="btn btn-amber" href="{BASE}/verify/sample-report/">Read the sample report</a> &nbsp;<a href="{BASE}/assets/downloads/tavino-supplier-check-sample.pdf" style="color:#fff;text-decoration:underline">or download the PDF</a></p>
</section>

<h2>What we check</h2>
<ul>
<li><strong>Identity match</strong> — the shop name against the registered legal company behind it.</li>
<li><strong>Official registry</strong> — registration status, capital, business scope, abnormal-operation and penalty records.</li>
<li><strong>Factory or trader?</strong> — licence scope, self-description and product structure, cross-checked three ways.</li>
<li><strong>Platform trade signals</strong> — shop age, transaction tier, repeat-buyer rate, any platform factory-inspection report.</li>
<li><strong>Records</strong> — litigation and dishonesty listings (Full and Compare).</li>
<li><strong>Price snapshot</strong> — your target product's dated tier prices and MOQ, positioned against two comparable suppliers (Full and Compare).</li>
</ul>
<p>Every report ends with a verdict — <strong>Verified</strong>, <strong>Partially verified</strong>, or <strong>Could not verify</strong> — a red-flag list, and a one-line ordering recommendation. Every number carries its source and date. What we cannot verify, we say so; that is part of the answer.</p>

<h2>What the checks catch</h2>
<p>From a recent check: a shop presenting itself as a 9-year factory. The registered company behind it was two years old, and the factory shown on its page belonged to a sister company. Verdict: real factory, messy paperwork — sample first, never prepay in full. That is the normal shape of a bad supplier: not a cartoon scam, just paperwork that does not match the story — invisible until someone checks.</p>

<h2>See a real report first</h2>
<p>This is an actual Supplier Check we ran on a Dongguan watch-parts manufacturer, with names and identifiers masked: <a href="{BASE}/verify/sample-report/">read the sample report</a> or <a href="{BASE}/assets/downloads/tavino-supplier-check-sample.pdf">download it as a PDF</a>.</p>

<h2>Choose your check</h2>
<p>Every check is researched by a person on the China side — registry by registry, record by record — so we take a limited number each week. If an order button below is live, a slot is open.</p>
<ul>
<li><strong>Basic — $49.</strong> Registry cross-check, status and penalty records, red-flag screen, verdict. One supplier. <a href="{PAYHIP_BASIC}">Order the Basic check</a></li>
<li><strong>Full — $79.</strong> Everything in Basic, plus factory-or-trader determination, platform trade signals, litigation and dishonesty records, price snapshot with two comparables, contact details cross-checked against a second source. One supplier. <a href="{STRIPE_VERIFY_79}">Order the Full check — $79</a></li>
<li><strong>Compare — $149.</strong> The Full check on up to five suppliers for the same product, one comparative report with a ranked recommendation, within 48 hours. <a href="{PAYHIP_COMPARE}">Order the Compare check</a></li>
</ul>

<h2>How it works</h2>
<ul>
<li>1. Order above — the Full check checks out securely via Stripe; Basic and Compare via Payhip.</li>
<li>2. Email your supplier's company name and/or 1688 shop link, plus the product you plan to buy, to <strong>tavinosourcing@proton.me</strong>.</li>
<li>3. Your report lands in your inbox within 48 hours of us receiving the details.</li>
</ul>
<p class="small">Scope, stated plainly: this is a remote desk verification based on platform records, public registries and the supplier's public materials. It is not an on-site factory audit and does not replace one — it is the check you run before an audit (or a deposit) is worth paying for.</p>

<h2>Want the whole order handled?</h2>
<p>Verification is step one. If you would rather not run the rest yourself — supplier negotiation in Chinese, ordering on 1688, payment, photo QC, consolidation and international shipping — our <a href="{BASE}/sourcing-service/">full-service sourcing</a> does it end to end: you approve one itemized quote, pay our service fee, wire the supplier directly for the goods, and receive the shipment. You stay the importer of record; we never take title to your goods.</p>

{'''<section class="subscribe-quiet">
<h2 style="color:var(--navy);font-size:20px;margin:0 0 8px">Not ordering yet?</h2>
<p>Subscribe to the free weekly brief — the same research, published as we find it.</p>
<script async src="https://subscribe-forms.beehiiv.com/v3/loader.js" data-beehiiv-form="''' + BEEHIIV_FORM + '''"></script>
</section>''' if BEEHIIV_ENABLED else ''}
</article>
</main>
{FOOTER}'''
# /verify/ + /pricing/ are the check tool (2026-12-22 launch): copy MVP, strip noindex
_mvp = os.path.expanduser('~/tavino-kb/2026-12-21-verify-agent-mvp')
for _src, _dst in [('index.html','verify/index.html'),('pricing.html','pricing/index.html'),
                   ('logic.js','verify/logic.js'),('data.js','verify/data.js'),('config.js','verify/config.js'),
                   ('config.js','pricing/config.js')]:
    _sp = os.path.join(_mvp, _src)
    if os.path.exists(_sp):
        os.makedirs(os.path.dirname(os.path.join(ROOT,_dst)), exist_ok=True)
        _txt = open(_sp).read().replace('<meta name="robots" content="noindex,nofollow">\n','')
        if _dst.endswith('.html'):
            _txt = inject_ga_funnel(_txt)
            if 'tavino-footer-links' not in _txt and '</body>' in _txt:
                _txt = _txt.replace('</body>', '<footer class="tavino-footer-links" style="border-top:1px solid #e3e6eb;margin-top:44px;padding:18px 20px;text-align:center;color:#5b6572;font-size:14px"><a href="https://tavinosourcing.com/support/">Support</a> \u00b7 <a href="https://tavinosourcing.com/privacy/">Privacy</a> \u00b7 <a href="https://tavinosourcing.com/terms/">Terms</a></footer>\n</body>', 1)
        open(os.path.join(ROOT,_dst),'w').write(_txt)

# ---------- Keyword Audit landing page (SEO judgement report, $59 one-off; in sitemap) ----------
os.makedirs(os.path.join(ROOT, 'keyword-audit'), exist_ok=True)
_kw_cta = (f'<p><a class="btn btn-amber" href="{STRIPE_KW_AUDIT_59}">Order the Keyword Audit — $59</a></p>'
           if STRIPE_KW_AUDIT_59 else
           '''<p><a class="btn btn-amber" href="mailto:tavinosourcing@proton.me?subject=Keyword%20Audit%20order%20—%20%2459&body=My%20site%3A%20">Order by email — $59</a></p>
<p class="small">Online checkout is being switched on. Until it is live: email us your site URL and we reply with a secure Stripe payment link — same $59, and the 2-business-day clock starts when your payment lands.</p>''')
_kw_mini = f'''<div class="summary-box">
<h3 style="margin:0 0 8px">Start smaller: the $9 Mini Verdict</h3>
<p style="margin:0 0 14px">15 keywords judged with SERP evidence, a one-line diagnosis of your site, your biggest competitor gap, and your first step for the next 90 days. Report within 2 business days.</p>
<p style="margin:0"><a class="btn btn-navy" href="{STRIPE_KW_MINI_9}">Order the Mini Verdict — $9</a></p>
<p class="small" style="margin:10px 0 0">New here? The first 3 Mini Verdicts are free — email your website URL to tavinosourcing@proton.me and ask for one. All we ask in return is a one-line testimonial if it helps you.</p>
</div>'''
keyword_audit = f'''{head('Keyword Audit — which keywords your small site can actually win — Tavino',
                   'Give us your URL. We check the live top 10 for every candidate keyword and tell you which ones a site at your current weight can actually win — with the SERP evidence attached. $59, one-off, report within 2 business days.',
                   '/keyword-audit/', 'assets/img/reports/kg-test.png')}
<body>
{HEADER}
<main>
<article>
<p class="meta">Tavino Keyword Audit</p>
<h1>Raw data is cheap. Knowing which keywords you can actually win is the part worth paying for.</h1>
<p class="lede">Send us your site&rsquo;s URL. We pull the candidate keywords, open the live Google top 10 for each one, and judge — at <em>your</em> site&rsquo;s current weight, not a big site&rsquo;s — which terms are winnable, which are traps, and which to attack first. You get a finished judgement with the evidence attached. Not another dashboard, not a raw keyword dump.</p>
{_kw_cta}
<p><a href="mailto:tavinosourcing@proton.me">Questions first? Email us</a></p>

<h2>Why a suite&rsquo;s difficulty score misleads small sites</h2>
<p>The big SEO suites grade keyword difficulty from a large site&rsquo;s point of view. A term scored &ldquo;hard&rdquo; can have a top 10 full of small niche sites and forum threads — beatable today, by you — while a term scored &ldquo;easy&rdquo; can be owned by app-store listings or an AI Overview that eats the clicks before anyone scrolls. The score cannot see either. We look at who actually holds the top 10, term by term. That is the whole product.</p>

<h2>How the audit works — three steps, three filters</h2>
<ol>
<li><strong>Profile and pull.</strong> We profile your site — what it already ranks for, its current weight, the topics it owns — then expand and filter a candidate keyword set (production scope: roughly 3,000 candidates filtered down).</li>
<li><strong>Judge every serious candidate against the live SERP.</strong> For each term that survives filtering (roughly 400 at production scope), we open the actual top 10 and run three filters:
<ul>
<li><strong>Intent traps</strong> — terms where Google hands the clicks to platform or app-store listing pages, so content cannot win no matter how good it is. Marked: do not spend content effort here.</li>
<li><strong>AI Overview exposure</strong> — terms where an AI answer sits on top and discounts the clicks even a #1 ranking would earn. Marked and downgraded before we tell you to write anything.</li>
<li><strong>Incumbent composition</strong> — who really holds the top 10: big brands and medical-grade authorities, or same-weight small sites and forum threads? The count of weak incumbents is the winnability signal a difficulty score hides.</li>
</ul></li>
<li><strong>One order of attack.</strong> Everything is merged into a single priority sequence: terms where you already sit at positions 11&ndash;20 first, then winnable long-tail, then the terms that need authority you do not have yet — laid out as a 90-day, three-batch plan, not a spreadsheet.</li>
</ol>

<h2>What you receive</h2>
<ul>
<li><strong>Site status page</strong> — your current ranking footprint and the exact criteria we judged against.</li>
<li><strong>Opportunity keyword table</strong> — every judged term with its verdict: attack / watch / skip, and the content form we recommend for it (guide, tool page, comparison, Q&amp;A).</li>
<li><strong>Per-keyword evidence appendix</strong> — for each term, the live top-10 list we based the verdict on, so you can open the same SERP and check our call yourself.</li>
<li><strong>90-day action sequence</strong> — three batches, in order, with the reasoning for each batch.</li>
<li><strong>Competitor-gap overview</strong> — the same-weight rivals who keep appearing in the top 10s you are absent from, and which clusters they cover that you do not.</li>
</ul>
<p>One thing we will not do: promise rankings. We show you which fights are winnable at your current weight and the evidence behind each call. What we cannot verify, we mark as not fetched — we never fill a gap with an invented number.</p>

<h2>From a real audit (excerpt)</h2>
<p>We ran this audit on <strong>plungelog.app</strong>, a cold-plunge content site. In the sample pass, 11 candidate keywords were judged with live SERP evidence: <strong>8 attackable, 1 watch, 2 already held</strong> — the site itself already ranks #2 for both held terms (&ldquo;how long to cold plunge&rdquo; and &ldquo;cold plunge before or after workout&rdquo;).</p>
<ul>
<li><strong>None</strong> of the 11 terms&rsquo; top results was dominated by a big medical site — every one was held by same-weight niche sites. A suite difficulty score systematically overrates this whole keyword set for a site like this.</li>
<li>The 8 attackable terms all sat in clusters the site had never touched: <em>equipment, maintenance and cost</em> — e.g. &ldquo;cold plunge chiller vs ice cost&rdquo; (5 of the top 5 are small niche sites), &ldquo;how to keep cold plunge water clean&rdquo; (5 of 5), &ldquo;how often replace cold plunge filter&rdquo; (4 of 4).</li>
<li>The headline judgement: <strong>stop stacking articles in the protocol cluster — you have already won it. The open door is the cluster next door.</strong></li>
<li>The 90-day order that followed: a tool page first (an ice-amount calculator, extending the calculator the site already runs), then the maintenance cluster written as one interlinked batch, then comparisons and audience terms.</li>
<li>The competitor-gap page named the rival that kept showing up — dipandheat.com, present in the top results for 4 of the 11 terms — and the clusters it covers that plungelog.app does not.</li>
</ul>
<p class="small">Fields the sample did not fetch (search volume and CPC were not pulled in that pass) are marked &ldquo;not fetched&rdquo; in the report itself — the same rule applies to yours.</p>

<h2>Price and terms</h2>
<ul>
<li><strong>$59, one-off.</strong> One site — or, if you run several small sites, your whole portfolio for the same $59.</li>
<li><strong>Report within 2 business days</strong> of payment and your site URL reaching us.</li>
<li><strong>No subscription, no auto-renewal.</strong> If the audit proves useful, we can re-run it periodically as competitors move — each round priced on its own, and you can stop any time.</li>
</ul>
{_kw_cta}
{_kw_mini}

<h2>How to order</h2>
<ul>
<li>1. Pay the $59 (Stripe checkout — see above).</li>
<li>2. The checkout page asks for your website URL — that is all we need to start. Seed topics, if you have them, are welcome by email.</li>
<li>3. Your report lands in your inbox within 2 business days.</li>
</ul>
<p class="small">Ordering the $9 Mini Verdict instead? The checkout page asks for your website URL — that's all we need to start.</p>
<p class="small">This is a desk research product based on live search results and public data, produced by Tavino LLC. It is independent of our supplier-verification service — if you need a Chinese supplier checked instead, see <a href="{BASE}/verify/">Supplier Check</a>.</p>
</article>
</main>
{FOOTER}'''
with open(os.path.join(ROOT, 'keyword-audit/index.html'), 'w') as f:
    f.write(keyword_audit)

# ---------- Sample report page (anonymized real check; trust piece for /verify/) ----------
os.makedirs(os.path.join(ROOT, 'verify/sample-report'), exist_ok=True)
sample_report = f'''{head('Sample supplier verification report — Tavino Supplier Check',
                   'An anonymized real Supplier Check: verdict, registry cross-check, factory-or-trader determination, price positioning, graded red flags and payment terms for a Dongguan watch-parts manufacturer.',
                   '/verify/sample-report/', 'assets/img/reports/kg-test.png')}
<body>
{HEADER}
<main>
<article>
<p class="meta">Tavino Supplier Check &middot; Sample report</p>
<h1>Supplier Verification Report — Sample</h1>
<p class="lede"><strong>Sample — supplier details anonymized.</strong> This is an actual check we ran, with the company name, shop link, contact numbers and identifiers withheld. The structure, evidence grading and wording are exactly what a paying client receives.</p>
<ul>
<li><strong>Supplier:</strong> Supplier A — a Dongguan-based watch-parts manufacturer (mod case kits; smartwatch straps &amp; cases), Dalang, Dongguan, Guangdong</li>
<li><strong>Channel:</strong> 1688 shop (URL withheld)</li>
<li><strong>Check date:</strong> 2026-11-21 &middot; <strong>Type:</strong> remote desk verification</li>
<li><strong>PDF version:</strong> <a href="{BASE}/assets/downloads/tavino-supplier-check-sample.pdf">download this report as a PDF</a></li>
</ul>

<section style="background:#0A2E5F;color:#e8eef6;border-radius:16px;padding:24px 28px;margin:28px 0">
<h2 style="color:#fff;margin:0 0 8px;font-size:21px">Verdict: Partially verified — go for a sample, no-go for bulk yet</h2>
<p style="margin:0;font-size:15.5px;line-height:1.6">A real, factory-backed supplier; safe to sample now. Two entity questions (Flags 1–2 below) must close before any bulk order or full prepayment: the contracting company is two years old behind a nine-year-old shop, and the plant sits with a sister company, not the entity you would pay.</p>
</section>

<h2>1. Identity &amp; registration</h2>
<ul>
<li>Shop display name and legal company name match exactly (name withheld); the shop publishes a photo of its business licence.</li>
<li>Platform-stated incorporation date: <strong>8 Nov 2023</strong> (1688 merchant profile).</li>
<li>Platform tenure: <strong>9 years on 1688</strong> — the shop account is far older than the contracting company (Flag 1).</li>
<li>Shop-published address: Dalang Town, Dongguan, Guangdong (full address in the client report).</li>
<li><strong>Could not verify in this pass:</strong> registered capital, legal representative, unified credit code, penalty / abnormal-operation records. The public registry mirrors were behind verification walls at check time; per our policy these fields are reported as unverified rather than estimated.</li>
</ul>

<h2>2. Factory or trader?</h2>
<p>Evidence points to a real manufacturer behind the shop:</p>
<ul>
<li>1688 badges: &ldquo;Super Factory&rdquo; and &ldquo;One-Diamond Factory 2026&rdquo;; platform ranking data cites a 2,200&nbsp;m&sup2; facility and a completed in-depth factory audit.</li>
<li>The shop publishes factory-exterior and equipment photos, and sells under its own house brand in a focused product line (watch cases and straps).</li>
<li>One structural caveat: the factory described in the shop&rsquo;s own company introduction is a <strong>different legal entity</strong> — a sister company (name withheld) credited there with the plant, the production lines and &ldquo;dozens of domestic and international patents&rdquo;. The two companies share the house brand and the same address.</li>
</ul>
<p>Reading: the supplier is best understood as the sales arm of a factory group — not a shell, but the entity you would contract and pay is not the entity that manufactures (Flag 2).</p>

<h2>3. Platform trading signals (1688, checked 2026-11-21)</h2>
<ul>
<li>Repeat-purchase rate: <strong>58.2%</strong> &middot; quality pass rate <strong>99.8%</strong> &middot; overall fulfilment <strong>98.2%</strong></li>
<li>Service score 4.0 / 5 — consultation 4.0, after-sales 3.7, logistics 3.1, product experience 3.0</li>
<li>Checked SKU (316L mod case kit): rated 5.0, 200+ reviews, 100% positive; 70+ sets sold</li>
<li>Followers 2,856; cross-border supply: yes; stated export regions include Europe, North America, Southeast Asia, Middle East, Africa, South America and Northeast Asia</li>
</ul>

<h2>4. Price positioning</h2>
<ul>
<li>Checked SKU: <strong>&yen;120/set</strong> with resin strap, <strong>&yen;180/set</strong> with steel strap, MOQ 1 set (live page, 2026-11-21). Our 2026-11-16 snapshot of the same offer read &yen;120&ndash;210; the top configuration had come down ~&yen;30.</li>
<li>Same-shop range for case kits: &yen;120&ndash;730 depending on material and finish. Against the five comparable mod-kit suppliers in our category snapshot, this supplier sits <strong>mid-range</strong> — neither the cheapest claim nor an outlier.</li>
<li>Category context from our 2026-12-14 sampled price bands (whole watches, not mod kits — context only): 1688 electronic/quartz watches &yen;0.67&ndash;22.92 and smart watches &yen;16.5&ndash;151.9 (n=47); Alibaba quartz $0.35&ndash;12.90, automatic $16.80&ndash;120 (n=50); US retail (Walmart) $12.71&ndash;62 (n=45). A machined steel case kit at &yen;120&ndash;180 is an accessory price, not a whole-watch price, and is not directly comparable to those bands.</li>
</ul>

<h2>5. Red flags, graded</h2>
<p>Every claim in a Tavino report carries an evidence grade: <strong>Confirmed</strong> (independent or documentary evidence), <strong>Partly</strong> (platform-stated or single-source), <strong>Not verified</strong> (could not be checked — stated, never estimated).</p>
<ul>
<li><strong>Flag 1 (medium) — tenure vs. entity age. Grade: Confirmed mismatch.</strong> The shop claims 9 years on the platform; the contracting company was incorporated in Nov 2023. Common when a shop is re-registered under a new entity, but ask for the business licence and confirm which entity issues the proforma invoice before a bulk order.</li>
<li><strong>Flag 2 (medium) — manufacturing claims sit with the sister company. Grade: Confirmed.</strong> The plant and patents belong on paper to the sister company, not to the supplier. If QC responsibility or IP matters for your order, get the relationship in writing.</li>
<li><strong>Flag 3 (low) — mediocre service sub-scores. Grade: Partly (platform data).</strong> Product experience 3.0/5 and logistics 3.1/5 sit oddly next to a 99.8% quality-pass rate. Expect average communication and shipping speed; keep first orders on 1688 escrow.</li>
<li><strong>Contact details. Grade: Not verified.</strong> The shop publishes one landline and one mobile (withheld here; the client report carries them in full). They could not be independently confirmed outside 1688 in this pass — treat as shop-published only and confirm on first contact before paying any deposit.</li>
<li><strong>Registry depth. Grade: Not verified.</strong> Capital, legal representative and penalty records were inaccessible at check time (see &sect;1).</li>
<li>Note: the shop&rsquo;s platform main category is registered as &ldquo;digital / computers&rdquo; while it sells watch parts — cosmetic and common on 1688; no action needed.</li>
</ul>

<h2>6. Payment terms we would insist on</h2>
<ul>
<li>Sample first (MOQ is 1 set — there is no reason to skip this), first order via 1688 platform escrow, never full prepayment to a bank account on order one.</li>
<li>Before scaling: business licence copy received, contracting entity confirmed, and the proforma invoice issued by that same entity.</li>
<li>Get the sister-company relationship in writing if QC or IP responsibility matters.</li>
<li>On arrival, check fit and finish of the case kit (buyer reviews praise fit; 70+ sold on the checked SKU).</li>
</ul>

<h2>Appendix — method, sources, limits</h2>
<p class="small">Desk verification from 1688 platform data (merchant profile, product pages, platform rankings) and public web sources, checked 2026-11-21; category price bands from Tavino&rsquo;s 2026-12-14 sampled listings (sample sizes stated in &sect;4). This is not an on-site factory audit and does not replace one. Fields marked &ldquo;could not verify&rdquo; were inaccessible at check time and were not estimated. Prices are snapshots and move; re-confirm before ordering.</p>
<p class="small">Sources: 1688 shop profile &amp; offer page (2026-11-21); 1688 platform ranking/wiki pages (Nov 2026); Tavino mod-kit category snapshot (2026-11-16); Tavino sampled price bands (2026-12-14).</p>

<section class="verify-card">
<h2>Want this check on your supplier?</h2>
<p>Registry cross-check, factory-or-trader determination, graded red flags and a clear verdict, in a PDF report within 48 hours. Full check $79, priced against the deposit it protects.</p>
<p><a class="btn btn-amber" href="{STRIPE_VERIFY_79}">Order verification &mdash; $79</a></p>
<p style="font-size:14.5px;margin:0"><a href="{BASE}/verify/" style="color:#fff;text-decoration:underline">Check a quote checks</a> &middot; <a href="mailto:tavinosourcing@proton.me" style="color:#fff;text-decoration:underline">Questions first? Email us</a> &middot; <a href="{STRIPE_PLAYBOOK_19}" style="color:#fff;text-decoration:underline">Not ready? Get the $19 Playbook first</a></p>
</section>
</article>
</main>
{FOOTER}'''
with open(os.path.join(ROOT, 'verify/sample-report/index.html'), 'w') as f:
    f.write(sample_report)

# ---------- Full-service sourcing page (代采; top of the sourcing ladder) ----------
os.makedirs(os.path.join(ROOT, 'sourcing-service'), exist_ok=True)
sourcing_service = f'''{head('Full-Service Sourcing from China — We Find, Verify, Buy and Ship | Tavino',
                   'Done-for-you purchasing from Chinese suppliers: shortlist, verification, ordering, photo QC, consolidation and international shipping. You pay the supplier directly; our service fee is separate. You stay the importer of record.',
                   '/sourcing-service/', 'assets/img/reports/kg-test.png')}
<body>
{HEADER}
<main>
<article>
<p class="meta">Tavino Sourcing Service</p>
<h1>You approve one quote. We handle China.</h1>
<p class="lede">We are your <strong>buyer's agent in China</strong> — the modern version of the old comprador, except our pay is a stated service fee, not a hidden cut of the goods. We sit on your side of the table: no supplier commissions, no kickbacks, no margin buried in the product price or the exchange rate. Tell us what you want to buy. We find the suppliers, verify who they really are, negotiate in Chinese, place the order, check the goods with photos before they leave, and coordinate export and international shipping. You approve one itemized quote; our service fee is paid to Tavino, and the product cost never passes through our hands. No 1688 account or supplier chat thread of your own needed.</p>
<p><a class="btn btn-amber" href="mailto:tavinosourcing@proton.me?subject=Full-service%20sourcing%20enquiry">Start with an email — tavinosourcing@proton.me</a></p>
<p>Not sure about a supplier yet? Start smaller: <a href="{STRIPE_VERIFY_79}">order the $79 supplier verification</a> first, or <a href="{BASE}/verify/sample-report/">read a sample verification report</a> to see how we work before you commit to anything.</p>

<h2>What is included</h2>
<ul>
<li><strong>Supplier shortlist</strong> — candidates from 1688 and factory-direct channels, priced against our <a href="{BASE}/import-cost-guides/">{GUIDE_COUNT} sampled category price bands</a> so you can see where every quote sits in the market, with sample sizes stated.</li>
<li><strong>Verification before money moves</strong> — the same registry cross-check, factory-or-trader determination and graded red-flag screen as our <a href="{BASE}/verify/">Supplier Check</a>, run on the supplier you are about to wire. If the check fails, we stop and tell you why before any payment reaches the supplier.</li>
<li><strong>Negotiation and ordering</strong> — MOQ, tier pricing, packaging, labelling and lead time negotiated in Chinese; we place the order as your agent, and you wire the product cost directly to the supplier against their invoice.</li>
<li><strong>Photo QC before dispatch</strong> — quantity, packaging and visible defects photographed and sent to you before the goods leave the warehouse. Third-party inspection (AQL) can be arranged at cost when the order value justifies it.</li>
<li><strong>Export and international shipping, coordinated</strong> — a licensed Chinese export agent handles foreign-exchange settlement, customs declaration and the international leg; we coordinate the whole chain and consolidate multiple suppliers into one shipment where it saves freight. You deal with one point of contact: us.</li>
<li><strong>Photo and email updates</strong> — we send status updates in English at each milestone, for both legs: supplier to consolidation warehouse, and the international leg to your door, so you never have to chase a Chinese tracking page.</li>
<li><strong>One point of contact</strong> — every update, photo and document from us, in English. No supplier is ever given your contact details unless you ask us to introduce you.</li>
</ul>

<h2>How it works</h2>
<ul>
<li>1. <strong>Email us the brief</strong> — product, quantity, target price if you have one, destination country, and any spec or reference link. Photos and competitor links help.</li>
<li>2. <strong>Shortlist and verification</strong> — we come back with supplier options, dated prices positioned against the category band, and our verification verdict on the recommended supplier.</li>
<li>3. <strong>One itemized quote</strong> — product cost, domestic freight, international freight estimate, and our service fee as separate lines. Nothing is buried in the product price.</li>
<li>4. <strong>Service fee first, then we order</strong> — our service fee is paid to Tavino by card or bank transfer; we then negotiate and place the order with the verified supplier.</li>
<li>5. <strong>The goods money bypasses us</strong> — depending on the supplier, you wire the product cost directly to the supplier, pay through 1688's cross-border RMB settlement, or pay a licensed export agent who settles with the supplier and handles customs and international freight (see the three payment routes below). Title to the goods is yours throughout.</li>
<li>6. <strong>QC photos, then shipment</strong> — you see the goods before they move; freight and duties are passed through at cost with receipts, and we send photo and email updates on both shipping legs until delivery.</li>
</ul>
<p>Timelines depend on the supplier's production lead time and the shipping lane; both are stated in your quote before you pay, and we update you at every milestone rather than promising a date we do not control.</p>

<h2>Pricing, stated plainly</h2>
<ul>
<li><strong>Service fee: 5% of the product cost, minimum $149 per order.</strong> Quoted as a fixed line before you pay — it does not grow after approval.</li>
<li><strong>Product cost never passes through our hands.</strong> We act as your buyer's agent, not as a reseller, and we take no commission from suppliers. Three payment routes, chosen by supplier type and stated in your quote:
<ul>
<li><strong>Supplier can receive USD</strong> (export-licensed factories): you wire the product cost directly to the supplier against their invoice.</li>
<li><strong>Domestic-only 1688 supplier</strong> (RMB only): you pay through 1688's official cross-border RMB settlement (Kuajingbao) — we set up the order and walk you through the payment step; you never negotiate or chat with the supplier.</li>
<li><strong>Larger orders</strong>: you pay a licensed Chinese export agent, who settles with the supplier by corporate transfer, declares customs and arranges international freight. We negotiate and coordinate; the agent runs the money-and-freight channel. Agent fees (typically around 1% of goods value) are passed through at cost.</li>
</ul></li>
<li><strong>Pass-through at cost:</strong> domestic freight, international freight and any duties or taxes are charged at the amount actually paid, with receipts available. We do not mark up freight or hide margin in the exchange rate; the rate used is stated on your quote.</li>
<li><strong>Service fee before ordering.</strong> We do not extend credit and we do not hold inventory — which is how the fee stays at 5% instead of a trader's margin. If a supplier fails verification, we stop before you wire anything and tell you why; the service fee for work already done is itemized.</li>
<li><strong>You are the importer of record.</strong> Goods are bought for you and shipped to you, and import compliance in your country (duties, product regulations, labelling) remains yours — we flag what we know, in writing, before you pay.</li>
</ul>

<h2>Factory checks, two ways</h2>
<p>Want eyes on the factory before you commit? Two tiers, stated in your quote before you pay:</p>
<ul>
<li><strong>Remote factory walkthrough — arranged where the supplier agrees.</strong> A supplier-led live video walkthrough of the premises, production lines, equipment and stock, which we attend remotely where the supplier agrees to host one; photos from the call are filed to your order record.</li>
<li><strong>On-site audit or inspection — third-party, always.</strong> Any in-person factory audit or inspection is done by an independent inspection firm (QIMA, SGS or similar), never by us — we have no inspectors on staff, and an independent report is worth more than our own say-so. You book and pay the firm directly; we coordinate access with the supplier, write the checklist around your product and its risks, interpret the report in plain language, and follow up on corrective actions with the supplier. You pay the firm directly — the fee never passes through us and carries no markup from us.</li>
</ul>

<h2>Why importers hand this over</h2>
<p>The hard part of buying from China is rarely the product price. It is knowing whether the company behind the shop page is who it claims to be, whether the quote sits inside the real market band, and who notices when production slips. That judgement is what our <a href="{BASE}/verify/sample-report/">verification reports</a> and <a href="{BASE}/import-cost-guides/">sampled price data</a> already do for clients who order themselves; this service simply runs the whole chain for clients who would rather spend their hours selling.</p>
<p>Scope, stated plainly: we are your buyer's agent, not a manufacturer, freight forwarder or customs broker — export declaration and international freight run through licensed agents we coordinate. We do not guarantee a supplier's product quality beyond the checks described above, and for high-value orders we will recommend third-party inspection before final payment to the supplier.</p>

<section class="verify-card">
<h2>Send us the brief</h2>
<p>Product, quantity, destination, target price if you have one. We reply with what a shortlist and quote would look like — no obligation, and no payment until you approve an itemized quote.</p>
<p><a class="btn btn-amber" href="mailto:tavinosourcing@proton.me?subject=Full-service%20sourcing%20enquiry">Email tavinosourcing@proton.me</a></p>
<p style="font-size:14.5px;margin:0"><a href="{BASE}/verify/" style="color:#fff;text-decoration:underline">Just verify a supplier — 2 free checks</a> &middot; <a href="{BASE}/verify/sample-report/" style="color:#fff;text-decoration:underline">Read the sample report</a> &middot; <a href="{STRIPE_PLAYBOOK_19}" style="color:#fff;text-decoration:underline">Get the $19 Playbook</a></p>
</section>
</article>
</main>
{FOOTER}'''
with open(os.path.join(ROOT, 'sourcing-service/index.html'), 'w') as f:
    f.write(sourcing_service)

# ---------- Thanks page (post-subscribe landing; not indexed, not in sitemap) ----------
thanks_head = head('Thanks — your data packs — Tavino',
                   'Thanks for subscribing. Your Tavino data packs are here.',
                   '/thanks/', 'assets/img/reports/kg-test.png')
thanks_head = thanks_head.replace('</head>', '<meta name="robots" content="noindex">\n</head>')
thanks = f'''{thanks_head}
<body>
{HEADER}
<main>
<article>
<p class="meta">Tavino research</p>
<h1>You're in — here are your data packs</h1>
<p class="lede">All episode packs, as CSVs with a sources README. Save them now; they are also in your welcome email.</p>
<ul>
<li><a href="{BASE}/who-supplies-americas-lighting/">Episode 4 — The #1 "Chinese Supplier" of US Lighting Is a Thai Auto-Parts Factory</a><br><a href="{BASE}/assets/downloads/tavino-dossier-ep4-lighting-data.zip">Download the lighting data pack (HS 9405, ZIP)</a> — 8 identified shippers, top US importers, six export-listing price bands</li>
<li><a href="{BASE}/who-supplies-americas-auto-parts/">Episode 3 — The #1 "Chinese Supplier" of US Auto Parts Is Advance Auto Parts Itself</a><br><a href="{BASE}/assets/downloads/tavino-dossier-ep3-autoparts-data.zip">Download the auto parts data pack (HS 8708, ZIP)</a> — 8 identified shippers, top-10 US importers, brake-disc price band</li>
<li><a href="{BASE}/who-supplies-americas-furniture/">Episode 2 — The 2.6-Kilogram Furniture Company</a><br><a href="{BASE}/assets/downloads/tavino-dossier-ep2-furniture-data.zip">Download the furniture data pack (HS 9401/9403, ZIP)</a> — 8 identified shippers, top-10 US importers, Anji chair price band</li>
<li><a href="{BASE}/who-supplies-americas-plastics/">Episode 1 — Eight of America's Top Plastic-Goods "Suppliers" Are Logistics Shells</a><br><a href="{BASE}/assets/downloads/tavino-dossier-ep1-plastics-data.zip">Download the plastics data pack (HS 3925/3926, ZIP)</a> — 9 identified shippers, real US buyers, PVC-blinds price band</li>
</ul>
<p><a href="{BASE}/">← Back to the research</a></p>
</article>
</main>
<script>
document.addEventListener("click", function(e){{
  var a = e.target.closest ? e.target.closest('a[href*="/assets/downloads/"]') : null;
  if (!a || !window.clarity) return;
  var m = (a.getAttribute("href") || "").match(/ep(\d)/);
  clarity("event", "datapack_click_ep" + (m ? m[1] : "x"));
}});
</script>
{FOOTER}'''
with open(os.path.join(ROOT, 'thanks/index.html'), 'w') as f:
    f.write(thanks)

# ---------- Homepage ----------
def cover_art(kicker, big, line):
    return (f'<div class="cover-art"><span class="ca-kicker">{html.escape(kicker)}</span>'
            f'<span class="ca-big">{html.escape(big)}</span>'
            f'<span class="ca-line">{html.escape(line)}</span></div>')

def dossier_card(slug, t, d, ep_label, big, line):
    return (f'<a class="card" href="{BASE}/{slug}/">{cover_art("Two-Sided Dossier", big, line)}'
            f'<div><span class="ep-tag">{html.escape(ep_label)}</span>'
            f'<h3>{html.escape(t)}</h3><p>{html.escape(d)}</p></div></a>\n')

def guide_card(slug, t, d, kicker, big, line):
    return (f'<a class="card" href="{BASE}/{slug}/">{cover_art(kicker, big, line)}'
            f'<div><h3>{html.escape(t)}</h3><p>{html.escape(d)}</p></div></a>\n')

featured = (f'<a class="card featured" href="{BASE}/{R4[0]}/">'
            + cover_art('Two-Sided Dossier · Latest', '0',
                        "identified Chinese household-lighting factories in the top eight")
            + f'<div><span class="ep-tag">Episode 4 · HS 9405</span>'
              f'<h3>{html.escape(R4[1])}</h3><p>{html.escape(D7)}</p></div></a>\n')

dossier_cards = ''
dossier_cards += dossier_card(R3[0], R3[1], D6, 'Episode 3 · HS 8708', '6 of 8',
                              'top suppliers are real factories — a first for this series')
dossier_cards += dossier_card(R2[0], R2[1], D5, 'Episode 2 · HS 9401/9403', '2.6 kg',
                              "average weight of one 'metal furniture' shipment by the #1 shipper")
dossier_cards += dossier_card(R1[0], R1[1], D4, 'Episode 1 · HS 3925/3926', '8 of 9',
                              'top shippers are logistics shells, not factories')

guide_cards = ''
guide_cards += guide_card(A6[0], t6, D10, 'Field note', '10 of 200',
                          'major defects in the sample - and the lot still passes AQL 2.5, by design')
guide_cards += guide_card(A5[0], t5, D9, 'Field note', '0 of 10',
                          'shops publish a sample fee - the number that decides the deal is the one left blank')
guide_cards += guide_card(A4[0], t4, D8, 'Field note', '\u00a53.08',
                          'what a \u00a50.88 custom air freshener card really costs once sample fees and add-ons land')
guide_cards += guide_card(A2[0], t2, D2, 'Field note', '12.2M',
                          'plastic-parts bills of lading in the record — the buyers are not who the ranking says')
guide_cards += guide_card(A3[0], t3, D3, 'Field note', '$15,020',
                          'what an $8,900 Chery costs landed in Lagos — FOB, freight and the full tax stack')
guide_cards += guide_card(A1[0], t1_title, D1, 'Guide', '5 steps',
                          'the desk check to run on any 1688 supplier before money moves')
home_desc = 'Check a 1688 supplier quote before you pay: 2 free instant checks from 1,301 sampled shops and 2,684 listings across 16 categories in depth, plus 74 import-cost category guides.'
home = f'''{head('Tavino — Check a 1688 Supplier Quote Before You Pay', home_desc, '/', 'assets/img/a1/img-1.jpg')}
<body>
{HEADER}
<main>
<section class="fhero">
<span class="fshape s1" aria-hidden="true"></span><span class="fshape s2" aria-hidden="true"></span><span class="fshape s3" aria-hidden="true"></span><span class="fshape s4" aria-hidden="true"></span>
<div class="hero-grid"><div class="hero-left"><span class="feyebrow">China sourcing intelligence</span>
<h1>Check the quote.<br><span class="grad">Before you pay.</span></h1>
<p class="flede">Before you pay a deposit, check the quote against 1,301 sampled 1688 shops. Two checks free, no signup.</p>
<p style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin-top:26px"><a class="fbtn fbtn-navy" href="{BASE}/verify/">Check</a><button type="button" class="fbtn fbtn-light copy-email" data-email="tavinosourcing@proton.me" title="Click to copy">Copy our email</button><a class="fbtn fbtn-light" href="{BASE}/checklist/">Free checklist</a></p></div>
<div style="margin:0;background:#fff;border:1px solid #e3e9f2;border-radius:16px;padding:18px 22px;text-align:left;box-shadow:0 10px 30px rgba(10,46,95,.08)">
<div style="font-size:13px;letter-spacing:.16em;text-transform:uppercase;color:#5b6a78;font-weight:700">Sample verdict</div><div style="display:flex;justify-content:space-between;align-items:center;margin:10px 0"><b style="color:#0A2E5F;font-size:24px">The quote is too cheap</b> <span style="background:#fdecec;color:#b3261e;border-radius:999px;padding:5px 13px;font-size:13px;font-weight:700;white-space:nowrap;flex:none;margin-left:12px">Bait price</span></div><div style="height:13px;border-radius:7px;background:linear-gradient(90deg,#e8a09a 0 32%,#f3d9a4 32% 48%,#a8d5b5 48% 100%);position:relative;margin:16px 0 6px"><i style="position:absolute;left:18%;top:-6px;width:4px;height:25px;background:#1c2733;border-radius:2px"></i></div><div style="display:flex;justify-content:space-between;font-size:13px;color:#5b6a78"><span>Bait zone</span><span>Credible band</span></div>
<p style="margin:8px 0 0;color:#445">In our Dec 2026 sample of 1,109 sampled 1688 listings, only 15% carried a factory signal and 68% carried neither factory nor trading signal. A price far below the credible band is usually a deposit, a part, or a different configuration — not the product you asked for.</p>
</div></div>
<style>.hero-grid{{display:grid;grid-template-columns:1.1fr .9fr;gap:48px;align-items:center;text-align:left;max-width:1060px;margin:0 auto}}.hero-left .flede{{margin-left:0}}.fhero h1{{text-align:left}}.fhero .feyebrow{{display:inline-block;white-space:nowrap;font-size:11px;letter-spacing:.14em}}@media(max-width:860px){{.hero-grid{{grid-template-columns:1fr}}</style><script>
(function(){{
var cards=[
{{t:"The quote is too cheap",r:"Bait price",rc:"#b3261e",rb:"#fdecec",pos:14,p:"In our Dec 2026 sample of 1,109 sampled 1688 listings, only 15% carried a factory signal and 68% carried neither factory nor trading signal. A price far below the credible band is usually a deposit, a part, or a different configuration — not the product you asked for."}},
{{t:"“Factory” may be a trader",r:"Identity check",rc:"#b3261e",rb:"#fdecec",pos:26,p:"Only 15% of sampled listings carried a factory signal; 68% carried neither signal. The badge on the page is a claim, not a verification — we cross-check shop age, badges, repeat-buyer rate and business registration."}},
{{t:"New shop, old promises",r:"Age signal",rc:"#9a6a00",rb:"#fdf0d5",pos:34,p:"Shops aged 1–2 years bait-price 49.4% of judged listings; 11+ year shops, 31.5%. Before a deposit moves, check how long the shop has actually existed — and whether the company behind it matches."}},
{{t:"Certificate claimed ≠ verified",r:"Paper check",rc:"#9a6a00",rb:"#fdf0d5",pos:44,p:"Only 18% of sampled shops display a certificate number at all, and a displayed number still needs format and issuer checks. CE on the listing is not CE on your shipment — ask for the evidence before paying."}}
];
var card=document.querySelector(".hero-grid>div:last-child"); if(!card)return;
var title=card.querySelector("b"),risk=card.querySelector("span"),marker=card.querySelector("i"),para=card.querySelector("p");
var dots=document.createElement("div");dots.style.cssText="display:flex;gap:7px;margin-top:16px";
cards.forEach(function(_,i){{var d=document.createElement("button");d.setAttribute("aria-label","Sample "+(i+1));d.style.cssText="width:26px;height:5px;border:0;border-radius:3px;background:#d8d2c6;cursor:pointer;padding:0";d.onclick=function(){{show(i);reset()}};dots.appendChild(d)}});
card.appendChild(dots);
var idx=0,timer;
function show(i){{idx=i;var c=cards[i];card.style.transition="opacity .35s";card.style.opacity=0;
setTimeout(function(){{title.textContent=c.t;risk.textContent=c.r;risk.style.color=c.rc;risk.style.background=c.rb;marker.style.left=c.pos+"%";para.textContent=c.p;
Array.prototype.forEach.call(dots.children,function(d,j){{d.style.background=j===i?"#F5A623":"#d8d2c6"}});card.style.opacity=1}},360)}}
function reset(){{clearInterval(timer);timer=setInterval(function(){{show((idx+1)%cards.length)}},4500)}}
Array.prototype.forEach.call(dots.children,function(d,j){{d.style.background=j===0?"#F5A623":"#d8d2c6"}});
card.addEventListener("mouseenter",function(){{clearInterval(timer)}});card.addEventListener("mouseleave",reset);reset();
}})();
</script><div class="fstats"><div><b>{GUIDE_COUNT}</b><span>category guides (import cost)</span></div><div><b>1,301</b><span>sampled shops in the structured check library (2,684 listings, 16 categories in depth)</span></div><div><b>48h</b><span>deep report turnaround</span></div><div><b>1,263</b><span>listings sampled across 8 categories (bait-price audit)</span></div></div>
<script>
fetch("/stats.json").then(function(r){{return r.json()}}).then(function(s){{
var b=document.querySelectorAll(".fstats b");if(b.length<2)return;
if(s.guides)b[0].textContent=s.guides;
if(s.shops)b[1].textContent=s.shops;
}}).catch(function(){{}});
</script><video class="freel" src="{BASE}/assets/tavino-showreel.mp4" autoplay muted loop playsinline preload="metadata" aria-label="Tavino showreel: check a 1688 supplier quote before you pay"></video>
<style>#pillars{{margin-top:0}}.fhero{{padding-bottom:22px}}.fhero{{background:transparent!important;box-shadow:none!important;border:0!important}}#pillars{{margin-top:0}}.fhero{{padding-bottom:22px}}.fhero{{background:transparent!important;box-shadow:none!important;border:0!important}}.freel{{display:block;width:calc(100% + 48px);margin:30px -24px 0;border-radius:30px;box-shadow:none}}</style>
</section>
<section id="pillars">
<div class="fdoors">
<a class="fdoor" style="grid-column:1/-1" href="{BASE}/topics/"><span class="fd-num">SOURCING</span><h3>China sourcing intelligence</h3><p>What things cost, who really makes them — checked before deposits move.</p><span class="fd-go">Enter sourcing <span class="fd-arrow">→</span></span></a>
<a class="fdoor" href="{BASE}/pricing/"><span class="fd-num">PRICING</span><h3>Free, $9, or $79 deep check</h3><p>Two full evidence packs free. $9 buys three more checks plus $10 credit toward the $79 deep report.</p><span class="fd-go">See pricing <span class="fd-arrow">→</span></span></a>
<a class="fdoor" href="{BASE}/1688-bait-price-audit/"><span class="fd-num">AUDIT</span><h3>1688 bait-price audit</h3><p>What 1,263 audited listings actually charge — and where the bait sits, category by category.</p><span class="fd-go">Read the audit <span class="fd-arrow">→</span></span></a>
</div>
<section style="max-width:880px;margin:34px auto 0;text-align:left">
<h2 style="text-align:center">Start here: importing from China</h2>
<ul style="font-size:16.5px;line-height:1.9">
<li><a href="{BASE}/how-to-find-a-manufacturer-in-china/">How to find a manufacturer in China for your product</a></li>
<li><a href="{BASE}/how-to-import-from-china-to-the-usa/">How to import from China to the USA, step by step</a></li>
<li><a href="{BASE}/most-profitable-products-to-import-from-china/">Most profitable products to import from China in 2026</a></li>
<li><a href="{BASE}/importing-from-china-mistakes/">10 importing-from-China mistakes that cost beginners money</a></li>
<li><a href="{BASE}/questions-to-ask-chinese-supplier-before-deposit/">Questions to ask a Chinese supplier before paying a deposit</a></li>
</ul>
</section>
<p style="text-align:center;margin:26px auto 0;font-size:16px">Buying from China and want it handled end to end? <a href="{BASE}/sourcing-service/"><strong>Full-service sourcing — we find, verify, buy and ship for you →</strong></a></p>
</section>
<script>(function(){{if(window.matchMedia("(prefers-reduced-motion: reduce)").matches)return;var h=document.querySelector(".fhero"),sh=h?h.querySelectorAll(".fshape"):[];if(!h||!sh.length)return;h.addEventListener("mousemove",function(e){{var r=h.getBoundingClientRect(),x=(e.clientX-r.left)/r.width-.5,y=(e.clientY-r.top)/r.height-.5;sh.forEach(function(el,i){{var d=(i+1)*7;el.style.translate=(x*d)+"px "+(y*d)+"px"}})}})}})();</script>
</main>
{FOOTER}'''
_home_ld = '<script type="application/ld+json">' + __import__('json').dumps([
 {'@context':'https://schema.org','@type':'Organization','name':'Tavino LLC','url':BASE+'/','email':'tavinosourcing@proton.me','description':home_desc,'sameAs':['https://www.linkedin.com/company/tavinosourcing/','https://x.com/Nathonni','https://www.youtube.com/@TavinoLLC']},
 {'@context':'https://schema.org','@type':'WebSite','name':'Tavino','url':BASE+'/','publisher':{'@type':'Organization','name':'Tavino LLC'}}]) + '</script>'
home = home.replace('</head>', _home_ld + '</head>', 1)
home = home.replace('<script type="text/javascript" async src="https://subscribe-forms.beehiiv.com/attribution.js"></script>', '')
with open(os.path.join(ROOT, 'index.html'), 'w') as f:
    f.write(home)


# ---------- YouTube transcript free tool page ----------
WORKER_URL = 'https://tavino-transcript.silversuperwolf.workers.dev'
ACTOR_URL = 'https://apify.com/nathonney/youtube-transcript-scraper?utm_source=tavinosourcing&utm_medium=free-tool&utm_campaign=transcript'
os.makedirs(os.path.join(ROOT, 'youtube-transcript'), exist_ok=True)
FAQ = [
    ('How do I get the transcript of a YouTube video?',
     'Paste the video link above and click Extract transcript. The tool reads the caption track YouTube already has for the video — manual captions when they exist, otherwise the auto-generated ones — and gives you the full text with timestamps, ready to copy or download as .txt or .srt. No signup, no extension.'),
    ('Is this YouTube transcript generator free?',
     'Yes — one video at a time, unlimited languages, no account. The free tool runs in your browser. If you need transcripts in bulk, the batch API below does 1,000 videos for $2.'),
    ('What if a video has no captions?',
     'Then there is no transcript to extract: YouTube only serves caption tracks the creator uploaded or its speech recognition generated. The tool tells you plainly instead of inventing text. For videos without any track, you would need speech-to-text on the audio.'),
    ('How accurate are auto-generated captions?',
     'Good enough for search, summaries and rough quotes; not good enough to publish verbatim. Expect errors on names, numbers and accents. When a video has manual captions, this tool prefers them automatically, and labels which kind you got.'),
    ('Which languages are supported?',
     'Any language the video has a caption track in. Leave the language box empty for the best track (manual English first, then the original language), or type a code like es, zh, ja or de to pick a specific track. If that track does not exist, the tool lists what is available — it never silently substitutes a translation.'),
    ('Can I get transcripts for many videos at once?',
     'That is what the batch version is for: paste hundreds of links, get one row per video with timestamps, language selection and JSON/CSV export, at $2 per 1,000 videos. See the link under the tool.'),
    ('Is there a YouTube transcript API?',
     'Yes — the same engine runs as an API on Apify (link under the tool): send video URLs or IDs, receive structured rows with the full transcript, timestamped segments, language and manual/auto labeling. It runs through residential proxies, so it also succeeds on runs where a free browser request gets refused.'),
]
import json as _json
faq_ld = _json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
                      "mainEntity": [{"@type": "Question", "name": q,
                                      "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]})
faq_html = '\n'.join(f'<h3>{html.escape(q)}</h3>\n<p>{html.escape(a)}</p>' for q, a in FAQ)
transcript_head = head('YouTube Transcript Generator — Free, with Timestamps | Tavino',
                       'Free YouTube transcript extractor: paste a link, get the full transcript with timestamps. Manual captions preferred, auto-generated supported, copy or download .txt/.srt. No signup.',
                       '/youtube-transcript/', 'assets/img/a2/cover.png')
transcript_head = transcript_head.replace('</head>', f'<script type="application/ld+json">{faq_ld}</script>\n</head>')
transcript = f'''{transcript_head}
<body>
{HEADER}
<main>
<article>
<p class="meta">Tavino free tool</p>
<h1>YouTube Transcript Generator — Free, with Timestamps</h1>
<p class="lede">Paste a YouTube link and get the full transcript in seconds: manual captions preferred, auto-generated supported, every line timestamped. No signup, nothing to install.</p>

<section id="tool" style="background:#fff;border:1px solid var(--line);border-radius:14px;padding:20px;margin:22px 0;font-family:system-ui,sans-serif">
<label for="yt-url" style="font-weight:700;color:var(--navy)">YouTube video link or ID</label>
<input id="yt-url" type="text" placeholder="https://www.youtube.com/watch?v=..." style="width:100%;padding:12px;margin:8px 0;font-size:16px;border:1px solid var(--line);border-radius:10px">
<label for="yt-lang" style="font-weight:700;color:var(--navy)">Caption language <span style="color:var(--mut);font-weight:400">(optional — e.g. en, es, zh, ja)</span></label>
<input id="yt-lang" type="text" placeholder="Auto (best track)" style="width:100%;padding:12px;margin:8px 0 14px;font-size:16px;border:1px solid var(--line);border-radius:10px">
<button id="yt-go" style="background:var(--navy);color:#fff;border:0;border-radius:10px;padding:13px 26px;font-size:16px;font-weight:700;cursor:pointer">Extract transcript</button>
<p id="yt-status" style="color:var(--mut);font-size:14.5px;margin:12px 0 0"></p>
<div id="yt-result" style="display:none;margin-top:16px">
<h2 id="yt-title" style="font-size:20px;margin:0 0 4px"></h2>
<p id="yt-meta" style="color:var(--mut);font-size:14px;margin:0 0 10px"></p>
<div style="margin-bottom:10px">
<button id="yt-copy" style="border:1px solid var(--navy);background:#fff;color:var(--navy);border-radius:8px;padding:8px 16px;font-weight:700;cursor:pointer">Copy text</button>
<button id="yt-dl-txt" style="border:1px solid var(--navy);background:#fff;color:var(--navy);border-radius:8px;padding:8px 16px;font-weight:700;cursor:pointer">Download .txt</button>
<button id="yt-dl-srt" style="border:1px solid var(--navy);background:#fff;color:var(--navy);border-radius:8px;padding:8px 16px;font-weight:700;cursor:pointer">Download .srt</button>
</div>
<div id="yt-segments" style="max-height:480px;overflow:auto;border:1px solid var(--line);border-radius:10px;padding:14px 16px;font-size:15px;line-height:1.7;background:var(--paper)"></div>
</div>
</section>

<section style="background:var(--navy);color:#fff;border-radius:14px;padding:20px 22px;margin:22px 0;font-family:system-ui,sans-serif">
<p style="margin:0 0 8px;font-size:18px;font-weight:700">Need transcripts for 10, 100, or 1,000 videos?</p>
<p style="margin:0 0 12px;color:#c9d4e2">The batch API does it for <strong style="color:#fff">$2 per 1,000 videos</strong> — timestamps, language selection, JSON/CSV export, one row per video including honest error rows.</p>
<a id="actor-cta" href="{ACTOR_URL}" target="_blank" rel="noopener" style="display:inline-block;background:var(--amber);color:#231a00;font-weight:700;border-radius:10px;padding:11px 22px;text-decoration:none">Get the batch transcript API</a>
</section>

<h2>How it works</h2>
<p>1. <strong>Paste</strong> any YouTube link — watch, Shorts, live or youtu.be — or the 11-character video ID.<br>
2. <strong>Extract</strong>: the tool asks YouTube for the video's caption tracks and prefers human-written captions over auto-generated ones.<br>
3. <strong>Copy or download</strong> the timestamped transcript as plain text or an .srt subtitle file.</p>
<p>Your browser fetches the caption text directly from YouTube; we never see or store the videos you look up. One video at a time is free — that is the deal that keeps it free.</p>

<h2>Frequently asked questions</h2>
{faq_html}

<p style="font-family:system-ui,sans-serif;font-size:15px">More from Tavino: <a href="{BASE}/verify/">verify a Chinese supplier before you pay</a> · <a href="{BASE}/#research">the research archive</a></p>
{SUBSCRIBE}
</article>
</main>
<script>
(function(){{
  var WORKER = "{WORKER_URL}";
  var ACTOR = "{ACTOR_URL}";
  var $ = function(id){{ return document.getElementById(id); }};
  var segments = [], videoTitle = "", videoId = "";
  function clarityEvent(name){{ if (window.clarity) clarity("event", name); }}
  $("actor-cta").addEventListener("click", function(){{ clarityEvent("actor_click"); }});
  function status(msg){{ $("yt-status").textContent = msg; }}
  function parseId(raw){{
    var s = raw.trim();
    if (/^[A-Za-z0-9_-]{{11}}$/.test(s)) return s;
    var m = s.match(/(?:v=|youtu\\.be\\/|shorts\\/|live\\/|embed\\/|\\/v\\/)([A-Za-z0-9_-]{{11}})/);
    return m ? m[1] : null;
  }}
  function fmtTime(sec){{
    sec = Math.floor(sec);
    var h = Math.floor(sec/3600), m = Math.floor(sec%3600/60), s = sec%60;
    var mm = (h>0 && m<10 ? "0" : "") + m, ss = (s<10 ? "0" : "") + s;
    return (h>0 ? h + ":" : "") + mm + ":" + ss;
  }}
  function srtTime(sec){{
    var ms = Math.round((sec - Math.floor(sec)) * 1000);
    var t = fmtTime(sec); if (t.split(":").length === 2) t = "0:" + t;
    var parts = t.split(":");
    return parts.map(function(p){{ return p.length<2 ? "0"+p : p; }}).join(":") + "," + ("00"+ms).slice(-3);
  }}
  function pickTrack(tracks, lang){{
    if (!tracks.length) return null;
    if (lang) {{
      var inLang = tracks.filter(function(t){{ return t.languageCode.toLowerCase().indexOf(lang) === 0; }});
      if (!inLang.length) return {{missing: lang}};
      return inLang.filter(function(t){{ return t.kind !== "asr"; }})[0] || inLang[0];
    }}
    var manual = tracks.filter(function(t){{ return t.kind !== "asr"; }});
    return manual.filter(function(t){{ return t.languageCode.indexOf("en") === 0; }})[0]
        || manual[0] || tracks[0];
  }}
  $("yt-go").addEventListener("click", function(){{
    clarityEvent("extract_click");
    var raw = $("yt-url").value;
    var ids = raw.split(/[\\s,]+/).filter(Boolean);
    if (ids.length > 1) {{
      status("One video at a time here — for " + ids.length + " videos, the batch API does 1,000 for $2: " + ACTOR);
      return;
    }}
    videoId = parseId(raw);
    if (!videoId) {{ status("That does not look like a YouTube link or video ID."); return; }}
    var lang = $("yt-lang").value.trim().toLowerCase();
    status("Asking YouTube for the caption tracks…");
    $("yt-result").style.display = "none";
    function askWorker(triesLeft){{
      return fetch(WORKER, {{method: "POST", headers: {{"Content-Type": "application/json"}},
                      body: JSON.stringify({{videoId: videoId}})}})
        .then(function(r){{ return r.json().then(function(d){{ return {{ok: r.ok, status: r.status, d: d}}; }}); }})
        .then(function(res){{
          if (!res.ok && res.status === 502 && triesLeft > 0) {{
            status("YouTube is being picky — retrying…");
            return new Promise(function(resolve){{ setTimeout(resolve, 1500); }})
              .then(function(){{ return askWorker(triesLeft - 1); }});
          }}
          return res;
        }});
    }}
    askWorker(3)
      .then(function(res){{
        var d = res.d;
        if (!res.ok) {{ status(d.message || "Something went wrong. Try again in a minute."); return; }}
        if (!d.tracks || !d.tracks.length) {{
          status("This video has no caption track on YouTube, so there is no transcript to extract.");
          return;
        }}
        var track = pickTrack(d.tracks, lang);
        if (track.missing) {{
          status("No '" + lang + "' captions on this video. Available: " +
                 d.tracks.map(function(t){{ return t.languageCode + (t.kind === "asr" ? " (auto)" : ""); }}).join(", "));
          return;
        }}
        videoTitle = d.title || videoId;
        status("Fetching the " + track.name + " captions…");
        return fetch(track.baseUrl + "&fmt=json3")
          .then(function(r){{ return r.text(); }})
          .then(function(text){{
            if (!text) throw new Error("empty");
            var data = JSON.parse(text);
            segments = (data.events || []).filter(function(e){{ return e.segs; }}).map(function(e){{
              return {{start: (e.tStartMs||0)/1000, dur: (e.dDurationMs||0)/1000,
                       text: e.segs.map(function(s){{ return s.utf8 || ""; }}).join("").replace(/\\n/g, " ").trim()}};
            }}).filter(function(s){{ return s.text; }});
            if (!segments.length) throw new Error("empty");
            var words = segments.map(function(s){{ return s.text; }}).join(" ").split(/\\s+/).length;
            $("yt-title").textContent = videoTitle;
            $("yt-meta").textContent = track.name + " · " + (track.kind === "asr" ? "auto-generated captions" : "manual captions") +
              " · " + segments.length + " segments · " + words.toLocaleString() + " words";
            $("yt-segments").innerHTML = segments.map(function(s){{
              return '<p style="margin:0 0 6px"><span style="color:var(--mut);font-variant-numeric:tabular-nums">' +
                     fmtTime(s.start) + '</span>  ' + s.text.replace(/&/g,"&amp;").replace(/</g,"&lt;") + '</p>';
            }}).join("");
            $("yt-result").style.display = "block";
            status("Done — copy it, or download .txt / .srt below.");
          }});
      }})
      .catch(function(){{
        status("YouTube refused the caption fetch from your browser. Try again — or use the batch API, which runs through residential proxies: " + ACTOR);
      }});
  }});
  function plainText(){{
    return segments.map(function(s){{ return "[" + fmtTime(s.start) + "] " + s.text; }}).join("\\n");
  }}
  function download(name, content){{
    var a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([content], {{type: "text/plain;charset=utf-8"}}));
    a.download = name; a.click(); URL.revokeObjectURL(a.href);
  }}
  $("yt-copy").addEventListener("click", function(){{
    navigator.clipboard.writeText(plainText()).then(function(){{ status("Copied to clipboard."); }});
  }});
  $("yt-dl-txt").addEventListener("click", function(){{ download(videoId + "-transcript.txt", plainText()); }});
  $("yt-dl-srt").addEventListener("click", function(){{
    var srt = segments.map(function(s, i){{
      return (i+1) + "\\n" + srtTime(s.start) + " --> " + srtTime(s.start + Math.max(s.dur, 1)) + "\\n" + s.text;
    }}).join("\\n\\n");
    download(videoId + "-transcript.srt", srt);
  }});
}})();
</script>
{FOOTER}'''
with open(os.path.join(ROOT, 'youtube-transcript/index.html'), 'w') as f:
    f.write(transcript)


# ---------- Importer checklists (2026-12-10, Boone YouTube landing pages) ----------
GUIDES = [
    ('ior-checklist', 'us-importer-of-record-checklist', '2026-12-10'),
    ('tariff-exposure-worksheet', 'tariff-exposure-worksheet', '2026-12-10'),
    ('toy-compliance-checklist', 'toy-import-compliance-checklist', '2026-12-10'),
    ('fcc-path-checklist', 'fcc-certification-path-checklist', '2026-12-10'),
    ('uflpa-cotton-documents', 'uflpa-cotton-document-checklist', '2026-12-10'),
    ('food-contact-documents', 'food-contact-materials-document-checklist', '2026-12-10'),
    # 2026-12-11 accelerated demand-gap pages (silva: build now, weekly later)
    ('how-to-buy-from-1688', 'how-to-buy-from-1688-outside-china', '2026-12-11', 'Tavino guide'),
    ('china-export-controls-tracker', 'china-export-controls-tracker', '2026-12-11', 'Tavino tracker'),
    ('china-trends-archive', 'china-trends', '2026-12-11', 'China Trends Weekly'),
    ('china-trends-week-2026-12-05', 'china-trends/week-of-2026-12-05', '2026-12-11', 'China Trends Weekly'),
    ('canton-fair-buyer-guide', 'canton-fair-buyer-guide', '2026-12-11', 'Tavino guide'),
    ('china-trip-digital-setup', 'china-trip-digital-setup', '2026-12-11', 'Tavino guide'),
    ('alibaba-supplier-badges', 'alibaba-supplier-badges-explained', '2026-12-11', 'Tavino guide'),
    # 2026-12-14 weekly iteration: trend edition 2 + three demand-gap pages
    ('china-trends-week-2026-12-07', 'china-trends/week-of-2026-12-07', '2026-12-14', 'China Trends Weekly'),
    ('chinese-new-year-2027', 'chinese-new-year-2027-factory-shutdown', '2026-12-14', 'Tavino guide'),
    ('factory-audit-vs-inspection', 'factory-audit-vs-inspection-china', '2026-12-14', 'Tavino guide'),
    ('cost-to-import-from-china', 'how-much-does-it-cost-to-import-from-china', '2026-12-14', 'Tavino guide'),
    # 2026-12-21 weekly iteration: trend edition 3 + private label/FBA + de minimis
    ('china-trends-week-2026-12-14', 'china-trends/week-of-2026-12-14', '2026-12-21', 'China Trends Weekly'),
    ('private-label-china', 'private-label-sourcing-from-china', '2026-12-21', 'Tavino guide'),
    ('de-minimis-ended', 'de-minimis-ended-small-importers', '2026-12-21', 'Tavino guide'),
    # 2026-12-28 weekly iteration: trend edition 4 + golden sample approval
    ('china-trends-week-2026-12-21', 'china-trends/week-of-2026-12-21', '2026-12-28', 'China Trends Weekly'),
    ('golden-sample-china', 'golden-sample-approval-china-sourcing', '2026-12-28', 'Tavino guide'),
]
def guide_src(name):
    p = os.path.join(ROOT, 'guides-src', name + '.md')
    if not os.path.exists(p):
        return None
    md = open(p).read()
    md = re.sub(r'<!--.*?-->', '', md, flags=re.S)
    lines = md.strip().split('\n')
    title = lines[0].lstrip('# ').strip()
    rest = '\n'.join(lines[1:]).strip()
    paras = rest.split('\n\n', 1)
    lede = paras[0].replace('\n', ' ').strip()
    lede = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', lede)  # plain-text lede: strip md links
    lede = lede.replace('**', '').replace('__', '')  # strip md bold markers
    body_md = paras[1] if len(paras) > 1 else ''
    body_html = markdown.markdown(body_md, extensions=['extra'])
    return title, lede, body_html

GUIDE_IMG = {
 'us-importer-of-record-checklist': 'packaging-boxes',
 'tariff-exposure-worksheet': 'luggage-suitcases',
 'toy-import-compliance-checklist': 'toys',
 'fcc-certification-path-checklist': 'wireless-earbuds',
 'uflpa-cotton-document-checklist': 'tote-bags',
 'food-contact-materials-document-checklist': 'kitchen-gadgets',
 'how-to-buy-from-1688-outside-china': 'phone-cases',
 'china-export-controls-tracker': 'computer-accessories',
 'china-trends': 'home-decor',
 'china-trends/week-of-2026-12-05': 'christmas-decorations',
 'china-trends/week-of-2026-12-07': 'candles',
 'canton-fair-buyer-guide': 'backpacks',
 'china-trip-digital-setup': 'phone-accessories',
 'alibaba-supplier-badges-explained': 'stationery',
 'chinese-new-year-2027-factory-shutdown': 'party-supplies',
 'factory-audit-vs-inspection-china': 'led-strip-lights',
 'how-much-does-it-cost-to-import-from-china': 'car-air-fresheners',
 'china-trends/week-of-2026-12-14': 'party-supplies',
 'china-trends/week-of-2026-12-21': 'christmas-decorations',
 'golden-sample-approval-china-sourcing': 'packaging-boxes',
 'private-label-sourcing-from-china': 'packaging-boxes',
 'de-minimis-ended-small-importers': 'luggage-suitcases',
 'pay-chinese-supplier-safely': 'wallets',
 'verify-1688-supplier': 'car-air-fresheners',
 'us-import-data-buyers': 'packaging-boxes',
 'chinese-suv-landed-cost': 'car-accessories',
 'custom-car-air-freshener-cost': 'car-air-fresheners',
 '1688-supplier-red-flags': 'solar-lights',
 'aql-pre-shipment-inspection': 'ceramic-mugs',
}
def guide_img(slug):
    img = GUIDE_IMG.get(slug)
    return f'assets/categories/{img}.webp' if img else 'assets/img/reports/kg-test.png'
guide_urls = []
guide_cards_new = ''
guide_meta = []
for src_name, slug, gdate, *glabel in GUIDES:
    g = guide_src(src_name)
    if not g:
        continue
    gtitle, glede, gbody = g
    gbody = with_toc_and_cta(gbody)
    if slug == 'tariff-exposure-worksheet':
        gbody = make_worksheet(gbody)
    if slug == 'us-importer-of-record-checklist':
        gbody = make_ior_checklist(gbody)
    os.makedirs(os.path.join(ROOT, slug), exist_ok=True)
    page = f"""{head(gtitle + ' — Tavino', glede[:300], f'/{slug}/', guide_img(slug), {'headline': gtitle, 'date': gdate})}
<body>
{HEADER}
<main>
<article>
<p class="meta">{glabel[0] if glabel else 'Tavino importer checklist'} · {gdate}</p>
<h1>{html.escape(gtitle)}</h1>
<figure class="guide-hero"><img src="{BASE}/{guide_img(slug)}" alt="{html.escape(gtitle)}" width="1200" height="800"></figure>
<p class="lede summary-box">{html.escape(glede)}</p>
{gbody}
</article>
{VERIFY_CARD}
{SUBSCRIBE}
</main>
{FOOTER}"""
    with open(os.path.join(ROOT, slug, 'index.html'), 'w') as f:
        f.write(page)
    guide_urls.append(f'/{slug}/')
    guide_meta.append((slug, gtitle, glede))
    if not glabel:
        guide_cards_new += guide_card(slug, gtitle, glede, 'Importer checklist', 'Checklist', glede[:90])

# sections appended to existing pages (2026-12-10)
def section_html(name):
    p = os.path.join(ROOT, 'guides-src', name + '.md')
    if not os.path.exists(p):
        return ''
    md = re.sub(r'<!--.*?-->', '', open(p).read(), flags=re.S).strip()
    return wrap_tables(markdown.markdown(md, extensions=['extra']))

def append_section(slug, sec_name):
    sec = section_html(sec_name)
    if not sec:
        return
    p = os.path.join(ROOT, slug, 'index.html')
    page = open(p).read()
    if sec[:60] in page:
        return
    page = page.replace('</article>', sec + '\n</article>', 1)
    with open(p, 'w') as f:
        f.write(page)


# 2026-12-15 simple homepage: checklists live on /guides/ only, no homepage injection

append_section('who-supplies-americas-furniture', 'section-furniture-tsca')
append_section('who-supplies-americas-lighting', 'section-lighting-ul')
append_section('1688-supplier-red-flags', 'section-redflags-payment-sop')

# GEO fix 2026-12-22: red-flags FAQPage structured data (answers from page evidence)
_rf_faq = [
 ('What are the biggest 1688 supplier red flags?', 'A registry age that does not match the shop\u2019s claimed years, a sample fee no listing prints (0 of the 10 shops we read published one), and prices far below the credible band. In the verification behind this guide, a shop presenting nine years of history sat on a company registered two years earlier.'),
 ('Do 1688 suppliers publish sample fees?', 'Rarely. None of the 10 air-freshener shops we read in nineteen locked fields published a sample fee, and five refunded it on a bulk order. Ask the fee, and whether it is refunded, in writing before ordering samples.'),
 ('How can I check if a 1688 shop is really a factory?', 'Cross-check the company name and registration date on the business licence against the shop\u2019s claimed years and address, and against the bank account you will pay. A narrow, cluster-consistent product range and a live video walkthrough of the production line settle most remaining doubt.'),
 ('Is a nine-year 1688 shop automatically trustworthy?', 'No. Shop tenure is a platform account age, not a company age. In our verification case the nine-year shop sat on a company registered two years earlier, so registry records, not shop badges, are the evidence.'),
 ('What should I ask a 1688 supplier before paying a deposit?', 'The exact company name on the business licence, registration date, whether the bank account is in that same company name, factory-or-trader status, and a live video walkthrough of the line making your product. Compare every answer against registry records before money moves.'),
 ('What prices on 1688 should make me suspicious?', 'Prices far below the credible band for the category. In our 1,263-listing audit across eight equipment categories, 29% to 97% of search-page listings were bait prices: deposits, accessories, or the cheapest SKU shown as the machine price.'),
]
_rf_faq_html = '<section class="faq"><h2>Frequently asked questions</h2>' + ''.join(f'<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>' for q, a in _rf_faq) + '</section>'
_rf_faq_ld = '<script type="application/ld+json">' + __import__('json').dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in _rf_faq]}) + '</script>'
_rf_path = os.path.join(ROOT, '1688-supplier-red-flags/index.html')
_rf_page = open(_rf_path).read() if os.path.exists(_rf_path) else ''
if _rf_page and 'FAQPage' not in _rf_page:
    _rf_page = _rf_page.replace('</article>', _rf_faq_html + '\n</article>', 1)
    _rf_page = _rf_page.replace('</head>', _rf_faq_ld + '\n</head>', 1)
    open(_rf_path, 'w').write(_rf_page)

append_section('who-supplies-americas-auto-parts', 'section-autoparts-fmvss')


# ---------- Guides & Tools index pages (2026-12-10 redesign phase 1) ----------
def hub_item(slug, title, desc, tag, img=None, alt=''):
    if img:
        return (f'<a class="hub-item has-img" href="{BASE}/{slug}/"><img src="{BASE}/{img}" alt="{html.escape(alt)}" loading="lazy" width="168" height="112">'
                f'<span><span class="hub-tag">{html.escape(tag)}</span><h3>{html.escape(title)}</h3><p>{html.escape(desc)}</p></span></a>\n')
    return (f'<a class="hub-item" href="{BASE}/{slug}/"><span class="hub-tag">{html.escape(tag)}</span>'
            f'<h3>{html.escape(title)}</h3><p>{html.escape(desc)}</p></a>\n')

_orig_guides = {g[1] for g in GUIDES if len(g) == 3}
checklist_items = ''.join(hub_item(slug, t, d, 'Importer checklist', img=guide_img(slug), alt=t) for slug, t, d in guide_meta if slug in _orig_guides)
field_items = ''
field_items += hub_item('1688-bait-price-audit', 'How to Spot Bait Prices on 1688: 1,263 Listings Audited', 'Bait-price shares from 29% to 97% across eight equipment categories, credible medians, method and limitations published in full.', 'Evidence', img='assets/img/reports/kg-test.png', alt='1688 bait price audit evidence page')
field_items += hub_item(A1[0], t1_title, D1, 'Guide A1', img=guide_img(A1[0]), alt=t1_title)
field_items += hub_item(A2[0], t2, D2, 'Field note', img=guide_img(A2[0]), alt=t2)
field_items += hub_item(A3[0], t3, D3, 'Field note', img=guide_img(A3[0]), alt=t3)
field_items += hub_item(A4[0], t4, D8, 'Field note', img=guide_img(A4[0]), alt=t4)
field_items += hub_item(A5[0], t5, D9, 'Guide A5', img=guide_img(A5[0]), alt=t5)
field_items += hub_item(A6[0], t6, D10, 'Guide A6', img=guide_img(A6[0]), alt=t6)
for _s, _t, _d in guide_meta:
    if _s not in _orig_guides:
        field_items += hub_item(_s, _t, _d, 'New guide', img=guide_img(_s), alt=_t)
os.makedirs(os.path.join(ROOT, 'guides'), exist_ok=True)
start_items = ''
start_items += hub_item('how-to-find-a-manufacturer-in-china', 'How to Find a Manufacturer in China for Your Product (Step by Step)', 'Define the spec, search by industrial cluster, shortlist on 1688 and Alibaba, verify factory-or-trader status and registry age, sample, then contract.', 'Start here')
start_items += hub_item('how-to-import-from-china-to-the-usa', 'How to Import from China to the USA: Step by Step (2026 Tariffs)', 'The full chain from supplier verification to US customs entry: tariffs, shipping, bonds, duties and the order each step has to happen in.', 'Start here')
start_items += hub_item('most-profitable-products-to-import-from-china', 'Most Profitable Products to Import from China in 2026', 'What actually leaves margin after freight, duty and returns — judged on sampled China price bands against US retail, not guru lists.', 'Start here')
start_items += hub_item('importing-from-china-mistakes', '10 Importing-from-China Mistakes That Cost Beginners Money', 'Budgeting from bait prices, trusting badges over registry records, and the other eight predictable places first orders lose money.', 'Start here')
start_items += hub_item('questions-to-ask-chinese-supplier-before-deposit', 'Questions to Ask a Chinese Supplier Before Paying a Deposit', 'Identity, specification, payment and production questions to put in writing before any deposit moves — with the answers that should stop you.', 'Start here')
guides_page = f"""{head('Guides & Importer Checklists — Tavino', 'Importer checklists and field notes from Tavino: Importer of Record rules, tariff exposure, toy, FCC, UFLPA and food-contact compliance, 1688 supplier checks and AQL inspection.', '/guides/', 'assets/img/reports/kg-test.png')}
<body>
{HEADER}
<main>
<section class="hero"><h1>Guides &amp; checklists</h1>
<p class="lede">Find the checklist for the problem in front of you — compliance files, tariff exposure, supplier checks — each one built to be worked through before money moves.</p></section>
<div class="hub-list">
<h2>Start here: importing from China</h2>
{start_items}
<h2>Importer checklists</h2>
{checklist_items}
<h2>Guides &amp; field notes</h2>
{field_items}
</div>
{VERIFY_CARD}
</main>
{FOOTER}"""
with open(os.path.join(ROOT, 'guides/index.html'), 'w') as f:
    f.write(guides_page)

os.makedirs(os.path.join(ROOT, 'tools'), exist_ok=True)
tools_items = ''
tools_items += hub_item('tariff-exposure-worksheet', 'Tariff Exposure Worksheet',
    'Fill in your SKUs and supplier quote: find your Annex A/B tier under the proposed Section 301 excess-capacity duties and price two landed-cost scenarios — margin calculates as you type, print or save as PDF.',
    'Worksheet · Sourcing', img=guide_img('tariff-exposure-worksheet'), alt='Tariff exposure worksheet')
tools_items += hub_item('us-importer-of-record-checklist', 'Importer of Record Checklist',
    'Tick off the 15 IOR, bond, and liability checks and fill in your open shipments before the January 5, 2027 foreign-IOR rule bites — print or save as PDF for your entry file.',
    'Checklist · Sourcing', img=guide_img('us-importer-of-record-checklist'), alt='Importer of Record checklist')
tools_items += hub_item('landed-cost-calculator', 'Landed Cost Calculator — FOB to Your Warehouse Door',
    'Enter the FOB price, quantity, freight, insurance, duty rate and clearance fees: get the true landed cost per unit, the full shipment total, and a line-by-line breakdown of where the money goes. Free, no signup.',
    'Free tool · Sourcing', img='assets/categories/car-air-fresheners.webp', alt='Landed cost calculator')
tools_items += hub_item('import-cost-guides', 'Import-Cost Guides by Category',
    f'{GUIDE_COUNT} free category guides: sampled 1688 vs Alibaba vs US retail price bands, typical MOQ, HS and compliance notes, red flags and landed-cost examples — from car air fresheners to baby products.',
    'Free guides · Sourcing', img='assets/categories/pet-supplies.webp', alt='Import-cost guides by category')
tools_items += hub_item('verify', 'Verify a Chinese Supplier Before You Pay', 'A desk verification of any Chinese supplier: registry cross-check, factory-or-trader determination, red flags and a clear verdict. 2 free instant checks; deep report in 48 hours — $79.', 'Supplier check · Sourcing', img='assets/categories/led-strip-lights.webp', alt='Verify a Chinese supplier')
tools_page = f"""{head('Tools — Tavino', 'Free tools from Tavino: the tariff-exposure worksheet, the landed-cost calculator, and the supplier verification check.', '/tools/', 'assets/img/reports/kg-test.png')}
<body>
{HEADER}
<main>
<section class="hero"><h1>Tools</h1>
<p class="lede">Free, no-signup utilities built from the same research desk — plus the supplier check we run for importers before a deposit moves.</p>
<p class="lede">All of these sit with <a href="{BASE}/topics/"><strong>Sourcing</strong></a>: landed-cost calculator, tariff worksheet, category guides and the supplier check.</p></section>
<div class="hub-list">
{tools_items}
</div>
</main>
{FOOTER}"""
with open(os.path.join(ROOT, 'tools/index.html'), 'w') as f:
    f.write(tools_page)

# ---------- Topic taxonomy (2026-12-11, all-information positioning) ----------
# Intent-routed shelves: each topic answers one visitor intent and lands on
# a hub; every content page is assigned to exactly one primary topic.
# China Trends has no on-site archive yet, so it lives as a section on the
# topics overview (daily snapshots on X + email brief), not an empty hub.
_gm = {s: (t, d) for s, t, d in guide_meta}
# Demand-gap page (2026-12-11 demand mining): "how to pay a Chinese supplier
# safely" is a top visitor question; process checklist, no invented figures.
os.makedirs(os.path.join(ROOT, 'pay-chinese-supplier-safely'), exist_ok=True)
_pay_body = '''
<p class="lede summary-box">Most money lost paying Chinese suppliers is not lost to bad products — it is wired to the wrong account. The payment method matters less than three things: who the account belongs to, when each part is released, and what was written down before the money moved. Run this checklist before the first deposit, and again any time bank details change.</p>
<h2>1. Confirm who you are actually paying</h2>
<ul>
<li><strong>Get the business licence</strong> and read the registered company name in Chinese, plus the 18-character Unified Social Credit Code. Everything else is reconciled against those two.</li>
<li><strong>The beneficiary name must match the registered name</strong> — not a similar name, not the trading name, not the owner's name. A mismatch is the single largest category of loss in China trade payments.</li>
<li><strong>Check the company is active</strong> on China's public enterprise credit register (gsxt.gov.cn) under that credit code, or have someone in China check it for you.</li>
<li><strong>Personal account = stop.</strong> A request to pay a finance manager's personal account "for tax reasons" is a near-universal fraud signal. A real supplier can receive money into a company account.</li>
<li><strong>Hong Kong or third-party accounts</strong> are not automatically a red flag — legitimate exporters often collect through a Hong Kong entity — but the relationship must be explained in writing and the contracted seller must still be identifiable.</li>
</ul>
<h2>2. Defeat the bank-account switch</h2>
<p>The classic scam is business email compromise: someone inside a mailbox — the supplier's or yours — reads a live order thread and, on payment day, sends a polite "we changed our bank, please pay the new account" message. Two defenses work:</p>
<ul>
<li><strong>Replying to the email is not verification.</strong> If the mailbox is compromised, the attacker answers. Verify through a channel you held before the request: call or video-call a number already on file, never a number supplied in the message asking for the change.</li>
<li><strong>A small test transfer is not verification either.</strong> If a criminal controls the new account, the test payment arrives fine and proves nothing about the real supplier.</li>
<li><strong>Lock the bank details at the first order</strong> and treat any later change as a new supplier onboarding: licence, registry check, callback, chopped notice on letterhead.</li>
</ul>
<h2>3. Structure the payment</h2>
<ul>
<li><strong>T/T (bank transfer)</strong> is the default for real production orders. The common structure is a 30% deposit to start production and the 70% balance after the goods pass inspection — asking for 100% before production starts is not normal.</li>
<li><strong>Hold the balance until inspection passes.</strong> Paying the balance before anyone has checked the goods removes the only leverage you have left. See <a href="''' + BASE + '''/aql-pre-shipment-inspection/">what a passed AQL inspection actually means</a> before you set the release condition.</li>
<li><strong>Alibaba Trade Assurance</strong> adds a dispute route for first orders placed and paid on-platform — but it only covers terms written into the platform order, not terms agreed in chat.</li>
<li><strong>Letters of credit</strong> suit large orders (roughly $50,000+): the bank pays against compliant documents, but documents must match exactly and the process is slow.</li>
<li>Budget for wire fees on every transfer and consolidate payments where you can; a credited wire in China is effectively outside recall, which is why all protection happens before you release it.</li>
</ul>
<h2>4. Before the deposit moves</h2>
<ul>
<li>Licence name = contract name = proforma invoice name = beneficiary name, character for character.</li>
<li>Registry status checked and dated; credit code written into the contract.</li>
<li>Deposit/balance split and the inspection release condition written down.</li>
<li>Bank details confirmed by callback on a pre-existing number.</li>
</ul>
<p>Not sure the company behind the account is who it claims to be? That is exactly what a <a href="''' + BASE + '''/verify/">supplier verification</a> checks — registry, factory-or-trader determination and red flags, before any deposit moves. Start with the free <a href="''' + BASE + '''/verify-1688-supplier/">five-step desk check</a> and the <a href="''' + BASE + '''/1688-supplier-red-flags/">red flags guide</a>.</p>
'''
_pay_page = f"""{head('How to Pay a Chinese Supplier Safely — Tavino', 'Before you wire a deposit to China: beneficiary-name matching, the bank-account switch scam, 30/70 structure, Trade Assurance limits, and the pre-deposit checklist.', '/pay-chinese-supplier-safely/', 'assets/img/reports/kg-test.png', {'headline': 'How to Pay a Chinese Supplier Safely', 'date': '2026-12-11'})}
<body>
{HEADER}
<main>
<article>
<p class="meta">Tavino guide · 2026-12-11</p>
<h1>How to Pay a Chinese Supplier Safely</h1>
<figure class="guide-hero"><img src="{BASE}/assets/categories/wallets.webp" alt="How to Pay a Chinese Supplier Safely" width="1200" height="800"></figure>
{with_toc_and_cta(_pay_body)}
</article>
{VERIFY_CARD}
{SUBSCRIBE}
</main>
{FOOTER}"""
with open(os.path.join(ROOT, 'pay-chinese-supplier-safely/index.html'), 'w') as f:
    f.write(_pay_page)
# ---------- Landed cost calculator (2026-12-13, free interactive tool) ----------
os.makedirs(os.path.join(ROOT, 'landed-cost-calculator'), exist_ok=True)
_calc_body = '''
<p class="lede summary-box">The FOB price is never the price. Freight, insurance, duty, port and brokerage fees and the domestic leg typically add 10-40% before the goods reach your warehouse — on the worked example below, a $1.85 FOB unit lands at $2.18, and that 33 cents is where importer margins quietly die. Enter your own numbers: the landed cost per unit, the shipment total and the cost breakdown update as you type. Free, no signup, nothing leaves your browser.</p>
<div class="calc-box" id="lc-calc">
<div class="calc-grid">
<div><label for="lc-fob">FOB unit price (USD)</label><input class="calc-input" id="lc-fob" type="text" inputmode="decimal" value="1.85"></div>
<div><label for="lc-qty">Quantity (units)</label><input class="calc-input" id="lc-qty" type="text" inputmode="decimal" value="5000"></div>
<div><label for="lc-freight">International freight, total (USD) <span class="hint">sea / air / rail, whole shipment</span></label><input class="calc-input" id="lc-freight" type="text" inputmode="decimal" value="550"></div>
<div><label for="lc-insurance">Cargo insurance, total (USD)</label><input class="calc-input" id="lc-insurance" type="text" inputmode="decimal" value="50"></div>
<div><label for="lc-duty">Duty rate (%) <span class="hint">on customs value, approx. FOB value</span></label><input class="calc-input" id="lc-duty" type="text" inputmode="decimal" value="8"></div>
<div><label for="lc-clearance">Clearance &amp; port fees, total (USD) <span class="hint">broker, MPF/HMF, terminal handling</span></label><input class="calc-input" id="lc-clearance" type="text" inputmode="decimal" value="200"></div>
<div><label for="lc-domestic">Domestic freight to warehouse, total (USD)</label><input class="calc-input" id="lc-domestic" type="text" inputmode="decimal" value="100"></div>
<div><label for="lc-price">Your selling price per unit (USD, optional)</label><input class="calc-input" id="lc-price" type="text" inputmode="decimal" value="" placeholder="e.g. 4.99"></div>
</div>
<div class="calc-result">
<div><div class="cr-lab">Landed cost / unit</div><div class="cr-num" id="lc-out-unit">—</div><div class="cr-sub" id="lc-out-markup"></div></div>
<div><div class="cr-lab">Total shipment cost</div><div class="cr-num" id="lc-out-total">—</div><div class="cr-sub" id="lc-out-goods"></div></div>
<div id="lc-margin-wrap" hidden><div class="cr-lab">Gross margin / unit</div><div class="cr-num" id="lc-out-margin">—</div><div class="cr-sub">before ads, platform fees, returns</div></div>
</div>
<div class="calc-bar" id="lc-bar"></div>
<p class="calc-legend" id="lc-legend"></p>
<div class="table-wrap"><table id="lc-table">
<thead><tr><th>Cost line</th><th class="num">Per unit</th><th class="num">Shipment total</th><th class="num">Share</th></tr></thead>
<tbody></tbody>
</table></div>
<p style="font-size:13.5px;color:var(--mut);margin:10px 0 0">Worked example pre-loaded: $1.85 FOB x 5,000 units, $550 freight, $50 insurance, 8% duty, $200 clearance, $100 domestic leg = $2.18 landed. Replace every number with your quote and your freight forwarder's figures.</p>
</div>
<h2>How landed cost is built</h2>
<p><strong>Landed cost = FOB price + international freight + insurance + duty + clearance and port fees + domestic freight</strong>, divided by the number of units. Each line behaves differently, which is why a single "add 30%" rule misleads:</p>
<ul>
<li><strong>Duty is charged on customs value</strong> — for US imports that is essentially the FOB transaction value, not the freight-inclusive total. A duty-rate change therefore moves only the duty line, and the <a href="''' + BASE + '''/tariff-exposure-worksheet/">tariff-exposure worksheet</a> prices that scenario SKU by SKU.</li>
<li><strong>Freight and clearance are mostly fixed per shipment.</strong> The same $550 freight bill is 11 cents a unit at 5,000 pieces and 55 cents at 1,000 — quantity is the strongest lever on landed cost after the FOB price itself.</li>
<li><strong>Insurance is cheap and routinely skipped.</strong> It is priced as a small percentage of cargo value; one lost or soaked container without it ends the product line, not just the order.</li>
<li><strong>The domestic leg is the forgotten line.</strong> Port to warehouse trucking, plus any warehousing and prep fees, belongs in the unit cost before you set a selling price — not discovered after.</li>
</ul>
<h2>What this calculator does not do</h2>
<p>It does not look up your HS code or duty rate — that depends on the product, its classification and the current tariff schedule, and getting it wrong is expensive. It does not include VAT/GST where that applies, platform referral fees, advertising, or returns; add those on top of landed cost before you call anything margin. And it cannot tell you whether the supplier behind the $1.85 quote is real — a landed cost built on a fictional factory is fiction at any precision.</p>
<p>Before the deposit moves, start with the <a href="''' + BASE + '''/verify/">2 free supplier checks</a> — shop age, factory-or-trader signal and price band. Need the named shortlist and full report? Order the <a href="''' + BASE + '''/deep/">$79 deep check</a>. Want the whole chain handled? See <a href="''' + BASE + '''/sourcing-service/">full-service sourcing</a>.</p>
<script>
(function(){
  var ids=["fob","qty","freight","insurance","duty","clearance","domestic","price"];
  var q=new URLSearchParams(location.search); ids.forEach(function(k){var v=q.get(k); if(v!==null){var el=document.getElementById("lc-"+k); if(el) el.value=v;}});
  var els={}; ids.forEach(function(k){els[k]=document.getElementById("lc-"+k)});
  function num(el){var n=parseFloat(String(el.value).replace(/[$,\\s%]/g,""));return isNaN(n)?0:n}
  function fmt(n,d){return n.toLocaleString("en-US",{minimumFractionDigits:d,maximumFractionDigits:d})}
  var colors=["#0A2E5F","#F5A623","#7fb069","#b3402a","#5b8e7d","#8e6cc8"];
  function calc(){
    var fob=num(els.fob),qty=num(els.qty),freight=num(els.freight),ins=num(els.insurance),
        dutyRate=num(els.duty)/100,clear=num(els.clearance),dom=num(els.domestic),price=num(els.price);
    var goods=fob*qty, duty=goods*dutyRate;
    var lines=[["Goods (FOB)",goods],["International freight",freight],["Cargo insurance",ins],
               ["Duty ("+fmt(dutyRate*100,1)+"% of customs value)",duty],
               ["Clearance & port fees",clear],["Domestic freight",dom]];
    var total=lines.reduce(function(s,l){return s+l[1]},0);
    var unit=qty>0?total/qty:0;
    document.getElementById("lc-out-unit").textContent=qty>0?"$"+fmt(unit,2):"—";
    document.getElementById("lc-out-total").textContent="$"+fmt(total,2);
    document.getElementById("lc-out-goods").textContent="goods value $"+fmt(goods,2);
    document.getElementById("lc-out-markup").textContent=(qty>0&&fob>0)?("+"+fmt((unit/fob-1)*100,1)+"% over FOB"):"";
    var mw=document.getElementById("lc-margin-wrap");
    if(price>0&&qty>0){mw.hidden=false;
      document.getElementById("lc-out-margin").textContent="$"+fmt(price-unit,2)+" ("+fmt((price-unit)/price*100,1)+"%)";
    }else{mw.hidden=true}
    var bar=document.getElementById("lc-bar"),legend=document.getElementById("lc-legend");
    bar.innerHTML="";legend.innerHTML="";
    lines.forEach(function(l,i){
      if(total>0&&l[1]>0){
        var seg=document.createElement("div");
        seg.style.width=(l[1]/total*100)+"%";seg.style.background=colors[i];
        seg.title=l[0]+" "+fmt(l[1]/total*100,1)+"%";bar.appendChild(seg);
        var s=document.createElement("span");
        s.innerHTML="<i style='background:"+colors[i]+"'></i>"+l[0]+" "+fmt(l[1]/total*100,1)+"%";
        legend.appendChild(s);
      }
    });
    var tb=document.querySelector("#lc-table tbody");tb.innerHTML="";
    lines.forEach(function(l){
      var tr=document.createElement("tr");
      tr.innerHTML="<td>"+l[0]+"</td><td class='num'>"+(qty>0?fmt(l[1]/qty,4):"—")+"</td><td class='num'>"+fmt(l[1],2)+"</td><td class='num'>"+(total>0?fmt(l[1]/total*100,1)+"%":"—")+"</td>";
      tb.appendChild(tr);
    });
    var tr=document.createElement("tr");
    tr.innerHTML="<td><strong>Landed cost</strong></td><td class='num'><strong>"+(qty>0?fmt(unit,4):"—")+"</strong></td><td class='num'><strong>"+fmt(total,2)+"</strong></td><td class='num'><strong>100%</strong></td>";
    tb.appendChild(tr);
  }
  ids.forEach(function(k){els[k].addEventListener("input",calc)});
  calc();
})();
</script>
'''
_calc_page = f"""{head('Landed Cost Calculator — FOB to Warehouse Door | Tavino', 'Free landed cost calculator: enter FOB price, quantity, freight, insurance, duty rate and clearance fees to get the true cost per unit, shipment total and line-by-line breakdown. Worked example: $1.85 FOB lands at $2.18.', '/landed-cost-calculator/', 'assets/img/reports/kg-test.png', {'headline': 'Landed Cost Calculator', 'date': '2026-12-13'})}
<body>
{HEADER}
<main>
<article>
<p class="meta">Tavino free tool · 2026-12-13</p>
<h1>Landed Cost Calculator</h1>
{with_toc_and_cta(_calc_body)}
</article>
{VERIFY_CARD}
{SUBSCRIBE}
</main>
{FOOTER}"""
with open(os.path.join(ROOT, 'landed-cost-calculator/index.html'), 'w') as f:
    f.write(_calc_page)
# ---------- Podcast landing page (2026-12-13, China Market Signal; redesign 2026-12-15) ----------
os.makedirs(os.path.join(ROOT, 'podcast'), exist_ok=True)
_pod_eps = [
    ('ep01', 'Episode 1', '6 min', 'The January 9 Trap: Your Exclusion Expires at Customs, Not at the Factory',
     'Section 301 exclusions expire for goods entered after 9 January 2027 \u2014 the date that counts is the customs entry date, not the ship date. What to check on every open purchase order now.',
     '/landed-cost-calculator/', 'Run your numbers: landed cost calculator'),
    ('ep02', 'Episode 2', '5 min 49 s', '$1.85 Becomes $2.18: The 18 Percent Nobody Quotes You',
     'A $1.85 FOB quote becomes $2.18 at your warehouse door. The full cost stack \u2014 freight, insurance, duty, clearance, domestic trucking \u2014 worked line by line.',
     '/landed-cost-calculator/', 'Run your numbers: landed cost calculator'),
    ('ep03', 'Episode 3', '5 min 17 s', 'Five Supplier Red Flags You Can Check From Your Desk',
     'Five checks before wiring a deposit: license age mismatch, borrowed factory photos, sample-fee chaos, a too-perfect price ladder, and changing payment details.',
     '/verify/', 'Want the checks done for you: supplier verification'),
]
_ep_cards = ''.join(
    f'<div class="ep-card"><img src="{BASE}/assets/img/podcast/cover-{slug}.jpg" alt="{title} episode cover" width="800" height="800" loading="lazy">'
    f'<div class="ep-body"><p class="ep-meta">{tag} \u00b7 {dur} \u00b7 13 December 2026</p><h3>{title}</h3><p>{desc}</p>'
    f'<p class="ep-links"><a href="https://redcircle.com/shows/china-market-signal">\u25b6 Listen</a> &nbsp;\u00b7&nbsp; <a href="{BASE}{link}">{link_text}</a></p></div></div>'
    for slug, tag, dur, title, desc, link, link_text in _pod_eps)
_pod_page = f"""{head("China Market Signal Podcast \u2014 China's Market in Five Minutes a Week | Tavino", "China Market Signal: a weekly five-minute podcast on China's market for sellers, founders and investors. One concrete fact per episode \u2014 tariff dates, platform shifts, consumer trends, cost breakdowns \u2014 with numbers and sources. Listen free, send your questions.", '/podcast/', 'assets/img/podcast/cover.jpg')}
<body>
{HEADER}
<main>
<section class="pod-hero">
<img src="{BASE}/assets/img/podcast/cover.jpg" alt="China Market Signal podcast cover" width="800" height="800">
<div>
<p class="pod-kicker">Tavino podcast \u00b7 weekly \u00b7 5 minutes</p>
<h1>China Market Signal</h1>
<p class="pod-lede">A weekly five-minute brief on China\u2019s market \u2014 for sellers, founders, investors, and anyone outside China who needs to understand it. One concrete fact per episode: a tariff date, a platform shift, a consumer trend, a cost breakdown \u2014 with the numbers, the source, and what it means. No hype, no guru talk.</p>
<div class="pod-btns">
<a class="pod-btn" href="https://redcircle.com/shows/china-market-signal">\u25b6 Listen on RedCircle</a>
<a class="pod-btn alt" href="#episodes">Browse episodes &darr;</a>
</div>
<p class="pod-note">Free, no account needed. Spotify and Apple Podcasts: distribution submitted, listing coming soon.</p>
</div>
</section>
<div class="sec-head" id="episodes"><h2>Episodes</h2><span class="sec-note">New episode every week</span></div>
<div class="ep-grid">{_ep_cards}</div>
<section class="pod-listen">
<h2>Subscribe in any podcast app</h2>
<p>Paste the RSS feed into Apple Podcasts, Pocket Casts, Overcast or any app that accepts a feed URL \u2014 new episodes arrive automatically.</p>
<div class="rss-row">
<input id="rss-url" type="text" readonly value="https://feeds.redcircle.com/5256b055-5c89-4c6a-acbc-9c5943afa33a" aria-label="Podcast RSS feed URL">
<button type="button" onclick="navigator.clipboard.writeText(document.getElementById('rss-url').value);this.textContent='Copied'">Copy RSS</button>
</div>
</section>
<section class="pod-ask">
<h2>Tell us what to cover</h2>
<p>The show is built from questions outsiders actually ask about China\u2019s market. Send yours \u2014 a topic you want explained, a number you cannot verify, a supplier story you want checked against the data. Topic requests go into the episode queue, and business enquiries get a reply first.</p>
<div class="pod-btns" style="justify-content:center">
<button type="button" class="pod-btn copy-email" data-email="tavinosourcing@proton.me">Copy our email</button>
<a class="pod-btn alt" href="https://x.com/Nathonni">@Nathonni on X</a>
<a class="cta-mailto" href="mailto:tavinosourcing@proton.me?subject=China%20Market%20Signal%20\u2014%20question">or open your mail app</a>
</div>
<p class="pod-note">tavinosourcing@proton.me</p>
<p class="pod-note">The written record behind the show \u2014 trends, prices, policy, tools \u2014 lives on this site, starting with the <a href="{BASE}/topics/">topics index</a>.</p>
</section>
{cross_doors('signal')}
{VERIFY_CARD}
{SUBSCRIBE}
</main>
{FOOTER}"""
with open(os.path.join(ROOT, 'podcast/index.html'), 'w') as f:
    f.write(_pod_page)
TOPICS = [
    ('china-trends', 'What\u2019s Trending in China?',
     'China trends — I want to know what is happening in China',
     'What China is talking about, buying and searching for, ranked from hourly snapshots of what is trending in China and archived weekly — read for what it means outside China: products about to travel, prices about to move, policy about to land.',
     [('china-trends', 'China Trends Weekly: What China Is Talking About',
       'The permanent archive: weekly editions ranked from hourly trending snapshots (220,834 since 25 October 2026), each topic with its data and what it signals for outside readers.', 'Weekly archive'),
      ('china-trends/week-of-2026-12-21', 'China Trends, Week of 21\u201327 December 2026',
       'Annual-report season takes over (72 hours at #1), memory prices flip from squeeze to sell-off, chip-control pushback trends as the January deadlines approach. From 23,966 snapshots.', 'Week of 21 Dec 2026'),
      ('china-trends/week-of-2026-12-14', 'China Trends, Week of 14\u201320 December 2026',
       'The Mar-a-Lago meeting and Miami G20 swallow the week, chip-export lines trend on their own, and December ritual season begins: annual reports, a gala mascot, certified power banks at \u00a5400. From 25,397 snapshots.', 'Week of 14 Dec 2026'),
      ('china-trends/week-of-2026-12-07', 'China Trends, Week of 7\u201313 December 2026',
       'First full Monday-to-Sunday week: New York attacks and the 2027 policy tone lead, joined by the Nanjing memorial day, a meme blind box, an apple-candy backlash and tighter power-bank flight rules. From 25,345 snapshots.', 'Week of 7 Dec 2026'),
      ('china-trends/week-of-2026-12-05', 'China Trends, Week of 5\u201311 December 2026',
       'An attack in New York dominates China\u2019s conversation, Beijing sets the 2027 policy tone, memory prices squeeze phone makers, car exports pass ten million. From 24,463 snapshots.', 'Week of 5 Dec 2026')]),
    ('prices-products', 'What Does It Cost in China?',
     'Prices & products — I want to know what it costs',
     'Dated price snapshots from 1688 and Chinese exporters, with the full landed-cost stack — FOB, freight, duty and tax, line by line. Prices here carry dates, because a price without a date is a rumor.',
     [(A4[0], t4, D8, 'Price snapshot'),
      (A3[0], t3, D3, 'Landed cost'),
      ('landed-cost-calculator', 'Landed Cost Calculator — FOB to Your Warehouse Door',
       'Enter FOB price, quantity, freight, insurance, duty rate and clearance fees: true landed cost per unit, shipment total and line-by-line breakdown. Worked example: $1.85 FOB lands at $2.18. Free, no signup.', 'Free tool'),
      ('how-much-does-it-cost-to-import-from-china', 'How Much Does It Cost to Import from China?',
       f'The first-order budget frame: landed cost runs 1.3–2.2× the factory invoice by shipping method, plus samples, inspection, duty and the fees nobody quotes. With {GUIDE_COUNT} category guides.', 'Cost guide'),
      ('import-cost-guides', 'Import-Cost Guides by Category',
       f'{GUIDE_COUNT} categories: sampled 1688 vs Alibaba vs US retail price bands, typical MOQ, HS and compliance notes, category red flags and landed-cost examples.', 'Category guides')]),
    ('suppliers-sourcing', 'Is This Supplier Real?',
     'Suppliers & sourcing — I want to find, check and pay a supplier safely',
     'Who really makes what. Factory-or-trader determination, registry cross-checks, the red flags listings leave out, inspection math, and the Two-Sided Dossier: US import records crossed with China-side identity checks.',
     [('verify', 'Verify a Chinese Supplier Before You Pay',
       'A desk verification of any Chinese supplier: registry cross-check, factory-or-trader determination, red flags and a clear verdict. 2 free instant checks; deep report in 48 hours — $79.', 'Supplier check'),
      (A1[0], t1_title, D1, 'Guide A1'),
      (A5[0], t5, D9, 'Guide A5'),
      (A6[0], t6, D10, 'Guide A6'),
      ('alibaba-supplier-badges-explained', 'Alibaba Supplier Badges Explained: Gold, Verified, Trade Assurance',
       'What each badge actually checked — Gold is a paid membership, Verified is a third-party assessment report worth reading line by line, Trade Assurance only protects orders paid through the platform. Plus the four-minute profile routine.',
       'Badge decoder'),
      ('pay-chinese-supplier-safely', 'How to Pay a Chinese Supplier Safely',
       'Most money lost paying Chinese suppliers is wired to the wrong account. Beneficiary-name matching, the bank-account switch scam, 30/70 structure and the pre-deposit checklist.', 'Payment safety'),
      ('how-to-find-a-manufacturer-in-china', 'How to Find a Manufacturer in China for Your Product (Step by Step)',
       'Define the spec, search by industrial cluster, shortlist on evidence, verify factory-or-trader status, sample, then contract.', 'Start here'),
      ('how-to-import-from-china-to-the-usa', 'How to Import from China to the USA: Step by Step (2026 Tariffs)',
       'Supplier verification to US customs entry: tariffs, shipping, bonds, duties and the order each step has to happen in.', 'Start here'),
      ('most-profitable-products-to-import-from-china', 'Most Profitable Products to Import from China in 2026',
       'Margin after freight, duty and returns, judged on sampled China price bands against US retail.', 'Start here'),
      ('importing-from-china-mistakes', '10 Importing-from-China Mistakes That Cost Beginners Money',
       'Budgeting from bait prices, trusting badges over registry records, and eight more predictable first-order losses.', 'Start here'),
      ('questions-to-ask-chinese-supplier-before-deposit', 'Questions to Ask a Chinese Supplier Before Paying a Deposit',
       'Identity, specification, payment and production questions in writing before any deposit moves.', 'Start here'),
      ('factory-audit-vs-inspection-china', 'Factory Audit vs Pre-Shipment Inspection: Which to Buy',
       'Audit answers can this supplier produce, inspection answers does this batch match spec. Public price ranges, a decision rule by order size, and how to buy either well.', 'Audit guide'),
      ('private-label-sourcing-from-china', 'Private Label Sourcing from China: MOQs, Tooling, FBA Math',
       'Four purchases wearing one name: stock-plus-sticker at 50\u2013200 units to your own mould at 2,000\u20135,000. Packaging MOQs, sample fees, mould ownership and the FBA cost stack.', 'Private label'),
      ('golden-sample-approval-china-sourcing', 'Golden Sample Approval: Make Production Match the Sample',
       'Why samples lie politely — sample rooms, substituted materials, prototype tooling — and the seven-step approval workflow: spec first, PP sample on production tooling, signed and sealed reference, inspection against it before the balance.', 'Sample guide'),
      (R4[0], R4[1], D7, 'Dossier Ep.4'),
      (R3[0], R3[1], D6, 'Dossier Ep.3'),
      (R2[0], R2[1], D5, 'Dossier Ep.2'),
      (R1[0], R1[1], D4, 'Dossier Ep.1')]),
    ('trade-policy', 'What Rules Apply?',
     'Tariffs, trade policy & compliance — I want to keep up with the rules',
     'Tariffs, importer-of-record rules and compliance files, tracked to their effective dates. Each page is a working checklist or worksheet, built to be finished before money moves — not commentary about policy.',
     [('china-export-controls-tracker', 'China Export Controls Tracker: Rare Earths, Gallium, Germanium, Antimony',
       'Two suspension clocks — October 2025 expansion to 10 Jan 2027, US-specific clause to 27 Jan 2027 — while April 2025 rare-earth licensing never paused. Status table against MOFCOM announcements.', 'Tracker'),
      ('chinese-new-year-2027-factory-shutdown', 'Chinese New Year 2027: Factory Shutdown and Order Deadlines',
       'Official holiday 5–13 Feb 2027, real factory shutdown three to four weeks. Order-release deadlines by lead time, and what to do if you already missed the window.', 'Calendar'),
      ('de-minimis-ended-small-importers', 'De Minimis Is Gone: What Small Importers Pay Now',
       'The $800 duty-free door closed for China in May 2025 and everywhere that August, with statutory repeal in July 2027. Entry types, the duty stack, and why bulk now beats per-parcel.', 'Policy change')]
     + [(s, _gm[s][0], _gm[s][1], 'Checklist') for s, _, *_ in GUIDES if s in _gm and s in _orig_guides]),
    ('data-tools', 'Data & Tools',
     'I want the data, or a tool that does it for me',
     'Public records read properly — how to dig real buyers out of US import data — plus free tools from the same desk. No signup, no invented numbers: if the data cannot support a claim, the page says so.',
     [(A2[0], t2, D2, 'Data method'),
      ('landed-cost-calculator', 'Landed Cost Calculator — FOB to Your Warehouse Door',
       'Enter FOB price, quantity, freight, insurance, duty rate and clearance fees: true landed cost per unit, shipment total and line-by-line breakdown. Free, no signup.', 'Free tool')]),
    ('buying-going-china', 'Can I Buy It Myself?',
     'Buying & going to China — I want to order it myself, or go see it',
     'The do-it-yourself shelf: order from 1688 from outside China, work the Canton Fair and visit factories in the changeover gaps, and land with visa-free entry, Alipay, WeChat Pay and connectivity already working.',
     [('how-to-buy-from-1688-outside-china', 'How to Buy from 1688 Outside China',
       'Three routes across the language, payment and delivery gaps — agent, own account plus consolidation warehouse, direct export order — with real fee structures and the inspection-window trap.', '1688 guide'),
      ('canton-fair-buyer-guide', 'Canton Fair Buyer Guide: Dates, Phases, Badge, Factory Visits',
       '141st session, spring 2027: which phase fits your category, the free buyer badge, and using changeover gaps for Pearl River Delta factory visits.', 'Fair guide'),
      ('china-trip-digital-setup', 'China Business Trip: Visa-Free Entry, Alipay, WeChat Pay, eSIM',
       'The two visa-free doors (30-day and 240-hour transit), foreign-card QR payments and the \u00a5200 fee rule, and connectivity that keeps your apps working. Checked 11 Dec 2026.', 'Trip setup')]),
]
topic_urls = ['/topics/']
os.makedirs(os.path.join(ROOT, 'topics'), exist_ok=True)
for tslug, tname, intent, tlede, items in TOPICS:
    os.makedirs(os.path.join(ROOT, 'topics', tslug), exist_ok=True)
    items_html = ''.join(hub_item(s, t, d, tag) for s, t, d, tag in items)
    others_html = ''.join(
        f'<li><a href="{BASE}/topics/{o[0]}/">{o[1]}</a> — {o[2].lower()}</li>'
        for o in TOPICS if o[0] != tslug)
    page = f"""{head(tname + ' — Tavino', tlede[:300], f'/topics/{tslug}/', 'assets/img/reports/kg-test.png')}
<body>
{HEADER}
<main>
<section class="hero"><h1>{html.escape(tname)}</h1>
<p class="lede">{html.escape(tlede)}</p></section>
<div class="hub-list">
{items_html}
<h2>Not what you came for?</h2>
<ul>
{others_html}
</ul>
<p>Still not it? <a href="mailto:tavinosourcing@proton.me">Tell us what information you need</a> — if it can be found on the ground in China, that is the job.{' Or get the free weekly China brief below and the new pages land in your inbox.' if BEEHIIV_ENABLED else ''}</p>
</div>
{VERIFY_CARD}
</main>
{FOOTER}"""
    with open(os.path.join(ROOT, 'topics', tslug, 'index.html'), 'w') as f:
        f.write(page)
    topic_urls.append(f'/topics/{tslug}/')

_TOPIC_VISUAL = {
    'china-trends': ('home-decor', 'Home decor products trending in China',
                     'What China is talking about, buying and searching for — hourly snapshots, archived weekly.'),
    'prices-products': ('car-air-fresheners', 'Car air fresheners priced from Chinese factories',
                        'Dated 1688 and exporter price snapshots, with the full landed-cost stack line by line.'),
    'suppliers-sourcing': ('led-strip-lights', 'LED strip lights from a Chinese supplier',
                           'Factory-or-trader checks, registry cross-checks, red flags and inspection math.'),
    'trade-policy': ('packaging-boxes', 'Packaging boxes for imported goods',
                     'Tariffs, importer rules and compliance files, tracked to their effective dates.'),
    'data-tools': ('computer-accessories', 'Computer accessories and import data tools',
                   'Public records read properly, plus free tools from the same desk. No signup.'),
    'buying-going-china': ('luggage-suitcases', 'Luggage for a buying trip to China',
                           'Order from 1688 from abroad, work the Canton Fair, land payment-ready.'),
}
GEO_EXTRA_PAGES = [
    ('foreign-importer-declaration-cbp-2027', 'CBP foreign importer declaration 2027'),
    ('buying-export-documents-china-2027', 'Buying export documents in China (maidan) 2027'),
    ('eudr-china-supplier-geolocation-2026', 'EU deforestation regulation (EUDR) and Chinese suppliers 2026'),
    ('china-battery-export-vat-rebate-2027', 'China battery export VAT rebate ends 2027'),
    ('section-301-china-exclusions-expire-january-2027', 'Section 301 China exclusions expire 9 January 2027'),
    ('us-kitchen-cabinet-vanity-tariff-50-percent-january-2027', 'US kitchen cabinet and vanity tariff 50% from 1 January 2027'),
    ('eu-battery-passport-february-2027-china-supplier', 'EU battery passport from 18 February 2027: data to get from a Chinese supplier'),
    ('cbam-default-value-mark-up-20-percent-2027-china-supplier', 'CBAM default values get a 20% mark-up in 2027: verified data from a Chinese supplier'),
    ('ustr-china-ship-port-fee-suspension-extension-july-2027', 'USTR proposes extending China ship port fee suspension to 10 July 2027'),
    ('factory-or-trading-company-china', 'Factory or trading company? How to tell'),
    ('1688-supplier-scams', '1688 supplier scams: 9 patterns'),
    ('questions-to-ask-chinese-supplier-before-deposit', 'Questions to ask before paying a deposit'),
    ('first-time-importer-mistakes-china', 'First-time importer mistakes: 10 errors'),
    ('how-to-compare-chinese-supplier-quotations', 'How to compare supplier quotations'),
    ('how-to-read-a-1688-shop-page', 'How to read a 1688 shop page'),
    ('how-to-write-rfq-chinese-factory', 'How to write an RFQ a factory will answer'),
    ('proforma-invoice-china-supplier-checklist', 'Proforma invoice checklist'),
    ('when-to-pay-balance-chinese-supplier', 'When to pay the balance'),
    ('how-to-order-samples-from-china', 'How to order samples from China'),
    ('how-to-negotiate-moq-chinese-factory', 'How to negotiate MOQ down'),
    ('mold-tooling-costs-china-ownership', 'Mold and tooling costs: who owns the mold?'),
    ('trademark-infringement-risk-importing-from-china', 'Trademark infringement risk'),
    ('1688-vs-alibaba', '1688 vs Alibaba'),
    ('1688-vs-taobao-vs-pinduoduo', '1688 vs Taobao vs Pinduoduo'),
    ('made-in-china-vs-alibaba', 'Made-in-China.com vs Alibaba'),
    ('find-factories-on-1688-by-industrial-cluster', 'Find factories by industrial cluster'),
    ('how-to-pay-on-1688-without-alipay', 'How to pay on 1688 without Alipay'),
    ('hidden-costs-of-importing-from-china', 'Hidden costs of importing from China'),
    ('sourcing-from-china-for-amazon-fba', 'Sourcing from China for Amazon FBA'),
    ('first-import-from-china-timeline', 'First import timeline: inquiry to warehouse'),
    ('how-to-import-from-china-to-the-uk', 'Importing from China to the UK'),
    ('how-to-import-from-china-to-the-eu', 'Importing from China to the EU'),
    ('china-vs-vietnam-manufacturing', 'China vs Vietnam manufacturing'),
    ('sea-freight-cost-from-china', 'Sea freight cost from China 2026'),
    ('ul-vs-etl-vs-ce-certification-china', 'UL vs ETL vs CE certification'),
    ('importing-furniture-from-china', 'Importing furniture from China'),
    ('importing-clothing-from-china', 'Importing clothing from China'),
    ('importing-electronics-from-china', 'Importing electronics from China'),
    ('importing-baby-strollers-from-china', 'Importing baby strollers: 172-listing price bands'),
    ('importing-collectible-toys-from-china', 'Importing collectible toys: 162-listing price bands'),
    ('semrush-charged-after-cancelling-seo-tools-small-site', 'Semrush Charged Me After I Cancelled: How to Avoid Paying for SEO Tools You Barely Use'),
    ('is-semrush-worth-it-small-blog', 'Is Semrush Worth It for a Small Blog, or Are You Paying for Features You Never Open?'),
    ('ahrefs-credits-keyword-tool-no-per-click-charges', 'Ahrefs Credits Ran Out Again: Is There a Keyword Tool That Does Not Charge Per Click?'),
    ('cheapest-keyword-check-no-subscription-small-site', 'What Is the Cheapest Way to Check Which Keywords Your Site Can Rank For, Without a Monthly Subscription?'),
    ('semrush-vs-ahrefs-vs-one-off-keyword-audit', 'Semrush vs Ahrefs vs a One-Off Keyword Audit: What Does a Small Site Actually Need?'),
    ('which-keywords-can-small-website-rank-for', 'Which Keywords Can a Small Website Actually Rank For on Google?'),
    ('is-keyword-too-competitive-for-my-site', 'How Do I Know If a Keyword Is Too Competitive for My Site Before I Write the Article?'),
    ('find-keywords-competitors-rank-for', 'How Do I Find Keywords My Competitors Rank For That I Do Not?'),
    ('just-tell-me-which-keywords-to-write-about', 'I Do Not Understand SEO Dashboards. Can Someone Just Tell Me Which Keywords to Write About?'),
]
_topic_cards = ''
for tslug, tname, intent, tlede, items in TOPICS:
    _img, _alt, _hook = _TOPIC_VISUAL[tslug]
    _topic_cards += (f'<a class="topic-card" href="{BASE}/topics/{tslug}/">'
                     f'<img src="{BASE}/assets/categories/{_img}.webp" alt="{_alt}" loading="lazy" width="1200" height="800">'
                     f'<div class="tc-body"><h3>{html.escape(tname)}</h3>'
                     f'<p>{html.escape(_hook)}</p>'
                     f'<span class="topic-meta">{html.escape(intent)} · {len(items)} pages</span></div></a>\n')
_geo_links = lambda items: ''.join(f'<li><a href="{BASE}/{s}/">{html.escape(t)}</a></li>' for s, t in items)
_geo_section = ('<div class="hub-list">\n<h2>Buyer questions, answered with sampled evidence</h2>\n'
    '<p>Direct answers to the questions importers ask before money moves, built on our sampled 1688 evidence (1,301 sampled independent shops, 2,684 listings, 16 categories in depth).</p>\n'
    '<h3>Verify a supplier / avoid scams</h3><ul>' + _geo_links(GEO_EXTRA_PAGES[:21]) + '</ul>\n'
    '<h3>Platforms and finding factories</h3><ul>' + _geo_links(GEO_EXTRA_PAGES[21:26]) + '</ul>\n'
    '<h3>Import process, cost and compliance</h3><ul>' + _geo_links(GEO_EXTRA_PAGES[26:34]) + '</ul>\n'
    '<h3>Category price bands</h3><ul>' + _geo_links(GEO_EXTRA_PAGES[34:40]) + '</ul>\n' + '<h3>Keyword audit: which keywords can a small site win?</h3><ul>' + _geo_links(GEO_EXTRA_PAGES[40:]) + '</ul>\n</div>\n')
topics_page = f"""{head('Sourcing — China sourcing intelligence | Tavino', 'Tavino sourcing desk by topic: What is trending in China, what things cost, whether a supplier is real, which trade rules apply, and data & tools. First-hand information from China, routed by what you came to find out.', '/topics/', 'assets/img/reports/kg-test.png')}
<body>
{HEADER}
<main>
<section class="hero" style="text-align:center"><h1>What do you need to know about China?</h1>
<p class="lede" style="margin-left:auto;margin-right:auto;text-align:center">Pick the shelf that matches your question. Each one lands on dated, sourced pages — and if your question is not here yet, ask us; finding it is the job.</p>
<p class="fhero-btns" style="justify-content:center"><a class="fbtn fbtn-navy" href="{BASE}/verify/">Check a supplier quote</a><button type="button" class="fbtn fbtn-light copy-email" data-email="tavinosourcing@proton.me" title="Click to copy">Copy our email</button></p>
<p class="lede" style="font-size:16px;text-align:center"><a href="{BASE}/import-cost-guides/"><strong>{GUIDE_COUNT} category price guides</strong></a> · <a href="{BASE}/guides/"><strong>Guides &amp; checklists</strong></a> · <a href="{BASE}/tools/"><strong>Free tools</strong></a> · <a href="{BASE}/verify/"><strong>Check a quote</strong></a> · <a href="{BASE}/sourcing-service/"><strong>Full-service sourcing</strong></a></p></section>
<div class="topic-grid">
{_topic_cards}</div>
{_geo_section}<div class="hub-list">
<h2>Daily snapshots, weekly archive</h2>
<p>Every day we publish hourly snapshots of what is trending in China on <a href="https://x.com/Nathonni">X (@Nathonni)</a>; the <a href="{BASE}/china-trends/">weekly archive</a> on this site is the permanent record, ranked from the same snapshots with the method stated.{' The free weekly China brief in the footer carries trends, prices, policy and new research in one email.' if BEEHIIV_ENABLED else ''}</p>
</div>
{cross_doors('sourcing')}
{VERIFY_CARD}
</main>
{FOOTER}"""
with open(os.path.join(ROOT, 'topics/index.html'), 'w') as f:
    f.write(topics_page)

# Next-step routing on every content page: topic backlink + subscribe/verify
# already present via VERIFY_CARD/SUBSCRIBE/FOOTER; add the topic trail so no
# page is a dead end. Idempotent via marker comment.
for tslug, tname, intent, tlede, items in TOPICS:
    for s, t, d, tag in items:
        p = os.path.join(ROOT, s, 'index.html')
        if not os.path.exists(p):
            continue
        doc = open(p).read()
        if '<!-- topic-trail -->' in doc:
            continue
        trail = (f'<!-- topic-trail --><p class="meta">Filed under '
                 f'<a href="{BASE}/topics/{tslug}/">{html.escape(tname)}</a> · '
                 f'<a href="{BASE}/topics/">All topics</a></p>\n')
        if '</article>' in doc:
            doc = doc.replace('</article>', trail + '</article>', 1)
            open(p, 'w').write(doc)

# ---------- Programmatic category import-cost pages (2026-12-14) ----------
# Free-content / search-traffic play: one template, many category pages.
# Price bands sampled Dec 2026 from public listings (see _SAMPLED override below).
CATEGORIES = [
 # slug, name, 1688 band, Alibaba band, US retail band, typical MOQ, HS hint, compliance, category red flag, example FOB, example qty
 ('car-air-fresheners','Car Air Fresheners','$0.15–0.60','$0.30–1.20','$4.99–9.99','500–1,000 pcs per scent/design','HS 3307 (preparations for perfuming/deodorizing rooms)','Fragrance safety data (SDS) for freight; liquid/gel types face carrier restrictions — paper/card types ship easiest. California Prop 65 warnings may apply to some fragrance chemicals.','Scent longevity claims with no test basis, and liquid products quoted as if they were dry goods — the freight quote collapses when the carrier asks for the SDS.',0.35,5000),
 ('led-strip-lights','LED Strip Lights','$1.50–4.50 per 5m kit','$2.50–7.00 per 5m kit','$12.99–29.99','300–1,000 kits','HS 9405 / 8543 depending on construction','US sales need UL/ETL-listed power supplies for most retail channels; FCC rules apply to controllers with wireless (Wi-Fi/Bluetooth/IR remotes differ). Cheap unlisted adapters are the usual failure point.','A strip quoted with a no-name power adapter: the listing gets rejected or the adapter overheats. Price the certified adapter, not the strip.',2.80,2000),
 ('phone-cases','Phone Cases','$0.40–1.50','$0.80–2.50','$9.99–24.99','100–500 pcs per model/design','HS 3926 / 4202 depending on material','Trademark risk is the category: no brand logos, no MagSafe wording without licence. Model fit changes every phone cycle — dead stock is the real cost.','A supplier who will print any logo you send. That willingness is the red flag, and marketplaces remove listings for it.',0.80,3000),
 ('pet-supplies','Pet Supplies','$0.50–3.00','$1.00–5.00','$8.99–24.99','300–1,000 pcs','HS varies by item (4201 collars/leashes, 3926 plastic goods, 6307 textile)','Pet food/treats are FDA-regulated — this page covers hard goods only. Chew toys need non-toxic material claims you can document; California Prop 65 applies to some vinyl/PVC items.','Unsubstantiated "non-toxic / food-grade" claims on chew products with no test report behind them.',1.20,3000),
 ('kitchen-gadgets','Kitchen Gadgets','$0.60–3.50','$1.20–6.00','$9.99–29.99','500–2,000 pcs','HS 8215 / 3924 / 7323 depending on material','Anything touching food needs FDA food-contact compliance for the material (see our food-contact document checklist). Sharp/bladed items face carrier and marketplace restrictions.','"Food-grade silicone" at a price that only works for industrial-grade material. Ask for the FDA/LFGB test report tied to the batch.',1.50,3000),
 ('yoga-mats','Yoga Mats','$2.50–6.00','$4.00–10.00','$19.99–49.99','300–1,000 pcs','HS 3918 / 4016 depending on material (PVC/TPE/cork)','Bulky and light: freight is charged on volume, so landed cost is freight-led. PVC mats attract Prop 65 scrutiny in California; TPE/cork cost more and dodge most of it.','A great FOB price on a mat whose rolled volume eats the margin. Always quote freight on the packed carton dimensions first.',4.00,1000),
 ('water-bottles','Water Bottles (Stainless Steel)','$2.00–5.00','$3.50–8.00','$14.99–34.99','500–1,000 pcs','HS 7323 (stainless) / 3924 (plastic)','Food-contact compliance for coatings and straws/lids; lead/cadmium limits on exterior coatings. Section 301 duties have historically hit Chinese steel drinkware — check the current rate for your exact code.','Vacuum-insulation claims (24h cold) with no test, and coating prices that imply no food-contact testing was done.',3.20,2000),
 ('backpacks','Backpacks','$3.00–9.00','$5.00–15.00','$24.99–59.99','300–1,000 pcs','HS 4202','Textile labelling (fibre content, country of origin) and, for children\'s sizes, CPSIA lead/phthalate limits. Zips and stitching are where cheap bags fail — specify YKK or equivalent if you claim durability.','Sample made with good zips, production run with unbranded ones. Put component brands in the contract, not the chat.',5.50,1500),
 ('sunglasses','Sunglasses','$0.80–3.00','$1.50–5.00','$12.99–39.99','300–1,200 pcs per style','HS 9004','US FDA impact-resistance requirements for lenses (drop-ball test) and UV claims must be true. Brand-lookalike frames are an IP seizure risk at the border.','"UV400" printed on lenses that were never tested. Ask for the lens test report before you print it on the listing.',1.60,3000),
 ('watches','Watches (Fashion / Quartz)','$2.00–8.00','$3.50–15.00','$19.99–79.99','300–1,000 pcs per style','HS 9102','Movement origin and water-resistance claims must be documented; battery shipping rules apply to lithium cells. Lookalike dials of famous brands are seized, not warned.','A "Japanese movement" price that is actually a no-name movement. The movement calibre should be named in the quote.',4.50,1500),
 ('ceramic-mugs','Ceramic Mugs','$0.80–2.50','$1.50–4.50','$12.99–24.99','500–2,000 pcs','HS 6912','FDA lead/cadmium leaching limits for food-contact ceramics; Prop 65 in California. Breakage in transit is a cost line — packaging spec matters more than unit price.','Decal designs that wash off: ask whether the print is in-glaze or on-glaze and dishwasher-test the sample yourself.',1.40,3000),
 ('silicone-products','Silicone Products','$0.50–3.00','$1.00–5.50','$9.99–29.99','500–2,000 pcs','HS 3926 / 4016','Food-contact grades need FDA (US) or LFGB (EU) reports. "Platinum silicone" is a process claim — cheap product is usually peroxide-cured with fillers.','Filler-loaded silicone sold as food-grade. The burn test and the test report tell you; the listing photo does not.',1.20,3000),
 ('hair-accessories','Hair Accessories','$0.10–0.80','$0.25–1.50','$6.99–16.99','1,000–5,000 pcs','HS 9615','Mostly low-regulation; children\'s items fall under CPSIA. Tiny unit prices mean packaging and pick/pack dominate your real cost.','Margin math done on unit price alone. At $0.30 FOB, the retail box and freight per unit decide whether you make money.',0.35,10000),
 ('nail-supplies','Nail Supplies','$0.30–2.00','$0.60–4.00','$8.99–24.99','500–2,000 pcs','HS 3304 / 8214 depending on item','Gel polishes and liquids: SDS for freight, ingredient labelling, and FDA cosmetic rules. UV lamps are electrical goods — adapter certification again.','Unlabelled chemical liquids quoted as general cargo. One SDS request from the carrier stops the shipment.',0.90,5000),
 ('toys','Toys','$0.80–4.00','$1.50–7.00','$12.99–39.99','500–2,000 pcs','HS 9503','The most regulated category on this list: CPSIA, ASTM F963, Children\'s Product Certificate, tracking labels, age grading. Read our toy import compliance checklist before quoting.','A supplier who says certificates are "no problem" but cannot show a test report from a CPSC-accepted lab for this exact product.',2.00,3000),
 ('fishing-tackle','Fishing Tackle','$0.30–2.50','$0.60–5.00','$9.99–29.99','500–3,000 pcs','HS 9507','Lead sinkers/weights are restricted in several states — tungsten/steel alternatives cost more and travel better. Hooks are sharp goods for carriers and marketplaces.','Lead content nobody mentions until a state regulator or marketplace asks. Specify material in the order.',1.00,5000),
 ('camping-gear','Camping Gear','$2.00–12.00','$4.00–20.00','$24.99–79.99','300–1,000 pcs','HS varies (6306 tents, 7321 stoves, 9405 lanterns)','Flammability standards for tents (CPAI-84 in several states); gas stoves/canisters face strict transport rules — canisters usually cannot fly or sail as general cargo.','A stove quoted with fuel canisters included in the same carton. That shipment does not move as quoted.',6.00,1000),
 ('car-accessories','Car Accessories','$0.80–5.00','$1.50–9.00','$12.99–39.99','300–1,000 pcs','HS 8708 / 3926 depending on item','Anything electrical (chargers, lights) needs FCC/adapter compliance; anything safety-related (seat, steering, lighting) invites liability and standards questions. Cosmetic/organizer items are the safe end.','Vehicle-fitment claims copied from a listing. "Universal fit" returns are paid by you, not the factory.',2.20,3000),
 ('beauty-tools','Beauty Tools','$0.80–4.00','$1.50–7.00','$12.99–39.99','500–2,000 pcs','HS 8510 / 8214 / 3304 depending on item','Electrical tools (brushes, trimmers, LED masks) need adapter/FCC compliance; skin-contact claims ("anti-aging", "medical grade") can turn a cosmetic into a regulated device.','Medical claims in the supplier\'s English listing copy. You inherit them the moment you paste them into your store.',1.80,3000),
 ('home-decor','Home Decor','$1.00–6.00','$2.00–11.00','$16.99–49.99','300–1,000 pcs','HS varies by material (4420 wood, 6913 ceramic, 9405 lighting)','Wood products: Lacey Act declaration and fumigation/ISPM-15 for solid wood packaging. Lighting needs UL/ETL for retail. Fragile + bulky = freight and breakage decide the margin.','A beautiful FOB price on a fragile, voluminous item with retail-box packaging. Price the packed, insured, breakage-adjusted unit.',3.00,1500),
 ('candles','Scented Candles','$0.80–3.00','$1.50–5.50','$14.99–34.99','500–1,000 pcs','HS 3406','Fragrance SDS for freight; wick material (lead-core wicks are banned in the US); Prop 65 warnings for some fragrance/soot exposures in California. Glass jars break — packaging spec again.','"Soy wax" that is mostly paraffin. Wax blend percentages belong in the quote if your label claims them.',1.60,3000),
 ('tote-bags','Tote Bags (Canvas)','$0.60–2.00','$1.10–3.50','$12.99–29.99','500–2,000 pcs','HS 4202 / 6305','Fibre-content and origin labelling; cotton sourcing documentation matters under UFLPA — see our cotton document checklist. Print quality (screen vs heat transfer) is the visible difference.','Cotton origin nobody can document. Under UFLPA the shipment, not the supplier, carries the burden of proof.',1.10,3000),
 ('phone-accessories','Phone Accessories (Chargers & Cables)','$0.50–3.50','$1.00–6.00','$9.99–29.99','500–2,000 pcs','HS 8504 / 8544','Chargers need UL/ETL or at minimum FCC + safety testing for US retail; lithium power banks face strict air-freight rules and marketplace gating. Cables fail at the connector — cycle-test claims matter.','Wattage printed on the shell that the board cannot deliver. Test output with a meter before the production run, not after reviews.',1.60,3000),
 ('baby-products','Baby Products (Non-Food)','$1.00–5.00','$2.00–9.00','$14.99–39.99','500–1,000 pcs','HS varies (6111 clothing, 3924 feeding, 9403 furniture)','CPSIA across the board: lead, phthalates, small parts, tracking labels, Children\'s Product Certificates. Sleep products have additional federal rules. This category punishes shortcuts hardest.','Any supplier casual about certificates. In baby products the certificate file is the product; the goods are secondary.',2.50,2000),
('christmas-decorations', 'Christmas Decorations', '$0.01–0.69 per ornament (decorative types $0.35–0.69)', '$0.40–1.90 per ornament', 'Walmart: 24-pack $5.97, 50-pack $19.88', '100–720 pcs factory; 2–50 ready stock', 'HS 9505 (festive articles)', "If marketed to children 12 and under it is a children's product: CPSIA total lead ≤100ppm, coating lead ≤90ppm, phthalates ≤0.1%, third-party testing by a CPSC-accepted lab and a Children's Product Certificate. Adult decor is not automatically covered, but US retailers often test to the children's limits anyway.", 'Season timing: production slots for Christmas close months early, and a late vessel turns ornaments into January dead stock. Order against the shipping calendar, not the sales calendar.', 0.8, 5000, 'Price bands sampled Dec 2026 from ~45 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('party-supplies', 'Party Supplies', '$0.63–1.45 per balloon pack; foil balloons $0.03–0.17 each', '$1.80–3.68 per party set', 'Walmart balloon/banner sets $8.91–18.73', '10–100 sets', 'HS 9505 / 3926 depending on item', 'California Business & Professions Code 22942 requires conductive foil balloons to carry permanent high-voltage warning and manufacturer marks, weights when sold helium-filled, no conductive ribbon, with phased IEEE 2845 testing. Latex balloons for children need choking-hazard warnings.', 'Character/licensed party themes copied from Disney/Marvel listings: marketplaces remove them and customs can seize them. Generic themes only unless licensed.', 2.5, 2000, 'Price bands sampled Dec 2026 from ~60 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('stationery', 'Stationery (Notebooks & Pens)', 'gel pens $0.05–0.25 each', '$0.50–3.55 per notebook; pen+notebook sets $1.40–3.91', 'Walmart notebook+pen sets $7.69–13.99', '50–100 pcs; custom 300–5,000', 'HS 4820 (notebooks) / 9608 (pens)', "Stationery marketed to children 12 and under is a children's product: CPSIA lead/phthalate limits, CPSC-accepted lab testing, CPC and tracking labels; metal spirals, PVC covers and inks are test points. Adult office stationery does not automatically trigger CPC.", 'Paper weight quietly downgraded between sample and production. Specify gsm and page count in the contract and weigh the pre-shipment sample.', 1.8, 3000, 'Price bands sampled Dec 2026 from ~30 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('gardening-tools', 'Gardening Tools', 'pruning shears $0.41–1.25', '$0.52–2.80 per hand tool; pruning shears $1.30–3.99', 'Home Depot pruning shears $14.54–29.90', '100–1,000 pcs factory', 'HS 8201 (hand tools for agriculture/horticulture)', 'Processed wooden handles generally enter fine, but wooden packaging (pallets/crates) must be ISPM 15 heat-treated/fumigated with the IPPC mark or the whole shipment can be refused (APHIS).', '"Stainless" blades that rust in a season: specify steel grade (e.g. SK5 vs generic carbon) and test the sample outdoors before scaling.', 1.5, 2000, 'Price bands sampled Dec 2026 from ~55 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('kitchen-knives', 'Kitchen Knives', 'single cleaver $0.66–1.31; sets $0.54–0.96', 'chef knife $2.73–3.80; 5–7pc sets $3.68–9.89', 'Walmart 6–15pc sets $10.01–31.99', '100–1,000 sets', 'HS 8211 (knives)', 'Imported knives need permanent country-of-origin marking under 19 CFR 134 (etched/stamped on the blade; a sticker is not enough). The US has no federal age limit on kitchen knives, but some marketplaces and other countries (UK) impose 18+ delivery checks.', 'Steel grade claims (VG10, German steel) with no mill certificate. The grade name in the listing is marketing until the material cert matches the batch.', 5.0, 1500, 'Price bands sampled Dec 2026 from ~50 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('cookware', 'Cookware (Nonstick Pans)', '$1.48–5.92 per wok/pan', '$3.05–9.99 per pan', 'Walmart nonstick fry pans $17.89–29.88', '100–1,000 pcs factory', 'HS 7615 (aluminium) / 7323 (steel)', 'PTFE nonstick remains an FDA-authorized food-contact use federally (21 CFR 177.1550) with no federal PFAS cookware ban, but California AB 1200 requires disclosure of listed chemicals and restricts "free-of" claims, and Minnesota banned intentionally-added PFAS cookware from 2025-01-01. "PFOA-free" is not PFAS-free.', 'Set prices that are secretly per-piece bait. Confirm whether the quote is per set or per pan, with sizes and coating layers written out.', 6.0, 1000, 'Price bands sampled Dec 2026 from ~50 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('bedding-sets', 'Bedding Sets', 'starting prices only sampled ($0.99–3.91, not comparable full sets)', '$5–25 per set (microfiber $3.90–8.50, cotton/hotel $15–30)', 'not sampled', '100–500 sets custom', 'HS 6302 (bed linen)', 'FTC Textile Fiber Products Identification Act (16 CFR Part 303): labels must state fibre percentages, country of origin, and manufacturer/dealer name or RN number.', 'Thread-count inflation: "1000TC" microfiber priced like cotton. Specify fibre, weave and GSM, and wash-test the sample for pilling and shrinkage.', 12.0, 800, 'Price bands sampled Dec 2026 from ~80 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('towels', 'Towels', '¥4.5–25 ($0.63–3.52)', '$1–3 per bath/beach towel', 'not sampled', '500–2,000 pcs custom logo', 'HS 6302 (terry towelling)', 'FTC textile labelling (fibre, origin, RN); towels are flat goods and customs also expects fabric-origin marking.', 'GSM quietly cut from 550 to 400 between sample and bulk. Weigh a production towel against the approved sample — weight is the spec.', 2.0, 3000, 'Price bands sampled Dec 2026 from ~55 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('rugs', 'Rugs', 'mats $0.79–2.80 each', '$1.80–6.50 per sqm machine-made; finished rugs $11–30 each', 'not sampled', '100–500 sqm wholesale', 'HS 5703 / 5702 depending on construction', 'CPSC surface flammability: large rugs (one side over 6 ft and area over 24 sq ft) fall under 16 CFR 1630 and cannot be sold if they fail; small rugs under 16 CFR 1631 can be sold with a permanent FLAMMABLE label. Importers issue a GCC.', 'Price quoted per sqm vs per piece mixed in the same chat. Pin the unit, pile height and backing material before comparing quotes.', 18.0, 500, 'Price bands sampled Dec 2026 from ~70 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('table-lamps', 'Table Lamps', '$1.13–4.23 study/bedside lamps', '$3–25 (LED study $2.40–7, decorative $10–30)', 'not sampled', '50–100 pcs wholesale', 'HS 9405 (luminaires)', 'Lamps with LED drivers/dimmers/USB must meet FCC Part 15 EMC rules. UL/ETL (NRTL) safety listing is not a federal mandate but US retailers, insurers and electrical codes effectively require it — unlisted lamps rarely enter mainstream channels.', 'A CE/RoHS-only lamp sold as US-ready. Ask which NRTL listed the exact model, and check the listing number.', 8.0, 1000, 'Price bands sampled Dec 2026 from ~45 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('luggage-suitcases', 'Luggage & Suitcases', 'PP cases $5.35–13.94', '$10–35 per case; 3pc sets $28–37', 'not sampled', '100–600 pcs/sets wholesale', 'HS 4202 (suitcases)', 'Smart luggage lithium batteries: FAA rules require lithium-battery bags to travel in the cabin, or the battery removed before checking; the checked exception is only up to 2.7Wh (49 CFR 175.10(a)(26)). Non-removable-battery smart cases get refused by major airlines.', 'Wheel and handle durability is where cheap cases die. Specify wheel type and handle material, and drop-test the sample loaded.', 18.0, 600, 'Price bands sampled Dec 2026 from ~55 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('wallets', 'Wallets', 'PU $0.30–2.23; full-grain leather $4.06–10.58', '$1–7 (PU $0.48–3.50, leather/RFID $3.43–13.70)', 'not sampled', '100–500 pcs custom logo', 'HS 4202 (wallets/purses)', 'FTC Leather Guides (16 CFR Part 24): imitation leather must be labelled as simulated, never passed off as genuine. California Prop 65 makes wallets a lead-exposure focus category; over-limit products need warnings.', '"Genuine leather" that is PU-coated split or bonded leather. The FTC label you must print decides what you can claim — get the material breakdown in writing.', 3.0, 2000, 'Price bands sampled Dec 2026 from ~65 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('hats-caps', 'Hats & Caps', '$0.23–1.66 custom/promo caps', '$0.85–3.88 (blank $0.48–1.99, embroidered $1.40–4.50)', 'not sampled', '50–100 pcs custom logo', 'HS 6505 (headgear)', 'The US Textile Act generally does not cover hats/caps, but wool hats fall under the Wool Act; country-of-origin marking still applies, and team/brand logos need a licence.', 'Embroidery stitch count cut to hit the price. Approve a physical embroidered sample, not a render, before bulk.', 1.8, 3000, 'Price bands sampled Dec 2026 from ~65 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('socks', 'Socks', '$0.09–0.42 per pair cotton', '$0.30–1.50 per pair', 'branded sock packs cited $8–15 in supplier analysis (not a sampled retail listing)', '500–5,000 pairs bulk; custom 250+', 'HS 6115 (hosiery)', 'Socks need fibre content, manufacturer name or RN, and country of origin; certain sock subheadings require origin on the front of the package near the size.', 'Cotton percentage inflated on the label. Fibre content is a customs and FTC issue, not just marketing — test if you print a number.', 0.6, 10000, 'Price bands sampled Dec 2026 from ~55 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('activewear-leggings', 'Activewear & Leggings', '$1.09–3.15 per legging (wiki sample)', '$3.00–5.90 per legging; 2pc sets $6.00–13.41', 'not sampled', '50–200 pcs private label', 'HS 6104 / 6114 depending on construction', 'Textile labelling: generic fibre names with weight percentages, manufacturer name or RN, country of origin, plus FTC Care Labeling instructions.', 'Squat-proof claims on thin fabric. Specify GSM and elastane percentage, and stretch-test the sample under light before printing claims.', 4.5, 2000, 'Price bands sampled Dec 2026 from ~50 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('sneakers-shoes', 'Sneakers & Shoes', 'unbranded $1.80–5.07 per pair (counterfeit brand listings excluded)', '$4.50–14.99 unbranded factory; private label $14.80–38.80', 'not sampled', '10–100 pairs factory custom', 'HS 6402 / 6404 depending on upper', 'Imported shoes must carry clear, permanent, conspicuous origin marking under 19 U.S.C. 1304; unmarked shoes can draw a 10% ad valorem marking duty. Counterfeit brand shoes face CBP IP seizure.', 'Putian-style replica listings mixed into search results. If the price only works as a replica, it is not a supply source, it is a seizure risk.', 9.0, 1500, 'Price bands sampled Dec 2026 from ~60 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('stainless-steel-jewelry', 'Stainless Steel Jewelry', '$0.16–0.85 per necklace', '$0.99–1.99 per 18K PVD necklace', 'not sampled', '10–100 pcs', 'HS 7117 (imitation jewellery)', "California Health & Safety Code 25214.2 limits lead in adult plated metal jewellery (under 500ppm among other material limits); children's jewellery is stricter (component lead ≤100ppm, coating ≤90ppm, plus cadmium limits).", '"18K gold" that is thin PVD over steel with no plating thickness stated. Specify microns and salt-spray test hours if you claim tarnish resistance.', 1.4, 3000, 'Price bands sampled Dec 2026 from ~45 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('stickers', 'Stickers', '50pc packs $0.19–0.36 per pack', '$0.01–0.10 per die-cut vinyl sticker; packs $0.18–0.85', 'not sampled', '50–500 pcs custom; bulk 1,000–3,000', 'HS 3919 / 4821 depending on material', "Unlicensed anime/team/brand artwork is copyright/trademark infringement; stickers for children 12 and under must meet CPSIA lead/phthalate limits with a Children's Product Certificate.", 'Unit confusion: per-sticker vs per-pack pricing in the same quote. Pin size, material and unit before comparing.', 0.05, 20000, 'Price bands sampled Dec 2026 from ~60 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('packaging-boxes', 'Packaging Boxes (Mailer Boxes)', '$0.04–0.14 mainstream; large $0.22–0.36', '$0.10–0.60 per mailer box', 'not sampled', '100–1,000 pcs (commonly 500)', 'HS 4819 (cartons/boxes)', 'FSC or recycled claims need FSC Chain-of-Custody certification behind them, checked per batch with transaction records — a factory saying "eco" is not evidence.', 'Board grade downgraded (flute/ply) so boxes crush in transit. Specify board spec and crush-test a packed sample through the mail.', 0.3, 5000, 'Price bands sampled Dec 2026 from ~60 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('office-supplies', 'Office Supplies', 'ballpoint pens $0.08–0.23', '$0.50–1.35 spiral notebooks; pen+notebook sets $2.20–6.90', 'not sampled', '50–500 pcs', 'HS 4820 / 9608 / 3926 by item', "Supplies for children 12 and under are children's products: CPSC-accepted lab testing (coating lead ≤90ppm, accessible parts total lead ≤100ppm) and a CPC issued by the US importer.", 'Category breadth hides unit traps: per-pen vs per-box-of-50 pricing. Every quote line needs its unit written next to it.', 2.5, 3000, 'Price bands sampled Dec 2026 from ~40 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('art-supplies', 'Art Supplies (Acrylic Paint Sets)', '$1.06–2.20 per set', '$1.20–4.20 per acrylic set', 'not sampled', '48–500 sets', 'HS 3213 (artists colours)', 'All US art materials fall under LHAMA (16 CFR 1500.14(b)(8)): formulations need toxicologist chronic-hazard review at least every 5 years and "Conforms to ASTM D-4236" labelling; children\'s sets add CPC and lead limits.', '"Non-toxic" printed with no ASTM D-4236 review behind it. Ask for the toxicologist statement, not just EN71 paperwork.', 2.8, 2000, 'Price bands sampled Dec 2026 from ~50 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('bicycle-accessories', 'Bicycle Accessories', 'front lights $0.50–2.94', 'light sets $2.89–7.56; high-lumen front lights $8.50–12.59', 'not sampled', 'stock 2–100; OEM 500+', 'HS 8714 (bicycle parts/accessories)', 'Built-in lithium batteries need UN 38.3 test summary plus SDS for transport; equipment containing batteries ships as UN3481 and carriers/forwarder routinely demand the documents.', 'Lumen claims multiplied by ten. Measure output or buy on LED model and battery capacity, not the printed lumen number.', 4.5, 2000, 'Price bands sampled Dec 2026 from ~50 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('coffee-accessories', 'Coffee Accessories', 'hand grinders $2.04–3.59; pour-over gift sets $5.74–8.23', 'hand grinders $12–25.45 steel-core; ceramic drippers $2.20–5.50; sets $15–25.90', 'not sampled', '50–300 sets', 'HS 8210 / 6912 / 7323 by item', 'Parts contacting coffee/water are FDA food-contact materials under 21 CFR 174–179 authorizations or food-contact notifications; get material test reports. Electric models add lithium UN 38.3 transport rules.', 'Burr material swapped from steel to ceramic/plastic at the same listing photo. Name the burr material and core type in the order.', 15.0, 800, 'Price bands sampled Dec 2026 from ~45 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('board-games', 'Board Games', 'ready-made games $0.67–2.61 (not custom)', 'custom boxed games $0.99–4.59; guide quotes $3.95–4.60 at 5,000 sets', 'not sampled', 'listing 100–1,000; real custom runs 3,000–5,000 sets', 'HS 9504 (board games)', "Children's board games need ASTM F963 testing and a CPC from a CPSC-accepted lab. Monopoly/Uno/Pokemon-style listings are other companies' trademarks — lookalikes cannot be private-labelled legally.", 'Listing MOQ 100 vs real print-run MOQ 3,000+: paper components are printed in sheets, so small custom runs carry setup costs the listing price hides.', 3.5, 3000, 'Price bands sampled Dec 2026 from ~45 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('plush-toys', 'Plush Toys', '$0.30–1.36 small plush', '$0.35–4.43 (small $0.35–0.99, custom $0.99–3.75)', 'not sampled', 'stock 5–100; custom 100–1,000', 'HS 9503 (toys)', "Children's plush must meet ASTM F963-23 (16 CFR 1250); products for 12 and under need third-party testing by a CPSC-accepted lab and a Children's Product Certificate from the importer.", 'Character plush copied from anime/game IP. The factory will sew anything; the infringement liability lands on the importer.', 1.5, 3000, 'Price bands sampled Dec 2026 from ~70 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('computer-accessories', 'Computer Accessories (Keyboard & Mouse)', 'wireless sets $2.08–5.78', '$2.77–10.00 per keyboard+mouse set', 'not sampled', 'stock 1–100; OEM 500–3,000', 'HS 8471 (computer units/accessories)', 'Bluetooth/2.4GHz keyboards and mice are FCC Part 15 intentional radiators and need FCC ID certification before US sale; wired models use Part 15 Subpart B SDoC.', 'FCC ID belonging to a different model reused in the listing. Verify the ID in the FCC database against the exact model and photos.', 5.0, 2000, 'Price bands sampled Dec 2026 from ~60 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('gaming-accessories', 'Gaming Accessories (Controllers)', '$1.40–8.20', 'generic controllers $1.55–9.90; Xbox-compatible wireless $12.88–20.00', 'not sampled', '1–10 stock; factory 50–200', 'HS 9504 (video game controllers)', 'Wireless controllers need FCC ID certification. Microsoft can restrict unauthorized Xbox accessories at the console level, and listings must not use Xbox/PlayStation trademarks or imply official licensing — compatibility wording must be truthful.', '"For Xbox" controllers that stop working after a console update. Compatibility is a moving target; warranty terms matter more than unit price.', 8.0, 1500, 'Price bands sampled Dec 2026 from ~60 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('smart-home-devices', 'Smart Home Devices (Smart Plugs)', '$2.26–2.98 true smart plugs', '$1.89–6.89 WiFi smart plugs', 'not sampled', 'stock 1–50; OEM 500–1,000', 'HS 8536 / 8517 depending on construction', 'WiFi smart plugs need FCC ID certification. UL/ETL NRTL listing is not federally mandated but Amazon and US retailers effectively require it for mains-powered products, and the report model must match the sold model.', 'A plug with a US shape but 220V-only internals, or relay ratings below the printed amps. Test load rating before listing it for heaters.', 3.8, 2000, 'Price bands sampled Dec 2026 from ~35 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('solar-lights', 'Solar Lights', '$0.65–2.04 garden lights', 'garden/wall lights $0.34–5.35; flood/street $5.31–22.00', 'not sampled', '2–100 stock; custom 200–300', 'HS 9405 (luminaires)', 'Non-wireless solar lights use FCC Part 15B SDoC; Bluetooth/WiFi/remote models need FCC ID. Lithium batteries need UN38.3 test summary and MSDS or carriers can refuse the shipment.', 'Battery capacity and panel wattage inflated together, so runtime claims fail in winter. Specify mAh and panel watts, then discharge-test the sample.', 2.5, 3000, 'Price bands sampled Dec 2026 from ~55 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('power-banks', 'Power Banks', '10,000mAh finished $3.13–8.40 (kit prices excluded)', '$0.99–6.99; 10,000mAh core $3.30–5.86', 'not sampled', 'stock 1–100; custom logo 100–1,000', 'HS 8507 (lithium accumulators)', 'Power banks ship as UN3480 standalone lithium batteries and need model-specific UN38.3 test summaries; North American finished-product safety standard is UL 2056. 100Wh (~27,000mAh at 3.7V) is the airline carry-on no-approval limit, 160Wh the hard cap.', 'Capacity printed at cell level vs usable output, and kit (shell+PCBA) prices quoted as finished goods. Confirm finished, tested, labelled units.', 4.5, 2000, 'Price bands sampled Dec 2026 from ~70 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('wireless-earbuds', 'Wireless Earbuds', 'mainstream $0.87–1.41; higher-spec $2.77–3.94', 'budget TWS $0.66–1.99; ANC/brand-style $4.50–11.18', 'not sampled', 'stock 1–10; OEM 50–100+', 'HS 8518 (earphones)', 'Bluetooth earbuds are FCC intentional radiators: US sale/import requires FCC Certification with an FCC ID under 47 CFR Part 15; verify the supplier FCC ID matches the model in the FCC database.', 'AirPods-lookalike shells and packaging. Design/trademark seizure risk plus marketplace removal — original shell designs only.', 2.5, 3000, 'Price bands sampled Dec 2026 from ~60 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('bluetooth-speakers', 'Bluetooth Speakers', 'mini/desktop $0.83–3.52', 'mini $0.69–4.38; portable/party $4.23–10.92', 'not sampled', 'mini 10–100; factory 100–1,000', 'HS 8518 (loudspeakers)', 'Bluetooth speakers need FCC ID Certification; only non-wireless wired speakers use the SDoC path.', 'Wattage quoted as peak marketing watts. Buy on driver size, battery mAh and measured output, not the box number.', 6.0, 1500, 'Price bands sampled Dec 2026 from ~70 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('massage-tools', 'Massage Tools (Massage Guns)', '$2.26–11.03', 'mini $1.80–5.70; standard $5.80–15.99', 'not sampled', 'stock 1–20; OEM 100–1,000', 'HS 9019 (massage apparatus)', 'A massage gun claiming relief of muscle soreness is an FDA Class I therapeutic massager (21 CFR 890.5660, product code ISA): 510(k)-exempt but still needs FDA establishment registration, device listing and compliant labelling. Pure relaxation/fitness claims can use the general-wellness path — claim wording decides the regime.', 'Medical claims copied from the supplier listing into your store, turning a wellness gadget into an unregistered device. Rewrite claims deliberately.', 8.0, 1500, 'Price bands sampled Dec 2026 from ~60 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('fitness-equipment', 'Fitness Equipment (Resistance Bands)', 'TPE loop bands $0.06–0.45', 'single loop bands $0.12–1.51; 5pc/fabric sets $1.09–5.39; tube sets $4.62–8.50', 'not sampled (one secondary source cites $8–12 TikTok shop prices)', 'stock 1–100; custom logo 100–500 sets', 'HS 9506 (exercise equipment)', 'Latex resistance bands are a California Prop 65 enforcement hotspot for NDEA (nitrosamine); settlements set latex-band NDEA at or below 10ppb or require Prop 65 warnings.', 'Latex content and resistance levels untested: bands snap or under-deliver. Specify material (latex vs TPE vs fabric) and test pull strength per level.', 2.5, 3000, 'Price bands sampled Dec 2026 from ~60 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('makeup-brushes', 'Makeup Brushes', 'sets $0.27–2.00', '5–15pc sets $1.14–6.16 mainstream', 'not sampled', 'stock 1–30 sets; private label 100–1,000', 'HS 9603 (brushes)', 'A bare makeup brush is a tool, not a cosmetic, so MoCRA facility registration/product listing is not triggered; pre-loaded brushes or antibacterial/anti-acne claims change the regime, and vegan/cruelty-free claims need substantiation under FTC rules.', '"Vegan" brushes with animal-hair blends, or shedding fibres in week one. Specify fibre type and ferrule glue process, wash-test the sample.', 3.0, 2000, 'Price bands sampled Dec 2026 from ~55 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.'),
('pet-toys', 'Pet Toys', '$0.17–1.52 dog plush/chew', 'chew/plush/rope $0.32–1.99 mainstream; sets $2.24–6.60', 'not sampled', 'stock 1–20; custom 100–1,000', 'HS 9503 / 4201 by type', "Pet toys are not CPSIA children's products in the US — no CPC or mandatory third-party testing. The real exposure is California Prop 65 (phthalates in soft PVC/TPR, lead in coatings); edible chews fall under FDA animal-food rules.", 'Squeaker and stuffing safety for aggressive chewers: returns and vet-bill reviews follow weak seams. Specify stitching and materials for the dog size you target.', 1.0, 5000, 'Price bands sampled Dec 2026 from ~70 public Alibaba/1688 listings (index snapshots, not live quotes; 1688 RMB at ~7.1). US retail shown only where sampled from a named US retailer.')
]

# Sampled price bands (2026-12-14): real public-listing samples, all 60 categories x 3 channels.
_SAMPLED = {'car-air-fresheners': ('¥0.2–13 (≈$0.03–1.83)', 'paper cards $0.04–0.50; vent/diffuser $0.45–2.20; liquid/smart $2.39–9.90', '$2.88–7.58 (mostly 2–6 packs)', 24, 45, 40, 'Walmart'), 'led-strip-lights': ('¥1.3–8.59/m or kit (≈$0.18–1.21)', 'bare strip $0.17–1.19/m; smart kits $3.10–10.50', '$5.46–23.85/kit', 20, 20, 20, 'Walmart'), 'phone-cases': ('¥1.8–19.9 (≈$0.25–2.80)', '$0.15–2.50 (leather $5.03–15)', '$5.97–24.99', 32, 45, 45, 'Walmart'), 'pet-supplies': ('small goods ¥0.52–15.5 (≈$0.07–2.18)', '$0.38–9.65 (smart feeders $24.40–61.92)', 'dog toys $2.94–13.99', 25, 22, 45, 'Walmart'), 'kitchen-gadgets': ('¥0.9–12.26 (≈$0.13–1.73); sets ¥21.8–73', '$0.12–6.99; sets $11.55–21.75', '$2.97–19.97; sets $10–39.98', 42, 40, 40, 'Walmart'), 'yoga-mats': ('TPE/NBR ¥5–29.5 (≈$0.70–4.15); PU/rubber ¥35–95', 'NBR/PVC/TPE $1.20–5.50; PU/rubber $5.20–16', '$9.34–43.40', 50, 28, 35, 'Walmart'), 'water-bottles': ('stainless ¥4.44–19.8 (≈$0.63–2.79)', '$1.39–4.69 (UV smart $13.58–25.50)', '$8.07–27.99', 27, 45, 45, 'Walmart'), 'backpacks': ('¥6.79–58 (≈$0.96–8.17)', '$1.45–11.90; hiking $7.75–29.80', '$4.97–49.97', 50, 50, 50, 'Walmart'), 'sunglasses': ('¥1.19–21 (≈$0.17–2.96); polarized ¥6.5–21', '$0.20–5.50', 'unbranded $4.97–25.99', 25, 50, 50, 'Walmart'), 'watches': ('electronic/quartz ¥0.67–22.92 (≈$0.09–3.23); smart ¥16.5–151.9', 'quartz $0.35–12.90; automatic $16.80–120', '$12.71–62', 47, 50, 45, 'Walmart'), 'ceramic-mugs': ('¥1.4–15 (≈$0.20–2.11)', '$0.70–4.70', 'single $4.94–14.99; 4-packs $12.99–19.99', 55, 29, 34, 'Walmart'), 'silicone-products': ('small items ¥0.5–5.52 (≈$0.07–0.78); utensil sets to ¥13.8+', 'small $0.15–2.00; utensil sets $4.55–6.80', 'single $3.97–8.88; sets $11.88–29.38', 53, 50, 30, 'Walmart'), 'hair-accessories': ('clips ¥0.3–4.5 (≈$0.04–0.63); multipacks ¥4.8–13.5', 'claw clips $0.25–3.07', 'packs $1.48–9.97', 40, 16, 40, 'Walmart'), 'nail-supplies': ('gel polish ¥1.7–11.5/bottle (≈$0.24–1.62); tools ¥0.1–5.4', '$0.50–1.80/bottle; colour sets $28–120', 'kits with lamp $14.39–35.99', 45, 45, 35, 'Walmart'), 'toys': ('small/building ¥0.2–12.49 (≈$0.03–1.76); electronic ¥12.5–59', 'building sets $1.00–15.84', '$9.97–49.99', 55, 60, 45, 'Walmart'), 'fishing-tackle': ('rods ¥5–65 (≈$0.70–9.15); accessories ¥0.4–4.49', 'reels $1.10–7.70; rod+reel sets $3.69–27.80', 'combos $16.97–79.99', 65, 70, 50, 'Walmart'), 'camping-gear': ('folding chairs ¥6.9–38 (≈$0.97–5.35); tents ¥38–248', 'chairs $2.80–22.90; tents $18–64.73', 'chairs $9.97–72; tents $24.97–149', 65, 55, 47, 'Walmart'), 'car-accessories': ('phone holders ¥0.92–10.63 (≈$0.13–1.50); organizers ¥2.16–17.01', 'holders $0.50–3.00; wireless-charging $4.15–11.29', '$9.65–24.96', 30, 70, 35, 'Walmart'), 'beauty-tools': ('sponges ¥0.15–1.9; brush sets ¥1.9–14.18 (≈$0.27–2.00)', 'sponges $0.04–0.18; brush sets $0.45–4.49', 'sponge packs $2.74–10.99; brush sets $7.29–18.92', 35, 45, 40, 'Walmart'), 'home-decor': ('vases ¥0.5–17.1 (≈$0.07–2.41)', 'glass vases $0.17–1.50; ceramic $1.65–9.88', '$2.97–22.86', 38, 55, 55, 'Walmart'), 'candles': ('¥1.29–8.80 (≈$0.18–1.24)', '$0.45–3.99', '$3.96–19.97', 26, 40, 30, 'Walmart'), 'tote-bags': ('¥0.58–14 (≈$0.08–1.97), typical ¥2.60–9.90', '$0.25–1.50', 'single $7.99–19.99', 50, 40, 25, 'Walmart'), 'phone-accessories': ('cables/chargers ¥0.80–4.61 (≈$0.11–0.65)', '$0.18–0.99/cable', '$4.88–14.88/cable', 20, 40, 25, 'Walmart'), 'baby-products': ('bottles ¥5.55–68; merged mainstream ¥8.50–68 (≈$1.20–9.58)', 'bottles $0.36–3.64', 'bottle multipacks $11.96–26.99 ($4.00–9.50 each)', 26, 40, 25, 'Walmart'), 'christmas-decorations': ('small decor ¥0.10–11.64 (≈$0.01–1.64)', 'ornaments $0.12–3.13; trees $4.68–34.99', 'ornament sets $3.94–24.96', 23, 25, 30, 'Walmart'), 'party-supplies': ('¥0.90–10 (≈$0.13–1.41)', 'sets $0.17–3.90; balloons $0.01–0.06', 'basics $0.44–1.86/pack; themed sets $8.99–19.99', 40, 40, 30, 'Walmart'), 'stationery': ('notebooks ¥0.85–9 (≈$0.12–1.27)', '$0.28–1.80/book', 'single journals $7.04–20.58', 20, 35, 30, 'Walmart'), 'gardening-tools': ('hand tools ¥0.16–11.96 (≈$0.02–1.68)', 'hand tools/sets $1.02–12.24', 'tool sets $35.71–99.95', 30, 35, 22, 'Home Depot'), 'kitchen-knives': ('single ¥4.70–23.43 (≈$0.66–3.30)', 'single $2.63–11.44; sets $9.20–45.30', 'sets $15.89–39.89', 24, 30, 20, 'Walmart'), 'cookware': ('¥9–63 (≈$1.27–8.87)', 'single pans $2.50–14.50; sets $13–65', 'single pans $14.97–34.95; sets $24.49–149.99', 35, 40, 30, 'Walmart'), 'bedding-sets': ('true 4-pc sets ¥65–198 (≈$9.2–27.9); budget 3-pc ¥7.06–27.74', '$9.98–39', 'queen comforter sets $29.68–65.99; sheet sets $9.99–31.99', 37, 26, 38, 'Walmart'), 'towels': ('single ¥0.75–7.5 (≈$0.11–1.06)', '$0.45–3.90 each', 'single $3.75–12.96; sets $16.99–39.89', 56, 45, 40, 'Walmart'), 'rugs': ('small mats ¥1–23.5 (≈$0.14–3.31); living-room ¥49.5–218', '$1–18 (small/per-m²); 2x3m $11.99–17', '5x7 washable $30.77–58.98 (Walmart), $55.99–150 (Target)', 47, 60, 40, 'Walmart/Target'), 'table-lamps': ('¥6.5–59.9 (≈$0.92–8.44)', '$2.20–16', 'single $12.58–49.99', 39, 50, 45, 'Walmart'), 'luggage-suitcases': ('¥58–299 (≈$8.2–42.1); budget 20in ¥38–99.8', '$10.80–42; 3-pc sets $27–62', 'carry-on $30–87; 3-pc sets $69.99–99.99', 64, 60, 40, 'Walmart'), 'wallets': ('PU ¥2.4–15.8 (≈$0.34–2.23); leather ¥11–75.12', 'PU $1.04–3.70; leather $4–15', '$10.49–37.99', 55, 55, 40, 'Walmart'), 'hats-caps': ('¥3.8–20 (≈$0.54–2.82); promo caps ¥1.6–3.9', '$0.85–3.95', 'single $7.37–19.99', 50, 60, 35, 'Walmart'), 'socks': ('¥0.8–2.99/pair (≈$0.11–0.42)', '$0.49–1.70/pair', '6-packs $8.99–19.99; 12-packs $9.84–11.98', 60, 22, 60, 'Walmart'), 'activewear-leggings': ('¥10.56–39.9 (≈$1.49–5.62)', '$3.42–11.80; sets $7.98–14.35', 'single $10.39–19.99; 3-packs $14.99–21.96', 35, 60, 45, 'Walmart'), 'sneakers-shoes': ('¥13.5–49 (≈$1.90–6.90); stock/clearance ¥5.5–18', 'unbranded new $3.30–13.34', 'unbranded/Avia $12.15–40.39', 70, 50, 50, 'Walmart'), 'stainless-steel-jewelry': ('¥0.69–5.20 (≈$0.10–0.73)', '$0.66–5.08', '$10.70–22.89', 23, 7, 16, 'Walmart'), 'stickers': ('¥0.18–4.36 (≈$0.03–0.61)', 'custom die-cut $0.01–0.30 each', 'packs $6.99–16.99 (50–1416 pcs)', 25, 11, 8, 'Walmart'), 'packaging-boxes': ('mailer boxes ¥0.25–1.96 (≈$0.04–0.28)', '$0.10–0.89', '25–50 packs $19.99–34.99 (≈$0.42–0.80 each)', 20, 35, 20, 'Walmart'), 'office-supplies': ('¥0.65–5.53 (≈$0.09–0.78)', 'folders $0.10–1.85; accordion $2.38–4.15', 'basics $1.16–6.63; zip binders $17.99–37.99', 21, 40, 20, 'Walmart'), 'art-supplies': ('acrylic sets ¥5–15.60 (≈$0.70–2.20)', '$4.76–13.76', '$12.99–32.89', 29, 11, 18, 'Walmart'), 'bicycle-accessories': ('¥0.15–97, median ¥10 (≈$0.02–13.66, median $1.41)', 'spoke lights $0.10–3.25; headlights $2.18–12.87', '$8.99–20.99', 59, 40, 37, 'Walmart'), 'coffee-accessories': ('¥0.1–137.5, median ¥12 (≈$0.01–19.37, median $1.69)', 'manual kettles $1.99–10.36; electric gooseneck $24–34.35', '$13.99–46.29', 56, 13, 7, 'Walmart'), 'board-games': ('¥0.1–499, median ¥7.46 (≈$0.01–70.28, median $1.05)', '$0.98–7.00; custom $1.69–4.59', '$8.98–21.99', 60, 30, 35, 'Walmart'), 'plush-toys': ('¥4.50–15 (≈$0.63–2.11)', '$0.35–4.19', '$11.76–29.99', 50, 45, 40, 'Walmart'), 'computer-accessories': ('keyboard/mouse sets ¥5.85–52 (≈$0.82–7.32); mechanical ¥118–299', '$3.75–23.10', 'sets $17.92–26.99', 33, 5, 12, 'Walmart'), 'gaming-accessories': ('¥0.08–410, median ¥11 (≈$0.01–57.75, median $1.55)', '$1.6–15', '$20–90', 57, 33, 40, 'Walmart'), 'smart-home-devices': ('¥1–1,599, median ¥58 (≈$0.14–225.21, median $8.17)', '$1.89–6.92', '$14.99–29.95 (2/4-packs)', 54, 14, 25, 'Walmart'), 'solar-lights': ('¥6.6–16.8 (≈$0.93–2.37)', 'garden lights $0.34–5.80', '$10.25–36.99', 11, 36, 35, 'Walmart'), 'power-banks': ('¥22–62.9 (≈$3.1–8.9)', '$2–9.72', '$10–37.99', 27, 11, 30, 'Walmart'), 'wireless-earbuds': ('¥6.2–49 (≈$0.87–6.90)', '$1.18–8.89', '$12.59–22.99', 50, 19, 30, 'Walmart'), 'bluetooth-speakers': ('¥3.41–27 (≈$0.48–3.80)', '$0.89–12.98', '$9.89–35.99', 22, 48, 35, 'Walmart'), 'massage-tools': ('¥1–136, median ¥35 (≈$0.14–19.15, median $4.93)', '$2.30–17.99', '$10.99–59', 59, 28, 35, 'Walmart'), 'fitness-equipment': ('resistance bands ¥0.64–14.62 each (≈$0.09–2.06); sets ¥12–26.8', 'loop bands/sets $0.22–4.90; tube sets $2.20–8.50', '$7.50–24.99', 8, 31, 20, 'Walmart'), 'makeup-brushes': ('sets ¥0.69–14.75 (≈$0.10–2.08)', 'sets $0.40–7.88', '$5.99–19.99', 21, 35, 18, 'Walmart'), 'pet-toys': ('¥0.2–10.8 (≈$0.03–1.52); dog plush ¥5.5–10.8', '$0.20–3.69', 'single $2.92–11.96', 40, 45, 40, 'Walmart')}
def _apply_sampled(c):
    b=_SAMPLED.get(c[0])
    if not b: return c
    src=(f'Price bands sampled Dec 2026 from public listings: 1688 n\u2248{b[3]} (RMB list prices converted at \u00a57.1=$1), '
         f'Alibaba n\u2248{b[4]}, {b[6]} US retail n\u2248{b[5]}. List prices, not transaction prices; '
         'Alibaba index snapshots can lag live quotes, and pack sizes differ by channel — compare like-for-like specifications.')
    return (c[0],c[1],b[0],b[1],b[2])+tuple(c[5:11])+(src,)
CATEGORIES=[_apply_sampled(c) for c in CATEGORIES]


# Related checklists per category (2026-12-15 IA fix): lifts six low-inbound
# checklist/guide pages via genuinely related category pages.
_CHECKLISTS = {
 'uflpa-cotton-document-checklist': ('UFLPA & Cotton: The Document File to Build Before You Order',
   'If this product contains cotton, build the bale-to-garment evidence file before the purchase order.'),
 'china-export-controls-tracker': ('China Export Controls Tracker: Rare Earths, Gallium, Germanium, Antimony',
   'Export-licence controls on critical minerals can move component prices and lead times — track the current list.'),
 'fcc-certification-path-checklist': ('FCC Certification or SDoC? A Path Checklist for Importers',
   'Anything with a radio needs the right FCC path — whose name is on the grant decides your label.'),
 'food-contact-materials-document-checklist': ('Food-Contact Products: The Four Documents to Ask For',
   'There is no "FDA certificate" for a finished product — ask for these four documents by name.'),
 'how-much-does-it-cost-to-import-from-china': ('How Much Does It Cost to Import from China?',
   'The full cost stack beyond the factory price — freight, duty, inspection and the fees in between.'),
 'toy-import-compliance-checklist': ('Importing Toys from China: The Compliance Checklist Behind the CPC',
   'A supplier test report is not your Children\'s Product Certificate — the eFiled data must be right at entry.'),
}
_CAT_CHECKLISTS = {
 # cotton / textiles -> UFLPA
 'tote-bags': ['uflpa-cotton-document-checklist'],
 'towels': ['uflpa-cotton-document-checklist'],
 'bedding-sets': ['uflpa-cotton-document-checklist'],
 'socks': ['uflpa-cotton-document-checklist'],
 'hats-caps': ['uflpa-cotton-document-checklist'],
 'activewear-leggings': ['uflpa-cotton-document-checklist'],
 # electronics / components -> export controls + FCC where radio-bearing
 'computer-accessories': ['china-export-controls-tracker'],
 'gaming-accessories': ['china-export-controls-tracker'],
 'power-banks': ['china-export-controls-tracker'],
 'smart-home-devices': ['china-export-controls-tracker', 'fcc-certification-path-checklist'],
 'wireless-earbuds': ['china-export-controls-tracker', 'fcc-certification-path-checklist'],
 'bluetooth-speakers': ['china-export-controls-tracker', 'fcc-certification-path-checklist'],
 'led-strip-lights': ['fcc-certification-path-checklist'],
 'solar-lights': ['fcc-certification-path-checklist'],
 'phone-accessories': ['fcc-certification-path-checklist'],
 # food contact
 'kitchen-gadgets': ['food-contact-materials-document-checklist'],
 'water-bottles': ['food-contact-materials-document-checklist'],
 'ceramic-mugs': ['food-contact-materials-document-checklist'],
 'cookware': ['food-contact-materials-document-checklist'],
 'coffee-accessories': ['food-contact-materials-document-checklist'],
 'silicone-products': ['food-contact-materials-document-checklist'],
 # toys / children
 'toys': ['toy-import-compliance-checklist'],
 'plush-toys': ['toy-import-compliance-checklist'],
 'board-games': ['toy-import-compliance-checklist'],
 'baby-products': ['toy-import-compliance-checklist'],
 'party-supplies': ['toy-import-compliance-checklist'],
 # total-cost overview from high-volume starter categories
 'car-air-fresheners': ['how-much-does-it-cost-to-import-from-china'],
 'pet-supplies': ['how-much-does-it-cost-to-import-from-china'],
 'yoga-mats': ['how-much-does-it-cost-to-import-from-china'],
 'camping-gear': ['how-much-does-it-cost-to-import-from-china'],
 'watches': ['how-much-does-it-cost-to-import-from-china'],
 'luggage-suitcases': ['how-much-does-it-cost-to-import-from-china'],
}
def _checklist_html(slug):
    items = _CAT_CHECKLISTS.get(slug)
    if not items:
        return ''
    lis = ''.join(
        f'<li><a href="{BASE}/{k}/">{_CHECKLISTS[k][0]}</a> — {_CHECKLISTS[k][1]}</li>'
        for k in items)
    return f'<h2>Related checklists</h2><ul>{lis}</ul>\n'

def _cat_page(c, idx):
    slug, name, b1688, bali, bretail, moq, hs, compliance, redflag, fob, qty = c[:11]
    source = c[11] if len(c)>11 else 'Price bands are indicative December 2026 estimates for orientation, not quotes; sampled real-listing data for this category is queued for the next data pass.'
    title = f'Importing {name} from China: Supplier Prices, MOQ & Landed Cost'
    desc = (f'What {name.lower()} really cost from China: sampled 1688 vs Alibaba price bands ({b1688} vs {bali}), '
            f'typical MOQ {moq}, HS code and compliance notes, red flags, and a landed-cost worked example.')
    others = [x for x in CATEGORIES if x[0] != slug]
    related = others[idx % len(others):idx % len(others)+4]
    if len(related) < 4:
        related += others[:4-len(related)]
    rel_html = ''.join(f'<li><a href="{BASE}/importing-{r[0]}-from-china/">Importing {r[1]} from China</a></li>' for r in related)
    calc_url = f'{BASE}/landed-cost-calculator/?fob={fob}&qty={qty}'
    faqs = [
        (f'How much do {name.lower()} cost from a Chinese supplier?',
         f'Sampled bands as of December 2026: {b1688} on 1688 (domestic wholesale, usually before export packaging and agent fees) and {bali} on Alibaba for export-ready orders. US retail for comparable items runs {bretail}. These are sampled list-price ranges, not quotes — your specification, packaging and order size move the real number, so get dated quotes and verify the supplier behind them.'),
        (f'What is the minimum order quantity for {name.lower()}?',
         f'Typical factory MOQ is {moq}. Smaller trial orders are often possible at a higher unit price or through a trading company; the MOQ in the listing is a starting position, not a law.'),
        (f'What duty applies to {name.lower()} imported from China?',
         f'Classification hint: {hs}. The duty rate depends on the exact HS code and the current Section 301 list status, which changes — confirm the rate with your customs broker or the HTS before you price the product, then run it through the landed cost calculator.'),
        ('How do I check the supplier is real before paying?',
         'Match the business licence name to the bank beneficiary name, check the company on China\'s public enterprise register, and treat any request to pay a personal account as a stop sign. Our supplier verification does the registry cross-check and factory-or-trader determination for you within 48 hours.'),
    ]
    import json as _json
    faq_ld = {'@context': 'https://schema.org', '@type': 'FAQPage',
              'mainEntity': [{'@type': 'Question', 'name': q,
                              'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faqs]}
    faq_html = ''.join(f'<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>' for q, a in faqs)
    body = f'''
<figure class="cat-hero"><img src="{BASE}/assets/categories/{slug}.webp" alt="{html.escape(name)} imported from China — wholesale product photo" width="1200" height="800" fetchpriority="high"></figure>
<p class="lede summary-box">Sampled December 2026 price bands for {name.lower()}: <strong>{b1688}</strong> on 1688, <strong>{bali}</strong> on Alibaba, against <strong>{bretail}</strong> US retail. Typical MOQ {moq}. The gap between the 1688 band and your landed cost is where this category is won or lost — freight, duty, packaging and breakage, not the factory price. {source} Every number still needs a dated, specification-level quote behind it before money moves.</p>
<h2>Price bands: 1688 vs Alibaba vs US retail</h2>
<table>
<thead><tr><th>Channel</th><th>Sampled band</th><th>What it usually includes</th></tr></thead>
<tbody>
<tr><td>1688 (domestic wholesale)</td><td>{b1688}</td><td>Domestic packaging, RMB pricing, delivery inside China; export carton, agent and inspection extra</td></tr>
<tr><td>Alibaba (export)</td><td>{bali}</td><td>Export packaging, English communication, FOB or EXW terms; Trade Assurance on-platform</td></tr>
<tr><td>US retail</td><td>{bretail}</td><td>Comparable items at US retail — your margin pool before ads, platform fees and returns</td></tr>
</tbody>
</table>
<p>Why 1688 looks cheaper: it is the domestic price list. The same factory often sells to both channels; the Alibaba band adds export packaging, smaller-MOQ flexibility and the trader/factory margin for dealing with foreign buyers. Buying on 1688 from outside China is possible — see <a href="{BASE}/how-to-buy-from-1688-outside-china/">the three routes and their real fees</a> — but the saving only survives if freight and inspection are handled properly.</p>
<h2>MOQ, freight and duty</h2>
<ul>
<li><strong>MOQ:</strong> {moq} is typical. Below that, expect a unit-price premium or a trading company in the middle.</li>
<li><strong>Classification:</strong> {hs}. Confirm the exact code and current Section 301 status before pricing — duty is charged on customs value and moves with policy; our <a href="{BASE}/tariff-exposure-worksheet/">tariff-exposure worksheet</a> prices the scenarios.</li>
<li><strong>Freight:</strong> get the packed carton dimensions and weight before you fall in love with the FOB price; volumetric weight decides air and express quotes, and sea freight rewards consolidated volume.</li>
</ul>
<p>Worked example pre-loaded: <a href="{calc_url}">run {name.lower()} at ${fob:.2f} FOB x {qty:,} units through the landed cost calculator</a> and replace freight, duty and fees with your forwarder's figures.</p>
<h2>Compliance notes for {name.lower()}</h2>
<p>{compliance}</p>
<h2>Red flags specific to this category</h2>
<ul>
<li>{redflag}</li>
<li>Beneficiary name on the invoice does not match the business licence name, or payment is requested to a personal account — stop, whatever the price. See <a href="{BASE}/pay-chinese-supplier-safely/">how to pay a Chinese supplier safely</a>.</li>
<li>Badges treated as proof: Gold Supplier is a paid membership. Read <a href="{BASE}/alibaba-supplier-badges-explained/">what Alibaba badges actually checked</a> and the <a href="{BASE}/1688-supplier-red-flags/">1688 red-flag list</a>.</li>
<li>No pre-shipment inspection planned. Balance payment before anyone has seen the goods removes your only leverage — <a href="{BASE}/aql-pre-shipment-inspection/">what a passed AQL inspection means</a>.</li>
</ul>
<h2>Next steps: quote, inspection, verification</h2>
<p>Three moves before a deposit: (1) get a dated, specification-level quote and run the <a href="{calc_url}">landed cost</a>; (2) line up a pre-shipment inspection so the balance releases against checked goods; (3) verify the supplier's registry identity and factory-or-trader status. For freight and inspection quotes, or to have the supplier checked first, write to <a href="mailto:tavinosourcing@proton.me?subject={html.escape(name)}%20import%20—%20quote%20%2F%20inspection%20%2F%20verification">tavinosourcing@proton.me</a> with the product link and quantity — or start free: run the <a href="{BASE}/verify/">2 free supplier checks</a> first, order the <a href="{STRIPE_VERIFY_79}">$79 deep check</a> if you need the named shortlist and full report, or hand the whole chain to <a href="{BASE}/sourcing-service/">full-service sourcing</a>.</p>
<p><a class="btn btn-amber" href="{BASE}/verify/">Check your {html.escape(name.lower())} supplier — 2 free checks</a></p>
<p><a href="{STRIPE_VERIFY_79}">Deep check with report — $79</a> · <a href="{BASE}/sourcing-service/">Full-service sourcing</a> · <a href="mailto:tavinosourcing@proton.me">Questions first? Email us</a></p>
<h2>Frequently asked questions</h2>
{faq_html}
<!-- ad-slot: in-article (AdSense/Journey placeholder, activate after approval) -->
{_checklist_html(slug)}<h2>Related import-cost guides</h2>
<ul>{rel_html}</ul>
<p>All categories: <a href="{BASE}/import-cost-guides/">import-cost guides index</a> · <a href="{BASE}/tools/">free tools</a> · <a href="{BASE}/guides/">guides &amp; checklists</a></p>
<script type="application/ld+json">{_json.dumps(faq_ld)}</script>
'''
    page = f"""{head(title + ' | Tavino', desc[:300], f'/importing-{slug}-from-china/', f'assets/categories/{slug}.webp', {'headline': title, 'date': '2026-12-14'})}
<body>
{HEADER}
<main>
<article>
<p class="meta">Tavino import-cost guide · updated 2026-12-14 · price bands: see source note in the summary</p>
<h1>{html.escape(title)}</h1>
{with_toc_and_cta(body)}
</article>
<!-- ad-slot: below-article (placeholder) -->
{SUBSCRIBE}
</main>
{FOOTER}"""
    d = os.path.join(ROOT, f'importing-{slug}-from-china')
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'index.html'), 'w') as f:
        f.write(page)
    return f'/importing-{slug}-from-china/'

category_urls = [_cat_page(c, i) for i, c in enumerate(CATEGORIES)]

# ---------- Commercial equipment category pages (2026-12-18) ----------
# Demand-side research: ~/workspace/proactivity/2026-12-18-equipment-demand/
# China-side 1688 sampling pending; Alibaba list prices used and labelled as such.
EQUIPMENT = [
 dict(slug='laser-rust-removal-machines', name='Laser Rust Removal Machines',
  title='Importing Laser Rust Removal Machines from China: Prices, FDA Rules & Landed Cost',
  desc='Laser cleaning machine prices from China vs US retail, the FDA CDRH Class IV rules importers miss, spec fraud red flags, and honest payback math before you wire a deposit.',
  lede='Alibaba list prices for laser cleaning machines run <strong>$800&ndash;6,380</strong>, while US-warehouse retail for comparable units runs about <strong>$9,069 (1000W)</strong> to <strong>$14,545 (3000W)</strong>. That gap is real &mdash; and so is the reason it exists: power ratings are inflated, pulsed and continuous machines are mixed in the same listings, and a Class IV laser carries FDA obligations most first-time importers never hear about until customs asks.',
  rows=[('Alibaba (export list prices)','$800&ndash;6,380','Extremely wide band: 100W&ndash;3000W, pulsed vs continuous, handheld vs cabinet mixed together. List prices, not quotes.'),
        ('1688 (domestic wholesale)','&yen;15,000&ndash;57,000 credible whole machines','Sampled 180 listings on 1688, 2026-12-18. Credible whole-machine list prices (&ge;&yen;10,000, n=40) median &yen;34,190: pulsed 100&ndash;300W median &yen;35,496; continuous 1500&ndash;6000W median &yen;23,996. Roughly three quarters of search results are bait prices &mdash; deposits, accessories, or cheapest-SKU figures like &yen;12&ndash;40 &mdash; so every listing needs SKU-by-SKU verification before its price means anything. That verification is exactly what our check does.'),
        ('US retail (US warehouse)','1000W &asymp;$9,069; 3000W &asymp;$14,545','Landed, supported, and priced with US-side compliance and warranty baked in.')],
  source='Re-sampled 2026-12-24: 180 listings, 69 shops (all with detail); 59.4% of title-matched listings (95/160) under the ¥10,000 floor, credible median ¥26,000 (n=65). Earlier anchors checked 2026-12-18 from Alibaba category listings, US retail listings, and a 180-listing 1688 sample (2026-12-18). Alibaba and 1688 figures are list prices across mixed specifications &mdash; compare like-for-like wattage and laser type only.',
  payback='''<p>Short-video math usually divides the Alibaba price by a day rate and calls it payback. The honest stack is: machine + sea/air freight for a heavy, fragile optical system + duty + FDA compliance work + safety eyewear, fume extraction and training + the jobs you cannot take while the machine is down waiting on a part from Shenzhen. Run your own numbers as break-even jobs: <em>landed total &divide; net margin per job</em>. Purely as arithmetic, a $9,000 landed machine needs 30 jobs at $300 net margin or 90 jobs at $100 &mdash; your local demand for rust removal, paint stripping and weld cleaning decides which side of that line you land on, not the listing price. Beware the $150&ndash;300 &ldquo;cordless laser guns&rdquo; in social ads: real industrial machines start around $5,100, and the cheap guns are the scam that creates demand for verification in the first place.</p>''',
  pitfalls='''<ul>
<li><strong>Spec fraud is the core trap.</strong> A &ldquo;3000W&rdquo; listing may be peak power, a smaller source overdriven, or a continuous-wave unit sold where a pulsed unit was promised. The laser source brand and model, measured output, and cooling type belong in the contract &mdash; not in a chat screenshot.</li>
<li><strong>Class IV means FDA CDRH.</strong> Importing a Class IV laser into the US requires a product report and accession number, a US agent, and 21 CFR 1040.10 labelling and interlocks. As importer you are treated as the manufacturer for compliance &mdash; &ldquo;the factory said CE is enough&rdquo; does not clear customs.</li>
<li><strong>Eye and fire liability.</strong> Reflected beams injure eyes at distance; rust and paint removal produces fumes and sparks. Budget certified eyewear for the exact wavelength, extraction, and insurance before the first paid job.</li>
<li><strong>Service distance.</strong> Fibre, scan head and chiller failures idle the machine. Ask who stocks parts in your country and what a replacement source costs before you buy, not after.</li>
</ul>''',
  faq=[('How much does a laser rust removal machine cost from China?',
        'Alibaba list prices sampled December 2026 run $800–6,380 across mixed specifications; realistic industrial units start around $5,100. US-warehouse retail is about $9,069 for 1000W and $14,545 for 3000W. A dated quote against a named laser source and measured output is the only comparable number.'),
       ('Do I need FDA approval to import a laser cleaning machine?',
        'Class IV lasers need an FDA CDRH product report with an accession number, a US agent, and 21 CFR 1040.10 labelling and safety interlocks. The importer carries manufacturer-level responsibility, so confirm the exact model\u2019s paperwork before paying a deposit.'),
       ('Pulsed or continuous laser for rust removal?',
        'Pulsed machines clean delicate surfaces with less heat input; continuous machines are faster on heavy rust and thick coatings but can warp or discolour thin metal. Listings mix the two freely — specify which one you are buying, in writing.')]),
 dict(slug='cotton-candy-vending-machines', name='Cotton Candy Vending Machines',
  title='Importing Cotton Candy Vending Machines from China: Prices, Locations & Payback',
  desc='Fully automatic cotton candy machine prices, why Guangzhou factories already sell direct in the US, location economics, and the honest payback math behind the vendor claims.',
  lede='A fully automatic cotton candy vending machine from a Guangzhou factory sells direct in the US for <strong>$4,800&ndash;5,299</strong> &mdash; the factories already export to 130+ countries and stock US warehouses. So the question is no longer &ldquo;can I buy it cheaper in China?&rdquo; but &ldquo;which machine, in which location, with what consumables supply?&rdquo; That is a selection and location decision, and it is where the money is made or lost.',
  rows=[('Factory-direct US price (Guangzhou makers)','$4,800&ndash;5,299','Exported to 130+ countries, US warehousing offered. The factory has already captured most of the import margin.'),
        ('1688 (domestic wholesale)','Manual stall machines &yen;215&ndash;988; vending listings mostly bait','Sampled 180 listings on 1688, 2026-12-18. Of 21 fully automatic vending listings, 18 are priced at or below &yen;1,000 &mdash; deposit or cheapest-SKU bait figures, not machine prices; the only credible whole-machine list price in the sample is &yen;24,120 (one listing, an anchor not a band). Manual stall machines are the honest end of the search page: core band &yen;215&ndash;988, median &yen;384 (n=52), cart models at the top. Home and toy machines (median &asymp;&yen;72) dominate the results and drag every average down. No 1688 price in this category means anything until the exact SKU is verified &mdash; that verification is exactly what our check does.'),
        ('Vendor payback claims','&asymp;$0.31 cost vs $5&ndash;10 selling price','Manufacturer marketing figures &mdash; directionally useful, not a promise. Location decides the real number.')],
  source='Re-sampled 2026-12-24: 180 listings, 107 shops (all with detail); 95.1% of title-matched listings (154/162) under the ¥5,000 floor, credible median ¥25,500 (n=8, thin — treat as anchor, not band). Earlier anchors checked 2026-12-18 from Guangzhou factory-direct US listings, vendor economics pages, and a 180-listing 1688 sample (2026-12-18). Payback figures are vendor-stated and downgraded accordingly; 1688 figures are list prices across mixed machine types &mdash; compare like-for-like only.',
  payback='''<p>The vendor version: sugar and stick cost about $0.31, a cotton candy sells for $5&ndash;10, so the machine &ldquo;pays back in weeks.&rdquo; The honest version adds the three lines vendors leave out: <strong>location rent or revenue share (typically 10&ndash;30%)</strong>, your time restocking and cleaning a sugar machine in a public place, and downtime when a heating head or payment module fails. At a strong location &mdash; mall, cinema, tourist flow &mdash; the unit economics can genuinely work. At a weak location the same machine is a $5,000 ornament. Price the location before you price the machine: footfall, opening hours, who else sells snacks within sight, and what the venue charges for the corner.</p>''',
  pitfalls='''<ul>
<li><strong>Food safety is local.</strong> CE/UKCA/RoHS from the factory does not replace your city or state food-vending rules, health permits, and cleaning requirements for a machine that heats sugar in public.</li>
<li><strong>Consumables lock-in.</strong> Sugar, sticks and flavourings may be proprietary cartridges. Price a year of consumables and confirm a second source before the machine ships.</li>
<li><strong>Payment and connectivity.</strong> Card readers, QR payment and remote monitoring are region-specific. A machine configured for Chinese payment rails is a paperweight at a US mall.</li>
<li><strong>Direct-sell competition.</strong> When the factory itself sells in your country with a warehouse and warranty, importing the same unit only wins if your landed cost, service plan or location deal is genuinely better &mdash; run that comparison in the open.</li>
</ul>''',
  faq=[('How much does a cotton candy vending machine cost?',
        'Guangzhou factories sell fully automatic units direct in the US for $4,800–5,299 as of December 2026, with exports to 130+ countries. Cheaper listings usually mean smaller capacity, manual steps, or no payment system — compare the full specification.'),
       ('How fast does a cotton candy machine pay back?',
        'Vendors cite roughly $0.31 consumable cost against a $5–10 selling price, but location rent or revenue share of 10–30%, restocking time and downtime decide the real payback. A strong location can work; a weak one cannot be saved by a cheaper machine.'),
       ('Should I import one or buy factory-direct locally?',
        'If the factory already warehouses and supports the machine in your country, importing only wins on a verified landed-cost or service advantage. We check both routes against the same specification before you commit.')]),
 dict(slug='360-photo-booths', name='360 Photo Booths',
  title='Importing 360 Photo Booths from China: Prices, Rental Math & What to Check',
  desc='360 photo booth prices from China vs US sellers, rental income benchmarks, software subscription costs, and the checks that matter before importing a platform and arm.',
  lede='A complete 360 photo booth setup sells in the US for <strong>$1,949&ndash;3,349</strong>, with platform units listed at <strong>$1,099&ndash;2,199</strong> on import channels. Rental benchmarks are equally public: operators charge <strong>$400&ndash;1,500 per event</strong>, and booking-platform data puts the average photo booth booking around <strong>$681</strong>. The hardware is the easy part &mdash; software, insurance and your local event calendar decide whether it earns.',
  rows=[('Import-channel platform units','$1,099&ndash;2,199','Platform and rotating arm; camera, lighting, props and software often extra. Confirm what is in the crate.'),
        ('1688 (domestic wholesale)','&yen;2,000&ndash;5,000 core band','Sampled 128 listings on 2026-12-18: of 86 rotating-platform units, 34 listed under &yen;1,000 are deposit or entry-SKU bait prices; credible complete units (52 listings at &yen;1,000+) median &yen;2,645. Mirror booths, overhead rigs and inflatable enclosures are different products mixed into the same search page &mdash; without checking the specification, the price means nothing.'),
        ('US complete setups','$1,949&ndash;3,349','Bundled with local support, financing and software onboarding &mdash; the competition is service, not hardware.')],
  source='Re-sampled 2026-12-28: 180 listings, 39 shops (32 with detail); 38.2% of title-matched listings (68/178) under the ¥1,000 floor, credible median ¥2,645 (n=110). Earlier price and rental anchors checked 2026-12-18 from US operator and booking-platform sources (average booking &asymp;$681 across roughly 118,000 bookings) and import-channel listings. Rental figures are market benchmarks, not guaranteed income.',
  payback='''<p>At an average booking near $681, a $2,500 landed setup grosses its cost back in about four events &mdash; before the lines the ads omit: <strong>software subscriptions of roughly $499&ndash;1,799 per year</strong> for capture, effects and sharing, liability insurance venues increasingly require, transport and an attendant for every event, and the seasonality of weddings and corporate parties in your city. The honest question is not &ldquo;how many events to pay back?&rdquo; but &ldquo;how many events can I actually book per month, at what price, against how many local competitors?&rdquo; Count competitors within driving distance before you count profit.</p>''',
  pitfalls='''<ul>
<li><strong>Software is the product.</strong> Guests judge the video, not the platform. Confirm which app the unit runs, subscription cost after year one, offline behaviour at venues with bad signal, and whether your branding can replace the vendor watermark.</li>
<li><strong>Stability and safety.</strong> A rotating arm over guests on a wobbling platform is a liability claim waiting for a wedding. Load rating, motor quality and emergency stop belong in the specification.</li>
<li><strong>What is in the crate.</strong> Platform-only prices exclude camera or phone mount, ring light, props, backdrop and flight cases. Compare complete, event-ready setups.</li>
<li><strong>Thin service fees cut both ways.</strong> At $1,000&ndash;3,000 per unit this is a low-ticket import; freight and a single repair can erase the saving versus a local seller. Sometimes buying locally is the right answer, and we will say so.</li>
</ul>''',
  faq=[('How much does a 360 photo booth cost from China?',
        'Import-channel platform units list at $1,099–2,199 as of December 2026; complete US setups run $1,949–3,349. Confirm whether camera, lighting, props, cases and software are included before comparing prices.'),
       ('How much can a 360 photo booth earn per event?',
        'US operators charge $400–1,500 per event, and booking-platform data puts the average photo booth booking around $681. Software subscriptions ($499–1,799/year), insurance, transport and attendant time come out of that gross.'),
       ('Is importing a 360 photo booth worth it?',
        'It can be, if the landed saving survives freight and you have the software and service side covered. At this ticket size a local seller with warranty and financing is often competitive — compare complete setups, not platform prices.')]),

 dict(slug='coffee-trailers', name='Coffee Trailers',
  title='Importing Coffee Trailers from China: Real Prices, Bait Listings & Anti-Dumping Checks',
  desc='How much a coffee trailer from China really costs: 97% of filtered 1688 listings are bait prices, one credible anchor at ¥50,000, plus trailer registration and anti-dumping scope checks.',
  lede='Short answer: <strong>97% of the coffee-trailer listings we filtered on 1688 were bait prices</strong> &mdash; 33 of 34 title-matched listings sat under &yen;10,000, and exactly one credible whole-trailer list price appeared, <strong>&yen;50,000</strong> (one listing: an anchor, not a band). A roadworthy, fitted coffee trailer is a vehicle plus a commercial kitchen; any four-figure yuan price is a deposit, a bare cart, or a different product entirely.',
  rows=[('1688 (domestic wholesale)','&yen;50,000 single credible anchor; 97% bait','Sampled 140 listings on 2026-12-21; 34 matched coffee/food-trailer titles, 33 priced under &yen;10,000 (97%). Most of the raw search page is hand carts, camping wagons and folding trolleys. One credible whole-trailer list price: &yen;50,000. Treat it as an anchor to verify against, not a market band.'),
        ('What the cheap listings are','&yen;55&ndash;228 typical','The bulk of the page: folding hand carts and camping wagons (raw-sample median &yen;98). Useful for a market stall, useless as a trailer price reference.'),
        ('Specification spread','Bare shell vs fitted kitchen','Trailer size, axle and brake spec, generator or battery system, espresso machine, refrigeration, water tanks and interior fit-out move the real price by multiples. No two quotes compare until the fit-out list is identical.')],
  source='1688 sample 2026-12-21 (140 listings read, 34 title-matched), part of our <a href="https://tavinosourcing.com/1688-bait-price-audit/">1,263-listing bait-price audit</a>. List prices in RMB; the credible figure is a single listing, stated as such.',
  payback='''<p>A coffee trailer earns on location and throughput, not on purchase price. Before pricing the trailer, price the pitch: market and festival fees, the permit your city requires for mobile food vending, power (generator fuel or battery capacity for a full service day), water and waste handling, and insurance for towing and trading. A cheap shell that needs a local fit-out, re-wiring to your voltage and plug standard, and a registration fight can cost more landed-and-legal than a correctly specified unit. Get the fit-out list, axle/brake specification and electrical spec in writing, then run landed cost with the <a href="https://tavinosourcing.com/landed-cost-calculator/">landed-cost calculator</a>.</p>''',
  pitfalls='''<ul>
<li><strong>Anti-dumping and countervailing duties: check scope before deposit.</strong> Trailers, chassis and steel components from China sit in a part of the tariff schedule where anti-dumping and countervailing duty orders have repeatedly been imposed, extended and litigated by product scope. Whether your unit &mdash; complete trailer, bare chassis, or kit &mdash; falls inside an existing order depends on its HTS classification and the order&rsquo;s written scope, not on what the seller calls it. Have your customs broker confirm classification and AD/CVD exposure in writing before money moves; a scope surprise can add duties larger than the trailer&rsquo;s price.</li>
<li><strong>Road legality is local.</strong> Trailer registration, VIN, lighting, brakes, coupling type and weight limits differ by country and state. A trailer built for Chinese roads may need modification before it can be towed legally at home.</li>
<li><strong>Food-business permits.</strong> Health department approval, water/waste capacity, refrigeration temperatures and electrical safety certification are judged where you trade, not where the trailer was built.</li>
<li><strong>Electrical spec.</strong> Espresso machines, grinders, fridges and lighting must match your voltage, frequency and plug standard, on generator and on shore power.</li>
</ul>''',
  faq=[('How much does a coffee trailer cost from China?',
        'In our 2026-12-21 1688 sample, 33 of 34 title-matched coffee/food-trailer listings were bait prices under ¥10,000 (97%). One credible whole-trailer list price appeared: ¥50,000. That is a single anchor, not a band — the real price depends on size and fit-out, and needs a dated quote against a written specification.'),
       ('Why are coffee trailers on 1688 listed at a few hundred yuan?',
        'Those listings are folding hand carts, camping wagons and stall trolleys mixed into the same search page, plus deposit-style bait prices on real trailers. The raw search-page median was ¥98 — a cart price, not a trailer price.'),
       ('Do anti-dumping duties apply to Chinese trailers?',
        'They can, depending on HTS classification and the written scope of existing anti-dumping/countervailing orders covering trailers, chassis and steel components. Confirm classification and duty exposure with a customs broker before paying a deposit; scope, not the seller’s product name, decides.')]),
 dict(slug='soft-serve-ice-cream-machines', name='Soft Serve Ice Cream Machines',
  title='Importing Soft Serve Ice Cream Machines from China: Real Prices & Bait Listings',
  desc='Commercial soft serve machine prices from China: 39% of filtered 1688 listings are bait, credible median ¥3,079 (n=50), plus food-contact, refrigerant and voltage checks.',
  lede='Short answer: credible commercial soft-serve machines on 1688 list at a <strong>median of &yen;3,079</strong> (50 listings at or above the &yen;1,000 floor, sampled 2026-12-21), while <strong>39% of title-matched listings (32 of 82)</strong> are bait prices below that floor. The honest end of this page is usable &mdash; but capacity, compressor brand and refrigerant decide whether two &yen;3,000 machines are the same product.',
  rows=[('1688 credible whole machines','Median &yen;3,079 (n=50)','Sampled 158 listings on 2026-12-21; 82 matched commercial soft-serve titles, 32 under the &yen;1,000 floor (39% bait), 50 credible. Sellers cluster in Foshan, Guangzhou, Jiangmen and Yongkang.'),
        ('Bait listings','Under &yen;1,000','Deposits, home/toy machines and cheapest-SKU figures under commercial titles. A countertop home unit is not a shop machine.'),
        ('Specification spread','Single vs twin flavour, floor vs countertop','Output per hour, hopper size, compressor brand, refrigerant type and voltage move price and serviceability more than the badge does.')],
  source='1688 sample 2026-12-21 (158 listings read, 82 title-matched), part of our <a href="https://tavinosourcing.com/1688-bait-price-audit/">1,263-listing bait-price audit</a>. List prices in RMB.',
  payback='''<p>Soft-serve economics run on mix cost, serving price and cleaning discipline. The machine is the cheap part; daily cleaning and sanitising labour, mix supply, and downtime in peak season decide the margin. A machine that cannot hold temperature on a hot afternoon, or whose seals and scraper blades have no local source, loses the weekends that pay for it. Price a year of wear parts and confirm the refrigerant is legal and serviceable where you operate before comparing machine prices.</p>''',
  pitfalls='''<ul>
<li><strong>Food-contact documents.</strong> Parts touching mix need food-grade materials and documentation your health inspector accepts; a CE sticker alone does not cover food-contact compliance in most markets.</li>
<li><strong>Refrigerant legality.</strong> Confirm the refrigerant type is permitted and serviceable in your country; phased-out gases turn a cheap machine into an unserviceable one.</li>
<li><strong>Voltage and plug.</strong> Compressor machines are unforgiving about voltage and frequency. Specify your exact supply in the contract.</li>
<li><strong>Wear parts.</strong> Seals, O-rings, scraper blades and dispensing valves are consumables. Order spares with the machine and get part numbers in writing.</li>
</ul>''',
  faq=[('How much does a soft serve ice cream machine cost from China?',
        'Credible commercial listings on 1688 had a median list price of ¥3,079 (50 listings at or above ¥1,000, sampled 2026-12-21). 39% of title-matched listings were bait prices below that floor. Capacity and compressor specification decide the real quote.'),
       ('Where are soft serve machine factories in China?',
        'In our sample, sellers clustered in Foshan, Guangzhou and Jiangmen in Guangdong, plus Yongkang in Zhejiang. Cluster presence is a starting point, not proof a given shop is the factory.'),
       ('What should I check before importing a soft serve machine?',
        'Food-contact documentation, refrigerant type and legality, voltage/frequency match, output per hour at your ambient temperature, and local availability of seals and wear parts.')]),
 dict(slug='claw-machines', name='Claw Machines',
  title='Importing Claw Machines from China: Real Prices, 89% Bait Listings & Prize Rules',
  desc='Claw machine prices from China: 89% of filtered 1688 listings are bait, credible median ¥1,800 (n=13), Shantou cluster, payment-system and prize-law checks.',
  lede='Short answer: <strong>89% of title-matched claw-machine listings on 1688 are bait prices</strong> (110 of 123 under the &yen;1,000 floor, sampled 2026-12-21). Credible whole-machine list prices median <strong>&yen;1,800</strong> across just 13 listings &mdash; a thin honest end, so every quote needs specification-level verification before it means anything.',
  rows=[('1688 credible whole machines','Median &yen;1,800 (n=13)','Sampled 165 listings on 2026-12-21; 123 matched claw-machine titles, 110 under &yen;1,000 (89% bait), 13 credible. Sellers cluster in Shantou, Guangdong.'),
        ('Bait listings','Under &yen;1,000','Mini desktop toys, deposits and cheapest-SKU figures. A desktop claw toy and a mall floor machine share a search page, not a price.'),
        ('Specification spread','Mini vs full-size floor machine','Cabinet size, claw strength adjustment, payment system (coin, bill, card, QR), prize chute and lighting decide both price and whether venues accept the machine.')],
  source='1688 sample 2026-12-21 (165 listings read, 123 title-matched), part of our <a href="https://tavinosourcing.com/1688-bait-price-audit/">1,263-listing bait-price audit</a>. List prices in RMB; credible n is small and stated.',
  payback='''<p>Claw machines earn on placement and prize cost, not cabinet price. The honest stack: machine landed, prizes customers actually want, venue rent or revenue share, restocking visits, and payment fees. A machine whose claw strength cannot be adjusted to a fair, legal payout rate either empties itself or earns a reputation that empties the location. Check your local rules on skill-vs-chance amusement devices before importing &mdash; in some jurisdictions payout settings are regulated.</p>''',
  pitfalls='''<ul>
<li><strong>Prize and gaming rules.</strong> Some states and countries regulate claw payout strength or classify machines by whether skill predominates. Confirm legality where the machine will stand.</li>
<li><strong>Payment system.</strong> Coin mechanisms, bill validators and card readers are currency- and region-specific. A machine configured for Chinese QR payment earns nothing in a US mall.</li>
<li><strong>Prize supply.</strong> Plush and prizes are a continuing import line of their own, with toy-safety rules attached. Price prizes before the cabinet.</li>
<li><strong>Thin credible sample.</strong> Only 13 of 123 listings carried credible prices. Budget from verified quotes, not search-page medians.</li>
</ul>''',
  faq=[('How much does a claw machine cost from China?',
        'Credible whole-machine list prices on 1688 median ¥1,800 across 13 listings (sampled 2026-12-21); 89% of title-matched listings were bait prices under ¥1,000. Cabinet size and payment system decide the real quote.'),
       ('Where are claw machines made in China?',
        'Sellers in our sample clustered in Shantou, Guangdong — the toy and amusement manufacturing cluster. Verify factory-or-trader status per supplier; cluster address alone proves nothing.'),
       ('Are claw machines legal everywhere?',
        'No. Payout-strength settings and skill-vs-chance classification are regulated in some jurisdictions. Check local amusement-device rules before importing.')]),
 dict(slug='massage-chairs', name='Massage Chairs',
  title='Importing Massage Chairs from China: Real Prices & the Fu’an Factory Cluster',
  desc='Massage chair prices from China: only 29% bait listings, credible median ¥1,986 (n=60), Fu’an Fujian cluster, freight and warranty math for bulky goods.',
  lede='Short answer: massage chairs are the most honest page in our audit &mdash; only <strong>29% bait listings</strong> (25 of 85 title-matched under &yen;1,000), with credible whole-chair list prices at a <strong>median of &yen;1,986</strong> (60 listings, sampled 2026-12-21). Sellers concentrate in <strong>Fu&rsquo;an, Fujian</strong>, the massage-appliance cluster. The trap here is not the list price; it is freight volume and warranty on a bulky, motorised product.',
  rows=[('1688 credible whole chairs','Median &yen;1,986 (n=60)','Sampled 166 listings on 2026-12-21; 85 matched massage-chair titles, 25 under &yen;1,000 (29% bait), 60 credible. Fu&rsquo;an, Fujian dominates the seller map.'),
        ('Bait listings','Under &yen;1,000','Massage cushions, pillows and cheapest-SKU figures under full-chair titles. A cushion is not a chair.'),
        ('Specification spread','Track type, airbags, motors, upholstery','SL-track vs L-track, roller mechanism, airbag count, heating, zero-gravity positions and upholstery grade separate a &yen;1,500 chair from a &yen;6,000 one.')],
  source='1688 sample 2026-12-21 (166 listings read, 85 title-matched), part of our <a href="https://tavinosourcing.com/1688-bait-price-audit/">1,263-listing bait-price audit</a>. List prices in RMB.',
  payback='''<p>A massage chair&rsquo;s landed cost is dominated by volume: one chair can occupy the freight space of a pallet of small goods, and retail returns of a 60&ndash;100 kg motorised product are expensive. The honest comparison is landed-and-supported cost per chair against local retail, including a warranty reserve for motors, boards and air pumps. Importing wins at container scale with a service plan; at one or two units, local retail with warranty frequently wins, and we will say so when the math says so.</p>''',
  pitfalls='''<ul>
<li><strong>Freight volume.</strong> Quote freight on packed dimensions and weight per chair, not on the factory price. Bulky goods punish small orders.</li>
<li><strong>Electrical safety.</strong> Motors, heating and control boards need the certification your market requires (UL/ETL in the US, CE in Europe) for the exact model, not a cousin model.</li>
<li><strong>Warranty and parts.</strong> Motors, air pumps, boards and upholstery wear. Confirm spare-part pricing and who pays return freight before ordering.</li>
<li><strong>Upholstery claims.</strong> &ldquo;Leather&rdquo; in listings ranges from genuine to PU to PVC. Specify material in the contract with a sample swatch.</li>
</ul>''',
  faq=[('How much does a massage chair cost from China?',
        'Credible whole-chair list prices on 1688 median ¥1,986 across 60 listings (sampled 2026-12-21), with only 29% bait listings — the most honest category in our eight-category audit. Track type and mechanism decide the real quote.'),
       ('Where are massage chairs made in China?',
        'Fu’an in Fujian province dominates our sample — it is the recognised massage-appliance manufacturing cluster. Verify each supplier’s factory-or-trader status individually.'),
       ('Is importing one massage chair worth it?',
        'Usually not: freight volume and warranty risk on a single bulky unit often erase the factory-price saving versus local retail. Container-scale orders with a service plan are where importing wins.')]),
 dict(slug='vending-machines', name='Vending Machines',
  title='Importing Vending Machines from China: Real Prices, 90% Bait Listings & Payment Traps',
  desc='Vending machine prices from China: 90% of filtered 1688 listings are bait, credible median ¥4,100 (n=11), plus payment-system, refrigeration and placement checks.',
  lede='Short answer: <strong>90% of title-matched vending-machine listings on 1688 are bait prices</strong> (101 of 112 under the &yen;2,000 floor, sampled 2026-12-21). Credible whole-machine list prices median <strong>&yen;4,100</strong> across 11 listings. The machine is the easy part; payment rails, refrigeration and placement contracts decide whether it earns.',
  rows=[('1688 credible whole machines','Median &yen;4,100 (n=11)','Sampled 146 listings on 2026-12-21; 112 matched vending-machine titles, 101 under &yen;2,000 (90% bait), 11 credible. Dongguan sellers appear most in the raw sample.'),
        ('Bait listings','Under &yen;2,000','Deposits, mini desktop dispensers and cheapest-SKU figures. A desktop capsule toy machine is not a drink vendor.'),
        ('Specification spread','Ambient vs refrigerated, coil vs locker','Capacity, refrigeration, payment system, telemetry and product type (drinks, snacks, lockers) move price by multiples.')],
  source='1688 sample 2026-12-21 (146 listings read, 112 title-matched), part of our <a href="https://tavinosourcing.com/1688-bait-price-audit/">1,263-listing bait-price audit</a>. List prices in RMB; credible n is small and stated.',
  payback='''<p>Vending payback is placement math: footfall, product margin, restocking labour, venue commission and downtime. A &yen;4,100 machine in a dead corridor earns less than a dearer machine in a busy gym. Price the location contract first, then the machine &mdash; and confirm the payment system works with your customers&rsquo; cards and phones before the machine ships, because retrofitting payment hardware is where cheap imports get expensive.</p>''',
  pitfalls='''<ul>
<li><strong>Payment rails are regional.</strong> Card readers, bill validators, coin mechanisms and QR systems must match your market. Chinese payment configuration is a paperweight abroad.</li>
<li><strong>Refrigeration and refrigerant.</strong> Confirm cooling performance at your ambient temperature and that the refrigerant is legal and serviceable locally.</li>
<li><strong>Telemetry and software.</strong> Remote stock monitoring often runs on vendor cloud services; confirm it works in your country and what it costs after year one.</li>
<li><strong>Placement before purchase.</strong> Signed locations first, machines second. Inventory without placements is warehouse rent.</li>
</ul>''',
  faq=[('How much does a vending machine cost from China?',
        'Credible whole-machine list prices on 1688 median ¥4,100 across 11 listings (sampled 2026-12-21); 90% of title-matched listings were bait prices under ¥2,000. Refrigeration, capacity and payment system decide the real quote.'),
       ('Why are vending machines on 1688 listed so cheap?',
        'Most cheap listings are deposits, mini desktop dispensers, or the cheapest SKU in a multi-variant listing. Only 11 of 112 title-matched listings in our sample carried credible whole-machine prices.'),
       ('What matters most when importing a vending machine?',
        'Payment-system compatibility with your market, refrigeration performance and refrigerant legality, telemetry that works in your country, and signed placement locations before purchase.')]),
]

# 2027-01-02 KB expansion: 6 new equipment guides (sampled 2026-12-28/29, floors Silva-approved 2027-01-02)
NEW_EQUIPMENT = [
 dict(slug='cold-plunge-tubs', name='Cold Plunge Tubs',
  title='Importing Cold Plunge Tubs from China: 1688 Prices & Bait Share',
  desc='Cold plunge tub prices on 1688: 74.0% of title-matched listings sit under the ¥2,000 credible floor; credible median ¥5,240 (n=38). Sampled 180 listings, 2026-12-28.',
  lede='We sampled <strong>180 cold plunge tub listings</strong> on 1688 (first three search pages, 2026-12-28; 78 shops, 67 with shop detail collected). <strong>74.0% of title-matched listings (108/146)</strong> sit under the &yen;2,000 credible floor &mdash; deposits, inflatable pools, or chiller-only SKUs wearing a tub photo. Credible complete units median <strong>&yen;5,240 (n=38)</strong>.',
  rows=[('1688 title-matched listings','146 of 180 sampled','First three search pages, 2026-12-28; 24 promoted listings included and flagged in our data.'),
        ('Bait share','74.0% under &yen;2,000','108 of 146 title-matched listings below the credible floor.'),
        ('Credible median','&yen;5,240 (n=38)','Complete-unit list prices at or above the floor; list prices, not transaction prices.')],
  source='1688 sample 2026-12-28 (180 listings, 78 shops, 67 with detail; shop years shown for 88.9% of listings, repeat-buyer rate for 84.4%, MOQ=1 on 80.0%). First three search pages, not whole-site. Floor &yen;2,000 set from the sampled price distribution.',
  payback='''<p>Cold plunge payback is utilisation math: sessions per day, membership or rental price, water treatment and chiller running costs, and downtime when a chiller or pump fails far from the factory. Budget from the credible band (&yen;5,240 median in our sample), then add freight for a bulky insulated tub, duty, and a spare chiller/pump plan &mdash; the search-page price will not survive contact with a specification.</p>''',
  pitfalls='''<ul>
<li><strong>Chiller spec is the product.</strong> Cooling capacity, lowest temperature held under load, and insulation decide whether the tub works; a cheap listing often prices the tub without the chiller.</li>
<li><strong>Water hygiene.</strong> Filtration, ozone/UV and drainage design matter for commercial use; confirm what is included and what consumables cost.</li>
<li><strong>Electrical and safety.</strong> Voltage, plug, RCD/GFCI expectations and local rules for water-plus-electricity equipment differ by market.</li>
<li><strong>Freight volume.</strong> Insulated tubs ship mostly air; quote freight on packed dimensions before comparing factory prices.</li>
</ul>''',
  faq=[('How much does a cold plunge tub cost from China?',
        'Credible complete-unit list prices on 1688 median ¥5,240 across 38 listings (sampled 2026-12-28); 74.0% of title-matched listings were under the ¥2,000 credible floor. Chiller capacity and insulation decide the real quote.'),
       ('Why are cold plunge tubs on 1688 listed so cheap?',
        'Most cheap listings are deposits, inflatable pools, or tub-only/chiller-only SKUs. Only 38 of 146 title-matched listings in our sample carried credible complete-unit prices.')]),
 dict(slug='sauna-rooms', name='Sauna Rooms',
  title='Importing Sauna Rooms from China: 1688 Prices & Bait Share',
  desc='Sauna room prices on 1688: 68.8% of title-matched listings sit under the ¥3,000 credible floor; credible median ¥8,434 (n=48). Sampled 173 listings, 2026-12-28.',
  lede='We sampled <strong>173 sauna room listings</strong> on 1688 (first three search pages, 2026-12-28; 53 shops, 34 with shop detail collected). <strong>68.8% of title-matched listings (106/154)</strong> sit under the &yen;3,000 credible floor, and 116 of the 173 listings were promoted placements &mdash; this search page is mostly advertising. Credible complete units median <strong>&yen;8,434 (n=48)</strong>. Shop-signal coverage here is thin (years shown for 41.0% of listings), so treat seller claims with extra care.',
  rows=[('1688 title-matched listings','154 of 173 sampled','First three search pages, 2026-12-28; 116 promoted listings (67%) included and flagged in our data.'),
        ('Bait share','68.8% under &yen;3,000','106 of 154 title-matched listings below the credible floor.'),
        ('Credible median','&yen;8,434 (n=48)','Complete-unit list prices at or above the floor; list prices, not transaction prices.')],
  source='1688 sample 2026-12-28 (173 listings, 53 shops, 34 with detail; shop years and repeat-buyer rate shown for only 41.0% of listings, MOQ=1 on 62.4%). First three search pages, not whole-site. Floor &yen;3,000 set from the sampled price distribution.',
  payback='''<p>Sauna payback depends on whether the unit is for home resale, a gym, or a rental property: installation, electrical work, heater replacement and timber quality decide lifetime cost more than the factory price. Budget from the credible band (&yen;8,434 median in our sample) plus freight for flat-packed timber, duty, and local electrical certification.</p>''',
  pitfalls='''<ul>
<li><strong>Timber species and thickness.</strong> Cheap listings substitute fast-grown softwood for cedar/hemlock; species, board thickness and moisture content belong in the contract.</li>
<li><strong>Heater and controls.</strong> Heater brand/power, control panel and safety cut-offs must match your voltage and local electrical rules.</li>
<li><strong>Promoted-page distortion.</strong> Two thirds of sampled listings were promoted placements; ranking on this page is bought, not earned.</li>
<li><strong>Thin shop signals.</strong> Years/repeat-rate were shown for only 41.0% of sampled listings &mdash; verify the factory identity before any deposit.</li>
</ul>''',
  faq=[('How much does a sauna room cost from China?',
        'Credible complete-unit list prices on 1688 median ¥8,434 across 48 listings (sampled 2026-12-28); 68.8% of title-matched listings were under the ¥3,000 credible floor. Timber species, size and heater decide the real quote.'),
       ('Why are sauna rooms on 1688 listed so cheap?',
        'Most cheap listings are deposits, sauna blankets/tents, or heater-only SKUs, and 67% of the sampled page was promoted placements. Only 48 of 154 title-matched listings carried credible complete-unit prices.')]),
 dict(slug='golf-simulators', name='Golf Simulators',
  title='Importing Golf Simulators from China: 1688 Prices & Bait Share',
  desc='Golf simulator prices on 1688: 63.3% of title-matched listings sit under the ¥3,000 credible floor; credible median ¥7,857 (n=36). Sampled 175 listings, 2026-12-29.',
  lede='We sampled <strong>175 golf simulator listings</strong> on 1688 (first three search pages, 2026-12-29; 85 shops, 73 with shop detail collected). <strong>63.3% of title-matched listings (62/98)</strong> sit under the &yen;3,000 credible floor &mdash; practice nets, mats and sensors sold under simulator photos. Credible complete setups median <strong>&yen;7,857 (n=36)</strong>.',
  rows=[('1688 title-matched listings','98 of 175 sampled','First three search pages, 2026-12-29; 42 promoted listings included and flagged in our data.'),
        ('Bait share','63.3% under &yen;3,000','62 of 98 title-matched listings below the credible floor.'),
        ('Credible median','&yen;7,857 (n=36)','Complete-setup list prices at or above the floor; list prices, not transaction prices.')],
  source='1688 sample 2026-12-29 (175 listings, 85 shops, 73 with detail; shop years shown for 83.4% of listings, repeat-buyer rate for 79.4%, MOQ=1 on 84.0%). First three search pages, not whole-site. Floor &yen;3,000 set from the sampled price distribution.',
  payback='''<p>A golf simulator is a system, not a box: launch monitor, impact screen, enclosure, projector, hitting mat and software licences. Payback for a commercial bay is booked hours; for home resale it is whether the software keeps working and updating. Budget from the credible band (&yen;7,857 median in our sample) and price every component in writing &mdash; the cheap listing is usually one component.</p>''',
  pitfalls='''<ul>
<li><strong>Component bait.</strong> The displayed price is often a net, mat or sensor alone; confirm the full bill of materials.</li>
<li><strong>Software and licences.</strong> Course libraries and launch-monitor software may be subscription, region-locked, or Chinese-language only.</li>
<li><strong>Accuracy claims.</strong> Camera vs radar measurement and ball/club data quality vary hugely; ask what is measured vs estimated.</li>
<li><strong>Room fit.</strong> Ceiling height and enclosure dimensions decide usability; measure before ordering.</li>
</ul>''',
  faq=[('How much does a golf simulator cost from China?',
        'Credible complete-setup list prices on 1688 median ¥7,857 across 36 listings (sampled 2026-12-29); 63.3% of title-matched listings were under the ¥3,000 credible floor. Launch monitor type and software decide the real quote.'),
       ('Why are golf simulators on 1688 listed so cheap?',
        'Most cheap listings price a single component — net, mat or sensor — under a full simulator photo. Only 36 of 98 title-matched listings in our sample carried credible complete-setup prices.')]),
 dict(slug='smart-cat-litter-boxes', name='Smart Cat Litter Boxes',
  title='Importing Smart Cat Litter Boxes from China: 1688 Prices & Bait Share',
  desc='Smart cat litter box prices on 1688: 55.2% of title-matched listings sit under the ¥300 credible floor; credible median ¥543 (n=78). Sampled 175 listings, 2026-12-29.',
  lede='We sampled <strong>175 smart cat litter box listings</strong> on 1688 (first three search pages, 2026-12-29; 70 shops, 58 with shop detail collected). <strong>55.2% of title-matched listings (96/174)</strong> sit under the &yen;300 credible floor &mdash; manual boxes and accessories under automatic-box photos. Credible automatic units median <strong>&yen;543 (n=78)</strong>.',
  rows=[('1688 title-matched listings','174 of 175 sampled','First three search pages, 2026-12-29; 65 promoted listings included and flagged in our data.'),
        ('Bait share','55.2% under &yen;300','96 of 174 title-matched listings below the credible floor.'),
        ('Credible median','&yen;543 (n=78)','Automatic-unit list prices at or above the floor; list prices, not transaction prices.')],
  source='1688 sample 2026-12-29 (175 listings, 70 shops, 58 with detail; shop years and repeat-buyer rate shown for 68.0% of listings, MOQ=1 on 75.4%). First three search pages, not whole-site. Floor &yen;300 set from the sampled price distribution.',
  payback='''<p>For resale, margin lives in returns and warranty: motor/gear failures, sensor false triggers and app quality drive refund rates more than factory price. Budget from the credible band (&yen;543 median in our sample), then add freight for a bulky low-density box, duty, and a returns allowance.</p>''',
  pitfalls='''<ul>
<li><strong>Safety sensors.</strong> Weight/infrared anti-pinch behaviour is the category&rsquo;s known hazard; ask how the unit stops when a cat enters mid-cycle.</li>
<li><strong>App and cloud.</strong> App language, server region and whether the box works offline decide usability abroad.</li>
<li><strong>Consumables.</strong> Waste-bag and litter compatibility lock buyers in; confirm generic consumables fit.</li>
<li><strong>Manual-box bait.</strong> Over half the sampled page priced manual boxes or accessories as if automatic.</li>
</ul>''',
  faq=[('How much does a smart cat litter box cost from China?',
        'Credible automatic-unit list prices on 1688 median ¥543 across 78 listings (sampled 2026-12-29); 55.2% of title-matched listings were under the ¥300 credible floor.'),
       ('Why are smart litter boxes on 1688 listed so cheap?',
        'Most cheap listings are manual litter boxes or accessories under automatic-box photos. Only 78 of 174 title-matched listings in our sample carried credible automatic-unit prices.')]),
 dict(slug='laser-hair-removal-devices', name='Laser Hair Removal Devices',
  title='Importing Laser Hair Removal Devices from China: 1688 Prices & Bait Share',
  desc='Laser hair removal device prices on 1688: only 14.0% of title-matched listings sit under the ¥50 floor; credible median ¥140 (n=147). Sampled 182 listings, 2026-12-29.',
  lede='We sampled <strong>182 laser hair removal device listings</strong> on 1688 (first three search pages, 2026-12-29; 70 shops, 66 with shop detail collected). This is the cleanest page we have sampled: only <strong>14.0% of title-matched listings (24/171)</strong> sit under the &yen;50 floor, and credible units median <strong>&yen;140 (n=147)</strong>. The risk here is not bait pricing &mdash; it is regulation and claims.',
  rows=[('1688 title-matched listings','171 of 182 sampled','First three search pages, 2026-12-29; only 9 promoted listings.'),
        ('Bait share','14.0% under &yen;50','24 of 171 title-matched listings below the floor — the lowest bait share in our 16 sampled categories.'),
        ('Credible median','&yen;140 (n=147)','Unit list prices at or above the floor; list prices, not transaction prices.')],
  source='1688 sample 2026-12-29 (182 listings, 70 shops, 66 with detail; shop years and repeat-buyer rate shown for 96.7% of listings, MOQ=1 on 75.3%). First three search pages, not whole-site. Floor &yen;50 set from the sampled price distribution.',
  payback='''<p>Home IPL/laser devices are a claims-and-compliance business: marketplace listing survival, advertising rules and returns decide profit more than the &yen;140 median factory price. Budget for certification, compliant marketing copy, and a returns rate driven by unrealistic expectations.</p>''',
  pitfalls='''<ul>
<li><strong>Regulatory status.</strong> Hair-removal devices are regulated as medical/cosmetic devices in many markets (e.g. FDA clearance in the US); a factory CE mark is not clearance.</li>
<li><strong>IPL vs laser wording.</strong> Most home devices are IPL, not laser; mislabelling gets listings removed and ads rejected.</li>
<li><strong>Skin-tone and safety claims.</strong> Unsubstantiated &ldquo;permanent removal&rdquo; or all-skin-tone claims create liability.</li>
<li><strong>Battery and shipping.</strong> Lithium batteries add freight restrictions; confirm battery specs and transport documents.</li>
</ul>''',
  faq=[('How much does a laser hair removal device cost from China?',
        'Credible unit list prices on 1688 median ¥140 across 147 listings (sampled 2026-12-29); only 14.0% of title-matched listings were under the ¥50 floor — an unusually honest search page.'),
       ('What is the main risk importing hair removal devices?',
        'Regulation and claims, not bait pricing: device clearance status in your market, IPL-vs-laser labelling, and substantiation for removal claims.')]),
 dict(slug='electric-bikes', name='Electric Bikes',
  title='Importing Electric Bikes from China: 1688 Prices & Bait Share',
  desc='Electric bike prices on 1688: 33.1% of title-matched listings sit under the ¥800 credible floor; credible median ¥1,518 (n=93). Sampled 150 listings, 2026-12-29.',
  lede='We sampled <strong>150 electric bike listings</strong> on 1688 (first three search pages, 2026-12-29; 65 shops, 54 with shop detail collected). <strong>33.1% of title-matched listings (46/139)</strong> sit under the &yen;800 credible floor &mdash; deposits, frames and battery-only SKUs. Credible complete bikes median <strong>&yen;1,518 (n=93)</strong>.',
  rows=[('1688 title-matched listings','139 of 150 sampled','First three search pages, 2026-12-29; 22 promoted listings included and flagged in our data.'),
        ('Bait share','33.1% under &yen;800','46 of 139 title-matched listings below the credible floor.'),
        ('Credible median','&yen;1,518 (n=93)','Complete-bike list prices at or above the floor; list prices, not transaction prices.')],
  source='1688 sample 2026-12-29 (150 listings, 65 shops, 54 with detail; shop years shown for 74.7% of listings, repeat-buyer rate for 70.7%, MOQ=1 on 72.0%). First three search pages, not whole-site. Floor &yen;800 set from the sampled price distribution.',
  payback='''<p>E-bike economics are battery economics: cell brand/grade, capacity honesty, charger quality and warranty handling decide returns. Budget from the credible band (&yen;1,518 median in our sample) plus dangerous-goods freight for lithium batteries, duty, and local road-legality compliance (motor power and speed limits differ by market).</p>''',
  pitfalls='''<ul>
<li><strong>Battery honesty.</strong> Capacity (Ah), cell brand and BMS quality are where cheap bikes cheat; get the battery spec in writing.</li>
<li><strong>Road legality.</strong> Motor wattage, throttle and top speed decide whether the bike is a bicycle or a moped in your market.</li>
<li><strong>Dangerous-goods freight.</strong> Lithium batteries restrict carriers and add cost; confirm UN38.3 and transport documents.</li>
<li><strong>Deposit bait.</strong> A third of the sampled page priced deposits or components as complete bikes.</li>
</ul>''',
  faq=[('How much does an electric bike cost from China?',
        'Credible complete-bike list prices on 1688 median ¥1,518 across 93 listings (sampled 2026-12-29); 33.1% of title-matched listings were under the ¥800 credible floor. Battery capacity and motor spec decide the real quote.'),
       ('Why are electric bikes on 1688 listed so cheap?',
        'Most cheap listings are deposits, frames, or battery-only SKUs. Only 93 of 139 title-matched listings in our sample carried credible complete-bike prices.')]),
]
EQUIPMENT = EQUIPMENT + NEW_EQUIPMENT

def _equipment_page(e):
    import json as _json
    slug, name = e['slug'], e['name']
    rows = ''.join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in e['rows'])
    faq_html = ''.join(f"<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>" for q, a in e['faq'])
    faq_ld = {'@context': 'https://schema.org', '@type': 'FAQPage',
              'mainEntity': [{'@type': 'Question', 'name': q,
                              'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in e['faq']]}
    others = ''.join(f'<li><a href="{BASE}/importing-{o["slug"]}-from-china/">Importing {o["name"]} from China</a></li>'
                     for o in EQUIPMENT if o['slug'] != slug)
    body = f'''
{('<figure class="cat-hero"><img src="' + BASE + '/assets/equipment/' + slug + '.webp' + ('?v=2' if slug == '360-photo-booths' else '?v=3') + '" alt="' + html.escape(name) + ' from China — China price guide, illustrative product image" width="1200" height="800" fetchpriority="high"><figcaption style="font-family:system-ui,sans-serif;font-size:13.5px;color:var(--mut);margin-top:6px">Illustrative image &mdash; actual model photos provided during verification.</figcaption></figure>') if os.path.exists(os.path.join(ROOT, 'assets/equipment', slug + '.webp')) else ''}
<p class="lede summary-box">{e['lede']}</p>
<h2>Price bands: China vs overseas retail</h2>
<table>
<thead><tr><th>Channel</th><th>Band</th><th>What it usually includes</th></tr></thead>
<tbody>{rows}</tbody>
</table>
<p class="small">{e['source']}</p>
<h2>Payback math, honestly</h2>
{e['payback']}
<h2>What buyers actually get hurt by</h2>
{e['pitfalls']}
<h2>Buying one without wiring money into the dark</h2>
<p>Equipment orders fail differently from carton goods: one unit, one factory, one wire &mdash; and a specification that only gets tested after it lands. Start free: run the <a href="{BASE}/verify/">2 free supplier checks</a> on the factory you are already talking to. Need more? The <a href="{STRIPE_VERIFY_79}">$79 deep check</a> adds collected fields, a named shortlist and a full report within 48 hours. Want the whole chain handled? Our <a href="{BASE}/sourcing-service/">full-service sourcing</a> runs it on your side of the table: supplier verification against registry records, specification confirmed in writing before money moves, staged payment terms, a video factory walkthrough arranged where the supplier agrees, and independent on-site inspection by a firm you book and pay directly. The service fee is <strong>5% of the goods value, minimum $149 per order</strong>, stated upfront &mdash; and your goods money never passes through us: you pay the supplier or a licensed trade agency directly.</p>
<p><a class="btn btn-amber" href="{BASE}/verify/">Check the supplier — 2 free checks</a></p>
<p><a href="{STRIPE_VERIFY_79}">Deep check with report — $79</a> &middot; <a href="{BASE}/checklist/">Free bait-price checklist (PDF)</a> &middot; <a href="{BASE}/sourcing-service/">See how full-service sourcing works</a> &middot; <a href="mailto:tavinosourcing@proton.me?subject={html.escape(name)}%20import%20enquiry">Questions first? Email us the listing you are looking at</a></p>
<h2>Frequently asked questions</h2>
{faq_html}
<h2>Related equipment guides</h2>
<ul>{others}<li><a href="{BASE}/1688-bait-price-audit/">1688 bait price audit: how much of the search page is fake?</a></li></ul>
<p>All categories: <a href="{BASE}/import-cost-guides/">import-cost guides index</a> &middot; <a href="{BASE}/landed-cost-calculator/">landed cost calculator</a> &middot; <a href="{BASE}/sourcing-service/">full-service sourcing</a></p>
<script type="application/ld+json">{_json.dumps(faq_ld)}</script>
'''
    page = f"""{head(e['title'] + ' | Tavino', e['desc'][:300], f'/importing-{slug}-from-china/', 'assets/img/reports/kg-test.png', {'headline': e['title'], 'date': '2026-12-18', 'modified': '2026-12-22'})}
<body>
{HEADER}
<main>
<article>
<p class="meta">Tavino equipment import guide &middot; updated 2026-12-22 &middot; price anchors: see source note under the table</p>
<h1>{html.escape(e['title'])}</h1>
{with_toc_and_cta(body)}
</article>
{SUBSCRIBE}
</main>
{FOOTER}"""
    d = os.path.join(ROOT, f'importing-{slug}-from-china')
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'index.html'), 'w') as f:
        f.write(page)
    return f'/importing-{slug}-from-china/'

equipment_urls = [_equipment_page(e) for e in EQUIPMENT]
category_urls += equipment_urls

# ---------- 1688 bait-price audit evidence page (2026-12-19, GEO asset) ----------
# Data: first-hand 1688 samples 2026-12-18, archived in
# ~/workspace/proactivity/2026-12-18-equipment-demand/ (evidence links internal only).
def _bait_audit_page():
    import json as _json
    faq = [
        ('Are cheap 1688 prices real?',
         'Usually not for equipment. In our 2026-12-18 sample, 78% of laser cleaning machine listings (140 of 180) were priced below the credible whole-machine floor, 86% of fully automatic cotton candy vending listings (18 of 21) were at or below ¥1,000, and 40% of 360 photo booth platform listings (34 of 86) were under ¥1,000. Those figures are deposits, accessories, or the cheapest SKU in a multi-variant listing — not the price of the machine in the photo.'),
        ('What is a bait price on 1688?',
         'A bait price (引流价) is a list price set far below the cost of the complete product to win search ranking and clicks. Common forms: a deposit amount shown as the price, an accessory or spare part listed under the machine\u2019s title and photo, or a multi-SKU listing whose displayed price is the smallest, weakest variant. The real price only appears after you select the exact specification — or ask.'),
        ('What does a laser rust removal machine really cost on 1688?',
         'Credible whole-machine list prices in our sample (40 listings at ¥10,000 or more) had a median of ¥34,190. Pulsed 100–300W units (n=14) median ¥35,496; continuous 1500–6000W units (n=26) median ¥23,996. Anything advertised at a few hundred or a few thousand yuan is not a complete industrial machine.'),
        ('What does a cotton candy vending machine really cost on 1688?',
         'Of 21 fully automatic vending listings sampled, 18 were bait prices at or below ¥1,000 and only one credible whole-machine list price appeared: ¥24,120. That is a single anchor, not a price band. Manual stall machines are the honest end of the page: core band ¥215–988, median ¥384 (n=52).'),
        ('What does a 360 photo booth really cost on 1688?',
         'Credible complete rotating-platform units (52 listings at ¥1,000 or more) had a median list price of ¥2,645, with a core band of ¥2,000–5,000 (44 listings). 34 of 86 platform listings under ¥1,000 were bait prices. Mirror booths, overhead rigs and inflatable enclosures mixed into the same search page are different products.'),
        ('How can I tell if a 1688 price is bait?',
         'Three quick tests: the price is a round deposit-like number (¥880, ¥1,000) far below every credible competitor; the listing has many SKUs and the displayed price belongs to the smallest variant; or the same seller posts the same machine at wildly different prices across duplicate listings. Passing all three tests still does not verify the specification — that takes a SKU-by-SKU check against the factory.'),
    ]
    faq_html = ''.join(f"<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>" for q, a in faq)
    faq_ld = {'@context': 'https://schema.org', '@type': 'FAQPage',
              'mainEntity': [{'@type': 'Question', 'name': q,
                              'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}
    body = f'''
<p class="lede summary-box"><strong>Short answer: most equipment prices on 1688 search pages are not machine prices.</strong> On 2026-12-18 and 2026-12-21 we sampled 1,263 listings across eight equipment categories. Laser cleaning machines: <strong>140 of 180 listings (78%)</strong> sat below the credible whole-machine floor; credible units median <strong>&yen;34,190</strong>. Fully automatic cotton candy vending machines: <strong>18 of 21 listings (86%)</strong> were bait prices at or below &yen;1,000; one credible list price, <strong>&yen;24,120</strong>. 360 photo booth platforms: <strong>34 of 86 listings (40%)</strong> under &yen;1,000 were bait; credible units median <strong>&yen;2,645</strong>. If a 1688 equipment price looks too cheap to build, it is a deposit, an accessory, or the cheapest SKU &mdash; every time we checked.</p>

<h2>The audit at a glance</h2>
<table>
<thead><tr><th>Category</th><th>Listings sampled</th><th>Bait-price share</th><th>Credible whole-machine median</th></tr></thead>
<tbody>
<tr><td><a href="{BASE}/importing-laser-rust-removal-machines-from-china/">Laser rust removal / cleaning machines</a></td><td>180</td><td>140 below &yen;10,000 (78%)</td><td>&yen;34,190 (n=40)</td></tr>
<tr><td><a href="{BASE}/importing-cotton-candy-vending-machines-from-china/">Cotton candy vending machines (fully automatic)</a></td><td>21 of 180</td><td>18 at or below &yen;1,000 (86%)</td><td>&yen;24,120 (n=1, anchor only)</td></tr>
<tr><td><a href="{BASE}/importing-360-photo-booths-from-china/">360 photo booth rotating platforms</a></td><td>86 of 128</td><td>34 under &yen;1,000 (40%)</td><td>&yen;2,645 (n=52)</td></tr>
<tr><td><a href="{BASE}/importing-coffee-trailers-from-china/">Coffee / food trailers</a></td><td>34</td><td>33 under &yen;10,000 (97%)</td><td>&yen;50,000 (n=1, anchor only)</td></tr>
<tr><td><a href="{BASE}/importing-soft-serve-ice-cream-machines-from-china/">Commercial soft-serve ice cream machines</a></td><td>82</td><td>32 under &yen;1,000 (39%)</td><td>&yen;3,079 (n=50)</td></tr>
<tr><td><a href="{BASE}/importing-claw-machines-from-china/">Claw machines</a></td><td>123</td><td>110 under &yen;1,000 (89%)</td><td>&yen;1,800 (n=13)</td></tr>
<tr><td><a href="{BASE}/importing-massage-chairs-from-china/">Massage chairs</a></td><td>85</td><td>25 under &yen;1,000 (29%)</td><td>&yen;1,986 (n=60)</td></tr>
<tr><td><a href="{BASE}/importing-vending-machines-from-china/">Vending machines</a></td><td>112</td><td>101 under &yen;2,000 (90%)</td><td>&yen;4,100 (n=11)</td></tr>
</tbody>
</table>
<p class="small">How the 1,263 adds up: 488 listings sampled on 2026-12-18 (laser, cotton candy, 360 photo booths) + 775 sampled on 2026-12-21 (five more categories). The table shows title-matched subsets per category, so its column does not sum to 1,263.</p>
<p class="small">Sampled 2026-12-18 (first three categories) and 2026-12-21 (five more categories) from 1688 search results, first three pages per category. Batch 2 uses title-keyword filtering plus a stated price floor per category; the floor is shown in the table. List prices in RMB; medians are of credible whole-machine listings only, as defined in the method below.</p>

<h2>How we sampled, and what counts as a bait price</h2>
<p>On 2026-12-18 we read the first three pages of 1688 search results for each category &mdash; 180 laser listings, 180 cotton candy listings, and 128 deduplicated photo booth listings &mdash; and recorded every list price, minimum order quantity, and product type from the listing titles. No listings were clicked through to individual sellers for this audit; it measures what a buyer sees on the search page, which is where the bait does its work.</p>
<p>A listing counts as a <strong>bait price</strong> when its displayed price cannot buy the complete product in the photo: a deposit amount presented as the price, an accessory or spare part sold under the machine&rsquo;s title, the cheapest variant of a multi-SKU listing, or a figure far below the material cost of the machine (a &yen;12 &ldquo;laser cleaning machine&rdquo; is not a pricing strategy, it is a ranking trick). A listing counts as <strong>credible</strong> when its price sits in the band where complete machines actually transact for that category &mdash; &yen;10,000+ for laser machines, &yen;1,000+ for photo booth platforms &mdash; and its title describes a complete unit.</p>
<p><strong>Limitations, stated plainly:</strong> this is a single-day snapshot of search-page list prices, not transaction prices; prices and rankings change daily. Duplicate listings from the same seller are common, so independent sellers are far fewer than listing counts. Credible medians describe the honest end of the search page, not a quote for your specification. We will re-sample and update this page; the date above is the date of the data, not of the writing.</p>

<h2>Laser cleaning machines: 78% of the page is not a machine price</h2>
<p>Of 180 listings, 62 (34%) were priced under &yen;500 &mdash; figures like &yen;2, &yen;12 and &yen;40 that are deposits or accessories wearing a machine&rsquo;s photo. Another 73 listings between &yen;500 and &yen;5,000 were mostly bait or low-end welding-combo SKUs (a &ldquo;3000W&rdquo; title at &yen;897 does not survive contact with a bill of materials). Only <strong>40 listings (22%)</strong> carried credible whole-machine prices at &yen;10,000 or more, median <strong>&yen;34,190</strong>: pulsed 100&ndash;300W units (n=14) median &yen;35,496, range &yen;16,200&ndash;56,992; continuous 1500&ndash;6000W units (n=26) median &yen;23,996. Pulsed and continuous machines &mdash; different tools for different work &mdash; are mixed in the same results, so even the credible band needs specification checks before two prices can be compared. Full guide: <a href="{BASE}/importing-laser-rust-removal-machines-from-china/">importing laser rust removal machines from China</a>.</p>

<h2>Cotton candy vending machines: 86% bait, one honest anchor</h2>
<p>The cotton candy search page mixes three different products: fully automatic vending machines (21 listings), manual stall machines (70), and home/toy machines (68, median about &yen;72) that drag every average into fiction. Within the vending machines buyers actually want, <strong>18 of 21 listings (86%)</strong> were priced at or below &yen;1,000 &mdash; mostly tidy deposit-like figures between &yen;880 and &yen;1,000. Exactly <strong>one</strong> credible whole-machine list price appeared: <strong>&yen;24,120</strong>. One listing is an anchor, not a band, and we report it as such. Manual stall machines are the honest end of the page &mdash; core band &yen;215&ndash;988, median &yen;384 (n=52) &mdash; but they are a different product from a vending machine and must never be averaged with one. Full guide: <a href="{BASE}/importing-cotton-candy-vending-machines-from-china/">importing cotton candy vending machines from China</a>.</p>

<h2>360 photo booths: 40% bait, and three other products in the results</h2>
<p>Of 128 deduplicated listings, 86 were the rotating platform buyers mean by &ldquo;360 photo booth&rdquo;; the rest were mirror/AI booths (13), overhead rigs (5), and background walls or inflatable enclosures (21) &mdash; different products sharing one search page. Among the 86 platforms, <strong>34 (40%)</strong> listed under &yen;1,000 (lowest &yen;66) were bait. Credible complete units &mdash; <strong>52 listings at &yen;1,000 or more, median &yen;2,645</strong>, core band &yen;2,000&ndash;5,000 (44 listings) &mdash; are the prices worth comparing, and even then only after confirming platform size, motor, and what else is in the crate. About seven in ten listings came from Shenzhen sellers, many of them duplicate listings from the same shops. Full guide: <a href="{BASE}/importing-360-photo-booths-from-china/">importing 360 photo booths from China</a>.</p>

<h2>What this means if you are buying</h2>
<ul>
<li><strong>Never budget from a search-page price.</strong> In these categories the median search result is bait or a different product. Budget from the credible band, then verify the exact SKU.</li>
<li><strong>The bait share is itself a signal.</strong> Categories where 78&ndash;86% of listings are bait are categories where sellers compete on ranking tricks, not machines &mdash; specification fraud (inflated wattage, swapped components) lives in the same listings.</li>
<li><strong>Duplicate listings inflate choice.</strong> One seller posting the same machine 17 times is one option, not seventeen. Count factories, not listings.</li>
<li><strong>A credible price still is not a verified supplier.</strong> It only means the number is physically possible. Registry records, factory-or-trader status, and the specification in writing are separate checks.</li>
</ul>
<p>That last step is what our <a href="{BASE}/verify/">Supplier Check</a> does: registry cross-check, factory-or-trader determination, price positioning against bands like the ones above, and graded red flags &mdash; for a flat <strong>$79</strong>, before any deposit moves. <a href="{STRIPE_VERIFY_79}">Order a Supplier Check</a>, or <a href="mailto:tavinosourcing@proton.me?subject=1688%20listing%20price%20question">email us the listing you are looking at</a> and we will tell you which side of this audit it falls on.</p>

<h2>Frequently asked questions</h2>
{faq_html}
<p>Related: <a href="{BASE}/1688-supplier-red-flags/">1688 supplier red flags</a> &middot; <a href="{BASE}/verify-1688-supplier/">five-step desk check</a> &middot; <a href="{BASE}/import-cost-guides/">import-cost guides index</a> &middot; <a href="{BASE}/sourcing-service/">full-service sourcing</a></p>
<script type="application/ld+json">{_json.dumps(faq_ld)}</script>
'''
    title = 'How to Spot Bait Prices on 1688: 1,263 Listings Audited'
    desc = 'We sampled 1,263 equipment listings on 1688 across eight categories: bait shares from 29% (massage chairs) to 97% (coffee trailers). Credible medians, method and limitations, published in full.'
    page = f"""{head(title + ' | Tavino', desc, '/1688-bait-price-audit/', 'assets/img/reports/kg-test.png', {'headline': title, 'date': '2026-12-19', 'modified': '2026-12-22'})}
<body>
{HEADER}
<main>
<article>
<p class="meta">Tavino research &middot; sampled 2026-12-18 and 2026-12-21 &middot; updated 2026-12-22 &middot; method and limitations stated on this page</p>
<h1>{html.escape(title)}</h1>
{with_toc_and_cta(body)}
</article>
{SUBSCRIBE}
</main>
{FOOTER}"""
    d = os.path.join(ROOT, '1688-bait-price-audit')
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'index.html'), 'w') as f:
        f.write(page)
    return '/1688-bait-price-audit/'

bait_audit_url = _bait_audit_page()
_equipment_items = ''.join(hub_item(f"importing-{e['slug']}-from-china", f"Importing {e['name']} from China",
                                    e['desc'], 'Equipment import guide',
                                    img=(f"assets/equipment/{e['slug']}.webp{'?v=2' if e['slug'] == '360-photo-booths' else ''}" if os.path.exists(os.path.join(ROOT, 'assets/equipment', e['slug'] + '.webp')) else None),
                                    alt=f"{e['name']} imported from China — illustrative product image") for e in EQUIPMENT)

# Category hub
os.makedirs(os.path.join(ROOT, 'import-cost-guides'), exist_ok=True)
_cat_items = ''.join(hub_item(f'importing-{c[0]}-from-china', f'Importing {c[1]} from China',
                              f'1688 {c[2]} vs Alibaba {c[3]} vs US retail {c[4]}. MOQ {c[5]}, compliance notes and a landed-cost example.',
                              'Import-cost guide', img=f'assets/categories/{c[0]}.webp',
                              alt=f'{c[1]} imported from China — wholesale product photo') for c in CATEGORIES) + _equipment_items
_cat_hub = f"""{head('Import-Cost Guides by Category — China Supplier Prices & Landed Cost | Tavino', f'Free import-cost guides for {len(CATEGORIES) + len(EQUIPMENT)} product categories: sampled 1688 vs Alibaba vs US retail price bands, typical MOQ, HS and compliance notes, category red flags and landed-cost examples for importing from China.', '/import-cost-guides/', 'assets/img/reports/kg-test.png')}
<body>
{HEADER}
<main>
<section class="hero"><h1>Import-cost guides by category</h1>
<span class="search-wrap big-search" style="display:block"><input class="site-search-input" type="search" placeholder="Search a category — yoga, earbuds, pet toys, 香片…" aria-label="Search categories" autocomplete="off"><span class="search-results" hidden></span></span>
<p class="lede">What it really costs to import each category from China: 1688 vs Alibaba price bands, MOQ, duty and compliance notes, and the red flags that matter for that product. Free, dated, and sampled from real public listings on all three channels.</p></section>
<div class="hub-list">
{_cat_items}
</div>
{VERIFY_CARD}
</main>
{FOOTER}"""
with open(os.path.join(ROOT, 'import-cost-guides/index.html'), 'w') as f:
    f.write(_cat_hub)
category_urls.append('/import-cost-guides/')



# ---------- branch pages: studio + automation (2026-12-15 four pillars) ----------
os.makedirs(os.path.join(ROOT,'studio'),exist_ok=True)
os.makedirs(os.path.join(ROOT,'automation'),exist_ok=True)
_studio = head('Playable Ads & Interactive Demos — Tavino Studio','Single-file HTML5 playable ads, interactive product demos, ROI calculators and landing pages for mobile game teams and funded startups. 368 HTML5 games shipped; sample first, small fixed-price pilot.','/studio/','assets/img/games/tide-blocks.jpg') + f"""<body>
{HEADER}
<main>
<section class="bhero">
<h1>Demo experiences<br><span class="grad">visitors can actually try.</span></h1>
<p class="blede">Playable ads, interactive product demos, ROI calculators and landing pages — single-file, lightweight, no external requests, ready in days. Built for teams that need marketing engineering fast, and would rather show than tell.</p>
<p class="bbtns"><a class="bbtn bbtn-navy" href="#how-a-pilot-works">See how a pilot works &darr;</a><a class="bbtn bbtn-light" href="#what-we-build">What we build</a></p>
<div class="proofstrip">
<div><b>368</b><span>HTML5 mini games shipped</span></div>
<div><b>1 file</b><span>complete experience, no external requests</span></div>
<div><b>48 h</b><span>pilot main version, variants after</span></div>
<div><b>10 s</b><span>to first interaction, no signup wall</span></div>
</div>
</section>

<section class="bsec" id="what-we-build"><h2>What we build</h2>
<p class="bsub">Four formats, one pipeline: the same production line that shipped a library of 368 HTML5 mini games, each a complete single-file experience with its own art, logic and tests.</p>
<div class="bgrid">
<div class="bcard acc-amber"><h3>Playable ads</h3><p>Short playables built from your real gameplay — an instant hook, real interaction, and an end card that earns the install tap. Creative fatigue is the tax every scaling game pays; a weekly cadence of fresh playables is how you stop paying it.</p><ul><li>Built from your game&rsquo;s own mechanic and art direction</li><li>Single HTML file, packaged to ad-network specs</li><li>Variants included, so creative testing starts immediately</li></ul></div>
<div class="bcard acc-navy"><h3>Interactive product demos</h3><p>A demo sandbox visitors can play with in the first 10 seconds, before booking a call. Instead of a brochure page describing the product, they touch a working slice of it — the difference between reading about value and feeling it.</p><ul><li>Guided first-run experience of your core workflow</li><li>Embeds in your existing site or stands alone</li><li>No account, no install, no waiting for a sales reply</li></ul></div>
<div class="bcard acc-green"><h3>ROI calculators &amp; tools</h3><p>Calculators that turn your pricing logic into a number the visitor produces themselves. Our own <a href="{BASE}/landed-cost-calculator/">landed-cost calculator</a> is a live example: enter the inputs, get the full cost stack, line by line.</p><ul><li>Your formula, your assumptions, shown transparently</li><li>Result page designed to start a conversation, not end one</li><li>Works as a lead magnet without a paywall</li></ul></div>
<div class="bcard acc-brick"><h3>Landing pages</h3><p>Conversion-focused pages for launches, new markets and campaign traffic — mobile-first, fast, and written around one action. The page a funded team needs this week, not after a redesign project.</p><ul><li>One message, one call to action, no template bloat</li><li>Localized variants for new-market tests</li><li>Pairs with a playable or demo as the hero</li></ul></div>
</div></section>

<section class="bsec" id="how-a-pilot-works"><h2>How a pilot works</h2>
<p class="bsub">Sample first, then a small fixed-price pilot. You judge shipped work you can click — no inflated claims, no invented client logos.</p>
<div class="steps">
<div class="step"><span class="snum">1</span><h3>Send the link</h3><p>Your game, product or campaign page, plus whatever brand assets you have. Public materials are enough to start.</p></div>
<div class="step"><span class="snum">2</span><h3>See a sample</h3><p>We build a clickable sample from your own material and send it to you privately. You see the quality bar before any commitment.</p></div>
<div class="step"><span class="snum">3</span><h3>Small fixed-price pilot</h3><p>One concept, scoped and priced upfront. Main version within 48 hours of kickoff, then variants for testing.</p></div>
<div class="step"><span class="snum">4</span><h3>Cadence, if it earns it</h3><p>If the pilot performs, a weekly drop of fresh concepts and variants. If it does not, you keep the work and we stop.</p></div>
</div></section>

<section class="bsec"><h2>Who this is for</h2>
<div class="who">
<div><h3>Mobile game teams</h3><p>Your best creative is fatiguing and the in-house queue is full. Overflow playable capacity, shipped weekly, without another hire.</p></div>
<div><h3>Funded startups</h3><p>Fresh budget, growth pressure, team not yet hired. A demo or ROI tool that makes the product tangible while you recruit.</p></div>
<div><h3>Growth &amp; marketing teams</h3><p>Campaigns that need an interactive hero this week — a playable, a calculator, a landing page — not next quarter.</p></div>
</div></section>

<section class="bsec faq"><h2>Questions, answered plainly</h2>
<details><summary>What do you need from us to start?</summary><p>A link to the game or product and any brand assets you want used. For a playable, your store listing and gameplay footage are enough for the sample; production assets make the pilot sharper.</p></details>
<details><summary>What exactly do we receive?</summary><p>A single self-contained HTML file per concept — no external requests, so it loads fast and packages cleanly to ad-network requirements — plus the variants agreed in the pilot scope.</p></details>
<details><summary>How is pricing structured?</summary><p>Sample first, then a small fixed-price pilot quoted upfront for one concept with variants. A weekly cadence is priced only after the pilot proves itself. No long contract to start.</p></details>
<details><summary>Who owns the work?</summary><p>Work built from your game, product and brand materials is yours to run. Pilot terms are agreed in writing before work starts — no surprises after delivery.</p></details>
<details><summary>Why should we believe the 368-games claim?</summary><p>It is our production library: 368 complete HTML5 mini games, each shipped as a single file. Ask and we will send playable samples you can open on your phone — that is the proof, not a logo wall.</p></details>
</section>

<section class="ctaband"><h2>Send us your game or product link</h2>
<p>We reply with what a sample would look like for it — concept, format and pilot scope. If it is not a fit, we say so plainly.</p>
<p class="bbtns"><button type="button" class="bbtn bbtn-navy copy-email" data-email="tavinosourcing@proton.me">Copy our email</button><a class="bbtn bbtn-light" href="https://www.linkedin.com/company/tavinosourcing/">Message us on LinkedIn</a><a class="cta-mailto" href="mailto:tavinosourcing@proton.me?subject=Playable%20%2F%20demo%20pilot">or open your mail app</a></p>
<p class="bsub">tavinosourcing@proton.me — subject: Playable / demo pilot</p>
</section>
{cross_doors('studio')}
</main>
{FOOTER}"""
open(os.path.join(ROOT,'studio/index.html'),'w').write(_studio)
_auto = head('AI Automation — Enquiry Bots, Lead Follow-up, n8n Templates | Tavino','AI automation for chat enquiries, lead follow-up and customer support, plus a ready-made n8n AI agent template pack for $49. Sample first, small fixed-price pilot.','/automation/','assets/categories/computer-accessories.webp') + f"""<body>
{HEADER}
<main>
<section class="bhero bhero-green">
<h1>Capacity, without<br><span class="grad">hiring the whole unit.</span></h1>
<p class="blede">Chat enquiry handling, lead follow-up and support agents for teams that just raised, just launched, or just got busy — built on the same desk that collects and checks China-side data every day.</p>
<p class="bbtns"><a class="bbtn bbtn-navy" href="#how-a-pilot-works">See how a pilot works &darr;</a><a class="bbtn bbtn-light" href="#what-we-automate">What we automate</a></p>
<div class="proofstrip">
<div><b>24/7</b><span>first response, every time zone</span></div>
<div><b>3</b><span>production workflows in the template pack</span></div>
<div><b>$49</b><span>template pack, run it yourself today</span></div>
<div><b>1</b><span>workflow pilot before any cadence</span></div>
</div>
</section>

<section class="bsec" id="what-we-automate"><h2>What we automate</h2>
<p class="bsub">Three jobs that quietly leak revenue when they depend on someone remembering. Each one is built with a human handoff — automation handles the routine, your team handles the judgement.</p>
<div class="bgrid">
<div class="bcard acc-green"><h3>Enquiry handling</h3><p>Chat enquiries answered in seconds, day and night: the questions your team repeats daily, handled consistently, with anything unusual routed to a human with the full conversation attached. Overnight questions from other time zones stop going cold.</p><ul><li>Instant first response on your existing chat channels</li><li>Structured capture: who, what, how much, when</li><li>Human handoff with context, never a dead end</li></ul></div>
<div class="bcard acc-navy"><h3>Lead follow-up</h3><p>New leads assigned, messaged and written back to your CRM automatically — the follow-up that actually happens, every time, including the second and third touch that busy teams skip.</p><ul><li>Assignment rules matched to your sales process</li><li>Follow-up sequence with reply detection</li><li>Every step logged back to the CRM record</li></ul></div>
<div class="bcard acc-amber"><h3>AI customer support</h3><p>A support agent grounded in your own documentation, answering the repeatable questions and escalating the rest with a summary. Your team reads fewer tickets and better ones.</p><ul><li>Answers from your docs, not from thin air</li><li>Escalation with conversation summary attached</li><li>Unanswered questions reported back as doc gaps</li></ul></div>
<div class="bcard acc-brick"><h3>n8n AI Agent Template Pack — $49</h3><p>The same three workflows as ready-made n8n templates: chat enquiries, lead follow-up and AI support, built with built-in n8n nodes only and no credentials baked in. Import, connect your accounts, run it yourself today.</p><ul><li><a href="https://silvershadowwolf3.gumroad.com/l/n8n-ai-agent-template-pack">Get it on Gumroad — $49</a></li><li><a href="https://whop.com/tavinosourcing/n8n-ai-agent-templates-whatsapp-enquiries-lead-follow-up-rag-support">Get it on Whop — $49</a></li><li>Placeholders documented; your keys stay yours</li><li><a href="{BASE}/templates/">Browse the template library</a> — the workbook portfolio behind the pack</li></ul></div>
</div></section>

<section class="bsec"><h2>Template or custom?</h2>
<p class="bsub">Start where the risk is lowest. The template pack proves the workflow on your stack for $49; custom work adapts it to your process, channels and CRM.</p>
<div class="who">
<div><h3>Template pack — $49</h3><p>Three production workflows, self-installed. Right if you run n8n already and want the pattern working this week.</p></div>
<div><h3>Custom pilot</h3><p>One workflow, built and tuned on your channels and data, scoped and priced upfront. Right if the process has quirks a template cannot know.</p></div>
<div><h3>Monthly cadence</h3><p>New workflows and tuning each month, only after a pilot earns it. Right when automation becomes a habit, not a project.</p></div>
</div></section>

<section class="bsec" id="how-a-pilot-works"><h2>How a pilot works</h2>
<div class="steps steps-green">
<div class="step"><span class="snum">1</span><h3>Map one workflow</h3><p>Pick the leakiest job — enquiries, follow-up or support. We map the current process and where it breaks.</p></div>
<div class="step"><span class="snum">2</span><h3>See it working</h3><p>A working sample on your real scenario, not a slide deck. You judge behaviour, tone and handoff quality.</p></div>
<div class="step"><span class="snum">3</span><h3>Small fixed-price pilot</h3><p>One workflow in production, scoped and priced upfront, with success criteria agreed before kickoff.</p></div>
<div class="step"><span class="snum">4</span><h3>Expand, if it earns it</h3><p>More workflows on a monthly cadence — or stop, keep the workflow, and run it yourself.</p></div>
</div></section>

<section class="bsec faq"><h2>Questions, answered plainly</h2>
<details><summary>What stack do you build on?</summary><p>n8n workflows with built-in nodes wherever possible, so you are not locked into exotic tooling. The template pack runs on a standard n8n install, cloud or self-hosted.</p></details>
<details><summary>What happens to our credentials and data?</summary><p>Your keys stay in your accounts. Templates ship with documented placeholders and no credentials baked in; custom work is connected under your own accounts, so you can revoke access at any time.</p></details>
<details><summary>Will customers be stuck talking to a bot?</summary><p>No. Every workflow is built with a human handoff: anything the agent cannot answer confidently is routed to your team with the full conversation and a summary attached.</p></details>
<details><summary>How is pricing structured?</summary><p>The template pack is $49, one payment. Custom work starts with a small fixed-price pilot for one workflow, quoted upfront; a monthly cadence is priced only after the pilot proves itself.</p></details>
<details><summary>We are not technical. Can we still use this?</summary><p>That is what the custom pilot is for: we build and tune it on your channels, and hand over a workflow your team operates by exception, not by engineering.</p></details>
</section>

<section class="ctaband ctaband-green"><h2>Tell us which job leaks the most</h2>
<p>Enquiries going cold overnight, leads followed up late, or support tickets repeating the same answers. We reply with what a pilot would look like — scope, timeline and fixed price.</p>
<p class="bbtns"><button type="button" class="bbtn bbtn-navy copy-email" data-email="tavinosourcing@proton.me">Copy our email</button><a class="bbtn bbtn-light" href="https://www.linkedin.com/company/tavinosourcing/">Message us on LinkedIn</a><a class="cta-mailto" href="mailto:tavinosourcing@proton.me?subject=AI%20automation%20pilot">or open your mail app</a></p>
<p class="bsub">tavinosourcing@proton.me — subject: AI automation pilot</p>
</section>
{cross_doors('automation')}
</main>
{FOOTER}"""
open(os.path.join(ROOT,'automation/index.html'),'w').write(_auto)

# ---------- GEO buyer-question pages (2026-12-22, question bank v2 P0) ----------
GEO_PAGES = [
 dict(slug='how-to-find-a-manufacturer-in-china',
  title='How to Find a Manufacturer in China for Your Product (Step by Step)',
  desc='Step-by-step: define the spec, search by industrial cluster, shortlist on 1688 and Alibaba, verify factory-or-trader status and registry age, sample, then contract. With our sampled evidence.',
  lede='Short answer: find the <strong>industrial cluster</strong> first, then the factory inside it. In our 1,263-listing 1688 audit, sellers concentrated hard by category &mdash; massage chairs in Fu&rsquo;an, claw machines in Shantou, soft-serve machines around Foshan/Guangzhou. Searching the cluster beats searching the whole country, and verifying the company behind the shop beats trusting the shop page: in one verification a &ldquo;nine-year&rdquo; shop sat on a company registered two years earlier.',
  sections=[
   ('Step 1: Write the specification before you search','Factories quote what you specify. Materials, dimensions, tolerances, certifications, packaging and target quantity belong in a one-page spec sheet before any inquiry. Vague inquiries get vague quotes, and vague quotes are where bait pricing lives: in equipment categories we sampled, 29%&ndash;97% of search-page listings were bait prices.'),
   ('Step 2: Find the industrial cluster for your product','China manufactures by cluster: one city or county often makes most of a category. Cluster factories share suppliers, workers and logistics, which is why prices and quality cluster too. Search 1688 and Alibaba by product plus cluster city, and treat sellers outside the cluster as probable traders until proven otherwise. Our <a href="https://tavinosourcing.com/import-cost-guides/">import-cost guides</a> name the cluster for each sampled category.'),
   ('Step 3: Shortlist on evidence, not badges','Platform badges describe what a seller paid for, not what it is. Shortlist on: business-registry age matching the shop&rsquo;s claimed years, a product range narrow enough to be a real factory, repeat-buyer signals, and prices inside the credible band for the category (our <a href="https://tavinosourcing.com/1688-bait-price-audit/">bait-price audit</a> publishes those bands). Read the <a href="https://tavinosourcing.com/1688-supplier-red-flags/">red flags</a> before you message anyone.'),
   ('Step 4: Verify factory-or-trader status and registry records','A trading company is not automatically bad &mdash; but you should know which you are paying, because it changes price, lead time and who controls quality. Cross-check the company name on the business licence against the bank account you will pay, the registered address against the claimed factory location, and the registry age against the shop history. This is the core of our <a href="https://tavinosourcing.com/verify/">$79 Supplier Check</a>.'),
   ('Step 5: Sample, then contract with the spec attached','Order samples from two or three shortlisted factories, test against your spec sheet, and put the approved sample, materials, tolerances, packaging, lead time and defect remedy into the contract. Staged payments tied to production milestones protect you better than any platform promise.')],
  faq=[('How do I find a manufacturer in China for my product?','Define a one-page specification, identify the industrial cluster that makes your category, shortlist factories inside it on 1688/Alibaba using registry age, product-range focus and credible price bands, verify factory-or-trader status, sample from two or three, then contract with the spec attached.'),
       ('Is it better to buy from a factory or a trading company?','Factories usually win on price and specification control; traders can win on small mixed orders and communication. The risk is paying factory prices to a trader you mistook for a factory. Verify which one you have before deposit.'),
       ('How can I tell if a Chinese supplier is a real factory?','Check registry age against claimed shop years, whether the product range is narrow and cluster-consistent, whether the registered address matches the claimed plant, and whether prices sit inside the credible band. A live video walkthrough of the production line settles most remaining doubt.')]),
 dict(slug='how-to-import-from-china-to-the-usa',
  title='How to Import from China to the USA: Step by Step (2026 Tariffs)',
  desc='Importing from China to the USA step by step: supplier verification, Incoterms, Section 301 and reciprocal tariffs, de minimis ended, customs broker, landed cost math.',
  lede='Short answer: importing from China to the USA in 2026 means pricing the <strong>full landed stack</strong> before you order &mdash; goods, freight, insurance, Section 301 and reciprocal tariffs, customs brokerage and domestic delivery. Two rules changed the math for small importers: <strong>de minimis duty-free entry for Chinese goods ended in 2025</strong>, so small parcels are dutiable like everything else; and tariff exposure now varies enough by category that the HS code, not the factory price, often decides whether a product works.',
  sections=[
   ('Step 1: Verify the supplier and lock the specification','Before logistics, the supplier: registry check, factory-or-trader status, specification in writing, staged payment terms. Our <a href="https://tavinosourcing.com/1688-supplier-red-flags/">red-flags guide</a> and <a href="https://tavinosourcing.com/verify/">Supplier Check</a> cover this step; it is cheaper than every later step combined.'),
   ('Step 2: Choose Incoterms and who controls freight','EXW leaves everything to you; FOB hands over at the Chinese port; DDP promises delivery to your door with duties handled &mdash; convenient, but you lose visibility of the declared value and classification used in your name. As importer of record you remain liable for declarations made for you. Read our <a href="https://tavinosourcing.com/guides/">importer checklists</a> on Importer of Record duties before choosing DDP.'),
   ('Step 3: Classify the product and price the tariffs','Duty is set by HS classification plus Section 301 lists and reciprocal-tariff measures that change by announcement. Classify before ordering, check anti-dumping/countervailing scope for your category, and run scenarios with the <a href="https://tavinosourcing.com/landed-cost-calculator/">landed-cost calculator</a> and <a href="https://tavinosourcing.com/tariff-exposure-worksheet/">tariff exposure worksheet</a>. Budget from the landed number, never the factory price.'),
   ('Step 4: Ship, clear customs, and keep the file','Sea freight for volume, air for samples and urgency. A licensed customs broker files entry; you supply commercial invoice, packing list, bill of lading and any product-specific certificates (FCC for electronics, FDA for food-contact, CPC for children&rsquo;s products). Keep the entry file: customs can audit years later.'),
   ('Step 5: De minimis is gone &mdash; plan small orders accordingly','Chinese goods lost de minimis duty-free treatment in 2025, and the exemption is scheduled for statutory repeal. Test orders and parcels now need formal or informal entry and duty payment like commercial shipments. See <a href="https://tavinosourcing.com/de-minimis-ended-small-importers/">what de minimis ending means for small importers</a>.')],
  faq=[('How do I import from China to the USA step by step?','Verify the supplier and lock the specification, choose Incoterms, classify the product and price Section 301/reciprocal tariffs plus freight with a landed-cost model, ship and clear through a customs broker with product certificates ready, and keep the entry file for audit.'),
       ('Do I still get duty-free de minimis entry from China?','No. De minimis duty-free entry for Chinese goods ended in 2025; small parcels are now dutiable and need entry filing. Price small test orders with duty and brokerage included.'),
       ('Do I need a customs broker to import from China?','For commercial shipments, effectively yes: classification, entry filing, bond and product-specific agency requirements are broker work. You remain the importer of record and liable for what is declared.')]),
 dict(slug='most-profitable-products-to-import-from-china',
  title='What Products Are Most Profitable to Import from China in 2026?',
  desc='No list makes you profitable. The categories where importers actually keep margin share four traits; our 1,263-listing audit shows where bait pricing hides the real cost.',
  lede='Short answer: there is no profitable product list &mdash; there are profitable <strong>positions</strong>. In our sampled categories, margin survived where four traits lined up: a credible China price far below local retail, freight volume small relative to value, a specification buyers can verify, and a location or channel the importer controls. Equipment like laser cleaning machines (credible 1688 median &yen;34,190 vs US retail around $9,069&ndash;14,545) shows the gap; the same audit shows 78% of its listings are bait, which is where unprepared importers donate the margin back.',
  sections=[
   ('Trait 1: A real price gap after landed cost','Compare credible China prices &mdash; not bait listings &mdash; against local retail, then subtract freight, duty and compliance. Our <a href="https://tavinosourcing.com/import-cost-guides/">import-cost guides</a> publish sampled 1688 vs Alibaba vs US retail bands by category, and the <a href="https://tavinosourcing.com/1688-bait-price-audit/">bait-price audit</a> shows how much of each search page to ignore (29% for massage chairs up to 97% for coffee trailers).'),
   ('Trait 2: Value density beats volume','Small, light, valuable goods survive freight; bulky goods donate margin to shipping. Massage chairs (credible median &yen;1,986) look cheap until packed volume and warranty returns are priced. Run every candidate through the <a href="https://tavinosourcing.com/landed-cost-calculator/">landed-cost calculator</a> before falling in love with the factory price.'),
   ('Trait 3: A specification you can verify','Profit leaks through spec fraud: inflated wattage, swapped components, thinner materials. Categories where you can test the delivered spec against the contracted spec &mdash; measured output, materials, dimensions &mdash; keep their margin. Categories you cannot verify need inspection budget in the price.'),
   ('Trait 4: A channel or location you control','Cotton candy vending, claw machines and photo booths all show the same pattern in our guides: the machine is rarely the constraint; placement, footfall and operating labour are. Importers who control distribution keep margin; importers who buy first and hunt for buyers afterwards fund warehouse rent.'),
   ('What to avoid','Categories where the factory already sells direct in your country with warehousing and warranty (margin already captured), products whose compliance cost exceeds the price gap, and anything whose business case starts from a bait listing price.')],
  faq=[('What is the most profitable product to import from China in 2026?','No single product: margin survives where a credible China price sits far below local retail after freight and duty, value density is high, the specification is verifiable, and you control the sales channel or location. Our category guides publish the sampled price gaps to test candidates against.'),
       ('How do I know if a China price gap is real?','Use credible-band prices, not search-page bait: in our audit 29–97% of equipment listings were bait depending on category. Then subtract freight, duty, compliance and warranty reserve with a landed-cost model.'),
       ('Which imports lose money most often?','Bulky low-value goods where freight eats the gap, products whose factories already sell direct locally with warranty, and any deal budgeted from a bait listing price.')]),
 dict(slug='importing-from-china-mistakes',
  title='Importing from China: 10 Mistakes That Cost Beginners the Most',
  desc='The ten costliest beginner mistakes importing from China: budgeting from bait prices, skipping registry checks, wrong Incoterms, tariff surprises, and more, with sampled evidence.',
  lede='Short answer: beginners lose money in predictable places. The costliest is <strong>budgeting from a bait price</strong> &mdash; in our 1,263-listing audit, 78% of laser-machine listings, 89% of claw-machine listings and 97% of coffee-trailer listings were priced below any credible whole-machine floor. The other nine mistakes below are the ones we see repeated in verification work, in roughly the order they bite.',
  sections=[
   ('1. Budgeting from the search-page price','The displayed price is often a deposit, an accessory, or the cheapest SKU. Budget from the credible band for the category, then verify the exact SKU. Method and bands: <a href="https://tavinosourcing.com/1688-bait-price-audit/">bait-price audit</a>.'),
   ('2. Trusting the shop page instead of the registry','Shop years, badges and photos are marketing. Registry age, licence name, address and bank-account name are evidence. A &ldquo;nine-year factory&rdquo; in our work sat on a two-year-old company. See <a href="https://tavinosourcing.com/1688-supplier-red-flags/">red flags</a>.'),
   ('3. Paying a personal account or a mismatched company','The account you wire should belong to the company on the licence and contract. Mismatches are where deposits disappear. Read <a href="https://tavinosourcing.com/pay-chinese-supplier-safely/">how to pay a Chinese supplier safely</a>.'),
   ('4. Skipping samples, or approving a golden sample','Sample from the production line, not a showroom shelf, and keep a sealed approved sample as the contract reference for bulk.'),
   ('5. Choosing DDP without understanding importer liability','DDP convenience hides declared value and classification filed in your name. As importer of record, the liability is yours.'),
   ('6. Pricing before classifying','HS code, Section 301 exposure and anti-dumping scope can exceed the factory margin. Classify and model landed cost before ordering: <a href="https://tavinosourcing.com/landed-cost-calculator/">calculator</a>.'),
   ('7. Assuming de minimis still exists','Duty-free small-parcel entry from China ended in 2025. Test orders need duty and entry budgeted.'),
   ('8. No inspection before the balance payment','Once the balance wires and goods ship, leverage is gone. Independent pre-shipment inspection is booked and paid by you directly; understand <a href="https://tavinosourcing.com/aql-pre-shipment-inspection/">what AQL sampling does and does not promise</a>.'),
   ('9. Ignoring product compliance until customs asks','FCC, FDA, CPC, UL/CE and food-contact documents are category-specific and model-specific. &ldquo;The factory has CE&rdquo; is not a compliance file.'),
   ('10. Buying inventory before distribution','Machines without placements and cartons without a channel convert margin into storage rent. Secure the buyer, venue or listing first.')],
  faq=[('What is the biggest mistake beginners make importing from China?','Budgeting from bait listing prices. In our 1,263-listing audit, most equipment search pages were majority bait — up to 97% for coffee trailers. Budget from credible price bands and verify the exact SKU.'),
       ('How do I avoid supplier scams when importing from China?','Verify registry age, licence and bank-account name match, factory-or-trader status and credible price positioning before deposit; stage payments against milestones; inspect before the balance wires.'),
       ('What costs do beginners forget?','Tariffs and anti-dumping exposure, brokerage, compliance testing, freight on packed volume, warranty returns, and storage for inventory bought before distribution.')]),
 dict(slug='questions-to-ask-chinese-supplier-before-deposit',
  title='Questions to Ask a Chinese Supplier Before Paying a Deposit',
  desc='The exact questions to ask a Chinese supplier before any deposit: registry, factory status, specification, price basis, payment account, lead time, inspection and remedies.',
  lede='Short answer: ask questions whose answers can be <strong>checked</strong>, not admired. In our verification work the deposit-losing pattern is consistent: a shop story that registry records contradict (nine claimed years, two registered), a price below the credible band for the category, and a payment account that does not match the licence. The questions below surface all three before money moves.',
  sections=[
   ('Identity questions','What is the exact company name on your business licence, and can you send a copy? When was the company registered? Is the bank account in that same company name? Are you the factory or a trading company &mdash; and if a trader, which factory produces this? Where is the plant, and can we do a live video walkthrough of the line making this product? Compare answers against registry records and our <a href="https://tavinosourcing.com/1688-supplier-red-flags/">red-flags guide</a>.'),
   ('Specification questions','What exactly is included at this price &mdash; model, materials, dimensions, tolerances, accessories, packaging? Which certifications does this exact model hold, and can you send the reports? What is the sample fee, and is it refunded on order? (In one ten-shop read, 0 of 10 listings published a sample fee; ask directly.)'),
   ('Price-basis questions','Is this price EXW, FOB or DDP, and to which port? What quantity does it assume, and what are the price tiers? How long is the quote valid? A price far below the credible band in our <a href="https://tavinosourcing.com/1688-bait-price-audit/">bait-price audit</a> needs an explanation in writing, not reassurance.'),
   ('Production and quality questions','What is the production lead time after deposit, and what does it depend on? Can we appoint an independent inspector before the balance payment? What defect rate and remedy &mdash; rework, replacement, refund &mdash; will you put in the contract? How are cartons marked and packed for export?'),
   ('Payment and contract questions','What deposit percentage, and what milestones trigger the balance? Will the contract attach the specification and approved sample as annexes? What happens if shipment is late or inspection fails? Staged payments against verified milestones protect you more than any promise. If answers stay vague, run a <a href="https://tavinosourcing.com/verify/">Supplier Check</a> before wiring anything.')],
  faq=[('What questions should I ask a Chinese supplier before paying a deposit?','Ask for the business licence copy and registration date, whether they are factory or trader, exact specification and certifications for the model, price basis and tiers, sample fee, lead time, inspection access, defect remedy, and whether the payment account matches the licence name. Verify answers against registry records.'),
       ('How much deposit should I pay a Chinese factory?','Stage it: a modest deposit to start production, balance only after independent inspection passes. The percentage matters less than the milestones it is tied to and the contract annexes behind it.'),
       ('What are warning signs in a supplier’s answers?','Registry age contradicting claimed history, prices far below the credible category band without explanation, payment to a personal or mismatched account, refusal of video walkthrough or third-party inspection, and sample fees that stay unprinted and unanswered.')]),
]

def _geo_page(g):
    import json as _json
    faq_html = ''.join(f"<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>" for q, a in g['faq'])
    faq_ld = {'@context': 'https://schema.org', '@type': 'FAQPage',
              'mainEntity': [{'@type': 'Question', 'name': q,
                              'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in g['faq']]}
    secs = ''.join(f"<h2>{html.escape(h)}</h2><p>{b}</p>" for h, b in g['sections'])
    others = ''.join(f'<li><a href="{BASE}/{o["slug"]}/">{html.escape(o["title"])}</a></li>'
                     for o in GEO_PAGES if o['slug'] != g['slug'])
    body = f'''
<p class="lede summary-box">{g['lede']}</p>
{secs}
<h2>Before money moves</h2>
<p>That verification step is what our <a href="{BASE}/verify/">Supplier Check</a> does: registry cross-check, factory-or-trader determination, price positioning against sampled bands, and graded red flags &mdash; flat <strong>$79</strong>, before any deposit. Need the whole chain handled? <a href="{BASE}/sourcing-service/">Full-service sourcing</a> is 5% of goods value, minimum $149, fee stated upfront, and your goods money never passes through us.</p>
<p><a class="btn btn-amber" href="{BASE}/verify/">Order a Supplier Check — $79</a></p>
<h2>Frequently asked questions</h2>
{faq_html}
<h2>Related buyer guides</h2>
<ul>{others}<li><a href="{BASE}/1688-bait-price-audit/">How to spot bait prices on 1688: 1,263 listings audited</a></li><li><a href="{BASE}/1688-supplier-red-flags/">1688 supplier red flags</a></li><li><a href="{BASE}/import-cost-guides/">Import-cost guides by category</a></li></ul>
<script type="application/ld+json">{_json.dumps(faq_ld)}</script>
'''
    page = f"""{head(g['title'] + ' | Tavino', g['desc'][:300], '/' + g['slug'] + '/', 'assets/img/reports/kg-test.png', {'headline': g['title'], 'date': '2026-12-22', 'modified': '2026-12-22'})}
<body>
{HEADER}
<main>
<article>
<p class="meta">Tavino buyer guide &middot; updated 2026-12-22 &middot; evidence and method stated on this page</p>
<h1>{html.escape(g['title'])}</h1>
{with_toc_and_cta(body)}
</article>
{SUBSCRIBE}
</main>
{FOOTER}"""
    d = os.path.join(ROOT, g['slug'])
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'index.html'), 'w') as f:
        f.write(page)
    return '/' + g['slug'] + '/'

geo_urls = [_geo_page(g) for g in GEO_PAGES]

# ---------- sitemap + robots ----------
urls = ['/', '/who-supplies-americas-lighting/', '/who-supplies-americas-auto-parts/', '/who-supplies-americas-furniture/', '/who-supplies-americas-plastics/',
        '/1688-bait-price-audit/', '/verify-1688-supplier/', '/us-import-data-buyers/', '/chinese-suv-landed-cost/', '/custom-car-air-freshener-cost/', '/1688-supplier-red-flags/', '/aql-pre-shipment-inspection/', '/verify/', '/deep/', '/checklist/', '/pricing/', '/keyword-audit/', '/verify/sample-report/', '/sourcing-service/', '/guides/', '/tools/', '/pay-chinese-supplier-safely/', '/landed-cost-calculator/'] + guide_urls + topic_urls + category_urls + geo_urls + ['/' + s + '/' for s, _t in GEO_EXTRA_PAGES]
import datetime as _dt
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
for u in urls:
    _fp = os.path.join(ROOT, u.strip('/'), 'index.html') if u != '/' else os.path.join(ROOT, 'index.html')
    _lm = _dt.date.fromtimestamp(os.path.getmtime(_fp)).isoformat() if os.path.exists(_fp) else '2026-12-22'
    sm += f'<url><loc>{BASE}{u}</loc><lastmod>{_lm}</lastmod></url>\n'
sm += '</urlset>\n'
with open(os.path.join(ROOT, 'sitemap.xml'), 'w') as f:
    f.write(sm)
with open(os.path.join(ROOT, 'robots.txt'), 'w') as f:
    f.write(f'User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n')
open(os.path.join(ROOT, '.nojekyll'), 'w').write('')


# ---------- search index (2026-12-10 redesign phase 1; static, no backend) ----------
import json as _sjson
def _strip_tags(x):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()
search_entries = []
for u in urls:
    fp = os.path.join(ROOT, u.strip('/'), 'index.html') if u != '/' else os.path.join(ROOT, 'index.html')
    if not os.path.exists(fp):
        continue
    doc = open(fp).read()
    mt = re.search(r'<title>(.*?)</title>', doc, re.S)
    md_ = re.search(r'<meta name="description" content="(.*?)"', doc, re.S)
    title = _strip_tags(mt.group(1)).replace(' — Tavino', '') if mt else u
    desc = _strip_tags(md_.group(1))[:220] if md_ else ''
    _doc_ns = re.sub(r'<script.*?</script>', ' ', doc, flags=re.S)
    heads = ' '.join(_strip_tags(h) for h in re.findall(r'<h[123][^>]*>(.*?)</h[123]>', _doc_ns, re.S))
    _tag = 'Category' if u.startswith('/importing-') else ('Tool' if u in ('/tools/','/landed-cost-calculator/','/tariff-exposure-worksheet/','/youtube-transcript/') else ('Guide' if any(k in u for k in ('checklist','guide','red-flags','inspection','badges','safely','1688','tariff','fcc','uflpa','food-contact','toy-import')) else 'Page'))
    _alias = ''
    if u.startswith('/importing-'):
        _slug = u[len('/importing-'):-len('-from-china/')]
        _alias = _slug.replace('-',' ') + ' import cost china supplier price moq'
    search_entries.append({'title': title, 'url': BASE + u, 'desc': desc, 'keywords': heads[:600], 'tag': _tag, 'aliases': _alias})
with open(os.path.join(ROOT, 'search-index.json'), 'w') as f:
    _sjson.dump(search_entries, f, ensure_ascii=False)
print('search index entries:', len(search_entries))
# ---------- llms.txt (2026-12-22 GEO): buyer-question map for AI crawlers ----------
_ll_groups = [
 ('Verify a supplier / avoid scams', lambda u: any(k in u for k in ('verify','red-flags','bait-price','badges','safely','questions-to-ask','mistakes','find-a-manufacturer','factory-or-trading','supplier-scams','quotations','shop-page','rfq','proforma','when-to-pay-balance','order-samples','negotiate-moq','mold-tooling','trademark','vs-alibaba','vs-taobao','industrial-cluster','pay-on-1688'))),
 ('Import process, tariffs and landed cost', lambda u: any(k in u for k in ('import-from-china','how-much-does-it-cost','landed-cost','tariff','de-minimis','importing-from-china-mistakes','most-profitable','hidden-costs','amazon-fba','first-import','vietnam','sea-freight'))),
 ('Category import-cost guides (sampled prices)', lambda u: u.startswith('/importing-')),
 ('Guides, checklists and compliance', lambda u: any(k in u for k in ('guide','checklist','inspection','fcc','uflpa','food-contact','toy','canton','how-to-buy','certification'))),
 ('Tools and services', lambda u: any(k in u for k in ('tools','calculator','worksheet','transcript','sourcing-service'))),
]
_ll_used = set(); _ll = ['# Tavino — China sourcing intelligence',
 '> Tavino LLC helps overseas buyers verify Chinese suppliers and price imports from China with first-hand sampled evidence: 1,301 sampled 1688 shops / 2,684 listings across 16 categories in depth, 1,263 listings audited across eight equipment categories (bait-price shares 29%-97%), category import-cost guides, and a flat $79 Supplier Check. Goods money never passes through Tavino; fees are stated upfront.',
 '']
for _name, _pred in _ll_groups:
    _items = [e for e in search_entries if e['url'] not in _ll_used and _pred(e['url'].replace(BASE,''))]
    if not _items: continue
    _ll.append(f'## {_name}')
    for e in _items:
        _ll_used.add(e['url'])
        _ll.append(f"- [{e['title']}]({e['url']}): {e['desc']}")
    _ll.append('')
_rest = [e for e in search_entries if e['url'] not in _ll_used]
if _rest:
    _ll.append('## More from Tavino')
    for e in _rest:
        _ll.append(f"- [{e['title']}]({e['url']}): {e['desc']}")
    _ll.append('')
open(os.path.join(ROOT,'llms.txt'),'w').write('\n'.join(_ll))
print('llms.txt entries:', len(search_entries))

os.makedirs(os.path.join(ROOT,'search'),exist_ok=True)
_search_page = head('Search Tavino — categories, guides, tools | Tavino','Search all Tavino import-cost category guides, free tools and checklists.','/search/','assets/img/reports/kg-test.png') + '<body>' + HEADER + '<main><section class="hero"><h1>Search Tavino</h1><span class="search-wrap big-search" style="display:block"><input id="search-page-input" class="site-search-input" type="search" placeholder="Search a category — yoga, earbuds, pet toys, \u9999\u7247\u2026" aria-label="Search Tavino" autocomplete="off"><span class="search-results" hidden></span></span></section><div class="hub-list" id="search-page-results"></div></main>' + FOOTER
open(os.path.join(ROOT,'search/index.html'),'w').write(_search_page)

# ---------- nav current-pillar label (2026-12-15) ----------
# HEADER is a shared constant, so the active state is stamped per page here,
# after every page (incl. the search page) has been written. Static pages
# that predate data-pillar get their nav anchors normalised first.
def _pillar_for(path):
    """Map a site path to its pillar key, or None for no highlight.
    /tools/ is the shared cross-pillar toolbox, so it highlights nothing;
    home, search and thanks likewise."""
    if path in ('/', '/tools/', '/search/', '/thanks/'):
        return None
    if path.startswith(('/verify/', '/verify-1688-supplier/',
                        '/1688-supplier-red-flags/', '/alibaba-supplier-badges-explained/',
                        '/factory-audit-vs-inspection-china/', '/pay-chinese-supplier-safely/')):
        return 'verify'
    if path.startswith('/studio/'):
        return 'playable'
    if path.startswith(('/automation/', '/templates/', '/youtube-transcript/')):
        return 'automation'
    if path.startswith(('/podcast/', '/china-trends/', '/who-supplies-americas-',
                        '/us-import-data-buyers/')):
        return 'signal'
    return 'sourcing'

_NAV_OLD = [
    (f'<a href="{BASE}/topics/">Sourcing</a>',
     f'<a class="nav-link" data-pillar="sourcing" href="{BASE}/topics/">Sourcing</a>'),
    (f'<a href="{BASE}/studio/">Playable &amp; Demos</a>',
     f'<a class="nav-link" data-pillar="playable" href="{BASE}/studio/">Playable &amp; Demos</a>'),
    (f'<a href="{BASE}/automation/">Automation</a>',
     f''),
    (f'<a href="{BASE}/podcast/">Signal</a>',
     f''),
]
_nav_stamped = 0
for _dirpath, _dirnames, _files in os.walk(ROOT):
    _dirnames[:] = [d for d in _dirnames if d not in ('assets', 'dl', 'downloads-src',
                                                      'guides-src', '__pycache__')]
    if 'index.html' not in _files:
        continue
    _fp = os.path.join(_dirpath, 'index.html')
    _rel = os.path.relpath(_dirpath, ROOT)
    _path = '/' if _rel == '.' else '/' + _rel.replace(os.sep, '/') + '/'
    _doc = open(_fp).read()
    _orig = _doc
    if not PLAYBOOK_ENABLED:
        # $19 Playbook delisted 2026-12-22: strip CTA anchor + preceding separator
        _doc = re.sub(r'\s*(?:&middot;|\u00b7)\s*<a[^>]+href="' + re.escape(STRIPE_PLAYBOOK_19) + r'"[^>]*>.*?</a>', '', _doc, flags=re.S)
        _doc = re.sub(r'<a[^>]+href="' + re.escape(STRIPE_PLAYBOOK_19) + r'"[^>]*>.*?</a>', '', _doc, flags=re.S)
    if 'class="site-nav"' not in _doc:
        if _doc != _orig:
            open(_fp, 'w').write(_doc)
        continue
    for _old, _new in _NAV_OLD:
        _doc = _doc.replace(_old, _new)
    _doc = _doc.replace(f'<a class="nav-verify" href="{BASE}/verify/">',
                        f'<a class="nav-verify" data-pillar="verify" href="{BASE}/verify/">')
    # clear any stale stamp (idempotent re-runs on static pages)
    _doc = _doc.replace('class="nav-link nav-active"', 'class="nav-link"')
    _doc = _doc.replace('class="nav-verify nav-active"', 'class="nav-verify"')
    _doc = re.sub(r'(<a class="nav-(?:link|verify)" data-pillar="\w+") aria-current="page"', r'\1', _doc)
    _pillar = _pillar_for(_path)
    if _pillar == 'verify':
        _doc = _doc.replace(
            '<a class="nav-verify" data-pillar="verify"',
            '<a class="nav-verify nav-active" data-pillar="verify" aria-current="page"', 1)
    elif _pillar:
        _doc = _doc.replace(
            f'<a class="nav-link" data-pillar="{_pillar}"',
            f'<a class="nav-link nav-active" data-pillar="{_pillar}" aria-current="page"', 1)
    if _path not in OFFLINE_PATHS:
        # offline 2026-12-22: strip entry links from every other page (static pages keep old nav/footer)
        _doc = re.sub(r'<div class="footer-col">\s*<p class="footer-head">Playable.*?</ul>\s*</div>', '', _doc, flags=re.S)
        _doc = re.sub(r'<li><a[^>]+href="[^"]*/(?:studio|youtube-transcript|automation|templates|podcast)/"[^>]*>.*?</a></li>', '', _doc, flags=re.S)
        _doc = re.sub(r'<a[^>]+href="[^"]*/(?:studio|youtube-transcript|automation|templates|podcast)/"[^>]*>.*?</a>', '', _doc, flags=re.S)
    if not BEEHIIV_ENABLED:
        # weekly-brief form offline 2026-12-22: strip embeds from static pages too
        _doc = re.sub(r'<section class="(?:subscribe-quiet|footer-subscribe)"[^>]*>.*?</section>', '', _doc, flags=re.S)
        _doc = re.sub(r'<script[^>]+beehiiv\.com[^>]*></script>', '', _doc)
        _doc = re.sub(r'<li><a href="#subscribe">.*?</a></li>', '', _doc, flags=re.S)
        _doc = _doc.replace(' — the free weekly China brief in the footer carries the change the week it happens.', '.')
        _doc = _doc.replace('Want the week in your inbox instead of checking back? The free weekly China brief — trends, prices, policy, and new research — is in the footer of this page.', 'New editions land in this archive each week.')
        _doc = re.sub(r', or in the free weekly China brief in the footer', '', _doc)
    _doc = re.sub(r'style(?:-\w+)?\.css(?:\?v=[^"]+)?', 'style-20261222c.css', _doc)
    # turnaround wording 2026-12-17: static guide pages keep old copy
    _doc = _doc.replace('24\u201348 hours', '48 hours').replace('24-48 hours', '48 hours')
    # slogan change 2026-12-15 (silva): static pages keep old footers
    _doc = _doc.replace('China, first-hand. Products, shipped.', 'China sourcing intelligence.')
    _doc = _doc.replace('Four desks, one team: ', '')
    _doc = _doc.replace('We find it. We build it. China sourcing intelligence, AI automation, and a weekly signal on what China is doing next.', 'China sourcing intelligence — check a 1688 supplier quote before you pay.')
    _doc = _doc.replace('© 2026 Tavino LLC · We find it. We build it. ·', '© 2026 Tavino LLC ·')
    if _path in OFFLINE_PATHS and 'noindex' not in _doc and '</head>' in _doc:
        _doc = _doc.replace('</head>', '<meta name="robots" content="noindex,nofollow">\n</head>', 1)
    _doc = _doc.replace('Four desks, one team. If you came', 'If you came')
    # pillar numbers removed site-wide (2026-12-15 silva): static pages keep
    # old footers, so strip '01 \u00b7 ' style prefixes here idempotently
    _doc = re.sub(r'0[1-4] \u00b7 (?=(?:Sourcing|Playable|Automation|Signal|SOURCING|PLAYABLE|AUTOMATION|SIGNAL))', '', _doc)
    _doc = re.sub(r'\u00b7 0[1-4] (?=(?:Sourcing|Automation))', '\u00b7 ', _doc)
    _doc = re.sub(r'<style id="nav-critical">.*?</style>\n?', '', _doc, flags=re.S)
    if '</head>' in _doc:
        _doc = _doc.replace('</head>', NAV_CRITICAL + '\n</head>', 1)
    if _doc != _orig:
        open(_fp, 'w').write(_doc)
    if _pillar:
        _nav_stamped += 1
print('nav active stamped:', _nav_stamped)
# offline demo pages (static, not built above): noindex, files kept
import glob as _glob
for _fp in _glob.glob(os.path.join(ROOT,'demo-*','index.html')) + _glob.glob(os.path.join(ROOT,'demos','*.html')):
    _doc = open(_fp).read()
    if 'noindex' not in _doc and '</head>' in _doc:
        open(_fp,'w').write(_doc.replace('</head>','<meta name="robots" content="noindex,nofollow">\n</head>',1))
        print('demo noindex added:', os.path.relpath(_fp, ROOT))

print('BUILD OK')
for dirpath, _, files in os.walk(ROOT):
    for fn in sorted(files):
        p = os.path.join(dirpath, fn)
        print(os.path.relpath(p, ROOT), os.path.getsize(p))
