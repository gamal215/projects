#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني صفحة «مشاريع جيمي» من projects.json + لقطات حقيقية في CAPS.

كل رقم في الصفحة محسوب من المحتوى نفسه (عدد الكروت وحالاتها)، ومفيش رقم مكتوب بالإيد.
الأغلفة لقطات شاشة حقيقية من اللينك الأساسي لكل مشروع (CAPS/<sha1>.png).
"""
import json, os, re, hashlib, html, datetime
from PIL import Image, ImageStat

B = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(B, "projects.json")
CAPS = os.environ.get("CAPS", "/workspace/cap/proj")
OUT = os.path.join(B, "index.html")
COV = os.path.join(B, "covers")
os.makedirs(COV, exist_ok=True)

ST = {"ok": "شغال", "wip": "بيتعمل", "wait": "مستني جيمي", "stop": "متوقف"}
GOOD_HOSTS = ("gamal215.github.io", "pages.dev", "itch.io")
BAD_HOSTS = ("orcid.org", "youtu.be", "youtube.com")

def esc(s):
    return html.escape(s, quote=True)

def shot(url):
    """مسار الغلاف لمشروع من لينكه، أو None لو مفيش لقطة صالحة."""
    k = hashlib.sha1(url.encode()).hexdigest()[:12]
    src = os.path.join(CAPS, k + ".png")
    if not os.path.exists(src):
        return None
    try:
        im = Image.open(src).convert("RGB")
    except Exception:
        return None
    if sum(ImageStat.Stat(im).stddev) / 3 < 4:   # صفحة فاضية
        return None
    w, h = im.size
    target = 16 / 9
    if w / h > target:                            # أعرض من اللازم: قص من الجنب
        nw = int(h * target); im = im.crop(((w - nw) // 2, 0, (w + nw) // 2, h))
    else:
        nh = int(w / target); im = im.crop((0, 0, w, min(h, nh)))
    out = os.path.join(COV, k + ".webp")
    im.resize((640, 360), Image.LANCZOS).save(out, "WEBP", quality=82, method=5)
    return "covers/" + k + ".webp"

def pick_cover(item):
    links = [u for u, _ in item["links"] if u.startswith("http") and not any(b in u for b in BAD_HOSTS)]
    for pref in (True, False):
        for u in links:
            if (any(h in u for h in GOOD_HOSTS)) != pref:
                continue
            p = shot(u)
            if p:
                return p
    return None

secs = json.load(open(DATA, encoding="utf-8"))
total = sum(len(s["items"]) for s in secs)
by_st = {k: sum(1 for s in secs for i in s["items"] if i["st"] == k) for k in ST}
today = datetime.date.today()
AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
             "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
date_ar = f"{today.day} {AR_MONTHS[today.month - 1]} {today.year}"

def card(i):
    cov = pick_cover(i)
    links = i["links"]
    primary = links[0] if links else None
    others = links[1:]
    host = re.sub(r'^https?://(www\.)?', '', primary[0]).split('/')[0] if primary else ""
    if cov:
        media = (f'<a class="cv" href="{esc(primary[0])}" target="_blank" rel="noopener">'
                 f'<img src="{cov}" alt="{esc(i["title"])}" loading="lazy" width="640" height="360"></a>')
    elif primary:
        media = (f'<a class="cv none" href="{esc(primary[0])}" target="_blank" rel="noopener">'
                 f'<span>{esc(host)}</span></a>')
    else:
        media = '<div class="cv none"><span>لسه مفيش لينك</span></div>'
    lk = "".join(f'<a class="ln" href="{esc(u)}" target="_blank" rel="noopener">{esc(t)} ↗</a>' for u, t in others)
    return (f'<article class="card {i["st"]}">{media}<div class="body">'
            f'<div class="top"><h3>{esc(i["title"])}</h3><span class="pill {i["st"]}">{esc(ST.get(i["st"], i["status"]))}</span></div>'
            f'<p>{esc(i["desc"])}</p><div class="lk">'
            + (f'<a class="go" href="{esc(primary[0])}" target="_blank" rel="noopener">{esc(primary[1])} ↗</a>' if primary else "")
            + lk + "</div></div></article>")

_chips = []
for _k, _v in [("all", "الكل")] + list(ST.items()):
    _cls = ' class="on"' if _k == "all" else ""
    _chips.append(f'<button data-f="{_k}"{_cls}>{_v}</button>')
chips = "".join(_chips)
stats = "".join(f'<span class="stat"><b>{n}</b> {ST[k]}</span>' for k, n in by_st.items() if n)
jump = "".join(f'<a href="#{s["id"]}">{esc(s["title"])}</a>' for s in secs)
sections = ""
for s in secs:
    n = len(s["items"])
    sections += (f'<section class="grp" id="{s["id"]}"><header><h2>{esc(s["title"])}</h2>'
                 f'<span class="sub">{esc(s["sub"])}</span><span class="n">{n}</span></header>'
                 f'<div class="grid">{"".join(card(i) for i in s["items"])}</div></section>')

page = f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>مشاريع جيمي — جمال أيمن</title>
<meta name="description" content="كل مشاريع جمال أيمن في صفحة واحدة: {total} مشروع — منصات تعليمية، روايات، ألعاب، قنوات، موسيقى وأدوات. أغلفة ولقطات حقيقية من كل موقع شغال.">
<meta name="theme-color" content="#fbf7ef">
<meta property="og:type" content="website">
<meta property="og:title" content="مشاريع جيمي — جمال أيمن">
<meta property="og:description" content="{total} مشروع في صفحة واحدة، بأغلفة حقيقية من كل موقع شغال.">
<meta property="og:url" content="https://gamal215.github.io/projects/">
<style>
*{{box-sizing:border-box}}
html{{-webkit-text-size-adjust:100%}}
body{{margin:0;background:#fbf7ef;color:#1d232e;font:16px/1.65 "Segoe UI",Tahoma,system-ui,sans-serif}}
a{{color:inherit;text-decoration:none}}
.wrap{{max-width:1180px;margin:0 auto;padding:0 16px}}
header.top{{padding:34px 0 14px}}
.kick{{font-size:12px;letter-spacing:.08em;color:#8a7f6a;margin:0 0 6px}}
h1{{font-size:clamp(26px,4vw,38px);margin:0 0 8px;letter-spacing:-.3px}}
.lead{{margin:0;color:#5d6672;font-size:.98rem;max-width:70ch}}
.stats{{display:flex;flex-wrap:wrap;gap:6px;margin:16px 0 0}}
.stat{{background:#fff;border:1px solid #e8e0d2;border-radius:999px;padding:4px 12px;font-size:.8rem;color:#4a5361}}
.stat b{{color:#1f6b4f}}
.bar{{position:sticky;top:0;z-index:20;background:rgba(251,247,239,.94);backdrop-filter:blur(8px);border-bottom:1px solid #e8e0d2;margin-top:18px}}
.bar .wrap{{display:flex;gap:10px;flex-wrap:wrap;align-items:center;padding:10px 16px}}
#q{{flex:1 1 220px;min-width:180px;padding:10px 14px;border:1px solid #e0d8c8;border-radius:10px;background:#fff;font:inherit;font-size:.92rem}}
.filters{{display:flex;gap:6px;flex-wrap:wrap}}
.filters button{{border:1px solid #e0d8c8;background:#fff;color:#4a5361;border-radius:999px;padding:6px 12px;font:inherit;font-size:.8rem;cursor:pointer}}
.filters button.on{{background:#1f6b4f;border-color:#1f6b4f;color:#fff;font-weight:700}}
.jump{{display:flex;gap:8px;flex-wrap:wrap;padding:12px 0 0}}
.jump a{{font-size:.8rem;color:#1f6b4f;background:#fff;border:1px solid #e8e0d2;border-radius:999px;padding:4px 11px}}
main{{padding:8px 0 40px}}
.grp{{margin-top:30px}}
.grp header{{display:flex;align-items:baseline;gap:10px;border-bottom:1px solid #e8e0d2;padding-bottom:7px}}
.grp h2{{font-size:1.25rem;margin:0}}
.grp .sub{{color:#8a7f6a;font-size:.82rem}}
.grp .n{{margin-inline-start:auto;color:#8a7f6a;font-size:.8rem}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px;margin-top:16px}}
.card{{display:flex;flex-direction:column;background:#fff;border:1px solid #e8e0d2;border-radius:14px;overflow:hidden;transition:transform .16s ease,box-shadow .16s ease}}
.card:hover{{transform:translateY(-3px);box-shadow:0 12px 26px rgba(29,35,46,.10)}}
.cv{{display:block;aspect-ratio:16/9;background:#efe9dd;overflow:hidden}}
.cv img{{width:100%;height:100%;object-fit:cover;display:block}}
.cv.none{{display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,#efe9dd,#e3dbc9)}}
.cv.none span{{font-size:.95rem;font-weight:700;color:#a99b80;direction:ltr;letter-spacing:.04em}}
.card .body{{padding:12px 14px 14px;display:flex;flex-direction:column;gap:8px;flex:1}}
.card .top{{display:flex;align-items:flex-start;gap:8px;justify-content:space-between}}
.card .top h3{{margin:0;font-size:1.02rem;line-height:1.35}}
.pill{{flex:none;font-size:.68rem;border-radius:999px;padding:2px 9px;white-space:nowrap}}
.pill.ok{{background:#e7f4ec;color:#1f6b4f}}
.pill.wip{{background:#fdf2dc;color:#8a6a1f}}
.pill.wait{{background:#e9eefb;color:#3a4a8a}}
.pill.stop{{background:#f3e9e9;color:#8a3a3a}}
.card p{{margin:0;color:#5d6672;font-size:.87rem;line-height:1.55}}
.lk{{margin-top:auto;display:flex;gap:8px;flex-wrap:wrap;align-items:center;padding-top:4px}}
.go{{background:#1f6b4f;color:#fff;border-radius:8px;padding:6px 12px;font-size:.8rem;font-weight:700}}
.ln{{color:#1f6b4f;font-size:.78rem}}
footer{{border-top:1px solid #e8e0d2;padding:22px 0 34px;color:#8a7f6a;font-size:.82rem}}
footer .row{{display:flex;gap:14px;flex-wrap:wrap;align-items:center}}
footer a{{color:#1f6b4f}}
#hint{{display:none;color:#8a7f6a;padding:22px 0}}
@media(max-width:520px){{.grid{{grid-template-columns:1fr}}}}
</style>
</head>
<body>
<div class="wrap">
<header class="top">
<p class="kick">جمال أيمن · ورشة واحدة</p>
<h1>مشاريع جيمي</h1>
<p class="lead">كل حاجة شغال عليها جمال أيمن في مكان واحد: منصات تعليمية، روايات، ألعاب، قنوات، موسيقى وأدوات. كل كارت بلقطة حقيقية من المشروع نفسه، والحالة مكتوبة زي ما هي.</p>
<div class="stats"><span class="stat"><b>{total}</b> مشروع</span>{stats}</div>
</header>
</div>
<div class="bar"><div class="wrap">
<input id="q" type="search" placeholder="دوّر على مشروع… (اسم أو كلمة)" aria-label="بحث في المشاريع">
<div class="filters" id="filters">{chips}</div>
</div></div>
<div class="wrap"><nav class="jump">{jump}</nav></div>
<main class="wrap">
<p id="hint">مفيش نتايج. جرّب كلمة تانية.</p>
{sections}
</main>
<footer><div class="wrap row">
<span>© جمال أيمن ٢٠٢٦</span>
<span>آخر تحديث: {date_ar}</span>
<a href="https://gamal215.github.io/games/">دُكّان — الألعاب ←</a>
<a href="https://gamal215.github.io/">الصفحة الرئيسية</a>
</div></footer>
<script>
(function(){{
  var q=document.getElementById('q'),hint=document.getElementById('hint'),fs=document.getElementById('filters');
  var cards=[].slice.call(document.querySelectorAll('.card')),grps=[].slice.call(document.querySelectorAll('.grp'));
  var f='all';
  function apply(){{
    var t=q.value.trim().toLowerCase(),shown=0;
    cards.forEach(function(c){{
      var okF=(f==='all')||c.classList.contains(f);
      var okT=!t||c.textContent.toLowerCase().indexOf(t)>-1;
      var show=okF&&okT;c.style.display=show?'':'none';if(show)shown++;
    }});
    grps.forEach(function(g){{
      var any=[].slice.call(g.querySelectorAll('.card')).some(function(c){{return c.style.display!=='none';}});
      g.style.display=any?'':'none';
    }});
    hint.style.display=shown?'none':'block';
  }}
  q.addEventListener('input',apply);
  fs.addEventListener('click',function(e){{
    var b=e.target.closest('button');if(!b)return;
    [].slice.call(fs.children).forEach(function(x){{x.classList.toggle('on',x===b);}});
    f=b.getAttribute('data-f');apply();
  }});
}})();
</script>
</body>
</html>
"""
open(OUT, "w", encoding="utf-8").write(page)
print("items", total, by_st, "->", OUT, os.path.getsize(OUT), "bytes")
print("covers", len([f for f in os.listdir(COV) if f.endswith('.webp')]))
