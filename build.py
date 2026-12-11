#!/usr/bin/env python3
"""Static site generator for NYE in Gold Coast.

Edit data/events.json (and the CONFIG block below), then run:
    python3 build.py
The complete site is written to ./docs, which Vercel serves as-is (see vercel.json).
"""
import hashlib
import json
import re
import shutil
from datetime import date
from html import escape
from pathlib import Path

# --------------------------------------------------------------------------------------
# CONFIG: change these before going live
# --------------------------------------------------------------------------------------
CONFIG = {
    "site_name": "NYE in Gold Coast",
    "site_url": "https://nyeingoldcoast.com",   # your live domain, no trailing slash
    "contact_email": "aj@metatapdigital.com",
    "listing_price": 450,                        # AUD, + GST
    "top6_price": 1950,                          # AUD, + GST, Top 6 featured placement
    # Listing submissions are emailed to contact_email via FormSubmit (no account needed;
    # the first submission sends a one-time activation email to that inbox).
    "form_endpoint": "https://formsubmit.co/ajax/aj@metatapdigital.com",
    # Stripe Payment Link (or similar) for the $450 + GST listing fee. While it still contains
    # "YOUR_", submitters see a thank-you message and you email them an invoice instead.
    "payment_link": "https://buy.stripe.com/YOUR_PAYMENT_LINK",
    "year": 2026,
    "next_year": 2027,
}

ROOT = Path(__file__).parent
OUT = ROOT / "docs"
EVENTS = json.loads((ROOT / "data" / "events.json").read_text())
TODAY = date.today().isoformat()
Y, NY = CONFIG["year"], CONFIG["next_year"]
URL = CONFIG["site_url"]
P = CONFIG["listing_price"]
T6 = f"{CONFIG['top6_price']:,}"
# Content hashes for cache busting: the CSS/JS URLs change whenever the files do.
VER = {f: hashlib.md5((ROOT / "src" / f).read_bytes()).hexdigest()[:10] for f in ("style.css", "main.js")}

CATEGORY_LABELS = {
    "party": "Parties",
    "dining": "Dinners",
    "fine-dining": "Fine dining",
    "cruise": "Cruises",
    "rooftop": "Rooftops",
    "beachfront": "Beachfront",
    "broadwater": "Broadwater & marina",
    "family": "Family-friendly",
    "budget": "Under $200",
    "vantage": "Fireworks events",
    "free": "Free",
}
AREAS = sorted({e["area"] for e in EVENTS})

NAV = [
    ("/#directory", "Events"),
    ("/new-years-eve-dinner-gold-coast/", "Dinners"),
    ("/new-years-eve-cruises-gold-coast/", "Cruises"),
    ("/new-years-eve-parties-gold-coast/", "Parties"),
    ("/gold-coast-fireworks-locations/", "Fireworks"),
    ("/plan-your-night/", "Plan"),
]

# Photography: Wikimedia Commons, freely licensed. Resized to WebP in src/img.
_KGBO = {"credit": "Kgbo", "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/"}
PHOTOS = {
    "gold": {
        "file": "surfers-gold-2019", "w": 1920, "h": 1440, **_KGBO,
        "alt": "Gold fireworks over the ocean at Surfers Paradise on New Year's Eve, with the lit-up towers and a crowd on the beach",
        "source": "https://commons.wikimedia.org/wiki/File:NYE_Fireworks_at_Surfers_Paradise_Beach,_Australia,_2019,_05.jpg",
    },
    "green": {
        "file": "surfers-green-2019", "w": 1920, "h": 1440, **_KGBO,
        "alt": "Fireworks bursting over Surfers Paradise beach at night, with people watching from the sand",
        "source": "https://commons.wikimedia.org/wiki/File:NYE_Fireworks_at_Surfers_Paradise_Beach,_Australia,_2019,_01.jpg",
    },
    "red": {
        "file": "surfers-red-2019", "w": 1920, "h": 1440, **_KGBO,
        "alt": "Red fireworks reflected in the surf at Surfers Paradise, with the skyline behind",
        "source": "https://commons.wikimedia.org/wiki/File:NYE_Fireworks_at_Surfers_Paradise_Beach,_Australia,_2019,_04.jpg",
    },
    "blue": {
        "file": "surfers-blue-2019", "w": 1920, "h": 1440, **_KGBO,
        "alt": "Blue fireworks over the beach at Surfers Paradise on New Year's Eve, reflected on the wet sand",
        "source": "https://commons.wikimedia.org/wiki/File:NYE_Fireworks_at_Surfers_Paradise_Beach,_Australia,_2019,_03.jpg",
    },
}
CAT_PHOTO = {"cruise": "blue", "broadwater": "blue", "dining": "green", "fine-dining": "green", "party": "red",
             "rooftop": "red", "vantage": "gold", "family": "gold"}


def j(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1).replace("</", "<\\/")


def money(n):
    return "Free" if n == 0 else f"${n:,.0f}"


def icon(name):
    return f'<i class="ph ph-{name}" aria-hidden="true"></i>'


ARROW = icon("arrow-right")


def img(key, cls="", sizes="100vw", eager=False):
    p = PHOTOS[key]
    f = p["file"]
    load = 'fetchpriority="high" loading="eager"' if eager else 'loading="lazy" decoding="async"'
    return (f'<img class="{cls}" src="/img/{f}-1920.webp" srcset="/img/{f}-960.webp 960w, /img/{f}-1920.webp 1920w" '
            f'sizes="{sizes}" width="{p["w"]}" height="{p["h"]}" alt="{escape(p["alt"])}" {load}>')


def preload(key):
    f = PHOTOS[key]["file"]
    return (f'<link rel="preload" as="image" href="/img/{f}-1920.webp" '
            f'imagesrcset="/img/{f}-960.webp 960w, /img/{f}-1920.webp 1920w" imagesizes="100vw">')


def words(text, accent=None, start=0):
    """Wrap each word for the staggered headline reveal. `accent` words get the gold colour."""
    out, i = [], start
    for w in text.split():
        cls = ' class="accent"' if accent and w in accent else ""
        out.append(f'<span class="w"><span{cls} style="--i:{i}">{escape(w)}</span></span>')
        i += 1
    return " ".join(out)


def countdown(size="lg", label=None):
    units = [("d", "days"), ("h", "hrs"), ("m", "min"), ("s", "sec")]
    inner = "".join(
        f'<div class="cd-u"><span class="cd-n" data-u="{k}">00</span><span class="cd-l">{v}</span></div>'
        for k, v in units
    )
    lab = f'<p class="cd-cap">{label}</p>' if label else ""
    return (f'<div class="cd cd--{size}"><div class="cd-row" data-countdown role="timer" '
            f'aria-label="Countdown to midnight, New Year\'s Eve {Y} on the Gold Coast">{inner}</div>{lab}</div>')


def deadline():
    return f'<p class="cd-deadline">{icon("clock")} Midnight AEST, Thursday 31 December {Y}</p>'


def loc_of(e):
    return e["suburb"] if e["suburb"] in e["area"] else f'{e["suburb"]}, {e["area"]}'


def photo_for(e):
    return next((CAT_PHOTO[c] for c in e["categories"] if c in CAT_PHOTO), "gold")


# --------------------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------------------
def layout(path, title, description, body, schema=None, og_type="website", active=None, head_extra="", og_image=None):
    canonical = URL + path
    schemas = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": CONFIG["site_name"],
            "url": URL + "/",
            "potentialAction": {
                "@type": "SearchAction",
                "target": URL + "/?q={search_term_string}#directory",
                "query-input": "required name=search_term_string",
            },
        }
    ] if path == "/" else []
    schemas += schema or []
    cur = ' aria-current="page"'
    nav = "".join(f'<li><a href="{h}"{cur if h == (active or path) else ""}>{t}</a></li>' for h, t in NAV)
    ld = "".join(f'<script type="application/ld+json">{j(s)}</script>' for s in schemas)
    og = og_image or f"{URL}/og.jpg"
    credits = " ".join(
        f'<a href="{p["source"]}" rel="noopener" target="_blank">Photo: {escape(p["credit"])}</a> '
        f'(<a href="{p["license_url"]}" rel="noopener license" target="_blank">{p["license"]}</a>), resized.'
        for p in PHOTOS.values()
    )
    return f"""<!doctype html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="geo.region" content="AU-QLD"><meta name="geo.placename" content="Gold Coast">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{CONFIG['site_name']}">
<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{canonical}"><meta property="og:image" content="{og}"><meta property="og:locale" content="en_AU">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{og}">
<meta name="theme-color" content="#080a10">
<script>document.documentElement.classList.add("js")</script>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&family=Geist:wght@400..600&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://unpkg.com/@phosphor-icons/web@2.1.1/src/regular/style.css">
{head_extra}
<link rel="stylesheet" href="/style.css?v={VER['style.css']}">
{ld}
<script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
<script defer src="/_vercel/insights/script.js"></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav" data-nav><div class="wrap nav-in">
<a class="logo" href="/" aria-label="NYE in Gold Coast, home">NYE <span>in</span> Gold Coast</a>
<nav aria-label="Main"><ul id="menu">{nav}</ul></nav>
<a class="btn btn-gold btn-sm nav-cta" href="/list-your-event/">List your event</a>
<button class="menu-btn" aria-label="Open menu" aria-expanded="false" aria-controls="menu">{icon("list")}</button>
</div></header>
<main id="main">
<div class="nav-sentinel" aria-hidden="true"></div>
{body}
</main>
<footer class="foot"><div class="wrap">
<div class="foot-grid">
<div class="foot-brand"><a class="logo" href="/">NYE <span>in</span> Gold Coast</a>
<p>The independent guide to New Year's Eve {Y} on the Gold Coast: free beach fireworks, Broadwater cruises, dinners and parties in one place.</p>
{countdown("sm")}</div>
<div><h2 class="foot-h">Explore</h2><ul>
<li><a href="/#directory">All NYE events</a></li><li><a href="/new-years-eve-dinner-gold-coast/">NYE dinners</a></li>
<li><a href="/new-years-eve-cruises-gold-coast/">NYE cruises</a></li><li><a href="/new-years-eve-parties-gold-coast/">NYE parties</a></li>
<li><a href="/family-new-years-eve-gold-coast/">Family NYE</a></li></ul></div>
<div><h2 class="foot-h">Plan</h2><ul>
<li><a href="/gold-coast-fireworks-locations/">Fireworks locations map</a></li><li><a href="/plan-your-night/">Fireworks times</a></li>
<li><a href="/plan-your-night/#transport">Transport</a></li><li><a href="/#faq">FAQ</a></li></ul></div>
<div><h2 class="foot-h">Venues</h2><ul>
<li><a href="/list-your-event/">List your event, ${P} + GST</a></li>
<li><a href="/about/">About NYE in Gold Coast</a></li>
<li><a href="mailto:{CONFIG['contact_email']}">{CONFIG['contact_email']}</a></li></ul></div>
</div>
<p class="fine">NYE in Gold Coast is an independent guide and is not affiliated with the City of Gold Coast, Destination Gold Coast or any official New Year's Eve event. Prices and details are supplied by venues or based on published information and may change. Prices marked 2025 are last year's and are a guide only. Always confirm with the venue before booking. We acknowledge the Kombumerri people and the Yugambeh Language Region, Traditional Custodians of the land and waters of the Gold Coast. © {Y} {CONFIG['site_name']}.</p>
<p class="fine credits">Photography via Wikimedia Commons. {credits}</p>
</div></footer>
<div class="grain" aria-hidden="true"></div>
<script src="/main.js?v={VER['main.js']}" defer></script>
</body>
</html>"""


def hero(photo, h1, sub, ctas, aside="", kind="full", crumbs="", pos="center"):
    return f"""<section class="hero hero--{kind}" data-hero style="--pos:{pos}">
<div class="hero-media">{img(photo, "hero-img", eager=True)}</div>
<canvas class="fx" data-fireworks aria-hidden="true"></canvas>
<div class="hero-shade" aria-hidden="true"></div>
<div class="wrap hero-grid">
<div class="hero-copy">{crumbs}<h1>{h1}</h1><p class="hero-sub reveal" style="--i:6">{sub}</p>
<div class="hero-ctas reveal" style="--i:7">{ctas}</div></div>
{f'<div class="hero-aside reveal" style="--i:8">{aside}</div>' if aside else ''}
</div></section>"""


# --------------------------------------------------------------------------------------
# Components
# --------------------------------------------------------------------------------------
def card(e, i):
    cats = " ".join(e["categories"])
    search = " ".join([e["name"], e["venue"], e["suburb"], e["area"], " ".join(e["categories"]), e["blurb"]]).lower()
    tags = "".join(f"<li>{CATEGORY_LABELS.get(c, c)}</li>" for c in e["categories"][:2])
    price = e.get("price_from")
    price_html = (
        "<b>Free</b><span>see details</span>" if price == 0
        else f"<b>{money(price)}</b><span>from, per person</span>" if price
        else "<b>TBA</b><span>see venue</span>"
    )
    rank = 2 if e.get("priority") else 1 if e.get("featured") else 0
    label = '<span class="ev-feat ev-prio">Priority</span>' if e.get("priority") else '<span class="ev-feat">Featured</span>' if e.get("featured") else ""
    return f"""<article class="ev reveal{' is-prio' if e.get('priority') else ' is-feat' if e.get('featured') else ''}" style="--i:{i % 6};view-transition-name:ev-{e['slug']}" data-cats="{cats}" data-area="{escape(e['area'])}" data-price="{price if price is not None else ''}" data-featured="{rank}" data-order="{i}" data-search="{escape(search)}">
<div class="ev-top"><span class="ev-loc">{icon("map-pin")} {escape(loc_of(e))}</span>{label}</div>
<h3><a class="ev-link" href="/events/{e['slug']}/">{escape(e['name'])}</a></h3>
<p>{escape(e['blurb'])}</p>
<ul class="ev-tags"><li class="ev-fw">{icon("sparkle")} {escape(e['fireworks'])}</li>{tags}</ul>
<div class="ev-foot"><div class="ev-price">{price_html}</div>
<a class="btn btn-gold btn-sm ev-book" href="{e['url']}" target="_blank" rel="noopener sponsored">Book {icon("arrow-up-right")}</a></div>
</article>"""


def directory(events, heading, sub, show_filters=True, anchor="directory"):
    used = []
    for e in events:
        for c in e["categories"]:
            if c not in used:
                used.append(c)
    order = [c for c in CATEGORY_LABELS if c in used] + [c for c in used if c not in CATEGORY_LABELS]
    chips = '<button class="chip" data-cat="all" aria-pressed="true">All</button>' + "".join(
        f'<button class="chip" data-cat="{c}" aria-pressed="false">{CATEGORY_LABELS.get(c, c.title())}</button>' for c in order
    )
    areas = '<option value="all">All areas</option>' + "".join(
        f'<option>{escape(a)}</option>' for a in AREAS if any(e["area"] == a for e in events)
    )
    filters = f"""<div class="dir-tools">
<label class="search">{icon("magnifying-glass")}<span class="sr">Search events</span><input id="q" type="search" placeholder="Search venue, suburb or vibe" autocomplete="off"></label>
<label class="sel"><span class="sr">Filter by area</span><select id="area">{areas}</select>{icon("caret-down")}</label>
<label class="sel"><span class="sr">Sort</span><select id="sort"><option value="featured">Featured first</option><option value="low">Price, low to high</option><option value="high">Price, high to low</option></select>{icon("caret-down")}</label>
</div>
<div class="chips" role="group" aria-label="Filter by type">{chips}</div>
<p class="count" aria-live="polite"></p>""" if show_filters else ""
    cards = "".join(card(e, i) for i, e in enumerate(events))
    return f"""<section class="sec" id="{anchor}" data-directory><div class="wrap">
<div class="sec-head split"><h2 class="reveal">{heading}</h2><p class="reveal" style="--i:1">{sub}</p></div>
{filters}
<div class="ev-grid">{cards}</div>
<p class="empty">No events match that search. Try another filter, or <a href="/list-your-event/">list yours</a>.</p>
</div></section>"""


def list_band():
    return f"""<section class="sec sec--tight"><div class="wrap"><div class="band reveal">
<div><h2>Selling NYE tickets on the Gold Coast?</h2><p>October to December is when locals and holidaymakers plan their Gold Coast New Year's Eve. Be in front of them for ${P} + GST, no commission.</p></div>
<a class="btn btn-ink" href="/list-your-event/">List your event {ARROW}</a></div></div></section>"""


def item_list(events, name):
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": name,
        "numberOfItems": len(events),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{URL}/events/{e['slug']}/", "name": e["name"]}
            for i, e in enumerate(events)
        ],
    }


def breadcrumbs(*pairs):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": URL + p} for i, (n, p) in enumerate(pairs)
        ],
    }


def crumb_html(*pairs):
    parts = [f'<a href="{p}">{escape(n)}</a>' for n, p in pairs[:-1]] + [f'<span aria-current="page">{escape(pairs[-1][0])}</span>']
    return f'<nav class="crumbs reveal" aria-label="Breadcrumb">{" / ".join(parts)}</nav>'


# --------------------------------------------------------------------------------------
# Content: FAQ, timeline, fireworks locations
# --------------------------------------------------------------------------------------
FAQ = [
    (f"What time are the Gold Coast New Year's Eve fireworks in {Y}?",
     f"On Thursday 31 December {Y} the City of Gold Coast normally runs two free beach displays: an early family show and a midnight show. In 2025 Surfers Paradise and Broadbeach (Kurrawa Park) had fireworks at 8pm and midnight, Coolangatta at 9pm and midnight, Broadwater Parklands and Coomera at 8pm, Varsity Lakes at 8:30pm and Paradise Point at 9pm. The {Y} program is usually confirmed in December, so check the council's website closer to the night."),
    ("Where is the best place to watch the fireworks on the Gold Coast?",
     "Surfers Paradise beach is the main event, with the biggest crowd and both shows. Kurrawa Park in Broadbeach has more room to spread out, and Coolangatta Beach is the relaxed southern option. For families, the 8pm shows at Broadwater Parklands, Coomera, Varsity Lakes and Paradise Point are quieter and end early. For a guaranteed view without a crowd, book a beachfront bar, a rooftop like SkyPoint or a Broadwater cruise."),
    ("Are the Gold Coast NYE fireworks free?",
     "Yes. All of the City of Gold Coast fireworks on the beaches and in the parklands are free and you don't need a ticket. Just turn up early to get a good spot. Some private venues, such as Southport Sharks, La Luna Beach Club and InterContinental Sanctuary Cove, run their own displays too."),
    ("How much does a New Year's Eve cruise on the Gold Coast cost?",
     "Broadwater NYE cruises are good value. In 2025 family cruises started from about $89 per child and $169 per adult, while adults-only midnight party cruises ran from about $179 to $400 per person. Sea World Cruises has already published $269 per adult for 2026, including a 4-hour drinks package. See our <a href=\"/new-years-eve-cruises-gold-coast/\">Gold Coast NYE cruises</a> list."),
    ("Where can I have dinner on New Year's Eve on the Gold Coast?",
     "Popular NYE dinners include Haven and LiTO at Mondrian and Rick Shores in Burleigh Heads, MĀRE in Main Beach, Norté in Mermaid Beach, T'ang Court at The Langham and Nineteen at The Star. Prices in 2025 ranged from about $99 for an early banquet to $550 for an all-inclusive seafood dinner. Early sittings are cheaper and suit families. See our <a href=\"/new-years-eve-dinner-gold-coast/\">NYE dinners on the Gold Coast</a> list."),
    ("What time should I arrive for the beach fireworks?",
     "For the midnight show at Surfers Paradise, the beach fills through the evening, so aim to arrive by about 9pm for a good spot on the sand. For the 8pm family shows, arrive in the late afternoon and make a picnic of it. Kurrawa Park and Coolangatta are usually easier to find space at."),
    ("Is public transport free on New Year's Eve on the Gold Coast?",
     "In 2025 the Queensland Government made all Translink public transport free from 8pm on New Year's Eve until 5:30am on New Year's Day, with 50 cent fares at other times. G:link trams ran every 7 to 8 minutes through the night and extra buses ran across the city. Check translink.com.au for the 2026 arrangements before you go."),
    ("Can I drink alcohol on the beach on New Year's Eve?",
     "No. Drinking alcohol in public places, including Gold Coast beaches, foreshores and parks, is generally against the law in Queensland, and police are out in force on New Year's Eve. Council family events such as New Year's Eve by the Sea at Broadwater Parklands are alcohol-free. If you want a drink with the fireworks, book a licensed beachfront bar, restaurant or cruise. Glass is not allowed on the beach."),
    ("What are the best family-friendly NYE options on the Gold Coast?",
     "The early 8pm fireworks at Surfers Paradise, Kurrawa Park, Broadwater Parklands and Coomera are made for kids. Free community events with rides, food trucks and entertainment run at Broadwater Parklands, Coomera, Varsity Lakes, Paradise Point, Miami and Robina Town Centre. Spirit of Gold Coast runs a family cruise for the 8pm show, and several restaurants offer early sittings with child pricing."),
    ("Is NYE in Gold Coast the official Gold Coast New Year's Eve website?",
     "No. NYE in Gold Coast is an independent guide and event directory. The free fireworks are run by the City of Gold Coast. We bring together the official fireworks information and bookable dinners, cruises and parties so you can plan the whole night in one place."),
    ("How do I list my New Year's Eve event on NYE in Gold Coast?",
     f"It's a one-off ${P} + GST fee with no commission, or ${T6} + GST for a Top 6 featured spot. Your event gets its own optimised page, a place in our directory and category pages, and a direct link to your booking page. <a href=\"/list-your-event/\">List your event here</a>."),
    ("Why does Coolangatta celebrate New Year an hour after Tweed Heads?",
     "Queensland doesn't use daylight saving, but New South Wales does. Tweed Heads, just over the border from Coolangatta, reaches midnight at 11pm Queensland time. The Gold Coast's own midnight fireworks run at midnight Queensland time (AEST)."),
]


def faq_block(items, heading, sub):
    qs = "".join(
        f'<details class="reveal" style="--i:{i % 6}"><summary>{escape(q)}{icon("plus")}</summary><div class="ans"><p>{a}</p></div></details>'
        for i, (q, a) in enumerate(items)
    )
    return f"""<section class="sec" id="faq"><div class="wrap faq-grid">
<div class="faq-side"><h2 class="reveal">{heading}</h2><p class="reveal" style="--i:1">{sub}</p></div>
<div class="faq">{qs}</div></div></section>"""


def faq_schema(items):
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items
        ],
    }


# (label, description, sky 0 day / 1 dusk / 2 night / 3 midnight, burst: "", "family", "midnight")
# Times follow the City of Gold Coast's 2025 program; the 2026 program is confirmed in December.
TIMELINE = [
    ("Afternoon", "Families head to the beach and parklands. Free community events at Broadwater Parklands, Miami and Robina start from about 4pm.", 0, ""),
    ("5pm to 6pm", "Entertainment starts at Paradise Point, Varsity Lakes and Coomera. Early dinner sittings begin across the coast.", 1, ""),
    ("Around 6pm", "In recent years The Esplanade and Orchid Avenue in Surfers Paradise closed to traffic from 6pm and became pedestrian zones.", 1, ""),
    ("8:00pm", "Family fireworks at Surfers Paradise, Kurrawa Park Broadbeach, Broadwater Parklands and Coomera (2025 times). Miami's Thorn Park also lists 8pm beach fireworks for 2026.", 2, "family"),
    ("8:30pm to 9pm", "Fireworks at Varsity Lakes (8:30pm), then Coolangatta, Paradise Point and Southport Sharks (9pm). In 2025 public transport became free from 8pm.", 2, "family"),
    ("Late evening", "Parties, rooftops and cruises are in full swing. The beach at Surfers Paradise fills up for the main show.", 2, ""),
    ("Midnight", f"Midnight fireworks at Surfers Paradise, Kurrawa Park and Coolangatta, plus private displays at The Star, Main Beach marina and Sanctuary Cove, to welcome {NY}.", 3, "midnight"),
    ("After midnight", "G:link and extra buses run through the night. In 2025 free travel ran until 5:30am. Allow time for queues.", 2, ""),
]


def night_story(heading, sub):
    steps = "".join(
        f'<li class="step" data-step data-sky="{sky}" data-burst="{burst}" data-clock="{escape(t)}"><h3>{escape(t)}</h3><p>{escape(d)}</p></li>'
        for t, d, sky, burst in TIMELINE
    )
    return f"""<section class="sec night" id="night"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">{heading}</h2><p class="reveal" style="--i:1">{sub}</p></div>
<div class="night-grid">
<div class="stage" aria-hidden="true">
<div class="sky sky-0"></div><div class="sky sky-1"></div><div class="sky sky-2"></div><div class="sky sky-3"></div>
<canvas class="fx" data-fireworks="story"></canvas>
<div class="stage-clock" data-stage-clock>Afternoon</div>
<div class="stage-water"></div>
</div>
<ol class="steps">{steps}</ol>
</div></div></section>"""


# name, area, fireworks, entry type, note, lat, lng (OpenStreetMap)
VANTAGE = [
    ("Surfers Paradise Foreshore", "Surfers Paradise", "8pm and midnight over the ocean", "free", "The main event and the biggest crowd. G:link to Cypress Ave, Cavill Ave or Surfers Paradise", -28.0018, 153.4317),
    ("Kurrawa Park and beachfront", "Broadbeach", "8pm and midnight", "free", "More room to spread out. G:link to Broadbeach North or South", -28.0284, 153.4345),
    ("Coolangatta Beach", "Coolangatta", "9pm and midnight (QLD time)", "free", "Relaxed southern option. Tweed Heads (NSW) is an hour ahead", -28.1659, 153.5384),
    ("Broadwater Parklands (The Great Lawn)", "Southport", "8pm over the Broadwater", "af", "Alcohol-free family event with bands and food trucks from 4pm", -27.9661, 153.4173),
    ("Paradise Point Parklands", "Paradise Point", "9pm", "free", "Local Broadwater favourite. Entertainment from 5pm", -27.8845, 153.3985),
    ("Coomera Sports Park", "Coomera", "8pm", "free", "Park and Ride shuttle from Dreamworld in 2025", -27.8643, 153.3227),
    ("Lake Orr waterfront", "Varsity Lakes", "8:30pm over the lake", "free", "New Year's Eve by the Lake. Family event from 5:30pm", -28.0772, 153.4189),
    ("Thorn Park", "Miami", "8pm beach fireworks", "free", "Miami Twilight NYE, 4pm to 8pm (2026 listing)", -28.0648, 153.4434),
    ("The Promenade, Robina Town Centre", "Robina", "Around 8pm (check time)", "free", "Carnival rides and family entertainment", -28.0774, 153.3853),
    ("Southport Sharks oval", "Southport", "9pm and midnight", "free", "The club's own display. Seafood buffet is ticketed", -27.9556, 153.3849),
    ("SkyPoint, Level 77 Q1", "Surfers Paradise", "From 230m up", "paid", "Ticketed party. NYE Climb from $179 for 2026", -28.0063, 153.4297),
    ("On the Broadwater", "Southport to Main Beach", "From the water", "paid", "Book a cruise for 8pm or midnight", -27.9640, 153.4225),
]
PILL = {
    "free": ("Free", "free"),
    "af": ("Free, alcohol-free", "free"),
    "free-t": ("Free, ticketed", "free"),
    "paid": ("Paid ticket", "paid"),
    "check": ("Check entry", "check"),
}


def pill(t):
    label, cls = PILL[t]
    return f'<span class="pill pill--{cls}">{label}</span>'


# --------------------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------------------
def marquee():
    links = "".join(
        f'<a href="/?area={escape(a)}#directory">{escape(a)}</a>{icon("sparkle")}' for a in AREAS
    )
    dup = re.sub(r'<a ', '<a tabindex="-1" ', links)
    return f"""<nav class="marquee" aria-label="Browse events by area"><div class="mq-track">{links}</div><div class="mq-track" aria-hidden="true">{dup}</div></nav>"""


def priority_spotlight(prio):
    if not prio:
        return ""
    cells = ""
    for i, e in enumerate(prio[:3]):
        pf = e.get("price_from")
        price = "Free" if pf == 0 else f"From {money(pf)}" if pf else "See venue"
        inc = "".join(f"<li>{icon('check')}{escape(x)}</li>" for x in e["includes"][:3])
        cells += f"""<article class="pr pr-{i} reveal" style="--i:{i}">
<div class="pr-media">{img(photo_for(e), "", sizes="(max-width: 900px) 100vw, 60vw")}</div>
<div class="pr-copy">
<span class="pr-kicker">{icon("star")} Priority listing</span>
<h3><a href="/events/{e['slug']}/">{escape(e['name'])}</a></h3>
<p class="pr-loc">{icon("map-pin")} {escape(loc_of(e))} · {icon("sparkle")} {escape(e['fireworks'])}</p>
<p class="pr-blurb">{escape(e['blurb'])}</p>
<ul class="pr-inc">{inc}</ul>
<div class="pr-foot"><span class="pr-price">{price}<small>{escape(e['price_text'])}</small></span>
<span class="pr-ctas"><a class="btn btn-gold btn-sm" href="{e['url']}" target="_blank" rel="noopener sponsored">Book {icon("arrow-up-right")}</a><a class="btn btn-ghost btn-sm" href="/events/{e['slug']}/">Details</a></span></div>
</div></article>"""
    return f"""<section class="sec sec--prio" aria-labelledby="prio-h"><div class="wrap">
<div class="sec-head split"><h2 id="prio-h" class="reveal">Priority listings</h2><p class="reveal" style="--i:1">Hand-picked NYE {Y} events with tickets on sale now. Venues can <a href="/list-your-event/">claim a priority spot</a>.</p></div>
<div class="prio">{cells}</div></div></section>"""


def featured_rail(featured):
    if not featured:
        return ""
    cards = "".join(
        f"""<a class="rc reveal" style="--i:{i};--gx:{(i * 37) % 100}%;--gy:{(i * 53) % 100}%" href="/events/{e['slug']}/">
<span class="rc-loc">{icon("map-pin")} {escape(e['suburb'])}</span>
<h3>{escape(e['name'])}</h3>
<p>{escape(e['blurb'])}</p>
<span class="rc-foot"><span class="rc-price">{money(e['price_from']) if e.get('price_from') is not None else 'TBA'}</span><span class="rc-fw">{icon("sparkle")} {escape(e['fireworks'])}</span></span>
</a>""" for i, e in enumerate(featured)
    )
    return f"""<section class="sec sec--rail"><div class="wrap rail-head">
<h2 class="reveal">Featured this year</h2>
<div class="rail-btns"><button class="icon-btn" data-rail="-1" aria-label="Previous featured events">{icon("arrow-left")}</button><button class="icon-btn" data-rail="1" aria-label="Next featured events">{icon("arrow-right")}</button></div>
</div>
<div class="rail" data-rail-track tabindex="0" role="region" aria-label="Featured events">{cards}</div></section>"""


def bento():
    cells = [
        ("b-dinner", "green", "/new-years-eve-dinner-gold-coast/", "Dinners by the beach", "From early banquets to oceanfront seafood feasts at Burleigh and Main Beach.", "See dinners"),
        ("b-cruise", "blue", "/new-years-eve-cruises-gold-coast/", "Out on the Broadwater", "Family cruises for the 8pm show and adults-only party boats for midnight.", "See cruises"),
        ("b-party", "red", "/new-years-eve-parties-gold-coast/", "Parties and rooftops", "SkyPoint, Surfers Paradise beach clubs, Burleigh Pavilion and The Star.", "See parties"),
        ("b-family", None, "/family-new-years-eve-gold-coast/", "Home by ten", "8pm beach fireworks, free community events and early sittings.", "See family picks"),
    ]
    out = ""
    for i, (cls, photo, href, h, p, cta) in enumerate(cells):
        media = f'<div class="b-media">{img(photo, "", sizes="(max-width: 768px) 100vw, 50vw")}</div>' if photo else '<div class="b-glow" aria-hidden="true"></div>'
        out += f'<a class="b {cls} reveal" style="--i:{i}" href="{href}">{media}<div class="b-copy"><h3>{h}</h3><p>{p}</p><span class="b-go">{cta} {ARROW}</span></div></a>'
    return f"""<section class="sec"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">Pick your kind of night</h2><p class="reveal" style="--i:1">Four ways to see in {NY}, from a beachfront table to a picnic rug on the sand at Surfers Paradise.</p></div>
<div class="bento">{out}</div></div></section>"""


def vantage_teaser():
    rows = "".join(
        f'<li><div><b>{escape(n)}</b><span>{escape(a)}. {escape(v)}</span></div>{pill(t)}</li>' for n, a, v, t, note, *_ in VANTAGE[:6]
    )
    return f"""<section class="sec"><div class="wrap zig">
<figure class="zig-media reveal">{img("green", "", sizes="(max-width: 768px) 100vw, 50vw")}</figure>
<div class="zig-copy"><h2 class="reveal">Where to watch for free</h2>
<p class="reveal" style="--i:1">The City of Gold Coast puts on free fireworks from Coomera to Coolangatta. Here's where to set up, and when each show starts.</p>
<ul class="vlist reveal" style="--i:2">{rows}</ul>
<a class="btn btn-ghost reveal" style="--i:3" href="/gold-coast-fireworks-locations/">Open the fireworks map {ARROW}</a></div>
</div></section>"""


def quick_form(fid, heading, prices=False):
    """Short listing form: event URL, company, contact, email, phone. Sends by email or WhatsApp."""
    pkg = (f'<fieldset class="qf-pkg"><legend>Package</legend>'
           f'<label class="qf-opt"><input type="radio" name="package" value="Standard listing, ${P} + GST" checked>'
           f'<span><b>${P}</b><small>+ GST</small><em>Standard listing</em></span></label>'
           f'<label class="qf-opt qf-top6"><input type="radio" name="package" value="Top 6 featured, ${T6} + GST">'
           f'<span><b>${T6}</b><small>+ GST</small><em>Top 6 featured</em></span></label></fieldset>')
    sub = ('No commission. Live within one business day.' if prices
           else f'From ${P} + GST. No commission. Live within one business day.')
    return f"""<form class="listing qf" id="{fid}" data-endpoint="{CONFIG['form_endpoint']}" data-payment="{CONFIG['payment_link']}" data-email="{CONFIG['contact_email']}">
<div class="qf-head"><p class="qf-title" id="{fid}-title">{heading}</p><p class="qf-sub">{sub}</p></div>
{pkg}
<div class="fld full"><label for="{fid}-url">Event URL *</label><input id="{fid}-url" name="event_url" type="url" required placeholder="https://"></div>
<div class="fld full"><label for="{fid}-co">Company name *</label><input id="{fid}-co" name="company" required autocomplete="organization"></div>
<div class="fld full"><label for="{fid}-contact">Contact name *</label><input id="{fid}-contact" name="contact_name" required autocomplete="name"></div>
<div class="fld"><label for="{fid}-email">Email *</label><input id="{fid}-email" name="email" type="email" required autocomplete="email"></div>
<div class="fld"><label for="{fid}-phone">Phone *</label><input id="{fid}-phone" name="phone" type="tel" required autocomplete="tel"></div>
<input type="hidden" name="_subject" value="New NYE in Gold Coast listing request">
<input type="hidden" name="_template" value="table"><input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<div class="fld full"><button class="btn btn-gold" type="submit">Send my listing request {ARROW}</button>
<p class="form-status" aria-live="polite"></p></div>
</form>"""


def page_home():
    prio = [e for e in EVENTS if e.get("priority")]
    featured = [e for e in EVENTS if e.get("featured") and not e.get("priority")]
    rest = [e for e in EVENTS if not e.get("featured") and not e.get("priority")]
    ordered = prio + featured + rest
    n = len(EVENTS)
    h1 = words("NYE in Gold Coast", start=0) + " " + words(str(Y), accent={str(Y)}, start=4)
    body = f"""
{hero("gold", h1, f"NYE in Gold Coast, sorted: {n} dinners, Broadwater cruises, parties and free beach fireworks for New Year's Eve on the Gold Coast. Compare and book direct.",
      f'<a class="btn btn-gold" href="#directory">Browse events {ARROW}</a><a class="btn btn-ghost" href="/gold-coast-fireworks-locations/">Fireworks locations</a></div>'
      f'<div><button type="button" class="list-pill" data-open-list>{icon("megaphone-simple")}<span>List your event <b>from ${P} + GST</b></span></button>',
      aside=countdown("lg") + deadline(), pos="35% 45%")}
<dialog class="list-modal" id="list-modal" aria-labelledby="hero-list-title">
<button type="button" class="list-close" data-close-list aria-label="Close">&times;</button>
{quick_form("hero-list", "List your NYE event")}
</dialog>
{marquee()}
{priority_spotlight(prio)}
{featured_rail(featured)}
{bento()}
{directory(ordered, f"Every Gold Coast NYE {Y} event", "Filter by type, area or budget. Every listing shows the price, what's included and which fireworks you'll see.")}
{night_story("The night, hour by hour", "Scroll through 31 December. Timings follow the City of Gold Coast's 2025 program and are confirmed in December. All times are Queensland time (AEST).")}
{vantage_teaser()}
{list_band()}
{faq_block(FAQ, "Questions, answered", "The things people ask most before the big night.")}
"""
    return layout(
        "/",
        f"NYE in Gold Coast {Y}: New Year's Eve Fireworks, Events & Dinners",
        f"NYE in Gold Coast {Y}: the live countdown, 8pm and midnight fireworks times and locations, plus {n} New Year's Eve dinners, Broadwater cruises, parties and free family events.",
        body,
        head_extra=preload("gold"),
        schema=[item_list(ordered, f"Gold Coast New Year's Eve {Y} events"), faq_schema(FAQ),
                {"@context": "https://schema.org", "@type": "Organization", "name": CONFIG["site_name"], "url": URL + "/",
                 "logo": URL + "/favicon.svg", "email": CONFIG["contact_email"]}],
    )


CATEGORY_PAGES = [
    {
        "path": "/new-years-eve-dinner-gold-coast/", "more": "Want to compare a dinner with a cruise or a party? Our {link} puts every option side by side.", "anchor": 1, "photo": "green", "pos": "35% 40%",
        "filter": lambda e: "dining" in e["categories"] or "fine-dining" in e["categories"],
        "title": f"NYE Dinner Gold Coast {Y}: New Year's Eve Restaurants & Set Menus",
        "h1": ("New Year's Eve dinners on the Gold Coast", None),
        "short": "Beachfront tables in Burleigh, Broadbeach and Main Beach, NYE set menus and early family sittings.",
        "desc": f"The best New Year's Eve dinners on the Gold Coast for {Y}: beachfront restaurants in Burleigh, Broadbeach and Main Beach, NYE set menus and early family sittings, with prices and booking links.",
        "intro": "A table with a view of the ocean or the Broadwater is the most relaxed way to see in the new year on the Gold Coast. Early sittings usually finish in time for the 8pm fireworks and suit families, while late sittings come with drinks packages that run past midnight.",
        "tips": ["Book early. Beachfront tables at Burleigh and Main Beach sell out by December.", "Early sittings ($99 to $220 in 2025) are the best value and often have child pricing.", "Check whether the restaurant can actually see a fireworks display. Burleigh had no council show in 2025.", "Use the free late-night public transport (offered in 2025) rather than driving."],
    },
    {
        "path": "/new-years-eve-cruises-gold-coast/", "more": "Not sold on the water? Browse {link}, from beachfront dinners to free fireworks on the sand.", "anchor": 2, "photo": "blue", "pos": "35% 40%",
        "filter": lambda e: "cruise" in e["categories"],
        "title": f"New Year's Eve Cruise Gold Coast {Y}: Broadwater Fireworks Cruises",
        "h1": ("Gold Coast New Year's Eve cruises", None),
        "short": "Family cruises for the 8pm show and adults-only party boats for midnight on the Broadwater.",
        "desc": f"Compare New Year's Eve cruises on the Gold Coast Broadwater for {Y}: family fireworks cruises for 8pm and adults-only midnight party boats from Southport, Surfers Paradise and Main Beach.",
        "intro": "The Broadwater is calm, sheltered and close to the fireworks, which makes a cruise one of the best ways to see in the new year on the Gold Coast. You can choose an early family cruise for the 8pm show or an adults-only party boat with drinks and canapés for midnight.",
        "tips": ["Choose your show: family cruises are timed for 8pm, party cruises for midnight.", "Check where you board. Departures are from Southport, Surfers Paradise and Main Beach.", "Most midnight cruises are 18+ and need photo ID.", "Cruises sell out. YOT Club's 2025 White Party sold out before the night."],
    },
    {
        "path": "/new-years-eve-parties-gold-coast/", "more": "Looking for something calmer? The {link} also covers dinners, cruises and family picks.", "anchor": 3, "photo": "red", "pos": "30% 45%",
        "filter": lambda e: "party" in e["categories"] or "rooftop" in e["categories"],
        "title": f"NYE Parties Gold Coast {Y}: Best New Year's Eve Parties & Rooftops",
        "h1": ("The best New Year's Eve parties on the Gold Coast", None),
        "short": "SkyPoint, Surfers Paradise beach clubs, rooftops, Burleigh Pavilion and The Star, with prices and tickets.",
        "desc": f"The Gold Coast's best New Year's Eve parties for {Y}: SkyPoint, Surfers Paradise beach clubs, rooftops, Burleigh Pavilion and The Star, with prices, inclusions and tickets.",
        "intro": "From Level 77 of Q1 to the beach bars of Burleigh and Kirra, these are the best NYE parties on the Gold Coast. Surfers Paradise has the most choice within walking distance of the midnight fireworks, while Burleigh and Mermaid Beach lean to rooftops and beach clubs.",
        "tips": ["First-release tickets are the cheapest, so buy early.", "Check whether drinks are included or pay as you go.", "Most parties are 18+, and Surfers Paradise and Broadbeach venues scan ID late at night.", "If the fireworks matter, pick a venue near Surfers Paradise, Broadbeach or Coolangatta."],
    },
    {
        "path": "/family-new-years-eve-gold-coast/", "more": "For grown-up plans after the kids are asleep, see all the {link} in one place.", "anchor": 4, "photo": "gold", "pos": "35% 45%",
        "filter": lambda e: "family" in e["categories"] or "vantage" in e["categories"],
        "title": f"Family New Year's Eve Gold Coast {Y}: Kid-Friendly NYE & 8pm Fireworks",
        "h1": ("Family-friendly New Year's Eve on the Gold Coast", None),
        "short": "Free 8pm fireworks, alcohol-free community events, family cruises and early sittings.",
        "desc": f"Kid-friendly ways to celebrate New Year's Eve {Y} on the Gold Coast: free 8pm fireworks, alcohol-free community events, family cruises and restaurants with early sittings.",
        "intro": "The Gold Coast is one of the easiest places in Australia for a family New Year's Eve. The City of Gold Coast runs free early fireworks across the city, and several community events have food trucks, rides and kids activities, so you can see a full show and be home before midnight.",
        "tips": ["Aim for an 8pm display with younger kids.", "Broadwater Parklands is an alcohol-free family event, a good choice for little ones.", "Pack hats, sunscreen, water, a picnic rug and ear protection.", "Agree on a meeting point in case anyone gets separated."],
    },
]


HOME_ANCHORS = ["NYE in Gold Coast", "NYE in Gold Coast guide", "every NYE in Gold Coast event", "full NYE in Gold Coast directory", "NYE in Gold Coast events"]


def home_link(i):
    return f'<a href="/">{HOME_ANCHORS[i % len(HOME_ANCHORS)]}</a>'


def lede(intro, tips, side_title, more=""):
    t = "".join(f'<li class="reveal" style="--i:{i}">{icon("check")}<span>{x}</span></li>' for i, x in enumerate(tips))
    return f"""<section class="sec sec--tight"><div class="wrap lede">
<div><p class="lede-text reveal">{intro}</p>{f'<p class="lede-more reveal" style="--i:1">{more}</p>' if more else ''}</div>
<div class="lede-tips"><h2 class="reveal">{side_title}</h2><ul class="ticks">{t}</ul></div>
</div></section>"""


def page_category(c):
    events = [e for e in EVENTS if c["filter"](e)]
    events.sort(key=lambda e: (not e.get("priority"), not e.get("featured"), e["price_from"] if e.get("price_from") is not None else 1e9))
    h1 = words(c["h1"][0]) + " " + words(str(Y), accent={str(Y)}, start=len(c["h1"][0].split()))
    body = f"""
{hero(c["photo"], h1, c["short"], f'<a class="btn btn-gold" href="#directory">Browse events {ARROW}</a><a class="btn btn-ghost" href="/list-your-event/">List your event</a>',
      aside=countdown("md") + deadline(), kind="page", pos=c["pos"], crumbs=crumb_html(("Home", "/"), (c["h1"][0], c["path"])))}
{lede(c["intro"], c["tips"], "Booking tips", c["more"].format(link=home_link(c["anchor"])))}
{directory(events, f"{len(events)} options, compared", "Prices are per person, from published packages. Confirm the current price with the venue.")}
{list_band()}"""
    return layout(
        c["path"], c["title"] + " | NYE in Gold Coast", c["desc"], body,
        head_extra=preload(c["photo"]),
        schema=[item_list(events, c["h1"][0]), breadcrumbs(("Home", "/"), (c["h1"][0], c["path"]))],
    )


def page_event(e):
    path = f"/events/{e['slug']}/"
    inc = "".join(f'<li class="reveal" style="--i:{i}">{icon("check")}<span>{escape(x)}</span></li>' for i, x in enumerate(e["includes"]))
    cats = ", ".join(CATEGORY_LABELS.get(c, c) for c in e["categories"])
    related = [x for x in EVENTS if x["slug"] != e["slug"] and (x["area"] == e["area"] or set(x["categories"]) & set(e["categories"]))][:3]
    photo = photo_for(e)
    pf = e.get("price_from")
    offer = {"@type": "Offer", "url": e["url"], "priceCurrency": "AUD", "availability": "https://schema.org/InStock",
             "validFrom": f"{Y}-01-01"}
    if pf is not None:
        offer["price"] = pf
    schema = {
        "@context": "https://schema.org",
        "@type": "Event",
        "name": f"{e['name']}: New Year's Eve {Y}",
        "description": e["blurb"] + " Includes: " + "; ".join(e["includes"]) + ".",
        "startDate": f"{Y}-12-31",
        "endDate": f"{NY}-01-01",
        "eventStatus": "https://schema.org/EventScheduled",
        "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
        "image": [f"{URL}/img/{PHOTOS[photo]['file']}-1920.webp", f"{URL}/og.jpg"],
        "location": {
            "@type": "Place", "name": e["venue"],
            "address": {"@type": "PostalAddress", "addressLocality": e["suburb"], "addressRegion": "QLD", "addressCountry": "AU"},
        },
        "organizer": {"@type": "Organization", "name": e["venue"].split(",")[0], "url": e["url"]},
        "offers": offer,
    }
    price_big = "Free" if pf == 0 else money(pf) if pf else "TBA"
    body = f"""
{hero(photo, words(e['name']), escape(e['blurb']),
      f'<a class="btn btn-gold" href="{e["url"]}" target="_blank" rel="noopener sponsored">Book with the venue {icon("arrow-up-right")}</a><a class="btn btn-ghost" href="/#directory">All events</a>',
      kind="page", pos="35% 45%", crumbs=crumb_html(("Home", "/"), ("Events", "/#directory"), (e["name"], path)))}
<section class="sec sec--tight"><div class="wrap event-layout">
<div class="event-main">
<h2 class="reveal">What's included</h2>
<ul class="ticks ticks--lg">{inc}</ul>
<div class="prose reveal">
<h2>About {escape(e['name'])}</h2>
<p>{escape(e['name'])} is at {escape(e['venue'])} in {escape(e['suburb'])} ({escape(e['area'])}). It's one of the {escape(cats.lower())} options for New Year's Eve {Y} on the Gold Coast. Fireworks: <b>{escape(e['fireworks'])}</b>. Age: <b>{escape(e['age'])}</b>.</p>
<p>Still deciding? Compare it with {home_link(EVENTS.index(e))} or browse <a href="/gold-coast-fireworks-locations/">free fireworks locations across the Gold Coast</a>. For the night itself, check the <a href="/plan-your-night/">fireworks timeline and transport tips</a>.</p>
<p class="notice">Details are based on the venue's most recently published NYE information (often from {Y - 1}) and can change. Confirm the price, times and inclusions with {escape(e['venue'].split(',')[0])} before booking. Are you the venue? <a href="/list-your-event/">Claim and upgrade this listing</a>.</p>
</div></div>
<aside class="side reveal" style="--i:2">
<div class="side-price"><b>{price_big}</b><span>{escape(e['price_text'])}</span></div>
<dl><dt>Date</dt><dd>Thursday 31 December {Y}</dd><dt>Time</dt><dd>{escape(e['time'])}</dd>
<dt>Where</dt><dd>{escape(e['venue'])}</dd><dt>Fireworks</dt><dd>{escape(e['fireworks'])}</dd><dt>Age</dt><dd>{escape(e['age'])}</dd></dl>
<a class="btn btn-gold btn-block" href="{e['url']}" target="_blank" rel="noopener sponsored">Book with the venue {icon("arrow-up-right")}</a>
{countdown("sm")}
</aside>
</div></section>
<section class="sec"><div class="wrap"><div class="sec-head"><h2 class="reveal">You might also like</h2></div>
<div class="ev-grid">{''.join(card(x, i) for i, x in enumerate(related))}</div></div></section>
{list_band()}"""
    return layout(
        path,
        (f"{e['name']} {Y}" if "NYE" in e["name"] or "New Year" in e["name"] else f"{e['name']} NYE {Y}")
        + f", {e['suburb']} | NYE in Gold Coast",
        f"{e['name']} New Year's Eve {Y} in {e['suburb']}: {e['price_text']}. {e['blurb']}"[:300],
        body, og_type="article", active="/#directory",
        schema=[schema, breadcrumbs(("Home", "/"), ("NYE events", "/#directory"), (e["name"], path))],
    )


def page_vantage():
    vp = [e for e in EVENTS if "vantage" in e["categories"]]
    faq = FAQ[1:3] + FAQ[5:6] + FAQ[7:8] + FAQ[11:12]
    points = [{"n": n, "a": a, "v": v, "t": PILL[t][0], "k": PILL[t][1], "note": note, "lat": lat, "lng": lng}
              for n, a, v, t, note, lat, lng in VANTAGE]
    rows = "".join(
        f'<li><button class="vp" data-vp="{i}"><span class="vp-top"><b>{escape(n)}</b>{pill(t)}</span><span class="vp-meta">{escape(a)}. {escape(v)}.</span><span class="vp-note">{escape(note)}</span></button></li>'
        for i, (n, a, v, t, note, *_) in enumerate(VANTAGE)
    )
    path = "/gold-coast-fireworks-locations/"
    body = f"""
{hero("gold", words("Gold Coast fireworks locations") + " " + words(str(Y), accent={str(Y)}, start=4),
      "Surfers Paradise beach, Kurrawa Park, Coolangatta and the Broadwater, plus the early family shows, mapped with times.",
      f'<a class="btn btn-gold" href="#map">Open the map {ARROW}</a><a class="btn btn-ghost" href="#events">Free fireworks events</a>',
      aside=countdown("md") + deadline(), kind="page", pos="35% 45%",
      crumbs=crumb_html(("Home", "/"), ("Fireworks locations", path)))}
<section class="sec" id="map"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">The coast, mapped</h2><p class="reveal" style="--i:1">Pick a spot to fly to it. Times are from the City of Gold Coast's 2025 program and community event organisers. The {Y} program is usually announced in December.</p></div>
<div class="map-wrap reveal"><div id="vmap" class="vmap" role="region" aria-label="Map of Gold Coast fireworks locations"></div>
<ol class="vps">{rows}</ol></div>
<script type="application/json" id="vp-data">{j(points)}</script>
</div></section>
{directory(vp, "Free NYE fireworks events", "Free community celebrations with fireworks, food trucks and family entertainment. No tickets needed.", show_filters=False, anchor="events")}
<section class="sec sec--tight"><div class="wrap lede">
<div class="prose reveal">
<h2>How to choose where to watch</h2>
<p><b>For the big night</b>, Surfers Paradise beach has both shows, the biggest crowd and dozens of bars and restaurants behind the sand. Catch the G:link to Cypress Avenue, Cavill Avenue or Surfers Paradise station.</p>
<p><b>For more space</b>, Kurrawa Park in Broadbeach has the same 8pm and midnight shows with grass to spread out on, and Coolangatta Beach is the laid-back southern option at 9pm and midnight.</p>
<p><b>With kids</b>, choose an early show: Broadwater Parklands and Coomera at 8pm, Varsity Lakes at 8:30pm or Paradise Point at 9pm. Broadwater Parklands is alcohol-free.</p>
<p><b>For a guaranteed view without the crowd</b>, book a <a href="/new-years-eve-cruises-gold-coast/">Broadwater cruise</a>, a beachfront bar on the Esplanade or a spot at SkyPoint, 230 metres above Surfers Paradise.</p>
<p><b>Rather have a table or a deck?</b> Our <a href="/">NYE in Gold Coast guide</a> lists every beachfront dinner, cruise and party with a fireworks view.</p></div>
<div class="lede-tips"><h2 class="reveal">What to bring</h2><ul class="ticks">
<li>{icon("check")}<span>Picnic rug or low beach chair</span></li><li>{icon("check")}<span>Water, snacks, hats and sunscreen for the afternoon</span></li>
<li>{icon("check")}<span>Charged phone and a power bank</span></li><li>{icon("check")}<span>Insect repellent for the parklands</span></li><li>{icon("check")}<span>No glass and no alcohol on the beach or in public parks</span></li></ul></div>
</div></section>
{faq_block(faq, "Fireworks questions", "Where, when and what's allowed: what to know before you pick a spot.")}
{list_band()}"""
    head = ('<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" crossorigin="">'
            '<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin="" defer></script>')
    return layout(
        path,
        f"Gold Coast Fireworks New Year's Eve {Y}: Locations & Times | NYE in Gold Coast",
        f"Where to watch the Gold Coast New Year's Eve fireworks in {Y}: a map of Surfers Paradise, Broadbeach, Coolangatta, Broadwater Parklands and more, with 8pm, 9pm and midnight times and arrival tips.",
        body, head_extra=head, schema=[faq_schema(faq), item_list(vp, "Free Gold Coast NYE fireworks events"),
                                       breadcrumbs(("Home", "/"), ("Fireworks locations", path))],
    )


def page_plan():
    faq = [FAQ[0], FAQ[6], FAQ[7], FAQ[8], FAQ[11]]
    body = f"""
{hero("blue", words("Plan your Gold Coast NYE") + " " + words(str(Y), accent={str(Y)}, start=5),
      "Fireworks times, the night's run sheet, the G:link and buses, road closures, alcohol rules and what to bring.",
      f'<a class="btn btn-gold" href="#night">See the timeline {ARROW}</a><a class="btn btn-ghost" href="#transport">Transport</a>',
      aside=countdown("md") + deadline(), kind="page", pos="35% 45%", crumbs=crumb_html(("Home", "/"), ("Plan your night", "/plan-your-night/")))}
{night_story("Fireworks times and the night's schedule", f"Based on the City of Gold Coast's 2025 program. The final {Y} program is usually published in December. All times are Queensland time (AEST, no daylight saving).")}
<section class="sec sec--tight" id="transport"><div class="wrap prose prose--wide reveal">
<p>Once you know how you're getting there, pick where you're going from <a href="/">every NYE in Gold Coast event</a> in our directory.</p>
<h2>Getting there by public transport</h2>
<p>Public transport is the easiest way to get to the beach on New Year's Eve. In 2025 the Queensland Government made all Translink services free from 8pm on New Year's Eve until 5:30am on New Year's Day, with 50 cent fares at other times. The G:link light rail ran every 7 to 8 minutes through the night and extra buses ran across the Gold Coast.</p>
<ul><li>Plan your trip on <a href="https://translink.com.au" rel="noopener" target="_blank">translink.com.au</a> and check the {Y} New Year's Eve arrangements in December.</li>
<li>For Surfers Paradise, use the G:link stations at Cypress Avenue, Cavill Avenue or Surfers Paradise. For Broadbeach, use Broadbeach North or Broadbeach South.</li>
<li>For Coomera, the 2025 Park and Ride ran from Dreamworld with buses every 10 minutes between 5pm and 9:30pm.</li>
<li>After midnight, expect queues at the tram stops. Taxis and rideshare are available but in high demand, with surge pricing.</li></ul>
<h2 id="roads">Road closures and driving</h2>
<p>In recent years The Esplanade in Surfers Paradise (between the Peppers Soul and Hanlan Street roundabouts) and Orchid Avenue closed to traffic from 6pm on 31 December until 4am on 1 January, with detours via Staghorn Avenue and Clifford Street. Parking near the beach fills early. If you drive, park further out, for example in Southport, and take the G:link in. Check the City of Gold Coast and Queensland Police for {Y} closures.</p>
<h2 id="alcohol">Alcohol and safety rules</h2>
<p>Drinking alcohol in public places, including beaches, the foreshore and parks, is generally not allowed in Queensland, and there is a large police presence on New Year's Eve. Glass is not allowed on the beach. Council family events like New Year's Eve by the Sea at Broadwater Parklands are alcohol-free. Surfers Paradise and Broadbeach are Safe Night Precincts, where many late-night venues scan ID on entry, so bring photo ID if you're heading out.</p>
<h2 id="boating">Boating on the Broadwater</h2>
<p>The Broadwater is busy on New Year's Eve. Private boats must follow Maritime Safety Queensland rules, keep clear of fireworks barges and have a sober skipper. For most people a licensed <a href="/new-years-eve-cruises-gold-coast/">NYE cruise</a> is the easiest way to see the show from the water.</p>
<h2 id="accessibility">Accessibility</h2>
<p>The G:link is step-free at every station, and the Surfers Paradise and Broadbeach foreshores have paved paths close to the sand. Beach viewing on soft sand can be hard going, so the Esplanade path and Kurrawa Park are better options for wheelchairs and prams. Many venues in our directory have step-free access. Contact the venue to confirm.</p>
<h2>Safety and wellbeing</h2>
<ul><li>Drink plenty of water. It's usually hot and humid in late December.</li><li>Agree on a meeting point with your group.</li><li>Swim only between the flags, and never swim at night after the lifeguards have gone.</li><li>Keep pets inside and secure. Fireworks scare animals.</li><li>Follow police and staff directions, and look after your mates.</li></ul>
</div></section>
{faq_block(faq, "Planning questions", "Times, transport and the rules on the night.")}
{list_band()}"""
    return layout(
        "/plan-your-night/",
        f"Gold Coast NYE {Y} Fireworks Times, Transport & Road Closures | NYE in Gold Coast",
        f"Gold Coast New Year's Eve {Y} planning guide: 8pm, 9pm and midnight fireworks times, public transport and the G:link, Surfers Paradise road closures, alcohol rules and what to bring.",
        body, head_extra=preload("blue"),
        schema=[faq_schema(faq), breadcrumbs(("Home", "/"), ("Plan your night", "/plan-your-night/"))],
    )


def season_section():
    months = [
        ("October", "Building", "Planning begins", "Big parties, cruises and rooftop events release first-tier tickets, and people start searching \"New Year's Eve Gold Coast\". Groups start comparing options.", "List now and you're live for the whole season."),
        ("November", "Rising", "Comparing and booking", "Locals and holidaymakers compare prices, inclusions and fireworks views side by side. Beachfront tables, cruises and party tickets get booked.", "Your price, inclusions and Book button win the comparison."),
        ("December", "Peak", "Peak searches, last-minute rush", "Search interest peaks as summer holidaymakers arrive. People chase the last tables, final release tiers and late tickets right up to 31 December.", "Sell your remaining tickets while demand is at its highest."),
    ]
    cols = "".join(
        f"""<div class="mo mo-{i} reveal" style="--i:{i}"><div class="mo-bar" aria-hidden="true"><span></span></div>
<p class="mo-num"><b>{n}</b> relative interest</p><h3><span>{m}</span>{t}</h3><p>{d}</p><p class="mo-win">{icon("arrow-right")} {w}</p></div>""" for i, (m, n, t, d, w) in enumerate(months)
    )
    return f"""<section class="sec" id="season"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">The Gold Coast books New Year's Eve in three months</h2>
<p class="reveal" style="--i:1">Every year, searches like "New Year's Eve Gold Coast", "Gold Coast fireworks" and "NYE dinner Gold Coast" climb from October and peak in the final weeks of December. That's when people choose a venue and buy tickets.</p></div>
<div class="months">{cols}</div>
<p class="fineprint reveal">Bars show the typical seasonal pattern of search interest, not exact search volumes.</p>
</div></section>"""


def page_list():
    faq = [
        ("What do I get for $" + str(P) + " + GST?", "A dedicated event page built for search, with Google Event structured data. You also get a listing in our main directory and the matching category pages (dinners, cruises, parties, family), a direct link to your own booking page, and edits until 31 December."),
        ("What is the Top 6 package?", "For $" + T6 + " + GST your event takes one of only six featured spots at the top of the home page and the directory, with a Featured badge, top placement on its category pages and everything in the standard listing. Spots are first come, first served."),
        ("Why should I list now rather than in December?", "Search interest in Gold Coast New Year's Eve builds from October and peaks in the final weeks of December. Listing early means your page is live and indexed by Google for the whole season, not just the last-minute rush. New pages can take days or weeks to rank, so the earlier you're in, the more of the season you capture. It's the same $" + str(P) + " + GST whenever you list."),
        ("Do you take commission on bookings?", "No. Guests book directly with you through your own link, and you keep 100% of every ticket."),
        ("How long does my listing stay live?", f"Your listing stays live until New Year's Day {NY}, then rolls into our archive. Previous listers get first right to renew for next year."),
        ("How fast will my listing go live?", "Usually within one business day of payment. We'll email you the link."),
        ("Can I update prices or details?", "Yes. Email us any changes (sold-out tiers, price releases, new acts) and we'll update your page."),
    ]
    why = [
        ("target", "High-intent visitors", "People only visit a NYE guide when they're about to book."),
        ("magnifying-glass", "Our name is the search", '<a href="/">NYE in Gold Coast</a> is built around the exact phrases people type into Google.'),
        ("file-text", "Your own SEO page", "A dedicated page with Google Event schema, eligible for event rich results."),
        ("squares-four", "Listed where people browse", "The main directory plus every matching category page."),
        ("hand-coins", "Zero commission", "Guests click straight through to your booking page."),
        ("pencil-simple", "Updates until NYE", "Change prices, add tiers or mark sold-out tiers any time."),
    ]
    why_html = "".join(
        f'<li class="reveal" style="--i:{i}">{icon(ic)}<div><b>{t}</b><span>{d}</span></div></li>' for i, (ic, t, d) in enumerate(why)
    )
    h1 = words("List your New Year's Eve event")
    body = f"""
{hero("red", h1, "October to December is when the Gold Coast plans New Year's Eve. Be the event they find.",
      f'<a class="btn btn-gold" href="#form">List your event {ARROW}</a><a class="btn btn-ghost" href="#season">See the season</a></div><div class="hero-cd">' + countdown("md", "left to sell this season") + deadline(),
      aside=quick_form("form", "Choose your package", prices=True), kind="page hero--form", pos="30% 45%",
      crumbs=crumb_html(("Home", "/"), ("List your event", "/list-your-event/")))}
{season_section()}
<section class="sec"><div class="wrap offer">
<div class="offer-why"><h2 class="reveal">Why venues list here</h2><ul class="why">{why_html}</ul>
<p class="payoff reveal">At typical Gold Coast NYE prices of $150 to $550 a head, a handful of bookings covers your ${P} + GST listing. Everything after that is yours.</p></div>
<div class="tickets">
<div class="ticket reveal" style="--i:2">
<div class="ticket-main">
<p class="ticket-kicker">Admit one listing, NYE {Y}</p>
<div class="ticket-amt"><sup>$</sup>{P}</div>
<p class="ticket-sub">AUD + GST. One-off. No commission.</p>
<ul class="ticks">
<li>{icon("check")}<span>Dedicated event page with Google Event schema</span></li>
<li>{icon("check")}<span>Directory and category page placement</span></li>
<li>{icon("check")}<span>Book button straight to your site</span></li>
<li>{icon("check")}<span>Unlimited edits until 31 December</span></li>
<li>{icon("check")}<span>Live within one business day</span></li>
</ul></div>
<div class="ticket-stub"><span>Valid Oct to Dec {Y}</span><a class="btn btn-gold btn-block" href="#form">List your event {ARROW}</a></div>
</div>
<div class="ticket ticket-top6 reveal" style="--i:3">
<div class="ticket-main">
<p class="ticket-kicker">Top 6 featured, only 6 spots</p>
<div class="ticket-amt"><sup>$</sup>{T6}</div>
<p class="ticket-sub">AUD + GST. One-off. No commission.</p>
<ul class="ticks">
<li>{icon("check")}<span>One of 6 featured spots at the top of the home page</span></li>
<li>{icon("check")}<span>Top of the directory and your category pages</span></li>
<li>{icon("check")}<span>Featured badge on your listing</span></li>
<li>{icon("check")}<span>Everything in the standard listing</span></li>
</ul></div>
<div class="ticket-stub"><span>First come, first served</span><a class="btn btn-gold btn-block" href="#form">Get a Top 6 spot {ARROW}</a></div>
</div>
</div>
</div></section>
{faq_block(faq, "Listing questions", "Everything venues ask before they list.")}"""
    service = {
        "@context": "https://schema.org", "@type": "Service", "name": f"NYE {Y} event listing",
        "provider": {"@type": "Organization", "name": CONFIG["site_name"], "url": URL + "/"},
        "areaServed": "Gold Coast, QLD",
        "offers": [{"@type": "Offer", "name": "Standard listing", "price": P, "priceCurrency": "AUD", "url": URL + "/list-your-event/", "priceSpecification": {"@type": "PriceSpecification", "price": P, "priceCurrency": "AUD", "valueAddedTaxIncluded": False}},
                   {"@type": "Offer", "name": "Top 6 featured", "price": CONFIG["top6_price"], "priceCurrency": "AUD", "url": URL + "/list-your-event/", "priceSpecification": {"@type": "PriceSpecification", "price": CONFIG["top6_price"], "priceCurrency": "AUD", "valueAddedTaxIncluded": False}}],
    }
    return layout(
        "/list-your-event/",
        f"List Your New Year's Eve Event on the Gold Coast, ${P} + GST | NYE in Gold Coast",
        f"Promote your Gold Coast New Year's Eve {Y} party, dinner or cruise. ${P} + GST flat fee or ${T6} + GST for a Top 6 spot, no commission: a dedicated SEO event page, directory placement and a direct booking link.",
        body, head_extra=preload("red"),
        schema=[service, faq_schema(faq), breadcrumbs(("Home", "/"), ("List your event", "/list-your-event/"))],
    )


def page_about():
    body = f"""
{hero("blue", words("About NYE in Gold Coast"), "An independent guide to the Gold Coast's biggest night, built for people planning it.",
      f'<a class="btn btn-gold" href="/">Browse events {ARROW}</a><a class="btn btn-ghost" href="/list-your-event/">List your event</a>',
      kind="page", pos="35% 45%", crumbs=crumb_html(("Home", "/"), ("About", "/about/")))}
<section class="sec sec--tight"><div class="wrap lede">
<div class="prose reveal">
<h2>What we do</h2>
<p>NYE in Gold Coast brings every way to see in the new year on the Gold Coast into one place. That means beachfront dinners, Broadwater cruises, rooftop parties, family picks and the free council fireworks, each with its price, what's included and which fireworks you'll see.</p>
<p>Start with the <a href="/">NYE in Gold Coast</a> directory, then filter by area, budget or type. Every listing links straight to the venue to book. We don't take commission, so the price you see is the venue's price.</p>
<h2>Independent, not official</h2>
<p>We're an independent guide. The free fireworks on the beaches and in the parklands are run by the City of Gold Coast, which usually confirms the program in December. We follow its announcements and update our <a href="/plan-your-night/">planning guide</a> and <a href="/gold-coast-fireworks-locations/">fireworks locations map</a> as details are confirmed.</p>
<h2>For venues</h2>
<p>If you run a New Year's Eve event on the Gold Coast, you can <a href="/list-your-event/">list it for ${P} + GST</a>. You get your own event page, a place in the directory and a direct booking link, with no commission.</p>
</div>
<div class="lede-tips"><h2 class="reveal">Get in touch</h2><ul class="ticks">
<li>{icon("envelope-simple")}<span><a href="mailto:{CONFIG['contact_email']}">{CONFIG['contact_email']}</a></span></li>
<li>{icon("whatsapp-logo")}<span><a href="https://wa.me/61488898835" target="_blank" rel="noopener">WhatsApp +61 488 898 835</a></span></li>
<li>{icon("clock")}<span>We reply within one business day</span></li></ul></div>
</div></section>
{list_band()}"""
    return layout(
        "/about/",
        "About NYE in Gold Coast: Independent Gold Coast New Year's Eve Guide",
        f"About NYE in Gold Coast, the independent guide to Gold Coast New Year's Eve {Y}: how we list dinners, cruises, parties and fireworks locations, and how venues can list their event.",
        body, schema=[breadcrumbs(("Home", "/"), ("About", "/about/")),
                      {"@context": "https://schema.org", "@type": "AboutPage", "name": "About NYE in Gold Coast", "url": URL + "/about/"}],
    )


def page_404():
    body = hero("red", words("This page fizzled out"), "The page you're after isn't here, but the fireworks still are.",
                f'<a class="btn btn-gold" href="/">Back to all events {ARROW}</a>', aside=countdown("md") + deadline(), kind="page", pos="30% 45%")
    return layout("/404.html", "Page not found | NYE in Gold Coast", "Page not found.", body).replace(
        'content="index,follow', 'content="noindex,follow')


FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#0b0e15"/><g stroke="#e3ac4c" stroke-linecap="round" stroke-width="3.5"><path d="M32 30V10"/><path d="M33.5 30.5 47 17"/><path d="M34 32h20"/><path d="M33.5 33.5 47 47"/><path d="M32 34v20"/><path d="M30.5 33.5 17 47"/><path d="M30 32H10"/><path d="M30.5 30.5 17 17"/></g><circle cx="32" cy="32" r="3.5" fill="#f2ead9"/></svg>"""

OG_HTML = f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,700..800&family=Geist:wght@500&display=swap" rel="stylesheet">
<style>body{{margin:0;width:1200px;height:630px;background:#080a10;color:#f2ead9;font-family:Geist,sans-serif;position:relative;overflow:hidden}}
img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 45%}}
.s{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,10,16,.1) 0%,rgba(8,10,16,.75) 55%,rgba(8,10,16,.94) 100%)}}
.t{{position:absolute;right:72px;top:96px;width:600px}}h1{{font-family:'Bricolage Grotesque',sans-serif;font-size:88px;line-height:.95;letter-spacing:-.03em;margin:0}}
h1 span{{color:#e3ac4c}}p{{font-size:30px;color:#cfc6b4;margin:28px 0 0;line-height:1.35}}
.b{{position:absolute;right:72px;bottom:72px;width:600px;font-size:24px;color:#e3ac4c;letter-spacing:.02em}}</style></head><body>
<img src="/img/{PHOTOS['gold']['file']}-1920.webp" alt=""><div class="s"></div>
<div class="t"><h1>Gold Coast New Year's Eve <span>{Y}</span></h1><p>Free beach fireworks, Broadwater cruises, dinners and parties.</p></div>
<div class="b">nyeingoldcoast.com</div>
</body></html>"""


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    pages = {"/": page_home(), "/gold-coast-fireworks-locations/": page_vantage(),
             "/plan-your-night/": page_plan(), "/list-your-event/": page_list(), "/about/": page_about()}
    for c in CATEGORY_PAGES:
        pages[c["path"]] = page_category(c)
    for e in EVENTS:
        pages[f"/events/{e['slug']}/"] = page_event(e)
    for path, html in pages.items():
        f = OUT / path.strip("/") / "index.html" if path != "/" else OUT / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(html)
    (OUT / "404.html").write_text(page_404())
    shutil.copy(ROOT / "src" / "style.css", OUT / "style.css")
    shutil.copy(ROOT / "src" / "main.js", OUT / "main.js")
    (OUT / "keep").mkdir(exist_ok=True)
    shutil.copy(ROOT / "src" / "keep.html", OUT / "keep" / "index.html")
    shutil.copytree(ROOT / "src" / "img", OUT / "img")
    (OUT / "favicon.svg").write_text(FAVICON)
    (OUT / "og.html").write_text(OG_HTML)
    for og in ("og.jpg", "og.png"):   # og.png is kept for links shared before the redesign
        if (ROOT / "src" / og).exists():
            shutil.copy(ROOT / "src" / og, OUT / og)
    (OUT / ".nojekyll").write_text("")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /og.html\n\nSitemap: {URL}/sitemap.xml\n")
    prio = lambda p: "1.0" if p == "/" else "0.6" if p.startswith("/events/") else "0.8"
    sm = "".join(
        f"<url><loc>{URL}{p}</loc><lastmod>{TODAY}</lastmod><changefreq>weekly</changefreq><priority>{prio(p)}</priority></url>\n"
        for p in pages
    )
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}</urlset>\n')
    print(f"Built {len(pages)} pages into {OUT}")


if __name__ == "__main__":
    build()
