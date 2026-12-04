#!/usr/bin/env python3
"""
Calculs FIGÉS du rapport hebdomadaire (version 1.3, 04/12/2026).

Produit donnees_semaine.json au schéma du générateur generer_rapport.js v3.0.
Tous les chiffres viennent d'ici, identiques chaque semaine ; la partie rédigée
(synthese, constat) est laissée vide pour la rédaction.

Usage :
  python3 preparer_donnees.py --dossier /Users/.../Veille-Communication \
      --depot /tmp/rimnow-veille-main [--semaine 2026-11-27] --sortie donnees_semaine.json

--semaine : vendredi de début de la semaine à traiter ; par défaut la dernière
semaine close (du vendredi 00:00 au vendredi 00:00, heure de Nouakchott = UTC).
"""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

VERSION = "1.3"
UTC = timezone.utc
DEBUT_VEILLE = datetime(2026, 11, 27, tzinfo=UTC)          # semaine 0 (cas zéro)
MOIS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغشت",
        "سبتمبر", "أكتوبر", "نوفمبر", "دجمبر"]          # graphies mauritaniennes
NAQSA, NA, AUCUN = "ناقصة", "غ.م", "لا منشورات"


# ------------------------------------------------------------------ utilitaires
def from_iso(s: str) -> datetime:
    s = str(s).strip().replace(" ", "T")
    if len(s) == 10:
        s += "T00:00:00"
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    d = datetime.fromisoformat(s)
    return d.replace(tzinfo=UTC) if d.tzinfo is None else d.astimezone(UTC)


def lire_jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    out = []
    for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        l = l.strip()
        if not l:
            continue
        try:
            out.append(json.loads(l))
        except json.JSONDecodeError:
            print(f"ATTENTION : ligne {i} illisible dans {p.name}, ignorée", file=sys.stderr)
    return out


def entier(x) -> int | None:
    if x is None or x == "":
        return None
    try:
        return int(str(x).replace(".", "").replace(",", "").replace(" ", "").replace(" ", ""))
    except ValueError:
        return None


def milliers(n: int) -> str:                 # 1688053 -> « 1.688.053 » (usage du rapport n°0)
    return f"{n:,}".replace(",", ".")


def signe_entier(n: int) -> str:
    return ("+" if n > 0 else "−" if n < 0 else "") + milliers(abs(n))


def pct(x: float, dec: int = 1, signe: bool = True) -> str:
    s = f"{abs(x):.{dec}f}".replace(".", ",")
    if signe and float(f"{abs(x):.{dec}f}") != 0:      # pas de « −0,0% »
        s = ("+" if x > 0 else "−" if x < 0 else "") + s
    return s + "%"


def date_ar(d: datetime) -> str:
    return f"{d.day:02d} {MOIS[d.month - 1]} {d.year}"


def dept_de(l: dict):
    """Numéro du département : champ "n" s'il est numérique, sinon champ "dept" s'il est numérique
    (dans cas_zero_abonnes.jsonl, "dept" contient le nom et "n" le numéro)."""
    for k in ("n", "dept"):
        try:
            return int(l.get(k))
        except (TypeError, ValueError):
            continue
    return None


# ------------------------------------------------------------------ sources
def abonnes_semaine(audience: list[dict], semaine: datetime) -> dict[int, dict]:
    """Mesure de clôture (exacte de préférence) de chaque département pour une semaine."""
    cle = semaine.strftime("%Y-%m-%d")
    res: dict[int, dict] = {}
    for l in audience:
        if str(l.get("semaine_close", ""))[:10] != cle:
            continue
        n = dept_de(l)
        if n is None:
            continue
        prec = res.get(n)
        if prec is None or (l.get("exact") and not prec.get("exact")):
            res[n] = l
    return res


def cas_zero(path: Path) -> dict[int, int]:
    res = {}
    for l in lire_jsonl(path):
        n = dept_de(l)
        v = entier(l.get("abonnes", l.get("followers", l.get("abonnes_exact"))))
        if n is not None and v is not None:
            res[n] = v
    return res


def publications_fb(collecte: list[dict], semaine: datetime) -> dict[int, dict[str, dict]]:
    """Pour la semaine : {dept: {post_url: {date_post, enregistrement, provisoire, consolide, derniere, disparu}}}."""
    cle = semaine.strftime("%Y-%m-%d")
    res: dict[int, dict[str, dict]] = defaultdict(dict)
    for l in collecte:
        if not l.get("post_url") or str(l.get("semaine", ""))[:10] != cle:
            continue                                   # anciennes lignes sans rôle : hors méthode
        n = dept_de(l)
        if n is None:
            continue
        p = res[n].setdefault(l["post_url"], {})
        role = l.get("role", "")
        if role == "disparu":
            p["disparu"] = True
            continue
        if l.get("date_post"):
            p.setdefault("date_post", l["date_post"])
        if l.get("a_verifier"):
            p["a_verifier"] = True
        if role in ("enregistrement", "provisoire", "consolide"):
            p.setdefault(role, l)                     # une seule mesure par rôle (la première)
        if "reactions" in l and ("derniere" not in p or l.get("date_iso", "") >= p["derniere"].get("date_iso", "")):
            p["derniere"] = l
    return res


def interactions(l: dict) -> int:
    return sum(entier(l.get(k)) or 0 for k in ("reactions", "comments", "partages"))


def couverture_fb(couv: list[dict], semaine: datetime) -> dict[int, dict]:
    cle = semaine.strftime("%Y-%m-%d")
    res = {}
    for l in couv:
        if l.get("capture") == "vendredi" and str(l.get("semaine_close", ""))[:10] == cle:
            n = dept_de(l)
            if n is not None:
                res[n] = l
    return res


def reprises_rimnow(lignes: list[dict], debut: datetime, fin: datetime) -> tuple[dict[int, int], int]:
    vus, compte, a_verif = set(), defaultdict(int), 0
    for l in lignes:
        d = l.get("date_publication") or l.get("date_iso")
        n = dept_de(l)
        if not d or n is None:
            continue
        try:
            t = from_iso(d)
        except ValueError:
            continue
        if not (debut <= t < fin):
            continue
        k = (n, " ".join(str(l.get("titre", "")).split()), str(l.get("source", "")).strip())
        if k in vus:
            continue
        vus.add(k)
        compte[n] += 1
        if l.get("a_verifier"):
            a_verif += 1
    return compte, a_verif


def sites(depot: Path, debut: datetime, fin: datetime):
    """Publications et disponibilité des sites, lues dans le dépôt GitHub (sites_veille.py)."""
    if not (depot / "sites_veille.py").exists():
        return None
    sys.path.insert(0, str(depot))
    import sites_veille as sv                       # noqa: E402

    arts = sv.lire(sv.ARTICLES, debut - timedelta(days=1))
    groupes: dict[str, list[dict]] = defaultdict(list)
    for a in arts:
        groupes[a["cle"]].append(a)
    pubs: dict[int, list[dict]] = defaultdict(list)
    frontiere = 0
    for cle, vs in groupes.items():
        if all(v["historique"] and not v.get("date_site") for v in vs):
            continue
        dat = min((sv.datation(v) for v in vs), key=lambda x: x[1] if x[1] else 10**9)
        if dat[1] == 0:
            continue                                  # date inconnue : premier passage
        t = from_iso(dat[0])
        if not (debut <= t < fin):
            continue
        if dat[1] > 1 and sv.crosses_friday(t - timedelta(minutes=dat[1]), t):
            frontiere += 1
        pubs[vs[0]["n"]].append({"date": t, "langues": {v["langue"] for v in vs},
                                 "titre": next((v["titre"] for v in vs if v["titre"]), "")})

    mesures = [m for m in sv.lire(sv.DISPO, debut) if debut <= from_iso(m["t"]) < fin]
    debut_site: dict[int, datetime] = {}
    methode: dict[int, str] = {}
    for m in sorted(sv.lire(sv.DISPO), key=lambda m: m["t"]):
        if m.get("en_ligne"):
            debut_site.setdefault(m["n"], from_iso(m["t"]))
            if m.get("methode"):
                methode[m["n"]] = m["methode"]
    return pubs, mesures, debut_site, methode, frontiere, sv


# ------------------------------------------------------------------ comparaison S / S-1 (résumé exécutif)
def evolution(a, b) -> dict:
    """Écart absolu et relatif, présentés séparément (pas de parenthèses dans les phrases arabes)."""
    if not isinstance(a, int) or not isinstance(b, int):
        return {"dabs": NA, "dpct": NA}
    return {"dabs": signe_entier(a - b) if a != b else "0", "dpct": pct(100 * (a - b) / b, 1) if b else NA}


def affiche(x) -> str:
    return milliers(x) if isinstance(x, int) else x


def bilan_semaine(W, ref, audience, zero, collecte, couv_all, rim_lignes, depot) -> dict:
    """Totaux d'une semaine W (vendredi de début). Valeur = entier si mesure complète, sinon « ناقصة » / « غ.م »."""
    nb_fb = [d["n"] for d in ref if d.get("fb")]
    b = {}
    if W < DEBUT_VEILLE:                                   # avant la veille : seuls les abonnés du cas zéro existent
        b["abonnes"] = sum(zero[n] for n in nb_fb) if W == DEBUT_VEILLE - timedelta(days=7) and all(n in zero for n in nb_fb) else NA
        b.update(posts=NA, prov=NA, final=NA, sites=NA, couv=NA)
        return b
    ab = abonnes_semaine(audience, W)
    ok_ab = [n for n in nb_fb if ab.get(n, {}).get("exact") and entier(ab[n].get("followers")) is not None]
    b["abonnes"] = sum(entier(ab[n]["followers"]) for n in nb_fb) if len(ok_ab) == len(nb_fb) else NAQSA
    fb, cv = publications_fb(collecte, W), couverture_fb(couv_all, W)
    complet = all(cv.get(n, {}).get("statut") == "ok" for n in nb_fb)
    posts = [p for n in nb_fb for p in fb.get(n, {}).values()]
    b["posts"] = len(posts) if complet else NAQSA
    mes = [p.get("provisoire") or p.get("derniere") for p in posts]
    b["prov"] = sum(interactions(x) for x in mes if x) if complet else NAQSA
    b["final"] = sum(interactions(p["consolide"]) for p in posts) if (complet and all(p.get("consolide") for p in posts)) else NAQSA
    st = sites(depot, W, W + timedelta(days=7))
    avec_site = [d["n"] for d in ref if d.get("site")]
    if st is None:
        b["sites"] = NAQSA
    else:
        pubs, _, debut_site, methode, _, _ = st
        couverts = [n for n in avec_site if debut_site.get(n) is not None and (debut_site[n] <= W or methode.get(n) == "rss")]
        b["sites"] = sum(len(pubs.get(n, [])) for n in avec_site) if len(couverts) == len(avec_site) else NAQSA
    b["couv"] = sum(reprises_rimnow(rim_lignes, W, W + timedelta(days=7))[0].values())
    return b


# ------------------------------------------------------------------ assemblage
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dossier", required=True)
    ap.add_argument("--depot", required=True, help="clone du dépôt GitHub rimnow-veille")
    ap.add_argument("--semaine", help="AAAA-MM-JJ, vendredi de début de la semaine")
    ap.add_argument("--sortie", required=True)
    a = ap.parse_args()
    dossier, depot = Path(a.dossier), Path(a.depot)

    now = datetime.now(UTC)
    if a.semaine:
        S = from_iso(a.semaine)
    else:
        F = (now - timedelta(days=(now.weekday() - 4) % 7)).replace(hour=0, minute=0, second=0, microsecond=0)
        S = F - timedelta(days=7)
    if S.weekday() != 4:
        raise SystemExit("--semaine doit être un vendredi")
    F = S + timedelta(days=7)
    Sm1 = S - timedelta(days=7)
    numero = (S - DEBUT_VEILLE).days // 7 + 1

    ref = json.loads((dossier / "referentiel.json").read_text(encoding="utf-8"))["departements"]
    audience = lire_jsonl(dossier / "audience_fb.jsonl")
    ab_S, ab_prec = abonnes_semaine(audience, S), abonnes_semaine(audience, Sm1)
    zero = cas_zero(dossier / "cas_zero_abonnes.jsonl")
    collecte = lire_jsonl(dossier / "collecte_fb.jsonl")
    fb_S, fb_prec = publications_fb(collecte, S), publications_fb(collecte, Sm1)
    couv = couverture_fb(lire_jsonl(dossier / "couverture_fb.jsonl"), S)
    rimnow, rim_verif = reprises_rimnow(lire_jsonl(dossier / "collecte_rimnow.jsonl"), S, F)
    st = sites(depot, S, F)

    depts, limites = [], []
    tot_ab, tot_posts, tot_site, exacts, avf_fb, disparus = 0, 0, 0, 0, 0, 0
    for d in sorted(ref, key=lambda x: x["n"]):
        n = d["n"]
        r = {"n": n, "nom": d["ar"], "reactivite": NAQSA, "synthese_pour_redaction": {}}

        # --- attractivité (abonnés à la clôture)
        m = ab_S.get(n)
        cur = entier(m.get("followers")) if m else None
        if m and m.get("exact") and cur is not None:
            exacts += 1
            tot_ab += cur
            r["abonnes"] = milliers(cur)
            prev_m = ab_prec.get(n)
            prev = entier(prev_m.get("followers")) if prev_m and prev_m.get("exact") else None
            if prev is None and Sm1 < DEBUT_VEILLE + timedelta(days=1):
                prev = zero.get(n)                       # semaine 1 : la référence est le cas zéro
            if prev:
                r["abDeltaAbs"] = signe_entier(cur - prev)
                r["abDeltaPct"] = pct(100 * (cur - prev) / prev, 2)      # hebdomadaire : 2 décimales
            else:
                r["abDeltaAbs"] = r["abDeltaPct"] = NAQSA
            r["abCumulPct"] = pct(100 * (cur - zero[n]) / zero[n]) if zero.get(n) else NAQSA
        else:
            r["abonnes"] = (m.get("followers_texte") + " (تقريبي)") if m and m.get("followers_texte") else NAQSA
            r["abDeltaAbs"] = r["abDeltaPct"] = r["abCumulPct"] = NAQSA

        # --- production et engagement Facebook (semaine N, provisoire)
        cv = couv.get(n)
        capture_ok = bool(cv and cv.get("statut") == "ok")
        posts = fb_S.get(n, {})
        jours_fb = set()
        if not d.get("fb"):
            r.update(nbPosts=NA, reactions=NA, comments=NA, shares=NA, interactions=NA, taux=NA)
        elif not cv or cv.get("statut") == "echec":
            r.update(nbPosts=NAQSA, reactions=NAQSA, comments=NAQSA, shares=NAQSA, interactions=NAQSA, taux=NAQSA)
        else:
            r["nbPosts"] = len(posts) if capture_ok else f"{len(posts)} (رصد غير مكتمل)"
            tot_posts += len(posts)
            disparus += sum(1 for p in posts.values() if p.get("disparu"))
            avf_fb += sum(1 for p in posts.values() if p.get("a_verifier"))
            mes = [p.get("provisoire") or p.get("derniere") for p in posts.values()]
            mes = [x for x in mes if x]
            for p in posts.values():
                if p.get("date_post"):
                    jours_fb.add(from_iso(p["date_post"]).date())
            if not posts:
                r.update(reactions=0, comments=0, shares=0, interactions=0, taux=AUCUN)
            else:
                r["reactions"] = milliers(sum(entier(x.get("reactions")) or 0 for x in mes))
                r["comments"] = milliers(sum(entier(x.get("comments")) or 0 for x in mes))
                r["shares"] = milliers(sum(entier(x.get("partages")) or 0 for x in mes))
                r["interactions"] = milliers(sum(interactions(x) for x in mes))
                r["taux"] = pct(100 * statistics.median(interactions(x) / cur for x in mes), 2, False) \
                    if (cur and mes) else NAQSA

        # --- engagement consolidé de la semaine N-1
        pp = fb_prec.get(n, {})
        base_prec = ab_prec.get(n)
        bp = entier(base_prec.get("followers")) if base_prec and base_prec.get("exact") else (zero.get(n) if Sm1 < DEBUT_VEILLE + timedelta(days=1) else None)
        cons = [p["consolide"] for p in pp.values() if p.get("consolide")]
        if Sm1 < DEBUT_VEILLE:
            r["interactionsPrecConsolide"] = r["tauxPrecConsolide"] = NA          # pas de semaine N-1
        elif not pp:
            r["interactionsPrecConsolide"], r["tauxPrecConsolide"] = 0, AUCUN
        elif len(cons) < len(pp):
            r["interactionsPrecConsolide"] = r["tauxPrecConsolide"] = NAQSA      # consolidation incomplète
        else:
            r["interactionsPrecConsolide"] = milliers(sum(interactions(x) for x in cons))
            r["tauxPrecConsolide"] = pct(100 * statistics.median(interactions(x) / bp for x in cons), 2, False) if bp else NAQSA

        # --- sites
        jours_site = set()
        if not d.get("site"):
            r.update(sitePosts=NA, siteBilingues=NA, siteTitres=[], dispoGlobale="لا موقع", dispoPointe="لا موقع")
        elif st is None:
            r.update(sitePosts=NAQSA, siteBilingues=NAQSA, siteTitres=[], dispoGlobale=NAQSA, dispoPointe=NAQSA)
        else:
            pubs, mesures, debut_site, methode, _, _ = st
            sp = pubs.get(n, [])
            couvert = debut_site.get(n) is not None and (debut_site[n] <= S or methode.get(n) == "rss")
            if couvert:
                r["sitePosts"] = len(sp)
                r["siteBilingues"] = sum(1 for p in sp if {"ar", "fr"} <= p["langues"])
                r["siteTitres"] = [p["titre"] for p in sorted(sp, key=lambda p: p["date"]) if p["titre"]][:12]
                tot_site += len(sp)
                jours_site = {p["date"].date() for p in sp}
            else:
                r.update(sitePosts=NAQSA, siteBilingues=NAQSA, siteTitres=[])
            ms = [x for x in mesures if x["n"] == n]
            pt = [x for x in ms if from_iso(x["t"]).hour in (10, 20)]
            r["dispoGlobale"] = pct(100 * sum(x["en_ligne"] for x in ms) / len(ms), 0, False) if ms else "غير مقيس"
            r["dispoPointe"] = pct(100 * sum(x["en_ligne"] for x in pt) / len(pt), 0, False) if pt else "غير مقيس"

        # --- jours sans publication, tous canaux confondus
        fb_connu = (not d.get("fb")) or capture_ok
        site_connu = (not d.get("site")) or isinstance(r.get("sitePosts"), int)
        if fb_connu and site_connu and (d.get("fb") or d.get("site")):
            jours = {(S + timedelta(days=i)).date() for i in range(7)}
            r["joursSans"] = len(jours - jours_fb - jours_site)
        else:
            r["joursSans"] = NAQSA

        r["couvertures"] = rimnow.get(n, 0)
        r["constat"] = ""
        depts.append(r)

    # --- annexe disponibilité
    dispo = {"lignes": []}
    if st is not None:
        _, mesures, _, _, frontiere_sites, sv = st
        heures = len({m["t"][:13] for m in mesures})
        dispo["resume"] = (f"أُجري الرصد خلال {heures} ساعة من أصل 168 ساعة في الأسبوع؛ "
                           f"وتُحسب الإتاحة في أوقات الذروة من قياسات الساعة العاشرة صباحا والثامنة مساء.")
        for d in sorted(ref, key=lambda x: x["n"]):
            n = d["n"]
            if not d.get("site"):
                dispo["lignes"].append({"n": n, "nom": d["ar"], "site": "لا موقع", "releves": "-", "globale": "-",
                                        "pointe": "-", "temps": "-", "certificat": "-", "anomalies": "-"})
                continue
            ms = [m for m in mesures if m["n"] == n]
            up = [m for m in ms if m["en_ligne"]]
            pt = [m for m in ms if from_iso(m["t"]).hour in (10, 20)]
            certs = [m["certificat"] for m in ms if (m.get("certificat") or {}).get("https")]
            c = certs[-1] if certs else None
            if c and c.get("valide"):
                cert = c["expire"][:10]
            elif c:
                cert = "غير صالحة"
            elif any(m["en_ligne"] for m in ms) and str(d["site"]).startswith("http://"):
                cert = "لا HTTPS"
            else:
                cert = "-"
            anom = []
            pannes = sorted({str(m.get("code") or m.get("erreur")) for m in ms if not m["en_ligne"]})
            if any(m.get("erreur") == "page de maintenance" for m in ms):
                anom.append("صفحة صيانة")
            if [p for p in pannes if p not in ("200", "page de maintenance")]:
                anom.append("أعطال")
            redir = sorted({m["redirige_vers"] for m in ms if m.get("redirige_vers")})
            if redir:
                anom.append("يحيل إلى " + "، ".join(redir))
            dispo["lignes"].append({
                "n": n, "nom": d["ar"], "site": str(d["site"]).split("://")[-1].removeprefix("www.").rstrip("/"),
                "releves": len(ms),
                "globale": pct(100 * len(up) / len(ms), 0, False) if ms else "غير مقيس",
                "pointe": pct(100 * sum(m["en_ligne"] for m in pt) / len(pt), 0, False) if pt else "غير مقيس",
                "temps": (f"{sum(m['secondes'] for m in up) / len(up):.1f}".replace(".", ",") + " ث") if up else "-",
                "certificat": cert, "anomalies": "؛ ".join(anom) or "-"})
        if frontiere_sites:
            limites.append(f"{frontiere_sites} منشورا على المواقع ظهر في ساعة تتقاطع مع حد الأسبوع، وتُرك تصنيفها للمراجعة.")
    else:
        limites.append("بيانات المواقع (المنشورات والإتاحة) غير متاحة هذا الأسبوع.")

    # --- couverture et limites (faits, sans appréciation)
    nb_fb = sum(1 for d in ref if d.get("fb"))
    ok = sum(1 for v in couv.values() if v.get("statut") == "ok")
    inc = sum(1 for v in couv.values() if v.get("statut") == "incomplete")
    ech = nb_fb - ok - inc
    couverture = [f"فيسبوك: رُصدت {ok} صفحة رصدا كاملا من أصل {nb_fb}، و{inc} رصدا غير مكتمل، و{ech} لم تُرصد؛ "
                  f"ومنها {exacts} صفحة بعدد متابعين دقيق عند الإغلاق."]
    if avf_fb:
        limites.append(f"{avf_fb} منشورا على فيسبوك يحتاج تاريخه إلى تحقق لقربه من حد الأسبوع.")
    if disparus:
        limites.append(f"{disparus} منشورا رُصد خلال الأسبوع ثم لم يعد ظاهرا، وقد احتُسب لأنه نُشر فعلا.")
    if rim_verif:
        limites.append(f"{rim_verif} تغطية على المواقع الإخبارية الموريتانية الخاصة تحتاج تاريخها إلى تحقق.")
    if numero == 1:
        limites.append("العدد 1 أسبوع انتقالي: بدأ رصد منشورات المواقع الإلكترونية للقطاعات يوم 3 دجمبر 2026؛ "
                       "ولا تُحتسب قبل هذا التاريخ إلا المنشورات المؤرخة في موجز الموقع (RSS)، ويُشار بـ«ناقصة» إلى غيرها.")

    # --- résumé exécutif : semaine S comparée à S-1 (rapport n°0 = point de départ des abonnés)
    rim_lignes = lire_jsonl(dossier / "collecte_rimnow.jsonl")
    couv_all = lire_jsonl(dossier / "couverture_fb.jsonl")
    B = {w: bilan_semaine(w, ref, audience, zero, collecte, couv_all, rim_lignes, depot)
         for w in (S, Sm1, Sm1 - timedelta(days=7))}
    bS, b1, b2 = B[S], B[Sm1], B[Sm1 - timedelta(days=7)]
    evo = [
        {"cle": "abonnes", "libelle": "مجموع متابعي الصفحات القطاعية على فيسبوك عند إغلاق الأسبوع", "S": affiche(bS["abonnes"]), "S1": affiche(b1["abonnes"]),
         **evolution(bS["abonnes"], b1["abonnes"])},
        {"cle": "posts", "libelle": "عدد منشورات الصفحات القطاعية على فيسبوك", "S": affiche(bS["posts"]), "S1": affiche(b1["posts"]), **evolution(bS["posts"], b1["posts"])},
        {"cle": "prov", "libelle": "إجمالي التفاعلات المؤقتة مع هذه المنشورات، مقيسة عند إغلاق الأسبوع", "S": affiche(bS["prov"]), "S1": affiche(b1["prov"]),
         **evolution(bS["prov"], b1["prov"])},
        {"cle": "final", "libelle": "إجمالي التفاعلات النهائية مع منشورات الأسبوع السابق على فيسبوك", "S": affiche(b1["final"]),
         "S1": affiche(b2["final"]), **evolution(b1["final"], b2["final"])},
        {"cle": "sites", "libelle": "عدد المنشورات الجديدة على المواقع الإلكترونية للقطاعات", "S": affiche(bS["sites"]), "S1": affiche(b1["sites"]),
         **evolution(bS["sites"], b1["sites"])},
        {"cle": "couv", "libelle": "عدد التغطيات على المواقع الإخبارية الموريتانية الخاصة", "S": affiche(bS["couv"]), "S1": affiche(b1["couv"]),
         **evolution(bS["couv"], b1["couv"])},
    ]

    # --- résumé exécutif : indicateurs structurels
    # badge et nom : ligne de clôture d'audience_fb.jsonl, sinon dernier relevé de pages_fb.jsonl antérieur à la clôture
    releves = {}
    for l in sorted(lire_jsonl(dossier / "pages_fb.jsonl"), key=lambda l: str(l.get("date_iso", ""))):
        n_ = dept_de(l)
        if n_ is not None and str(l.get("date_iso", "")) <= (F + timedelta(days=1)).strftime("%Y-%m-%d"):
            releves[n_] = l
    nb_fb_l = [d["n"] for d in ref if d.get("fb")]
    def compte_fb(champ, exception=()):
        vals = {}
        for n_ in nb_fb_l:
            l = ab_S.get(n_)
            if l is not None and champ in l:
                vals[n_] = l[champ]
            elif champ in releves.get(n_, {}):
                vals[n_] = releves[n_][champ]
        if len(vals) < len(nb_fb_l):
            return NAQSA
        return f"{sum(1 for n_, x in vals.items() if x is False and n_ not in exception)} من أصل {len(nb_fb_l)}"
    avec_site = [d for d in ref if d.get("site")]
    hote = lambda u: str(u).split("://")[-1].split("/")[0].lower()
    if st is not None:
        pb = sum(1 for l in dispo["lignes"] if l["site"] != "لا موقع" and (
            l["globale"] not in ("100%", "غير مقيس") or l["pointe"] not in ("100%", "غير مقيس") or l["anomalies"] != "-" or l["certificat"] in ("غير صالحة", "لا HTTPS")))
        acces = f"{pb} من أصل {len(avec_site)}"
    else:
        acces = NAQSA
    structure = [
        {"libelle": "عدد صفحات فيسبوك القطاعية غير الموثقة بالشارة الزرقاء", "valeur": compte_fb("verifie")},
        {"libelle": "عدد صفحات فيسبوك القطاعية التي تحمل اسما مغايرا للتسمية الرسمية للقطاع (باستثناء «تآزر»)", "valeur": compte_fb("nom_conforme", (30,))},
        {"libelle": "عدد القطاعات التي لا تملك موقعا إلكترونيا مؤسسيا", "valeur": f"{len(ref) - len(avec_site)} من أصل {len(ref)}"},
        {"libelle": "عدد المواقع الإلكترونية للقطاعات التي تواجه مشكلة إتاحة، أيا كانت", "valeur": acces},
        {"libelle": "عدد المواقع الإلكترونية للقطاعات الواقعة خارج النطاق الحكومي «gov.mr»\u200f",
         "valeur": f"{sum(1 for d in avec_site if not hote(d['site']).endswith('.gov.mr'))} من أصل {len(avec_site)}"},
    ]

    out = {"numero": str(numero), "reference": f"{numero:04d}", "emission": F.strftime("%d/%m/%Y"),
           "suivant": {"numero": str(numero + 1), "du": date_ar(F), "au": date_ar(F + timedelta(days=6))}, "du": date_ar(S), "au": date_ar(F - timedelta(days=1)),
           "حصر": date_ar(F) + "، الساعة 00:05", "semaine_debut": S.strftime("%Y-%m-%d"),
           "totaux": {"abonnes_exacts": milliers(tot_ab), "pages_exactes": exacts, "posts_fb": tot_posts,
                      "posts_sites": tot_site, "reprises_rimnow": sum(rimnow.values())},
           "synthese": [], "evolution": evo, "structure": structure, "version_calculs": VERSION, "depts": depts, "disponibilite": dispo, "couverture": couverture, "limites": limites}
    for r in depts:
        r.pop("synthese_pour_redaction", None)
    Path(a.sortie).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"OK : semaine {S:%Y-%m-%d} (n°{numero}), {exacts}/{nb_fb} pages exactes, "
          f"{tot_posts} publications Facebook, {tot_site} publications de sites.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
