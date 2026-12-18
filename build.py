#!/usr/bin/env python3
"""
Générateur du site Save Future ONG.

  python build.py

Lit les contenus de _src/pages/*.html et _src/articles/*.html, les assemble avec
l'en-tête, le pied de page et le bandeau cookies communs, et écrit les pages HTML
finales à la racine du dossier (prêtes pour GitHub Pages ou tout hébergeur).

Chaque fichier source commence par un bloc de métadonnées JSON :
  <!--META { "title": "...", "description": "...", "nav": "apropos", ... } -->

Jetons disponibles dans les contenus :
  {{DON_FORM}}          formulaire de don (_src/partials/don-form.html)
  {{ARTICLES_LATEST}}   3 dernières actualités (cartes)
  {{ARTICLES_ALL}}      toutes les actualités (cartes filtrables)
  <img data-photo="nom" alt="..." class="...">  image avec srcset/dimensions automatiques
Dépendance : Pillow (pip install pillow) pour lire la taille des images.
"""
import html
import json
import re
from datetime import date
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "_src"

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SITE = {
    "name": "Save Future",
    "full_name": "Save Future ONG",
    # URL publique du site (avec / final). À changer lors du passage sur le domaine définitif.
    "url": "https://bignongomez.github.io/save-future-ong/",
    "email": "savefuture24@gmail.com",
    "phone": "+229 01 96 49 60 70",
    "phone_link": "+2290196496070",
    "address": "Abomey-Calavi, Bénin",
    # True = version de validation : pages non indexées par les moteurs de recherche.
    "maquette": True,
}

NAV = [
    {"id": "apropos", "label": "À propos", "children": [
        ("a-propos.html", "Notre mission"), ("equipe.html", "Notre équipe"),
        ("partenaires.html", "Partenaires"), ("rapports.html", "Rapports annuels"),
        ("contact.html", "Contact")]},
    {"id": "enjeux", "label": "Enjeux", "children": [
        ("enjeux.html", "Vue d’ensemble"), ("enjeux.html#biodiversite", "Biodiversité"),
        ("enjeux.html#forets", "Forêts et reboisement"), ("enjeux.html#eau-sols", "Eau et sols"),
        ("enjeux.html#climat", "Climat et résilience")]},
    {"id": "actions", "label": "Nos actions", "children": [
        ("nos-actions.html", "Domaines d’action"), ("projets.html", "Projets"),
        ("galerie.html", "Galerie")]},
    {"id": "actualites", "label": "Actualités", "href": "actualites.html"},
    {"id": "agir", "label": "Agir", "children": [
        ("agir.html", "Comment agir"), ("benevolat.html", "Devenir bénévole"),
        ("don.html", "Faire un don")]},
]

CHEVRON = ('<svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="2" '
           'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 4l4 4 4-4"/></svg>')

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]


def fr_date(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d} {MOIS[m - 1]} {y}"


# ---------------------------------------------------------------------------
# Images
# ---------------------------------------------------------------------------
_size_cache = {}


def img_size(rel):
    if rel not in _size_cache:
        with Image.open(ROOT / rel) as im:
            _size_cache[rel] = im.size
    return _size_cache[rel]


def photo_attrs(name, sizes="(max-width: 700px) 100vw, 50vw"):
    """Retourne (src, srcset, w, h) pour une photo (dossier photos/ ou image du template)."""
    p = f"assets/img/photos/{name}.jpg"
    if (ROOT / p).exists():
        small = f"assets/img/photos/{name}-800.jpg"
        w, h = img_size(p)
        sw, _ = img_size(small)
        return p, f"{small} {sw}w, {p} {w}w", w, h
    p = f"assets/img/{name}.jpg"
    w, h = img_size(p)
    return p, None, w, h


def expand_photos(text):
    def repl(m):
        attrs = m.group(1)
        name = re.search(r'data-photo="([^"]+)"', attrs).group(1)
        eager = "data-eager" in attrs
        attrs = re.sub(r'\s*data-photo="[^"]+"', "", attrs).replace(" data-eager", "")
        src, srcset, w, h = photo_attrs(name)
        out = f'<img src="{src}"'
        if srcset:
            sizes = re.search(r'data-sizes="([^"]+)"', attrs)
            attrs = re.sub(r'\s*data-sizes="[^"]+"', "", attrs)
            out += f' srcset="{srcset}" sizes="{sizes.group(1) if sizes else "(max-width: 700px) 100vw, 50vw"}"'
        out += f' width="{w}" height="{h}"'
        out += ' fetchpriority="high"' if eager else ' loading="lazy" decoding="async"'
        return out + attrs + ">"
    return re.sub(r"<img((?:(?!>).)*?data-photo=(?:(?!>).)*?)\s*/?>", repl, text, flags=re.S)


# ---------------------------------------------------------------------------
# Lecture des sources
# ---------------------------------------------------------------------------
def read_source(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"\s*<!--META\s*(\{.*?\})\s*-->\s*", raw, re.S)
    if not m:
        raise SystemExit(f"Bloc META manquant dans {path}")
    meta = json.loads(m.group(1))
    meta.setdefault("slug", path.stem)
    return meta, raw[m.end():]


def load_articles():
    arts = []
    for p in sorted((SRC / "articles").glob("*.html")):
        meta, body = read_source(p)
        meta["body"] = body
        arts.append(meta)
    arts.sort(key=lambda a: a["date"], reverse=True)
    return arts


# ---------------------------------------------------------------------------
# Gabarits
# ---------------------------------------------------------------------------
def render_header(active):
    items = []
    for n in NAV:
        cur = ' data-active="true"' if n["id"] == active else ""
        if "href" in n:
            ac = ' aria-current="page"' if n["id"] == active else ""
            items.append(f'<li class="nav__item"{cur}><a class="nav__link" href="{n["href"]}"{ac}>{n["label"]}</a></li>')
            continue
        sid = f'sm-{n["id"]}'
        links = "".join(f'<li><a href="{h}">{l}</a></li>' for h, l in n["children"])
        items.append(
            f'<li class="nav__item"{cur}><button class="nav__link" type="button" aria-expanded="false" '
            f'aria-controls="{sid}">{n["label"]} {CHEVRON}</button><ul class="submenu" id="{sid}">{links}</ul></li>')
    return f'''<header class="site-header" data-site-header>
     <div class="site-header__inner">
      <a class="site-header__logo" href="index.html" aria-label="Save Future – Accueil">
        <img src="assets/img/logo-save-future.png" width="282" height="187" alt="Save Future – Save the next Generation">
      </a>
      <div class="site-header__right">
        <nav class="nav" id="nav-principale" aria-label="Navigation principale">
          <button class="nav__close" type="button" aria-label="Fermer le menu" data-menu-close>
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>
          </button>
          <ul class="nav__list">
            {"".join(items)}
          </ul>
        </nav>
        <a class="btn btn--white give-btn" href="don.html">Faire un don {CHEVRON}</a>
        <button class="menu-toggle" type="button" aria-label="Ouvrir le menu" aria-expanded="false" aria-controls="nav-principale" data-menu-open>
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg>
        </button>
      </div>
     </div>
     <div class="nav-backdrop" hidden data-menu-close></div>
    </header>'''


def render_page_hero(meta, active):
    hero = meta.get("hero", {})
    crumbs = [("index.html", "Accueil")] + [tuple(c) for c in meta.get("breadcrumb", [])]
    crumb_html = "".join(f'<li><a href="{h}">{l}</a></li>' for h, l in crumbs)
    crumb_html += f'<li><span aria-current="page">{hero.get("crumb", meta["title"])}</span></li>'
    img = ""
    if hero.get("image"):
        src, srcset, w, h = photo_attrs(hero["image"])
        pos = hero.get("position", "center")
        ss = f' srcset="{srcset}" sizes="100vw"' if srcset else ""
        img = (f'<img class="page-hero__img" src="{src}"{ss} width="{w}" height="{h}" alt="" '
               f'fetchpriority="high" style="object-position: {pos}">')
    eyebrow = f'<p class="eyebrow" style="margin:0">{hero["eyebrow"]}</p>' if hero.get("eyebrow") else ""
    lead = f'<p class="page-hero__lead">{hero["lead"]}</p>' if hero.get("lead") else ""
    extra = hero.get("meta", "")
    return f'''<section class="page-hero" aria-labelledby="page-title">
    {img}
    {render_header(active)}
    <div class="page-hero__inner">
      <nav class="breadcrumb" aria-label="Fil d’Ariane"><ol>{crumb_html}</ol></nav>
      <div class="page-hero__copy">
        {eyebrow}
        <h1 id="page-title">{hero.get("title", meta["title"])}</h1>
        {lead}
        {extra}
      </div>
    </div>
  </section>'''


SOCIALS = [
    ("Facebook", '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M14 8V6.5c0-.8.2-1.2 1.3-1.2H17V2.2C16.6 2.1 15.7 2 14.7 2 12.3 2 10.7 3.5 10.7 6.1V8H8v3.2h2.7V22H14V11.2h2.6L17 8z"/></svg>'),
    ("Instagram", '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/></svg>'),
    ("YouTube", '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="2" y="5" width="20" height="14" rx="4"/><path d="M10 9l5 3-5 3z" fill="currentColor"/></svg>'),
    ("LinkedIn", '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M4 9h3.5v11H4zM5.7 3.5a2 2 0 110 4 2 2 0 010-4zM10 9h3.3v1.6c.5-1 1.8-1.9 3.6-1.9 3.5 0 4.1 2.3 4.1 5.3V20h-3.5v-5.3c0-1.3 0-2.9-1.8-2.9s-2 1.4-2 2.8V20H10z"/></svg>'),
]


def render_footer():
    socials = "".join(f'<li><a href="#" aria-label="{n} (lien à venir)">{svg}</a></li>' for n, svg in SOCIALS)
    year = date.today().year
    return f'''<section class="newsletter" aria-labelledby="nl-title">
    <div class="container">
      <div>
        <h2 id="nl-title">Restez informé</h2>
        <p>Recevez nos actualités et nos appels à mobilisation, une à deux fois par mois.</p>
      </div>
      <form data-form="newsletter" novalidate>
        <label class="visually-hidden" for="nl-email">Adresse e-mail</label>
        <input class="input" id="nl-email" type="email" name="email" autocomplete="email" placeholder="Votre adresse e-mail" required>
        <button class="btn btn--navy" type="submit">S’inscrire</button>
        <p class="form-error" role="alert" data-error></p>
        <p class="form-success" role="status" data-success>Merci ! Votre inscription est bien prise en compte.</p>
      </form>
    </div>
  </section>

  <footer class="site-footer">
    <div class="container footer-top">
      <div>
        <img class="footer-top__logo" src="assets/img/logo-save-future.png" width="282" height="187" loading="lazy" alt="Save Future">
        <address class="footer-contact">
          <span>ONG béninoise · {SITE["address"]}</span>
          <a href="mailto:{SITE["email"]}">{SITE["email"]}</a>
          <a href="tel:{SITE["phone_link"]}">{SITE["phone"]}</a>
        </address>
        <ul class="socials">{socials}</ul>
      </div>
      <div class="footer-cols">
        <nav class="footer-col" aria-labelledby="f-apropos">
          <h2 id="f-apropos">À propos de nous</h2>
          <ul>
            <li><a href="a-propos.html">Notre mission</a></li>
            <li><a href="equipe.html">Notre équipe</a></li>
            <li><a href="partenaires.html">Partenaires</a></li>
            <li><a href="rapports.html">Rapports annuels</a></li>
            <li><a href="contact.html">Contact</a></li>
          </ul>
        </nav>
        <nav class="footer-col" aria-labelledby="f-ressources">
          <h2 id="f-ressources">Ressources</h2>
          <ul>
            <li><a href="nos-actions.html">Nos actions</a></li>
            <li><a href="projets.html">Projets</a></li>
            <li><a href="actualites.html">Actualités</a></li>
            <li><a href="rapports.html">Publications</a></li>
            <li><a href="galerie.html">Galerie</a></li>
          </ul>
        </nav>
        <nav class="footer-col" aria-labelledby="f-impliquez">
          <h2 id="f-impliquez">Impliquez-vous</h2>
          <ul>
            <li><a href="don.html">Faire un don</a></li>
            <li><a href="agir.html">Agir</a></li>
            <li><a href="benevolat.html">Devenir bénévole</a></li>
            <li><a href="partenaires.html#devenir-partenaire">Nous soutenir</a></li>
          </ul>
        </nav>
      </div>
    </div>
    <div class="footer-bottom">
      <div class="container">
        <div>
          <p class="copyright" style="margin:0">© {year} Save Future. Tous droits réservés.</p>
          <div class="footer-links">
            <a href="mentions-legales.html">Mentions légales et conditions d’utilisation</a>
            <a href="confidentialite.html">Politique de confidentialité</a>
            <a href="accessibilite.html">Accessibilité</a>
            <button type="button" data-cookie-open>Gérer les cookies</button>
          </div>
        </div>
        <form class="search" role="search" action="recherche.html" method="get">
          <input type="search" name="q" aria-label="Rechercher sur le site" placeholder="Rechercher sur le site">
          <button type="submit" aria-label="Rechercher">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>
          </button>
        </form>
      </div>
    </div>
  </footer>'''


COOKIE_UI = '''<div class="cookie-banner" role="region" aria-label="Gestion des cookies" hidden data-cookie-banner>
    <div class="cookie-banner__text">
      <h2>Votre vie privée compte</h2>
      <p>Nous utilisons des cookies strictement nécessaires au fonctionnement du site. Avec votre accord, nous utilisons aussi des cookies de mesure d’audience et affichons des contenus externes (carte). Vous pouvez changer d’avis à tout moment via « Gérer les cookies » en bas de page. <a href="confidentialite.html#cookies">En savoir plus</a></p>
    </div>
    <div class="cookie-banner__actions">
      <button type="button" class="cookie-btn cookie-btn--ghost" data-cookie-reject>Tout refuser</button>
      <button type="button" class="cookie-btn cookie-btn--ghost" data-cookie-open>Personnaliser</button>
      <button type="button" class="cookie-btn cookie-btn--solid" data-cookie-accept>Tout accepter</button>
    </div>
  </div>

  <dialog class="cookie-modal" aria-labelledby="cookie-modal-title" data-cookie-modal>
    <form method="dialog" data-cookie-form>
      <div class="cookie-modal__head">
        <h2 id="cookie-modal-title">Préférences de cookies</h2>
        <button type="submit" class="cookie-modal__close" value="cancel" aria-label="Fermer">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>
        </button>
      </div>
      <div class="cookie-modal__body">
        <p>Choisissez les catégories de cookies que vous acceptez. Votre choix est conservé 6 mois, puis nous vous le redemanderons. <a class="link" href="confidentialite.html#cookies">Politique de cookies</a></p>
        <div class="cookie-cat">
          <div class="cookie-cat__row"><h3>Cookies nécessaires</h3><span class="cookie-cat__always">Toujours actifs</span></div>
          <p>Indispensables au fonctionnement du site (mémorisation de vos choix de cookies). Ils ne collectent aucune donnée à des fins publicitaires.</p>
        </div>
        <div class="cookie-cat">
          <div class="cookie-cat__row"><h3 id="cc-analytics">Mesure d’audience</h3>
            <label class="switch"><input type="checkbox" name="analytics" aria-labelledby="cc-analytics"><span></span></label></div>
          <p>Nous aident à comprendre comment le site est utilisé (pages vues, durée de visite) afin de l’améliorer. Données statistiques anonymisées.</p>
        </div>
        <div class="cookie-cat">
          <div class="cookie-cat__row"><h3 id="cc-external">Contenus externes</h3>
            <label class="switch"><input type="checkbox" name="external" aria-labelledby="cc-external"><span></span></label></div>
          <p>Permettent d’afficher des contenus hébergés par des tiers, comme la carte OpenStreetMap de la page Contact. Ces services peuvent recevoir votre adresse IP.</p>
        </div>
      </div>
      <div class="cookie-modal__foot">
        <button type="button" class="cookie-btn cookie-btn--ghost" data-cookie-reject>Tout refuser</button>
        <button type="button" class="cookie-btn cookie-btn--ghost" data-cookie-save>Enregistrer mes choix</button>
        <button type="button" class="cookie-btn cookie-btn--solid" data-cookie-accept>Tout accepter</button>
      </div>
    </form>
  </dialog>'''


def render_page(meta, body, active):
    # Cadre autour des photos de cartes : permet le zoom au survol sans déborder
    body = re.sub(r'(<img [^>]*class="media"[^>]*>)', r'<div class="media-wrap">\1</div>', body)
    title = meta["title"]
    full_title = f'{title} – {SITE["full_name"]}' if meta["slug"] != "index" else meta.get("seo_title", title)
    desc = html.escape(meta.get("description", ""), quote=True)
    url = SITE["url"] + ("" if meta["slug"] == "index" else f'{meta["slug"]}.html')
    og_img = SITE["url"] + photo_attrs(meta.get("og_image") or meta.get("hero", {}).get("image") or "hero")[0]
    robots = '\n  <meta name="robots" content="noindex, nofollow">' if SITE["maquette"] or meta["slug"] == "404" else ""
    jsonld = ""
    if meta["slug"] == "index":
        jsonld = '\n  <script type="application/ld+json">' + json.dumps({
            "@context": "https://schema.org", "@type": "NGO", "name": SITE["name"],
            "alternateName": SITE["full_name"], "slogan": "Save the next Generation", "url": SITE["url"],
            "logo": SITE["url"] + "assets/img/logo-save-future.png", "email": SITE["email"],
            "telephone": SITE["phone_link"],
            "address": {"@type": "PostalAddress", "addressLocality": "Abomey-Calavi", "addressCountry": "BJ"},
            "areaServed": "Bénin",
            "knowsAbout": ["Environnement et conservation", "Développement communautaire", "Autonomisation des femmes", "Écotourisme", "Énergies propres"],
            "description": "ONG béninoise à but non lucratif engagée en faveur de la protection de l’environnement, du développement durable et de l’autonomisation des communautés."},
            ensure_ascii=False) + "</script>"
    if meta.get("type") == "article":
        jsonld = '\n  <script type="application/ld+json">' + json.dumps({
            "@context": "https://schema.org", "@type": "NewsArticle", "headline": title,
            "datePublished": meta["date"], "image": og_img,
            "author": {"@type": "Organization", "name": SITE["name"]},
            "publisher": {"@type": "Organization", "name": SITE["name"]}}, ensure_ascii=False) + "</script>"

    if meta["slug"] == "index":
        content = body.replace("{{HEADER}}", render_header(active))
    else:
        content = render_page_hero(meta, active) + "\n\n  <main id=\"contenu\" tabindex=\"-1\">\n" + body + "\n  </main>"

    return f'''<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <script>document.documentElement.classList.add("js")</script>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(full_title)}</title>
  <meta name="description" content="{desc}">{robots}
  <meta name="theme-color" content="#031F3F">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="{"article" if meta.get("type") == "article" else "website"}">
  <meta property="og:locale" content="fr_FR">
  <meta property="og:site_name" content="{SITE["full_name"]}">
  <meta property="og:title" content="{html.escape(title, quote=True)}">
  <meta property="og:description" content="{desc}">
  <meta property="og:image" content="{og_img}">
  <meta property="og:url" content="{url}">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" type="image/png" href="assets/img/favicon.png">
  <link rel="apple-touch-icon" href="assets/img/apple-touch-icon.png">
  <link rel="preload" href="assets/fonts/barlow-normal-600-latin.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="assets/css/fonts.css">
  <link rel="stylesheet" href="assets/css/style.css">
  <link rel="stylesheet" href="assets/css/pages.css">{jsonld}
</head>
<body data-page="{meta["slug"]}">
  <a class="skip-link" href="#contenu">Aller au contenu principal</a>

  {content}

  {render_footer()}

  {COOKIE_UI}

  <script src="assets/js/consent.js"></script>
{"" if meta["slug"] != "recherche" else '  <script src="assets/js/search-index.js" defer></script>' + chr(10)}  <script src="assets/js/main.js" defer></script>
</body>
</html>
'''


# ---------------------------------------------------------------------------
# Cartes d'actualités
# ---------------------------------------------------------------------------
def article_card(a, heading="h3"):
    src, srcset, w, h = photo_attrs(a["image"])
    ss = f' srcset="{srcset}" sizes="(max-width: 700px) 100vw, 33vw"' if srcset else ""
    return f'''<article class="card" data-category="{a["category_slug"]}">
            <img class="media" src="{src}"{ss} width="{w}" height="{h}" loading="lazy" decoding="async" alt="{html.escape(a["image_alt"], quote=True)}">
            <p class="category">{a["category"]} · <time datetime="{a["date"]}">{fr_date(a["date"])}</time></p>
            <{heading} class="title-cond card__title"><a href="{a["slug"]}.html">{a["title"]}</a></{heading}>
            <p class="text">{a["excerpt"]}</p>
            <a class="link" href="{a["slug"]}.html" aria-label="Lire l’article : {html.escape(a["title"], quote=True)}">Lire l’article ›</a>
          </article>'''


def render_article_body(a, all_articles):
    related = [x for x in all_articles if x["slug"] != a["slug"]][:3]
    share_url = SITE["url"] + a["slug"] + ".html"
    from urllib.parse import quote
    u, t = quote(share_url, safe=""), quote(a["title"], safe="")
    return f'''
    <div class="container">
      <div class="article-layout">
        <article>
          <img class="article-cover" data-photo="{a["image"]}" alt="{html.escape(a["image_alt"], quote=True)}" data-sizes="(max-width: 1100px) 100vw, 900px">
          <div class="prose">
{a["body"]}
          </div>
        </article>
        <aside>
          <div class="aside-box">
            <h2>Partager cet article</h2>
            <div class="share">
              <a href="https://www.facebook.com/sharer/sharer.php?u={u}" target="_blank" rel="noopener" aria-label="Partager sur Facebook">{SOCIALS[0][1]}</a>
              <a href="https://www.linkedin.com/sharing/share-offsite/?url={u}" target="_blank" rel="noopener" aria-label="Partager sur LinkedIn">{SOCIALS[3][1]}</a>
              <a href="https://wa.me/?text={t}%20{u}" target="_blank" rel="noopener" aria-label="Partager sur WhatsApp"><svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 00-8.6 15.1L2 22l5-1.3A10 10 0 1012 2zm5.4 14.2c-.2.6-1.3 1.2-1.8 1.3-.5 0-.9.2-3-.6-2.5-1-4.1-3.6-4.2-3.7-.1-.2-1-1.4-1-2.6s.6-1.9.9-2.1c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 2c.1.1.1.3 0 .5l-.3.5-.4.4c-.1.2-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.3 2.4 1.5.3.1.5.1.6-.1l.9-1c.2-.3.4-.2.6-.1l1.9.9c.3.1.5.2.5.3.1.1.1.6-.1 1.2z"/></svg></a>
              <button type="button" data-copy-link aria-label="Copier le lien de l’article"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M10 13a5 5 0 007.5.5l3-3a5 5 0 00-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 00-7.5-.5l-3 3a5 5 0 007 7l1.7-1.7"/></svg></button>
            </div>
            <p class="share-status" role="status" data-copy-status></p>
          </div>
          <div class="aside-box">
            <h2>Agir avec nous</h2>
            <p class="text text--sm">Chaque soutien compte pour préserver la nature et accompagner les communautés.</p>
            <a class="btn btn--lime btn--sm" href="don.html">Faire un don</a>
          </div>
        </aside>
      </div>
    </div>

    <section class="section--light" aria-labelledby="t-related">
      <div class="container container--tight-top">
        <h2 class="h2" id="t-related">À lire aussi</h2>
        <hr class="rule">
        <div class="grid-3">
          {"".join(article_card(r) for r in related)}
        </div>
      </div>
    </section>'''


# ---------------------------------------------------------------------------
# Recherche : index de texte
# ---------------------------------------------------------------------------
def strip_tags(s):
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------
def build():
    articles = load_articles()
    don_form = (SRC / "partials" / "don-form.html").read_text(encoding="utf-8")
    latest = "\n          ".join(article_card(a) for a in articles[:3])
    all_cards = "\n          ".join(article_card(a, "h2") for a in articles)

    pages = []
    for p in sorted((SRC / "pages").glob("*.html")):
        meta, body = read_source(p)
        pages.append((meta, body))
    for a in articles:
        meta = dict(a)
        meta["type"] = "article"
        meta.setdefault("breadcrumb", [["actualites.html", "Actualités"]])
        meta["hero"] = {"title": a["title"], "eyebrow": a["category"], "image": a["image"],
                        "position": a.get("position", "center"), "crumb": "Article",
                        "meta": f'<p class="page-hero__meta">Publié le <time datetime="{a["date"]}">{fr_date(a["date"])}</time> · Équipe Save Future</p>'}
        meta["nav"] = "actualites"
        pages.append((meta, render_article_body(a, articles)))

    index = []
    for meta, body in pages:
        body = (body.replace("{{DON_FORM}}", don_form)
                    .replace("{{ARTICLES_LATEST}}", latest)
                    .replace("{{ARTICLES_ALL}}", all_cards))
        body = expand_photos(body)
        out = render_page(meta, body, meta.get("nav", ""))
        (ROOT / f'{meta["slug"]}.html').write_text(out, encoding="utf-8")
        if meta["slug"] not in ("404", "recherche"):
            index.append({"u": f'{meta["slug"]}.html', "t": meta.get("hero", {}).get("title", meta["title"]) if meta["slug"] != "index" else "Accueil",
                          "d": meta.get("description", ""), "x": strip_tags(body)[:4000]})
        print("  ok", meta["slug"] + ".html")

    (ROOT / "assets/js/search-index.js").write_text(
        "/* Généré par build.py — ne pas modifier */\nwindow.SF_SEARCH_INDEX = " +
        json.dumps(index, ensure_ascii=False) + ";\n", encoding="utf-8")

    today = date.today().isoformat()
    urls = "".join(f"  <url><loc>{SITE['url']}{'' if m['slug'] == 'index' else m['slug'] + '.html'}</loc><lastmod>{today}</lastmod></url>\n"
                   for m, _ in pages if m["slug"] not in ("404", "recherche"))
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n', encoding="utf-8")
    robots = "User-agent: *\nDisallow: /\n" if SITE["maquette"] else f"User-agent: *\nAllow: /\n\nSitemap: {SITE['url']}sitemap.xml\n"
    (ROOT / "robots.txt").write_text(robots, encoding="utf-8")
    print(f"\n{len(pages)} pages générées.")


if __name__ == "__main__":
    build()
