#!/usr/bin/env python3
"""
Construit le site web du rapport à partir du fichier Word.

Usage (depuis la racine du dépôt) :
    python3 tools/build_site.py

Entrées :
    source/rapport.docx   rapport Word final
    source/logo.png       logo Drone Inspect Gabon
    source/rapport.pdf    (facultatif) PDF officiel ; sinon il est généré avec LibreOffice

Sorties :
    index.html, assets/img/*, assets/pdf/*

Dépendances : pandoc, python3 avec beautifulsoup4 et Pillow,
LibreOffice (uniquement si source/rapport.pdf est absent).
"""
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source"
IMG = ROOT / "assets" / "img"
FULL = IMG / "full"
PDF_DIR = ROOT / "assets" / "pdf"

# --------------------------------------------------------------------------
# Métadonnées du rapport (à modifier ici si le rapport change)
# --------------------------------------------------------------------------
META = {
    "titre": "Relevé et caractérisation des obstacles",
    "aerodrome": "Aérodrome de Gamba – FOGX",
    "soustitre": "Mission d’actualisation de l’inventaire des obstacles par acquisition "
                 "LiDAR aéroportée et imagerie photogrammétrique",
    "client": "ASSALA",
    "prestataire": "Drone Inspect Gabon",
    "reference": "DROING-ASSALA-FOGX-RPT-2026-001",
    "version": "V0",
    "date": "Juillet 2026",
    "pdf_nom": "FOGX_Rapport_Releve_Obstacles_Juillet2026.pdf",
}

CHIFFRES = [
    ("39", "obstacles inventoriés"),
    ("21", "nouveaux obstacles"),
    ("10", "obstacles de 2014 non retrouvés"),
    ("600 ha", "de VSS couverts par le LiDAR"),
    ("1 802,9 m", "entre seuils"),
    ("12/30", "désignation calculée"),
]

# Livrables proposés au téléchargement (fichiers placés dans source/livrables/)
LIVRABLES = [
    ("FOGX_Fiches_des_obstacles.pdf", "Fiches individuelles des obstacles",
     "Annexe G – 39 fiches : coordonnées, altitudes, vues orthophoto, MNS et nuage de points."),
    ("FOGX_Inventaire_obstacles_juillet2026.xlsx", "Inventaire des obstacles (Excel)",
     "Annexes A et B – inventaire consolidé, ARP et seuils, obstacles non retrouvés."),
    ("FOGX_Plan_obstacles_orthophoto.pdf", "Plan E-1 – Obstacles sur orthophotographie",
     "Cartographie des obstacles sur l’orthophotographie (DOM)."),
    ("FOGX_Plan_obstacles_MNS.pdf", "Plan E-2 – Obstacles sur MNS",
     "Cartographie des obstacles sur le modèle numérique de surface."),
    ("FOGX_Plan_obstacles_MNT.pdf", "Plan E-3 – Obstacles sur MNT",
     "Cartographie des obstacles sur le modèle numérique de terrain."),
]

# Liens ajoutés sur la liste des annexes du rapport
LIENS_ANNEXES = {
    "A": "assets/livrables/FOGX_Inventaire_obstacles_juillet2026.xlsx",
    "B": "assets/livrables/FOGX_Inventaire_obstacles_juillet2026.xlsx",
    "E": "#livrables",
    "G": "assets/livrables/FOGX_Fiches_des_obstacles.pdf",
}

MAX_WEB = 1800      # largeur max des images affichées
MAX_FULL = 3200     # largeur max des images en plein écran


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, check=True, **kw)


# --------------------------------------------------------------------------
# Images
# --------------------------------------------------------------------------
def save_image(src: Path, name: str):
    """Écrit une version web et une version plein écran ; renvoie (web, full, w, h)."""
    im = Image.open(src)
    has_alpha = im.mode in ("RGBA", "LA", "P")
    keep_png = src.suffix.lower() == ".png" and src.stat().st_size < 200_000
    out = []
    for folder, maxw, q in ((IMG, MAX_WEB, 82), (FULL, MAX_FULL, 88)):
        x = im.copy()
        if x.width > maxw:
            x = x.resize((maxw, round(x.height * maxw / x.width)), Image.LANCZOS)
        if keep_png:
            path = folder / f"{name}.png"
            x.save(path, optimize=True)
        else:
            if has_alpha:
                bg = Image.new("RGB", x.size, (255, 255, 255))
                x = x.convert("RGBA")
                bg.paste(x, mask=x.split()[-1])
                x = bg
            path = folder / f"{name}.jpg"
            x.convert("RGB").save(path, quality=q, optimize=True, progressive=True)
        out.append(path)
    w, h = Image.open(out[0]).size
    return out[0].relative_to(ROOT).as_posix(), out[1].relative_to(ROOT).as_posix(), w, h


def make_logo_white():
    """Logo en blanc sur fond transparent, pour le bandeau sombre."""
    im = Image.open(SRC / "logo.png").convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            lum = (r + g + b) / 3
            if lum > 235:
                px[x, y] = (255, 255, 255, 0)
            elif abs(r - g) < 18 and abs(g - b) < 18:          # gris / noir -> blanc
                px[x, y] = (255, 255, 255, int(255 * (1 - lum / 255)))
            # le vert du logo est conservé
    im = im.crop(im.getbbox())
    im.save(IMG / "logo-blanc.png", optimize=True)
    Image.open(SRC / "logo.png").save(IMG / "logo.png", optimize=True)


def make_client_logo():
    """Logo du client : version d'origine et version blanche pour les fonds sombres."""
    src = SRC / "logo_client.png"
    if not src.exists():
        return
    im = Image.open(src).convert("RGBA")
    im = im.crop(Image.eval(im.convert("L"), lambda v: 255 - v).getbbox() or (0, 0, im.width, im.height))
    im.save(IMG / "logo-client.png", optimize=True)
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if r > 150 and r - g > 60 and r - b > 60:      # barre rouge conservée
                continue
            lum = (r + g + b) / 3
            px[x, y] = (255, 255, 255, int(a * (1 - lum / 255)))
    im.save(IMG / "logo-client-blanc.png", optimize=True)


def make_hero(cover: Path):
    """Image d'accueil : source/hero.jpg si présent, sinon le haut de la photo de couverture."""
    if (SRC / "hero.jpg").exists():
        im = Image.open(SRC / "hero.jpg").convert("RGB")
        w, h = im.size
        top = im.crop((0, int(h * 0.18), w, int(h * 0.18) + int(w * 0.46)))
        if top.width > 2400:
            top = top.resize((2400, round(top.height * 2400 / top.width)), Image.LANCZOS)
        top.save(IMG / "hero-piste.jpg", quality=84, optimize=True, progressive=True)
        return
    im = Image.open(cover).convert("RGB")
    top = im.crop((0, 0, im.width, int(im.height * 0.485)))
    if top.width < 1600:
        top = top.resize((1600, round(top.height * 1600 / top.width)), Image.LANCZOS)
    top.save(IMG / "hero-piste.jpg", quality=84, optimize=True, progressive=True)
    bottom = im.crop((0, int(im.height * 0.52), im.width, im.height))
    bottom.save(IMG / "aerogare.jpg", quality=84, optimize=True, progressive=True)


# --------------------------------------------------------------------------
# Conversion du contenu
# --------------------------------------------------------------------------
CAPTION_RE = re.compile(r"^(Figure \d+|Photo \d+(\s*\([^)]*\))?|Tableau \d+|Plan E-\d+)\s*[–-]")


def text_of(tag):
    return " ".join(tag.get_text(" ", strip=True).split())


def is_caption(tag):
    return tag is not None and getattr(tag, "name", None) == "p" and bool(CAPTION_RE.match(text_of(tag)))


def next_tag(tag):
    n = tag.next_sibling
    while n is not None and isinstance(n, NavigableString) and not n.strip():
        n = n.next_sibling
    return n


def slug_badge(txt):
    t = txt.lower()
    if "nouveau" in t:
        return "nouveau"
    if "modifi" in t:
        return "modifie"
    if "inchang" in t:
        return "inchange"
    return ""


ACRONYMES = ["VSS", "ARP", "DOM", "MNT", "MNS", "LiDAR", "GNSS", "WGS", "UTM", "EGM2008",
             "FOGX", "OACI", "NOAA", "RNAV", "AIP", "ANAC", "OCA/H"]


def sentence_case(label):
    """« EMPRISE DU LEVÉ ET COUVERTURE DE LA VSS » -> « Emprise du levé et couverture de la VSS »."""
    if not label.isupper():
        return label
    out = label.capitalize()
    for acr in ACRONYMES:
        out = re.sub(rf"(?<![\w]){re.escape(acr.lower())}(?![\w])", acr, out, flags=re.I)
    return out


def ascii_slug(text, used):
    import unicodedata
    s = unicodedata.normalize("NFD", text)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60].strip("-") or "section"
    base, i = s, 2
    while s in used:
        s, i = f"{base}-{i}", i + 1
    used.add(s)
    return s


def convert(docx: Path, media_dir: Path):
    out = subprocess.run(
        ["pandoc", str(docx), "-t", "html5", f"--extract-media={media_dir}"],
        check=True, capture_output=True, text=True).stdout
    soup = BeautifulSoup(out, "html.parser")

    # 1. Récupérer la fiche de contrôle et les sigles, puis supprimer la couverture et le sommaire
    h1s = soup.find_all("h1")
    fiche = soup.find("h1", string=re.compile("FICHE DE CONTR"))
    fiche_table = fiche.find_next("table") if fiche else None
    sigles = soup.find("h1", string=re.compile("ACRONYMES"))
    sigles_table = sigles.find_next("table") if sigles else None
    intro = next(h for h in h1s if text_of(h).startswith("1."))
    cover_img = soup.find("img")
    cover_src = Path(cover_img["src"]) if cover_img else None
    fiche_html = str(fiche_table.extract()) if fiche_table else ""
    sigles_html = str(sigles_table.extract()) if sigles_table else ""
    for n in list(soup.contents):
        if n is intro:
            break
        n.extract()
    for h in soup.find_all("h1"):
        if not text_of(h):
            h.decompose()
    used = set()
    for h in soup.find_all(["h1", "h2"]):
        t = re.sub(r"^\d+(\.\d+)*\.\s*", "", text_of(h))
        h["id"] = ascii_slug(t, used)

    # 2. Figures
    images = []
    for img in list(soup.find_all("img")):
        src = Path(img["src"])
        if not src.is_absolute():
            src = (Path.cwd() / src).resolve()
        p = img.find_parent("p")
        cap_text = ""
        if p is not None:
            img.extract()
            leftover = text_of(p)
            if CAPTION_RE.match(leftover):
                cap_text = leftover
                p_anchor = p
            else:
                nxt = next_tag(p)
                if is_caption(nxt):
                    cap_text = text_of(nxt)
                    nxt.decompose()
                p_anchor = p
        else:
            p_anchor = img
        images.append((src, cap_text))
        idx = len(images)
        name = f"fig-{idx:02d}"
        web, full, w, h = save_image(src, name)
        fig = soup.new_tag("figure", attrs={"class": "fig"})
        a = soup.new_tag("a", href=full, attrs={"class": "zoom", "data-caption": cap_text})
        im = soup.new_tag("img", src=web, alt=cap_text or "Illustration du rapport",
                          loading="lazy", width=str(w), height=str(h))
        a.append(im)
        fig.append(a)
        if cap_text:
            fc = soup.new_tag("figcaption")
            fc.string = cap_text
            fig.append(fc)
        p_anchor.replace_with(fig)

    # Les plans E-1 à E-3 côte à côte
    plans = [f for f in soup.find_all("figure") if f.figcaption and f.figcaption.get_text().startswith("Plan E-")]
    if len(plans) > 1:
        grid = soup.new_tag("div", attrs={"class": "plans"})
        plans[0].insert_before(grid)
        for f in plans:
            grid.append(f.extract())

    # 3. Tableaux
    for t in list(soup.find_all("table")):
        for cg in t.find_all("colgroup"):
            cg.decompose()
        for tag in t.find_all(True):
            tag.attrs.pop("style", None)
            if tag.name == "tr":
                tag.attrs.pop("class", None)
        cap = next_tag(t)
        cap_text = text_of(cap) if is_caption(cap) else ""
        if cap_text:
            cap.decompose()
        wrap = soup.new_tag("figure", attrs={"class": "tbl"})
        t.wrap(wrap)
        scroller = soup.new_tag("div", attrs={"class": "tbl-scroll"})
        t.wrap(scroller)
        if cap_text:
            fc = soup.new_tag("figcaption")
            fc.string = cap_text
            wrap.append(fc)
        if cap_text.startswith("Tableau 4"):
            wrap["id"] = "inventaire"
            wrap["class"] = ["tbl", "inventaire"]
            tools = BeautifulSoup(
                '<div class="tbl-tools">'
                '<input type="search" id="inv-search" placeholder="Rechercher un obstacle (ex. GX0915, arbre, antenne)…" aria-label="Rechercher un obstacle">'
                '<div class="chips" role="group" aria-label="Filtrer par statut">'
                '<button class="chip active" data-f="">Tous</button>'
                '<button class="chip" data-f="inchange">Inchangés</button>'
                '<button class="chip" data-f="modifie">Hauteur modifiée</button>'
                '<button class="chip" data-f="nouveau">Nouveaux</button>'
                '</div><span id="inv-count"></span></div>', "html.parser")
            wrap.insert(0, tools)
            for tr in t.find_all("tr"):
                tds = tr.find_all("td")
                if len(tds) > 2:
                    st = slug_badge(text_of(tds[2]))
                    if st:
                        tr["data-statut"] = st
                        label = text_of(tds[2]).replace("Ancien – ", "").capitalize()
                        tds[2].clear()
                        b = soup.new_tag("span", attrs={"class": f"badge {st}"})
                        b.string = label
                        tds[2].append(b)
                    tds[0]["class"] = "id"

    # 4. Nettoyage des styles résiduels et soulignements des légendes
    for tag in soup.find_all(["u", "em"]):
        if tag.find_parent("figcaption"):
            tag.unwrap()
    for tag in soup.find_all(True):
        if tag.name not in ("img",):
            tag.attrs.pop("style", None)

    # 5. Liens de téléchargement sur la liste des annexes
    for p in soup.find_all("p"):
        m = re.match(r"^Annexe ([A-Z]) [–-]", text_of(p))
        if m and m.group(1) in LIENS_ANNEXES and not p.find("a"):
            href = LIENS_ANNEXES[m.group(1)]
            a = soup.new_tag("a", href=href, attrs={"class": "annex-link"})
            if not href.startswith("#"):
                a["download"] = ""
            for c in list(p.contents):
                a.append(c.extract())
            p.append(a)
            p["class"] = "annex-item"

    # 6. Sections et navigation
    nav = []
    body = []
    current = None
    for el in list(soup.contents):
        if getattr(el, "name", None) == "h1":
            sid = el.get("id") or f"s{len(nav)}"
            title = text_of(el)
            m = re.match(r"^(\d+)\.\s*(.*)$", title)
            num, label = (m.group(1), m.group(2)) if m else ("", title)
            label = sentence_case(label)
            nav.append({"id": sid, "num": num, "label": label, "subs": []})
            current = {"id": sid, "num": num, "label": label, "els": []}
            body.append(current)
            continue
        if current is None:
            continue
        if getattr(el, "name", None) == "h2":
            nav[-1]["subs"].append({"id": el.get("id"), "label": text_of(el)})
        current["els"].append(str(el))
    return nav, body, fiche_html, sigles_html, cover_src


# --------------------------------------------------------------------------
# Page HTML
# --------------------------------------------------------------------------
def render(nav, body, fiche_html, sigles_html):
    esc = html.escape
    nav_html = []
    for s in nav:
        subs = "".join(f'<li><a href="#{esc(x["id"])}">{esc(x["label"])}</a></li>' for x in s["subs"])
        num = f'<span class="n">{esc(s["num"])}</span>' if s["num"] else '<span class="n">·</span>'
        nav_html.append(
            f'<li><a class="lvl1" href="#{esc(s["id"])}">{num}{esc(s["label"])}</a>'
            + (f'<ul>{subs}</ul>' if subs else "") + "</li>")
    sections = []
    for s in body:
        kicker = f'Chapitre {esc(s["num"])}' if s["num"] else "Annexes techniques"
        sections.append(
            f'<section class="chap" id="{esc(s["id"])}">'
            f'<header class="chap-head"><span class="kicker">{kicker}</span>'
            f'<h2 class="chap-title">{esc(s["label"])}</h2></header>'
            + "".join(s["els"]).replace("<h2", "<h3").replace("</h2>", "</h3>")
            + "</section>")
    stats = "".join(f'<div class="stat"><b>{esc(v)}</b><span>{esc(l)}</span></div>' for v, l in CHIFFRES)
    m = {k: esc(v) for k, v in META.items()}
    pdf = f"assets/pdf/{META['pdf_nom']}"
    pdf_size = (ROOT / pdf).stat().st_size / 1e6 if (ROOT / pdf).exists() else 0
    template = (ROOT / "tools" / "template.html").read_text(encoding="utf8")
    return (template
            .replace("{{NAV}}", "".join(nav_html))
            .replace("{{SECTIONS}}", "".join(sections))
            .replace("{{STATS}}", stats)
            .replace("{{FICHE}}", fiche_html)
            .replace("{{SIGLES}}", sigles_html)
            .replace("{{LIVRABLES}}", build_livrables())
            .replace("{{PDF}}", pdf)
            .replace("{{PDF_SIZE}}", f"{pdf_size:.1f}".replace(".", ","))
            .replace("{{TITRE}}", m["titre"])
            .replace("{{AERODROME}}", m["aerodrome"])
            .replace("{{SOUSTITRE}}", m["soustitre"])
            .replace("{{CLIENT}}", m["client"])
            .replace("{{PRESTATAIRE}}", m["prestataire"])
            .replace("{{REFERENCE}}", m["reference"])
            .replace("{{VERSION}}", m["version"])
            .replace("{{DATE}}", m["date"]))


def build_livrables():
    """Copie les livrables dans assets/livrables et renvoie le HTML des cartes."""
    dest = ROOT / "assets" / "livrables"
    dest.mkdir(parents=True, exist_ok=True)
    keep = {f for f, _, _ in LIVRABLES}
    for old in dest.iterdir():
        if old.is_file() and old.name not in keep:
            old.unlink()
    cards = []
    for fname, titre, desc in LIVRABLES:
        src = SRC / "livrables" / fname
        if not src.exists():
            print(f"Livrable absent, ignoré : {fname}")
            continue
        shutil.copyfile(src, dest / fname)
        size = src.stat().st_size / 1e6
        ext = src.suffix.lower().lstrip(".")
        taille = f"{size:.1f}".replace(".", ",") + " Mo" if size >= 0.1 else f"{src.stat().st_size // 1024} Ko"
        cards.append(
            f'<a class="liv" href="assets/livrables/{html.escape(fname)}" download>'
            f'<span class="liv-ext {ext}">{ext.upper()}</span>'
            f'<span class="liv-body"><b>{html.escape(titre)}</b><span>{html.escape(desc)}</span></span>'
            f'<span class="liv-size">{taille}<i aria-hidden="true">↓</i></span></a>')
    return "".join(cards)


def build_pdf():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    target = PDF_DIR / META["pdf_nom"]
    for old in PDF_DIR.glob("*.pdf"):
        if old != target:
            old.unlink()
    if (SRC / "rapport.pdf").exists():
        shutil.copy(SRC / "rapport.pdf", target)
        return
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        if target.exists():
            print("LibreOffice absent : le PDF existant est conservé.")
            return
        sys.exit("Erreur : ajoutez source/rapport.pdf ou installez LibreOffice.")
    with tempfile.TemporaryDirectory() as tmp:
        run([soffice, "--headless", "--convert-to", "pdf", "--outdir", tmp, str(SRC / "rapport.docx")])
        shutil.move(Path(tmp) / "rapport.pdf", target)


def main():
    docx = SRC / "rapport.docx"
    if not docx.exists():
        sys.exit("Erreur : source/rapport.docx introuvable.")
    for folder in (IMG, FULL):
        folder.mkdir(parents=True, exist_ok=True)
        for f in folder.glob("fig-*"):
            f.unlink()
    build_pdf()
    make_logo_white()
    make_client_logo()
    with tempfile.TemporaryDirectory() as tmp:
        cwd = os.getcwd()
        os.chdir(tmp)
        try:
            nav, body, fiche, sigles, cover = convert(docx, Path(tmp))
        finally:
            os.chdir(cwd)
        if cover is not None:
            make_hero(Path(tmp) / cover if not cover.is_absolute() else cover)
        page = render(nav, body, fiche, sigles)
    (ROOT / "index.html").write_text(page, encoding="utf8")
    print(f"OK : index.html ({len(page)//1024} Ko), {len(list(IMG.glob('fig-*')))} images.")


if __name__ == "__main__":
    main()
