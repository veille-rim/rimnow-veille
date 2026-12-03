#!/usr/bin/env python3
"""
Veille rimnow.com sans trou entre deux rapports.

Principe
--------
* `collecter` : lit la page chronologique https://www.rimnow.com/now.html
  (toutes les sources, 100 dépêches par page) et descend dans la pagination
  jusqu'à retrouver des dépêches déjà connues. Chaque nouvelle dépêche est
  ajoutée, sans doublon, à data/rimnow.jsonl avec l'heure où elle a été vue.
  À lancer souvent (toutes les 30 min, via GitHub Actions).

* `fenetre` : extrait du fichier les dépêches vues pendant le dernier
  créneau de N heures (créneaux fixes et contigus : 00h-04h, 04h-08h, ...).
  Deux rapports successifs couvrent donc des périodes qui se touchent
  sans se chevaucher : rien n'est perdu, rien n'est compté deux fois.
  Aucun accès réseau n'est nécessaire pour cette commande.

Dépendances : requests, beautifulsoup4 (Python 3.9+).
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

BASE_URL = "https://www.rimnow.com/now.html"
ITEMID = "274"
DATA_DIR = Path(__file__).resolve().parent / "data"
STORE = DATA_DIR / "rimnow.jsonl"
STATE = DATA_DIR / "etat.json"
DEBUG_HTML = DATA_DIR / "debug_page1.html"

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 rimnow-veille"
)
SOCIAL_HOSTS = ("facebook.com", "fb.com", "twitter.com", "x.com", "youtube.com",
                "instagram.com", "t.me", "whatsapp.com", "tiktok.com", "linkedin.com")

UTC = timezone.utc


# --------------------------------------------------------------------------
# Âge relatif en arabe : « منذ 3 ساعات », « منذ دقيقتين », « منذ يوم », ...
# --------------------------------------------------------------------------
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
AGE_RE = re.compile(r"^منذ\s*(?:(?P<num>\d+)\s*)?(?P<unit>[؀-ۿ]+)")
DUALS = {"دقيقتين", "دقيقتان", "ساعتين", "ساعتان", "يومين", "يومان",
         "أسبوعين", "اسبوعين", "أسبوعان", "شهرين", "شهران", "ثانيتين", "ثانيتان"}


def _unit_seconds(unit: str) -> int | None:
    if unit.startswith(("ثاني", "ثوان")):
        return 1
    if unit.startswith(("دقي", "دقائق")):
        return 60
    if unit.startswith("ساع"):
        return 3600
    if unit.startswith(("يوم", "أيام", "ايام")):
        return 86400
    if unit.startswith(("أسبوع", "اسبوع", "أسابيع", "اسابيع")):
        return 7 * 86400
    if unit.startswith(("شهر", "أشهر", "اشهر")):
        return 30 * 86400
    if unit.startswith(("سن", "عام", "أعوام", "اعوام")):
        return 365 * 86400
    if unit.startswith(("لحظ", "قليل")):   # « منذ لحظات », « منذ قليل »
        return 0
    return None


def parse_age(text: str) -> int | None:
    """Retourne l'âge en secondes (borne basse) ou None si ce n'est pas un âge."""
    t = text.translate(AR_DIGITS)
    t = re.sub(r"^[\s\W_]+|[\s\W_]+$", "", t)          # ponctuation en bordure
    m = AGE_RE.match(t)
    if not m:
        return None
    # La chaîne doit être un âge seul (pas « آخر تحديث: منذ ... » ni un titre).
    if len(t) > 25:
        return None
    unit = m.group("unit")
    secs = _unit_seconds(unit)
    if secs is None:
        return None
    if m.group("num"):
        n = int(m.group("num"))
    elif unit in DUALS:
        n = 2
    else:
        n = 1
    return n * secs


# --------------------------------------------------------------------------
# Analyse d'une page now.html
# --------------------------------------------------------------------------
def _is_source_link(url: str) -> bool:
    return "/rssaggregator/source/" in url or "view=source" in url


def parse_page(html: str | bytes, page_url: str) -> list[dict]:
    """Chaque dépêche = un lien suivi (dans l'ordre du document) d'un âge relatif.

    On ne dépend d'aucune classe CSS : on parcourt le document dans l'ordre,
    on retient le dernier lien rencontré, et le premier texte « منذ ... » qui
    suit lui est attribué. Le nom de la source est le texte du dernier lien
    vers une page « source » de rimnow.
    """
    from bs4 import BeautifulSoup, Comment, NavigableString, Tag

    soup = BeautifulSoup(html, "html.parser")
    root = soup.body or soup
    items: list[dict] = []
    current: dict | None = None
    source_name: str | None = None

    for node in root.descendants:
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
            if any(host == h or host.endswith("." + h) for h in SOCIAL_HOSTS) or not text:
                continue
            current = {"url": url, "title": text, "source": source_name, "age_s": None}
            items.append(current)
        elif isinstance(node, NavigableString) and not isinstance(node, Comment):
            if current is None or current["age_s"] is not None:
                continue
            if node.find_parent(["a", "script", "style"]) is not None:
                continue
            s = str(node).strip()
            if "منذ" not in s[:6]:          # « منذ ... », éventuellement après une puce
                continue
            age = parse_age(s)
            if age is not None:
                current["age_s"] = age
                current["age_txt"] = re.sub(r"\s+", " ", s)

    return [i for i in items if i["age_s"] is not None]


# --------------------------------------------------------------------------
# Stockage
# --------------------------------------------------------------------------
TASHKEEL = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFKC", text or "").lower()
    t = TASHKEEL.sub("", t)
    t = re.sub("[إأآٱ]", "ا", t).replace("ة", "ه").replace("ى", "ي")
    t = "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^\w\s]", " ", t).split())


def item_id(url: str) -> str:
    return hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]


def iso(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def from_iso(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


def load_store() -> list[dict]:
    if not STORE.exists():
        return []
    with STORE.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def save_store(items: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    items.sort(key=lambda i: (i["vu_le"], i["id"]))
    tmp = STORE.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    tmp.replace(STORE)


# --------------------------------------------------------------------------
# Commande : collecter
# --------------------------------------------------------------------------
def fetch(session, page: int, retries: int = 3) -> str:
    params = {"Itemid": ITEMID, "page": str(page)} if page > 1 else None
    last_exc = None
    for attempt in range(retries):
        try:
            r = session.get(BASE_URL, params=params, timeout=30)
            r.raise_for_status()
            return r.content
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Échec page {page} : {last_exc}")


def cmd_collecter(args) -> int:
    import requests

    store = load_store()
    known_urls = {i["url"] for i in store}
    now = datetime.now(UTC)
    # Doublons de titre (même source, même titre, URL différente) sur 48 h
    recent_cut = now - timedelta(hours=48)
    known_titles = {(i.get("source"), normalize(i["titre"]))
                    for i in store if from_iso(i["vu_le"]) >= recent_cut}
    first_run = not store
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "ar,fr;q=0.8"})

    added, pages_read, truncated = 0, 0, False
    for page in range(1, args.max_pages + 1):
        fetched_at = datetime.now(UTC)
        url = BASE_URL if page == 1 else f"{BASE_URL}?Itemid={ITEMID}&page={page}"
        html = fetch(session, page)
        parsed = parse_page(html, url)
        pages_read += 1

        if page == 1 and len(parsed) < args.min_items:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            DEBUG_HTML.write_bytes(html if isinstance(html, bytes) else html.encode())
            print(f"ERREUR : seulement {len(parsed)} dépêches reconnues en page 1 "
                  f"(attendu >= {args.min_items}). La structure du site a peut-être "
                  f"changé ; HTML enregistré dans {DEBUG_HTML}.", file=sys.stderr)
            return 2

        new_on_page = 0
        for it in parsed:
            key = (it["source"], normalize(it["title"]))
            if it["url"] in known_urls:
                continue
            known_urls.add(it["url"])
            if key in known_titles:          # même dépêche republiée sous une autre URL
                continue
            known_titles.add(key)
            store.append({
                "id": item_id(it["url"]),
                "url": it["url"],
                "titre": it["title"],
                "source": it["source"],
                "vu_le": iso(fetched_at),
                "publie_vers": iso(fetched_at - timedelta(seconds=it["age_s"])),
                "age_affiche": it.get("age_txt"),
                "page": page,
            })
            new_on_page += 1
        added += new_on_page

        oldest_h = max(i["age_s"] for i in parsed) / 3600 if parsed else 0
        print(f"page {page}: {len(parsed)} dépêches, {new_on_page} nouvelles, "
              f"plus ancienne ≈ {oldest_h:.1f} h")

        if not parsed:
            break
        if first_run:
            if oldest_h >= args.premiere_fois_heures:
                break
        elif new_on_page == 0 and oldest_h >= args.marge_heures:
            break
        time.sleep(args.pause)
    else:
        truncated = True
        print(f"ATTENTION : arrêt à {args.max_pages} pages, il reste peut-être "
              "des dépêches plus anciennes non lues.", file=sys.stderr)

    cut = now - timedelta(days=args.retention_jours)
    store = [i for i in store if from_iso(i["vu_le"]) >= cut]
    save_store(store)
    STATE.write_text(json.dumps({
        "derniere_collecte": iso(now),
        "pages_lues": pages_read,
        "nouvelles": added,
        "tronquee": truncated,
        "total_en_stock": len(store),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{added} nouvelles dépêches ; {len(store)} en stock.")
    return 0


# --------------------------------------------------------------------------
# Commande : fenetre
# --------------------------------------------------------------------------
def window_end(now: datetime, hours: int, anchor: str, lag_min: int) -> datetime:
    """Fin de la fenêtre à rapporter.

    Les créneaux commencent à `anchor` (HH:MM UTC = heure réelle d'une exécution
    de la tâche planifiée) puis toutes les `hours` heures. On prend le dernier
    début de créneau <= maintenant, moins `lag_min` minutes : une collecte
    commencée juste avant le rapport a ainsi le temps d'être enregistrée. Les
    fenêtres de deux rapports successifs se touchent exactement.
    """
    if 24 % hours:
        raise SystemExit("--heures doit diviser 24 (1, 2, 3, 4, 6, 8, 12, 24)")
    hh, mm = (int(x) for x in anchor.split(":"))
    step = timedelta(hours=hours)
    b = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    while b > now:
        b -= step
    while b + step <= now:
        b += step
    return b - timedelta(minutes=lag_min)


def load_keywords(path: str | None) -> list[str]:
    if not path:
        return []
    words = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            words.append(normalize(line))
    return words


def cmd_fenetre(args) -> int:
    store = load_store()
    now = datetime.now(UTC)
    if args.depuis:
        start = from_iso(args.depuis)
        end = from_iso(args.jusqua) if args.jusqua else now
    else:
        end = window_end(now, args.heures, args.ancre, args.decalage_minutes)
        start = end - timedelta(hours=args.heures)
    # Sélection sur l'heure où la dépêche a été vue par le collecteur : chaque
    # dépêche appartient à un et un seul créneau.
    sel = [i for i in store if start <= from_iso(i["vu_le"]) < end]

    keywords = load_keywords(args.mots_cles)
    if keywords:
        sel = [i for i in sel if any(k in normalize(i["titre"]) for k in keywords)]

    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    last = state.get("derniere_collecte")
    alert = None
    if not last:
        alert = "aucune collecte enregistrée"
    elif now - from_iso(last) > timedelta(minutes=args.alerte_minutes):
        alert = f"dernière collecte le {last}, le collecteur est peut-être arrêté"
    if state.get("tronquee"):
        alert = (alert + " ; " if alert else "") + "la dernière collecte a été tronquée"

    if args.format == "json":
        print(json.dumps({"debut": iso(start), "fin": iso(end), "alerte": alert,
                          "nombre": len(sel), "depeches": sel},
                         ensure_ascii=False, indent=2))
        return 0

    print(f"# Dépêches rimnow vues entre {iso(start)} et {iso(end)} (UTC)")
    print(f"Nombre : {len(sel)}" + (f" (filtrées sur {len(keywords)} mots-clés)" if keywords else ""))
    print(f"Collecte : {last or 'aucune'}" + (f" — ALERTE : {alert}" if alert else ""))
    print()
    for i in sel:
        hm = from_iso(i["publie_vers"]).strftime("%d/%m %H:%M")
        print(f"- [{hm}] {i.get('source') or '?'} — {i['titre']} — {i['url']}")
    return 0


# --------------------------------------------------------------------------
def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("collecter", help="lire now.html et enrichir data/rimnow.jsonl")
    c.add_argument("--max-pages", type=int, default=60)
    c.add_argument("--marge-heures", type=float, default=2.0,
                   help="profondeur minimale lue même sans nouveauté (défaut 2 h)")
    c.add_argument("--premiere-fois-heures", type=float, default=6.0,
                   help="profondeur lue lors de la toute première collecte")
    c.add_argument("--min-items", type=int, default=20,
                   help="en dessous, on considère que l'analyse a échoué")
    c.add_argument("--pause", type=float, default=1.5, help="secondes entre deux pages")
    c.add_argument("--retention-jours", type=int, default=30)
    c.set_defaults(func=cmd_collecter)

    f = sub.add_parser("fenetre", help="extraire les dépêches du dernier créneau")
    f.add_argument("--heures", type=int, default=4)
    f.add_argument("--ancre", default="00:00",
                   help="heure (UTC, HH:MM) d'une exécution de la tâche planifiée")
    f.add_argument("--decalage-minutes", type=int, default=20,
                   help="marge pour qu'une collecte en cours soit enregistrée")
    f.add_argument("--depuis", help="AAAA-MM-JJTHH:MM:SSZ (rattrapage manuel)")
    f.add_argument("--jusqua", help="AAAA-MM-JJTHH:MM:SSZ")
    f.add_argument("--mots-cles", help="fichier : un mot-clé par ligne")
    f.add_argument("--alerte-minutes", type=int, default=90)
    f.add_argument("--format", choices=["md", "json"], default="md")
    f.set_defaults(func=cmd_fenetre)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
