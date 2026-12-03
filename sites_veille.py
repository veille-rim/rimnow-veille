#!/usr/bin/env python3
"""
Veille des sites web institutionnels (domaines .gov.mr) — sans date affichée.

collecter  (GitHub Actions, toutes les heures)
    Pour chaque site : mesure la disponibilité (code, temps de réponse,
    certificat HTTPS) puis relève les articles par la meilleure méthode
    disponible : flux RSS, sinon plan du site, sinon comparaison des liens
    de la page d'accueil. Un article jamais vu est enregistré avec l'heure
    de la visite qui l'a découvert ET l'heure de la visite réussie
    précédente : il a été publié entre les deux, que le site affiche une
    date ou non.

nouvelles  (tâche planifiée, sans accès aux sites)
    Articles découverts après un curseur, avec date de publication
    (exacte si le flux RSS la donne, sinon intervalle entre deux visites),
    regroupés par article quand les versions arabe et française portent le
    même numéro, et le curseur suivant.

dispo  (rapport hebdomadaire)
    Tableau de disponibilité par site pour une période : taux global
    (toutes les heures), taux aux heures de pointe (10h et 20h, heure de
    Nouakchott = UTC), temps de réponse moyen, certificat, anomalies.

Dépendances : requests, beautifulsoup4, cryptography (collecter) ; rien pour
« nouvelles » et « dispo ».
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import socket
import ssl
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse, urlunparse, parse_qsl, urlencode

UTC = timezone.utc
ROOT = Path(__file__).resolve().parent
DIR = ROOT / "data" / "sites"
ARTICLES = DIR / "articles"
DISPO = DIR / "dispo"
CONNUS = DIR / "connus"
ETAT = DIR / "etat.json"

HEURES_POINTE = (10, 20)          # heure de Nouakchott = UTC
DEPARTEMENTS = {
    1: ("الوزارة الأولى", "https://www.primature.gov.mr"),
    2: ("وزارة تمكين الشباب والتشغيل والرياضة والخدمة المدنية", "https://majessc.gov.mr"),
    3: ("وزارة العدل", "https://justice.gov.mr"),
    4: ("وزارة الشؤون الخارجية", "https://www.diplomatie.gov.mr"),
    5: ("وزارة الدفاع", "https://defense.gov.mr"),
    6: ("وزارة الداخلية", None),
    7: ("وزارة الشؤون الإسلامية والتعليم الأصلي", "https://affairesislamiques.mr"),
    8: ("وزارة الشؤون الاقتصادية والتنمية", "https://www.economie.gov.mr"),
    9: ("وزارة المالية", "https://www.finances.gov.mr"),
    10: ("وزارة التكوين المهني والصناعة التقليدية والحرف", "https://mfpam.gov.mr"),
    11: ("وزارة التربية وإصلاح النظام التعليمي", "https://www.education.gov.mr"),
    12: ("وزارة التعليم العالي والبحث العلمي", "https://mesrs.gov.mr"),
    13: ("وزارة الصحة", "https://sante.gov.mr"),
    14: ("وزارة المياه والصرف الصحي", "https://www.hydraulique.gov.mr"),
    15: ("وزارة الطاقة والنفط", "https://www.energies-petrole.gov.mr"),
    16: ("وزارة الوظيفة العمومية والعمل", "https://www.fonctionpublique.gov.mr"),
    17: ("وزارة التحول الرقمي وعصرنة الإدارة", "https://mtnima.gov.mr"),
    18: ("وزارة الزراعة والسيادة الغذائية", "https://www.agriculture.gov.mr"),
    19: ("وزارة المعادن والصناعة", "https://mmi.gov.mr"),
    20: ("وزارة الصيد والبنية التحتية البحرية والمينائية", "https://www.peches.gov.mr"),
    21: ("وزارة التنمية الحيوانية", "https://elevage.gov.mr"),
    22: ("وزارة العقارات وأملاك الدولة والإصلاح العقاري", None),
    23: ("وزارة التجارة والسياحة", "https://www.commerce.gov.mr"),
    24: ("وزارة الإسكان والعمران والاستصلاح الترابي", "https://habitat.gov.mr"),
    25: ("وزارة التجهيز والنقل", "https://transports.gov.mr"),
    26: ("وزارة الثقافة والفنون والاتصال والعلاقات مع البرلمان", "https://culture.gov.mr"),
    27: ("وزارة العمل الاجتماعي والطفولة والأسرة", "https://masef.gov.mr"),
    28: ("وزارة البيئة والتنمية المستدامة", "http://www.environnement.gov.mr"),
    29: ("الوزارة المكلفة بالأمانة العامة للحكومة", "http://msgg.gov.mr"),
    30: ("المندوبية العامة للتضامن الوطني ومكافحة الإقصاء (تآزر)", "https://taazour.mr"),
    31: ("مفوضية حقوق الإنسان والعمل الإنساني والعلاقات مع المجتمع المدني", "https://cdhahrsc.gov.mr"),
    32: ("مفوضية الأمن الغذائي", "https://csa.gov.mr"),
}

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept-Language": "ar,fr;q=0.9"}
TIMEOUT = 25
FEED_PATHS = ["/rss.xml", "/fr/rss.xml", "/ar/rss.xml", "/feed/", "/?feed=rss2",
              "/index.php?format=feed&type=rss"]
MAP_PATHS = ["/sitemap.xml", "/wp-sitemap.xml", "/sitemap_index.xml"]
STATIC = re.compile(r"\.(jpe?g|png|gif|webp|svg|pdf|docx?|xlsx?|pptx?|zip|rar|mp4|mp3|css|js)$", re.I)
NAV = re.compile(r"/(tag|tags|category|categorie|page|author|feed|wp-json|wp-admin|wp-login|"
                 r"user|contact|search|recherche|comment|taxonomy)(/|$)|[?&](page|lang)=", re.I)
STRATEGIE_TTL_H = 24
STRATEGIE_VERSION = 3       # changer de version = nouveau passage de référence
MIN_PLAN = 5                # un plan du site de moins de 5 pages ne suffit pas


def now() -> datetime:
    return datetime.now(UTC)


def iso(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def from_iso(s: str) -> datetime:
    s = s.strip().replace(" ", "T")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def norm_url(u: str) -> str:
    """Même article = même clé, quelles que soient les variantes http/https, www, :443, /."""
    p = urlparse(u.strip())
    host = (p.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    q = urlencode([(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
                   if not k.lower().startswith("utm_")])
    path = re.sub(r"/{2,}", "/", p.path).rstrip("/") or "/"
    return urlunparse(("https", host, path, "", q, ""))


def langue_de(url: str, titre: str = "") -> str:
    low = url.lower()
    if re.search(r"(^|/)(_?ar)(/|$)|lang=ar", urlparse(low).path + "?" + urlparse(low).query):
        return "ar"
    if re.search(r"(^|/)(_?fr)(/|$)|lang=fr", urlparse(low).path + "?" + urlparse(low).query):
        return "fr"
    if titre:
        return "ar" if re.search(r"[؀-ۿ]", titre) else "fr"
    from urllib.parse import unquote
    return "ar" if re.search(r"[؀-ۿ]", unquote(url)) else "?"


def cle_article(n: int, url: str, guid: str = "") -> str:
    """Clé commune aux versions AR/FR : numéro de nœud Drupal (node/123, « 123 at »),
    ou ?p=123 WordPress ; sinon l'URL elle-même."""
    for s in (guid or "", url):
        m = re.search(r"(?:node/|[?&]q=node%2F|[?&]q=node/)(\d+)", s) or \
            re.search(r"^(\d+) at https?://", s) or re.search(r"[?&]p=(\d+)\b", s)
        if m:
            return f"{n}:node:{m.group(1)}"
    return f"{n}:url:{hashlib.sha1(norm_url(url).encode()).hexdigest()[:12]}"


# --------------------------------------------------------------------------
# Réseau
# --------------------------------------------------------------------------
def http_get(session, url):
    t0 = time.time()
    try:
        r = session.get(url, timeout=TIMEOUT, allow_redirects=True)
        return r, None, round(time.time() - t0, 2)
    except Exception as e:  # noqa: BLE001
        err = type(e).__name__
        if "SSL" in err or "SSL" in str(e)[:200]:
            try:
                r = session.get(url, timeout=TIMEOUT, allow_redirects=True, verify=False)
                return r, "certificat refusé", round(time.time() - t0, 2)
            except Exception as e2:  # noqa: BLE001
                err = type(e2).__name__
        return None, err, round(time.time() - t0, 2)


def certificat(host: str) -> dict:
    """Validité et date d'expiration du certificat HTTPS (observation publique)."""
    out = {"https": False}
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=10) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ss:
                cert = ss.getpeercert()
        exp = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=UTC)
        out.update(https=True, valide=True, expire=iso(exp))
        return out
    except ssl.SSLCertVerificationError as e:
        out.update(https=True, valide=False, motif=(e.verify_message or str(e))[:120])
    except Exception as e:  # noqa: BLE001
        out.update(motif=type(e).__name__)
        return out
    # certificat invalide : on lit quand même son expiration et son nom
    try:
        from cryptography import x509
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        with socket.create_connection((host, 443), timeout=10) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ss:
                der = ss.getpeercert(binary_form=True)
        c = x509.load_der_x509_certificate(der)
        exp = getattr(c, "not_valid_after_utc", None) or c.not_valid_after.replace(tzinfo=UTC)
        out["expire"] = iso(exp)
        try:
            names = c.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            out["noms"] = names.get_values_for_type(x509.DNSName)[:5]
        except Exception:  # noqa: BLE001
            pass
    except Exception:  # noqa: BLE001
        pass
    return out


# --------------------------------------------------------------------------
# Extraction des articles
# --------------------------------------------------------------------------
def is_feed(content: bytes) -> bool:
    return bool(re.search(rb"<(rss|feed|rdf:RDF)\b", content[:3000]))


def _txt(x: str) -> str:
    import html
    x = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", x, flags=re.S)
    x = re.sub(r"<[^>]+>", " ", x)
    return " ".join(html.unescape(x).split())


def parse_feed(content: bytes, base: str) -> list[dict]:
    txt = content.decode("utf-8", "ignore")
    out = []
    for blk in re.findall(r"<(?:item|entry)\b.*?</(?:item|entry)>", txt, re.S | re.I):
        def tag(name):
            m = re.search(rf"<{name}\b[^>]*>(.*?)</{name}>", blk, re.S | re.I)
            return _txt(m.group(1)) if m else ""
        url = tag("link")
        if not url:
            m = re.search(r"<link\b[^>]*href=[\"']([^\"']+)", blk, re.I)
            url = m.group(1) if m else ""
        guid = tag("guid") or tag("id")
        if not url and guid.startswith("http"):
            url = guid
        if url and not url.startswith("http"):
            url = urljoin(base, url)
        dt = None
        for name in ("pubDate", "published", "updated", "dc:date"):
            d = tag(name)
            if d:
                try:
                    dt = parsedate_to_datetime(d)
                except Exception:  # noqa: BLE001
                    try:
                        dt = from_iso(d)
                    except Exception:  # noqa: BLE001
                        dt = None
                if dt is not None:
                    dt = dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)
                    break
        out.append({"url": url, "titre": tag("title"), "date_site": iso(dt) if dt else None, "guid": guid})
    return [o for o in out if o["url"].startswith("http")]


def parse_sitemap(session, url: str, depth: int = 0) -> list[dict]:
    r, _, _ = http_get(session, url)
    if r is None or r.status_code != 200:
        return []
    c = r.content
    out = []
    if b"<sitemapindex" in c[:3000] and depth == 0:
        subs = re.findall(rb"<loc>\s*([^<]+?)\s*</loc>", c)
        # les sous-plans les plus récents sont en général les derniers ; on en lit 5 au plus
        for s in subs[-5:]:
            out += parse_sitemap(session, s.decode("utf-8", "ignore"), 1)
        return out
    for m in re.finditer(rb"<url>(.*?)</url>", c, re.S):
        blk = m.group(1)
        loc = re.search(rb"<loc>\s*([^<]+?)\s*</loc>", blk)
        lm = re.search(rb"<lastmod>\s*([^<]+?)\s*</lastmod>", blk)
        if loc:
            out.append({"url": loc.group(1).decode("utf-8", "ignore"), "titre": "",
                        "lastmod": lm.group(1).decode() if lm else None})
    return out


def liens_accueil(html: str, base: str) -> list[dict]:
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    host = (urlparse(base).hostname or "").lower().removeprefix("www.")
    out, seen = [], set()
    for a in soup.find_all("a", href=True):
        u = urljoin(base, a["href"]).split("#")[0]
        p = urlparse(u)
        if (p.hostname or "").lower().removeprefix("www.") != host:
            continue
        noeud = re.search(r"(^|/|=)node/\d+", p.path + "?" + p.query)
        if not noeud and len(p.path) + len(p.query) <= 15:
            continue
        if STATIC.search(p.path) or NAV.search(u) or "/sites/default/files/" in p.path:
            continue
        k = norm_url(u)
        if k in seen:
            continue
        seen.add(k)
        out.append({"url": u, "titre": " ".join(a.get_text(" ", strip=True).split())[:300]})
    return out


def decouvrir(session, base_url: str, html: str) -> dict:
    """Choisit la méthode de suivi d'un site : RSS, plan du site, ou liens."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    cands = [urljoin(base_url, l["href"]) for l in soup.find_all("link", href=True)
             if re.search(r"rss|atom", l.get("type") or "")]
    cands += [urljoin(base_url, p) for p in FEED_PATHS]
    feeds, vus = [], set()
    for u in cands:
        if "comment" in u.lower() or norm_url(u) in vus:
            continue
        vus.add(norm_url(u))
        r, _, _ = http_get(session, u)
        if r is not None and r.status_code == 200 and is_feed(r.content):
            items = parse_feed(r.content, u)
            if items:
                feeds.append(u)
        if len(feeds) >= 3:
            break
    sitemap = None
    for p in MAP_PATHS:
        r, _, _ = http_get(session, urljoin(base_url, p))
        if r is not None and r.status_code == 200 and (b"<urlset" in r.content[:3000]
                                                         or b"<sitemapindex" in r.content[:3000]):
            sitemap = urljoin(base_url, p)
            break
    methode = "rss" if feeds else "plan" if sitemap else "liens"
    return {"methode": methode, "flux": feeds, "plan": sitemap, "decouvert_le": iso(now()),
            "v": STRATEGIE_VERSION}


# --------------------------------------------------------------------------
# collecter
# --------------------------------------------------------------------------
def load_json(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def visiter(n: int, base: str, etat_site: dict, connus: set[str]) -> tuple[dict, list[dict], dict, set[str]]:
    import requests
    connus = set(connus)
    s = requests.Session()
    s.headers.update(UA)
    t = now()
    r, err, sec = http_get(s, base)
    host = urlparse(base).hostname
    mesure = {"n": n, "t": iso(t), "url": base, "secondes": sec}
    if r is not None and r.status_code < 400:
        m = re.search(r"""<meta[^>]+http-equiv=["']?refresh["']?[^>]+url=([^"'>\s]+)""", r.text[:3000], re.I)
        if m:
            r2, err2, sec2 = http_get(s, urljoin(r.url, m.group(1)))
            if r2 is not None:
                r, err, sec = r2, err2, round(sec + sec2, 2)
    if r is None:
        mesure.update(en_ligne=False, code=None, erreur=err)
    elif r.status_code < 400 and len(r.content) < 30000 and re.search(
            r"<title>[^<]*(maintenance|صيانة|en travaux|under construction)", r.text[:5000], re.I):
        mesure.update(en_ligne=False, code=r.status_code, erreur="page de maintenance")
    else:
        mesure.update(code=r.status_code, en_ligne=r.status_code < 400, erreur=err)
        fh = (urlparse(r.url).hostname or "").lower().removeprefix("www.")
        if fh and fh != host.lower().removeprefix("www."):
            mesure["redirige_vers"] = fh
    if base.startswith("https://") or (r is not None and r.url.startswith("https://")):
        mesure["certificat"] = certificat(urlparse(r.url).hostname if r is not None else host)

    nouveaux = []
    if not mesure["en_ligne"]:
        return mesure, nouveaux, etat_site, connus
    if mesure.get("redirige_vers"):
        # le domaine affiche le site d'un autre département : on ne lui attribue aucun article
        mesure["methode"] = "aucune (redirection)"
        return mesure, nouveaux, etat_site, connus

    strat = etat_site.get("strategie")
    change = False
    if (not strat or strat.get("v") != STRATEGIE_VERSION
            or now() - from_iso(strat["decouvert_le"]) > timedelta(hours=STRATEGIE_TTL_H)):
        nouvelle = decouvrir(s, r.url, r.text)
        change = bool(strat) and ((nouvelle["methode"], nouvelle["flux"], nouvelle["plan"]) !=
                                  (strat["methode"], strat["flux"], strat["plan"])
                                  or strat.get("v") != STRATEGIE_VERSION)
        strat = etat_site["strategie"] = nouvelle

    items, ok = [], False
    if strat["methode"] == "rss":
        for f in strat["flux"]:
            fr, _, _ = http_get(s, f)
            if fr is not None and fr.status_code == 200 and is_feed(fr.content):
                items += parse_feed(fr.content, f)
                ok = True
    elif strat["methode"] == "plan":
        items = parse_sitemap(s, strat["plan"])
        ok = len(items) >= MIN_PLAN
    if strat["methode"] == "liens" or not ok:
        items += liens_accueil(r.text, r.url)
    # la page d'accueil complète toujours : un article absent du flux reste repéré
    elif strat["methode"] in ("rss", "plan"):
        items += [x for x in liens_accueil(r.text, r.url) if "/node/" in x["url"] or
                  re.search(r"/(actualites?|news|akhbar|%d8%a3%d8%ae%d8%a8%d8%a7%d8%b1)/", x["url"], re.I)]
    mesure["methode"] = strat["methode"] if ok or strat["methode"] == "liens" else "liens (repli)"
    mesure["articles_vus"] = len(items)

    # premier passage, ou changement de méthode : les liens déjà présents sont l'historique du site
    premiere = not connus or change
    prev = etat_site.get("derniere_visite_ok")
    for it in items:
        k = norm_url(it["url"])
        if k in connus:
            continue
        connus.add(k)
        if premiere:
            # premier passage : on ne crée pas de « nouveautés » avec l'historique du site,
            # sauf les articles datés par le site lui-même (flux RSS), utiles au rattrapage
            if not it.get("date_site"):
                continue
        nouveaux.append({
            "id": hashlib.sha1(k.encode()).hexdigest()[:16],
            "n": n,
            "cle": cle_article(n, it["url"], it.get("guid", "")),
            "url": it["url"],
            "titre": it.get("titre") or "",
            "langue": langue_de(it["url"], it.get("titre") or ""),
            "vu_le": iso(t),
            "visite_precedente": prev,
            "date_site": it.get("date_site"),
            "lastmod": it.get("lastmod"),
            "methode": mesure["methode"],
            "historique": premiere,
        })
    etat_site["derniere_visite_ok"] = iso(t)
    return mesure, nouveaux, etat_site, connus


def titre_manquant(items: list[dict]) -> None:
    """Va chercher le titre des articles découverts sans titre (plan du site)."""
    import requests
    from bs4 import BeautifulSoup
    s = requests.Session()
    s.headers.update(UA)
    for it in [i for i in items if not i["titre"]][:60]:
        r, _, _ = http_get(s, it["url"])
        if r is not None and r.status_code == 200:
            soup = BeautifulSoup(r.text, "html.parser")
            og = soup.find("meta", attrs={"property": "og:title"})
            t = (og.get("content") if og else None) or (soup.title.get_text(" ", strip=True) if soup.title else "")
            it["titre"] = " ".join((t or "").split())[:300]
            if it["langue"] == "?":
                it["langue"] = langue_de(it["url"], it["titre"])


def cmd_collecter(args) -> int:
    DIR.mkdir(parents=True, exist_ok=True)
    CONNUS.mkdir(parents=True, exist_ok=True)
    etat = load_json(ETAT, {})
    t = now()
    jobs = []
    for n, (_, url) in DEPARTEMENTS.items():
        if not url:
            continue
        f = CONNUS / f"{n}.txt"
        connus = set(f.read_text(encoding="utf-8").split("\n")) - {""} if f.exists() else set()
        jobs.append((n, url, etat.get(str(n), {}), connus))

    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(lambda j: visiter(*j), jobs))

    mesures, nouveaux = [], []
    for (n, _, _, avant), (mesure, nv, etat_site, connus) in zip(jobs, res):
        mesures.append(mesure)
        nouveaux += nv
        etat[str(n)] = etat_site
        if connus != avant:
            (CONNUS / f"{n}.txt").write_text("\n".join(sorted(connus)) + "\n", encoding="utf-8")
        print(f"{n:>2} {'OK ' if mesure['en_ligne'] else 'KO '} {mesure.get('code')} "
              f"{mesure['secondes']}s {mesure.get('methode', '-')} +{len(nv)}")

    titre_manquant([x for x in nouveaux if not x["historique"]])
    jour, heure = t.strftime("%Y-%m-%d"), t.strftime("%H%M%S")
    (DISPO / jour).mkdir(parents=True, exist_ok=True)
    with (DISPO / jour / f"{heure}.jsonl").open("w", encoding="utf-8") as fh:
        for m in mesures:
            fh.write(json.dumps(m, ensure_ascii=False) + "\n")
    if nouveaux:
        (ARTICLES / jour).mkdir(parents=True, exist_ok=True)
        with (ARTICLES / jour / f"{heure}.jsonl").open("w", encoding="utf-8") as fh:
            for a in nouveaux:
                fh.write(json.dumps(a, ensure_ascii=False) + "\n")
    etat["_derniere_collecte"] = iso(t)
    ETAT.write_text(json.dumps(etat, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{sum(m['en_ligne'] for m in mesures)}/{len(mesures)} sites en ligne ; "
          f"{sum(not a['historique'] for a in nouveaux)} nouveaux articles.")
    return 0


# --------------------------------------------------------------------------
# Lecture (nouvelles, dispo)
# --------------------------------------------------------------------------
def lire(dossier: Path, debut: datetime | None = None) -> list[dict]:
    out = []
    if not dossier.exists():
        return out
    for day in sorted(dossier.iterdir()):
        if not day.is_dir():
            continue
        if debut and day.name < (debut - timedelta(days=1)).strftime("%Y-%m-%d"):
            continue
        for f in sorted(day.glob("*.jsonl")):
            out += [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    return out


def crosses_friday(earliest: datetime, latest: datetime) -> bool:
    d = earliest.replace(hour=0, minute=0, second=0, microsecond=0)
    while d <= latest:
        if d.weekday() == 4 and earliest < d <= latest:
            return True
        d += timedelta(days=1)
    return False


def datation(a: dict) -> tuple[str, int, str]:
    """(date de publication retenue, précision en minutes, origine)."""
    vu = from_iso(a["vu_le"])
    if a.get("date_site"):
        ds = from_iso(a["date_site"])
        if ds <= vu + timedelta(minutes=5):
            return iso(ds), 1, "date affichée par le site (flux RSS)"
    if a.get("visite_precedente"):
        prev = from_iso(a["visite_precedente"])
        return iso(vu), max(1, int((vu - prev).total_seconds() // 60)), "apparition entre deux visites"
    return iso(vu), 0, "date inconnue (premier passage)"


def cmd_nouvelles(args) -> int:
    t = now()
    raw = (args.apres or "").strip()
    apres = from_iso(raw) if raw else t - timedelta(hours=args.par_defaut_heures)
    arts = lire(ARTICLES, apres)
    etat = load_json(ETAT, {})
    curseur = max([a["vu_le"] for a in arts] + [iso(apres)])

    sel = []
    for a in arts:
        if a["historique"]:
            # rattrapage : article de l'historique, retenu seulement si le site le date dans la période
            if a.get("date_site") and from_iso(a["date_site"]) > apres and from_iso(a["vu_le"]) > apres:
                sel.append(a)
        elif from_iso(a["vu_le"]) > apres:
            sel.append(a)

    groupes: dict[str, list[dict]] = {}
    for a in sel:
        groupes.setdefault(a["cle"], []).append(a)

    alertes = []
    last = etat.get("_derniere_collecte")
    if not last:
        alertes.append("aucune collecte des sites enregistrée")
    elif t - from_iso(last) > timedelta(minutes=args.alerte_minutes):
        alertes.append(f"dernière collecte des sites le {last} : collecteur peut-être arrêté")

    print(f"CURSEUR_SUIVANT: {curseur}")
    print("HEURES: UTC = heure de Nouakchott. « publie » = date retenue ; la vraie heure est entre "
          "« publie » moins precision_min et « publie » (precision_min 1 = date affichée par le site).")
    print(f"PERIODE: après {iso(apres)} jusqu'à {curseur}")
    print(f"PUBLICATIONS: {len(groupes)} (versions arabe/française d'un même article regroupées)")
    print("ALERTE: " + " ; ".join(alertes) if alertes else "ALERTE: aucune")
    print()
    for cle, vs in sorted(groupes.items(), key=lambda kv: min(datation(v)[0] for v in kv[1])):
        vs.sort(key=lambda v: v["langue"])
        d0 = min((datation(v) for v in vs), key=lambda x: (x[1] if x[1] else 10**9))
        pub, prec, orig = d0
        latest = from_iso(pub)
        flag = " | FRONTIERE" if prec > 1 and crosses_friday(latest - timedelta(minutes=prec), latest) else ""
        if prec == 0:
            flag += " | DATE_INCONNUE"
        langues = "+".join(sorted({v["langue"] for v in vs}))
        titres = " / ".join(dict.fromkeys(v["titre"] or "(sans titre)" for v in vs))
        liens = " ".join(dict.fromkeys(v["url"] for v in vs))
        n = vs[0]["n"]
        print(f"[{n}] {DEPARTEMENTS[n][0]} | langues: {langues} | {titres} | {liens} | "
              f"publie: {pub} | precision_min: {prec} | origine: {orig}{flag}")
    return 0


def cmd_dispo(args) -> int:
    debut, fin = from_iso(args.debut), from_iso(args.fin)
    mesures = [m for m in lire(DISPO, debut) if debut <= from_iso(m["t"]) < fin]
    heures_prevues = int((fin - debut).total_seconds() // 3600)
    print(f"# Disponibilité des sites — du {iso(debut)} au {iso(fin)} (UTC = heure de Nouakchott)")
    print(f"Relevés horaires prévus : {heures_prevues} ; passages effectifs du collecteur : "
          f"{len({m['t'][:13] for m in mesures})}. Heures de pointe : "
          + " et ".join(f"{h}h" for h in HEURES_POINTE) + ".")
    print()
    print("| N° | Département | Site | Relevés | Disponibilité globale | Aux heures de pointe | "
          "Temps de réponse moyen | Certificat HTTPS | Anomalies |")
    print("|---|---|---|---|---|---|---|---|---|")
    for n, (nom, url) in DEPARTEMENTS.items():
        if not url:
            print(f"| {n} | {nom} | لا موقع | - | - | - | - | - | - |")
            continue
        ms = [m for m in mesures if m["n"] == n]
        if not ms:
            print(f"| {n} | {nom} | {url} | 0 | غير مقيس | غير مقيس | - | - | - |")
            continue
        up = [m for m in ms if m["en_ligne"]]
        pointe = [m for m in ms if from_iso(m["t"]).hour in HEURES_POINTE]
        pointe_up = [m for m in pointe if m["en_ligne"]]
        tps = round(sum(m["secondes"] for m in up) / len(up), 1) if up else None
        g = f"{round(100 * len(up) / len(ms))}%"
        p = f"{round(100 * len(pointe_up) / len(pointe))}% ({len(pointe)} relevés)" if pointe else "غير مقيس"
        # dernier certificat effectivement lu ; « pas de HTTPS » seulement si le site répondait
        certs = [m["certificat"] for m in ms if (m.get("certificat") or {}).get("https")]
        sans = [m for m in ms if m["en_ligne"] and m.get("certificat") and not m["certificat"].get("https")]
        c = certs[-1] if certs else None
        if not c:
            ctxt = "pas de HTTPS" if sans or (up and not url.startswith("https")) else "-"
        elif c.get("valide"):
            jours = (from_iso(c["expire"]) - fin).days
            ctxt = f"valide jusqu'au {c['expire'][:10]}" + (f" ⚠ expire dans {jours} j" if jours < 30 else "")
        else:
            ctxt = f"invalide ({c.get('motif', '')[:60]})"
        anomalies = []
        codes = sorted({str(m.get("code") or m.get("erreur")) for m in ms if not m["en_ligne"]})
        if codes:
            anomalies.append("pannes : " + ", ".join(codes))
        redir = sorted({m["redirige_vers"] for m in ms if m.get("redirige_vers")})
        if redir:
            anomalies.append("redirige vers " + ", ".join(redir))
        print(f"| {n} | {nom} | {url} | {len(ms)} | {g} | {p} | {tps if tps is not None else '-'} s | "
              f"{ctxt} | {'; '.join(anomalies) or '-'} |")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("collecter").set_defaults(func=cmd_collecter)
    n = sub.add_parser("nouvelles")
    n.add_argument("--apres", help="curseur du passage précédent (ISO, UTC) ; vide = 6 h")
    n.add_argument("--par-defaut-heures", type=float, default=6.0)
    n.add_argument("--alerte-minutes", type=int, default=150)
    n.set_defaults(func=cmd_nouvelles)
    d = sub.add_parser("dispo")
    d.add_argument("--debut", required=True, help="ex. 2026-12-04T00:00:00Z (vendredi minuit)")
    d.add_argument("--fin", required=True, help="ex. 2026-12-11T00:00:00Z")
    d.set_defaults(func=cmd_dispo)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
