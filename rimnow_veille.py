#!/usr/bin/env python3
"""
Veille rimnow.com sans dépêche perdue.

collecter  (GitHub Actions, toutes les 30 min)
    Lit les pages chronologiques de rimnow : now.html (arabe) et now-fr (français).
    Descend dans la pagination jusqu'à retrouver des dépêches déjà connues et
    enregistre les nouvelles dans data/lots/AAAA-MM-JJ/HHMMSS.jsonl (un petit
    fichier par passage, jamais réécrit).

nouvelles  (tâche planifiée sur le Mac, sans accès au site)
    Donne les dépêches vues APRÈS un curseur (horodatage du passage précédent),
    éventuellement pré-filtrées sur les mots d'un referentiel.json, et affiche
    le curseur à enregistrer pour le passage suivant. Le Mac peut rester éteint
    plusieurs jours : rien n'est perdu tant que le curseur a moins de
    --retention-jours.

Dépendances : requests + beautifulsoup4 pour « collecter » ; rien pour « nouvelles ».
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

UTC = timezone.utc
ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
LOTS = DATA_DIR / "lots"
STATE = DATA_DIR / "etat.json"
LEGACY_STORE = DATA_DIR / "rimnow.jsonl"

# Fils chronologiques de rimnow : (langue, URL page 1, modèle des pages suivantes)
FEEDS = [
    ("ar", "https://www.rimnow.com/now.html",
     "https://www.rimnow.com/now.html?Itemid=274&page={n}"),
    ("fr", "https://www.rimnow.com/now-fr",
     "https://www.rimnow.com/now-fr.html?Itemid=368&page={n}"),
]

USER_AGENT = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 rimnow-veille")
SOCIAL_HOSTS = ("facebook.com", "fb.com", "twitter.com", "x.com", "youtube.com",
                "instagram.com", "t.me", "whatsapp.com", "tiktok.com", "linkedin.com")

# Mots toujours retenus par « nouvelles » (règles d'attribution de la veille)
TOUJOURS = ["الناطق باسم الحكومة", "ببانا", "ببانه", "Babana", "porte-parole du gouvernement",
            "مجلس الوزراء", "Conseil des ministres", "والي", "wali"]


# --------------------------------------------------------------------------
# Âges relatifs : « منذ 3 ساعات », « منذ دقيقتين », « Il y a 7 heures », ...
# --------------------------------------------------------------------------
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
AGE_AR = re.compile(r"^\u0645\u0646\u0630\s*(?:(?P<num>\d+)\s*)?(?P<unit>[\u0600-\u06FF]+)")
AGE_FR = re.compile(r"^il y a\s+(?P<num>\d+|une?|quelques)?\s*(?P<unit>[a-zéû]+)", re.I)
DUALS = {"دقيقتين", "دقيقتان", "ساعتين", "ساعتان", "يومين", "يومان",
         "أسبوعين", "اسبوعين", "أسبوعان", "شهرين", "شهران", "ثانيتين", "ثانيتان"}


def _unit_ar(u: str) -> int | None:
    for prefixes, secs in ((("ثاني", "ثوان"), 1), (("دقي", "دقائق"), 60), (("ساع",), 3600),
                           (("يوم", "أيام", "ايام"), 86400),
                           (("أسبوع", "اسبوع", "أسابيع", "اسابيع"), 604800),
                           (("شهر", "أشهر", "اشهر"), 2592000),
                           (("سن", "عام", "أعوام", "اعوام"), 31536000),
                           (("لحظ", "قليل"), 0)):
        if u.startswith(prefixes):
            return secs
    return None


def _unit_fr(u: str) -> int | None:
    u = u.lower()
    for prefixes, secs in ((("seconde",), 1), (("minute", "min"), 60), (("heure", "h"), 3600),
                           (("jour",), 86400), (("semaine",), 604800), (("mois",), 2592000),
                           (("an",), 31536000), (("instant",), 0)):
        if u.startswith(prefixes):
            return secs
    return None


def parse_age(text: str) -> int | None:
    """Âge en secondes (borne basse), ou None si le texte n'est pas un âge seul."""
    t = re.sub(r"^[\s\W_]+|[\s\W_]+$", "", text.translate(AR_DIGITS))
    if len(t) > 25:
        return None
    m = AGE_AR.match(t)
    if m:
        unit, secs = m.group("unit"), _unit_ar(m.group("unit"))
        if secs is None:
            return None
        n = int(m.group("num")) if m.group("num") else (2 if unit in DUALS else 1)
        return n * secs
    m = AGE_FR.match(t)
    if m:
        secs = _unit_fr(m.group("unit"))
        if secs is None:
            return None
        num = (m.group("num") or "1").lower()
        n = int(num) if num.isdigit() else 1
        return n * secs
    return None


def age_precision(text: str | None) -> int:
    """Précision (en secondes) d'un âge affiché : « منذ 10 دقائق » -> 60,
    « منذ 3 ساعات » -> 3600, « منذ يوم » -> 86400. Inconnu -> 86400."""
    t = re.sub(r"^[\s\W_]+|[\s\W_]+$", "", (text or "").translate(AR_DIGITS))
    m = AGE_AR.match(t)
    if m:
        secs = _unit_ar(m.group("unit"))
    else:
        m = AGE_FR.match(t)
        secs = _unit_fr(m.group("unit")) if m else None
    return max(secs, 60) if secs is not None else 86400


# --------------------------------------------------------------------------
# Analyse d'une page : un lien suivi, dans l'ordre du document, d'un âge relatif
# --------------------------------------------------------------------------
def _is_source_link(url: str) -> bool:
    return "/rssaggregator/source/" in url or "view=source" in url


def parse_page(html, page_url: str) -> list[dict]:
    from bs4 import BeautifulSoup, Comment, NavigableString, Tag

    soup = BeautifulSoup(html, "html.parser")
    items, current, source_name = [], None, None
    for node in (soup.body or soup).descendants:
        if isinstance(node, Tag):
            if node.name != "a":
                continue
            href = (node.get("href") or "").strip()
            if not href or href.startswith(("#", "javascript:", "mailto:")):
                continue
            url = urljoin(page_url, href)
            host = (urlparse(url).hostname or "").lower()
            text = " ".join(node.get_text(" ", strip=True).split())
            if _is_source_link(url):
                source_name = text or source_name
                continue
            if not text or any(host == h or host.endswith("." + h) for h in SOCIAL_HOSTS):
                continue
            current = {"url": url, "title": text, "source": source_name, "age_s": None}
            items.append(current)
        elif isinstance(node, NavigableString) and not isinstance(node, Comment):
            if current is None or current["age_s"] is not None:
                continue
            if node.find_parent(["a", "script", "style"]) is not None:
                continue
            s = str(node).strip()
            if "منذ" not in s[:6] and not re.match(r"^\W{0,3}il y a", s, re.I):
                continue
            age = parse_age(s)
            if age is not None:
                current["age_s"] = age
                current["age_txt"] = " ".join(s.split())
    return [i for i in items if i["age_s"] is not None]


# --------------------------------------------------------------------------
# Stockage : data/lots/AAAA-MM-JJ/HHMMSS.jsonl
# --------------------------------------------------------------------------
TASHKEEL = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFKC", text or "").lower()
    t = TASHKEEL.sub("", t)
    t = re.sub("[إأآٱ]", "ا", t).replace("ة", "ه").replace("ى", "ي")
    t = "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^\w\s]", " ", t).split())


def iso(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def from_iso(s: str) -> datetime:
    s = s.strip().replace(" ", "T")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def load_items(since_days: float | None = None) -> list[dict]:
    items = []
    if not LOTS.exists():
        return items
    cut = (datetime.now(UTC) - timedelta(days=since_days)).date() if since_days else None
    for day in sorted(LOTS.iterdir()):
        if not day.is_dir():
            continue
        try:
            d = datetime.strptime(day.name, "%Y-%m-%d").date()
        except ValueError:
            continue
        if cut and d < cut:
            continue
        for f in sorted(day.glob("*.jsonl")):
            with f.open(encoding="utf-8") as fh:
                items.extend(json.loads(l) for l in fh if l.strip())
    return items


def write_lot(items: list[dict], when: datetime) -> Path:
    day = LOTS / when.strftime("%Y-%m-%d")
    day.mkdir(parents=True, exist_ok=True)
    path = day / (when.strftime("%H%M%S") + ".jsonl")
    with path.open("w", encoding="utf-8") as fh:
        for it in items:
            fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    return path


def migrate_legacy() -> None:
    """Reprend l'ancien fichier unique data/rimnow.jsonl (première version)."""
    if not LEGACY_STORE.exists():
        return
    with LEGACY_STORE.open(encoding="utf-8") as fh:
        old = [json.loads(l) for l in fh if l.strip()]
    for it in old:
        it.setdefault("langue", "ar")
    if old:
        write_lot(old, from_iso(max(i["vu_le"] for i in old)))
    LEGACY_STORE.unlink()


# --------------------------------------------------------------------------
# collecter
# --------------------------------------------------------------------------
def fetch(session, url: str, retries: int = 3) -> bytes:
    last = None
    for attempt in range(retries):
        try:
            r = session.get(url, timeout=30)
            r.raise_for_status()
            return r.content
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"échec {url} : {last}")


def collect_feed(session, lang, first_url, page_tpl, known_urls, known_titles,
                 first_run, args) -> tuple[list[dict], dict]:
    new, info = [], {"pages": 0, "nouvelles": 0, "tronquee": False, "erreur": None}
    for page in range(1, args.max_pages + 1):
        url = first_url if page == 1 else page_tpl.format(n=page)
        fetched_at = datetime.now(UTC)
        try:
            html = fetch(session, url)
        except RuntimeError as exc:
            info["erreur"] = str(exc)
            break
        parsed = parse_page(html, url)
        info["pages"] += 1
        if page == 1 and len(parsed) < args.min_items:
            dbg = DATA_DIR / f"debug_{lang}_page1.html"
            dbg.write_bytes(html)
            info["erreur"] = (f"seulement {len(parsed)} dépêches reconnues en page 1 "
                              f"(structure du site changée ?) ; HTML dans {dbg.name}")
            break
        count = 0
        for it in parsed:
            if it["url"] in known_urls:
                continue
            known_urls.add(it["url"])
            key = (it["source"], normalize(it["title"]))
            if key in known_titles:          # même dépêche republiée sous une autre URL
                continue
            known_titles.add(key)
            new.append({
                "id": hashlib.sha1(it["url"].encode()).hexdigest()[:16],
                "langue": lang,
                "url": it["url"],
                "titre": it["title"],
                "source": it["source"],
                "vu_le": iso(fetched_at),
                "publie_vers": iso(fetched_at - timedelta(seconds=it["age_s"])),
                "age_affiche": it.get("age_txt"),
                "precision_min": age_precision(it.get("age_txt")) // 60,
            })
            count += 1
        info["nouvelles"] += count
        oldest_h = max(i["age_s"] for i in parsed) / 3600 if parsed else 0
        print(f"[{lang}] page {page}: {len(parsed)} dépêches, {count} nouvelles, "
              f"plus ancienne ≈ {oldest_h:.1f} h")
        if not parsed:
            break
        if first_run:
            if oldest_h >= args.premiere_fois_heures:
                break
        elif count == 0 and oldest_h >= args.marge_heures:
            break
        time.sleep(args.pause)
    else:
        info["tronquee"] = True
    return new, info


def cmd_collecter(args) -> int:
    import requests

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    migrate_legacy()
    now = datetime.now(UTC)
    recent = load_items(since_days=3)
    known_urls = {i["url"] for i in recent}
    known_titles = {(i.get("source"), normalize(i["titre"])) for i in recent}
    langs_seen = {i.get("langue", "ar") for i in recent}

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "ar,fr;q=0.8"})

    all_new, infos = [], {}
    for lang, first_url, tpl in FEEDS:
        new, info = collect_feed(session, lang, first_url, tpl, known_urls, known_titles,
                                 lang not in langs_seen, args)
        all_new += new
        infos[lang] = info

    if all_new:
        print("écrit :", write_lot(all_new, now).relative_to(ROOT))

    # Rétention : on supprime les dossiers de jours trop anciens
    cut = (now - timedelta(days=args.retention_jours)).strftime("%Y-%m-%d")
    for day in LOTS.iterdir() if LOTS.exists() else []:
        if day.is_dir() and day.name < cut:
            for f in day.glob("*"):
                f.unlink()
            day.rmdir()

    STATE.write_text(json.dumps({"derniere_collecte": iso(now), "fils": infos},
                                ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
