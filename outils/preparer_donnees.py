#!/usr/bin/env python3
"""
Calculs FIGÉS du rapport hebdomadaire (version 3.1, 02/01/2027).

3.1 : LANGUES FACEBOOK. Dans "pourRedaction", une publication dont le champ langue est vide ("" : la page n'a
écrit aucun texte) n'est plus comptée sous « inconnue » dans "languesFb" : elle est comptée à part dans
"sansTexteFb". "languesFb" ne contient plus que ar, fr, ar+fr et inconnue (langue non relevée ou illisible).
Aucun autre calcul ne change ; generer_rapport.js n'utilise pas ces champs.

3.0 : (1) COMITÉS MINISTÉRIELS présidés par le Premier ministre : comptés pour la Primature seule (règle 2.9
inchangée) et, en plus, dans "couvComites" du département 1 (sous-ligne « منها لجان وزارية » du tableau comparatif,
generer_rapport.js 3.18). Un article est un comité s'il porte "comite_ministeriel": true (veille de la presse en
ligne à partir du 02/01/2027) ; pour les articles publiés avant COMITES_MARQUES_DEPUIS, un article rattaché à la
Primature et à au moins un autre secteur est tenu pour un comité. (2) ACTIVITÉS DISTINCTES dans un même titre
("activites_distinctes": true sur une ligne) : comptées comme activités propres de chaque secteur cité, jamais comme
activité commune ; l'article reste compté une fois dans le total. (3) NOMS DE PAGES : Taazour (n°30) est compté parmi
les pages dont le nom diffère du nom officiel complet, quelle que soit la valeur écrite par la capture.
Les autres chiffres ne changent pas.

2.9 : structure du rapport n°5 validé par l'utilisateur (01/01/2027), pour generer_rapport.js 3.17.
(1) COUVERTURES : chaque article (même titre, même source) est compté une seule fois ; un article rattaché à
plusieurs secteurs est une « activité commune » (champ "couvCommunes" de chaque secteur concerné, tableau
"activites" des activités communes, regroupées par secteurs et par dates proches), sauf s'il concerne le
Conseil des ministres (n°0 seul), un secteur tenu par intérim (ce secteur seul) ou la Primature (Primature
seule). "couvertures" ne contient plus que les activités propres du secteur ; le total du résumé compte chaque
article une fois ; "couvRegionales" (n°6) ne porte que sur ses activités propres. Voir couvertures().
(2) INTERACTIONS DÉFINITIVES : la somme des publications mesurées après six jours est donnée même si certaines
n'ont pas pu l'être ; leur nombre est indiqué ("precSansMesure" par secteur, "sans_mesure" dans "evolution").
(3) ÉCARTS : "ecartsSemaine" (écart avec la semaine précédente) et "ecartsBase" (écart avec la semaine de base
du 04 au 10/12/2026, recalculée avec les règles actuelles) de chaque secteur, textes prêts à afficher ;
abonnés en %, وسيط et disponibilité en points.
(4) SITES : publications bilingues toujours « غ.م » (appariement des versions arabe et française non fiable ;
"siteLangues" donne les langues relevées, pour la rédaction) ; problème d'accès = disponibilité globale inférieure à 98 % ; observations
« أعطال » (moins de 98 %), « انقطاع عابر » (de 98 % à moins de 100 %), « صيانة » ; nombre de tests = heures mesurées.
(5) NOMS DE PAGES : plus d'exception pour Taazour. (6) Données pour la rédaction (formats, langues et jours de
publication par secteur) et chiffres du résumé en points clés ("totaux", "structure_chiffres").
Les autres chiffres ne changent pas.

2.8 : heure réelle des relevés — si l'heure médiane des relevés exacts d'abonnés (audience_fb.jsonl) de la semaine
diffère de plus d'une heure de celle de la semaine précédente, champ "avertissement_horaire" (phrase prête à
afficher, sous les comparaisons du résumé, generer_rapport.js 3.16) : les variations des abonnés et des interactions
provisoires portent alors sur 7 jours et quelques heures. Libellés « عند إغلاق الأسبوع » remplacés par l'heure réelle
du relevé (« يوم الجمعة نحو الساعة 04:00 ») dans "evolution" et "couverture". Les chiffres ne changent pas.

2.7 : sites — un site sur lequel aucun article n'a jamais été relevé depuis le début du suivi (articles.jsonl du dépôt)
n'est pas tenu pour mesuré : son nombre de publications est « ناقصة » (et non 0), ses jours sans publication aussi,
dans les fiches, le tableau comparatif, les variations, les cumuls et le total du résumé ; ces sites sont signalés
dans les limites. Les autres chiffres ne changent pas.

2.6 : disponibilité des sites — (1) incidents de mesure : une tournée de relevés (relevés espacés de moins de 2 min) où au moins 3 sites habituellement
disponibles (en ligne dans au moins 90 % des relevés de la semaine) sont en échec est attribué à l'outil de mesure et
écarté pour tous les sites (taux, temps de réponse, observations, indicateur structurel) ; ces relevés sont signalés
dans les limites. (2) « 100% » n'est affiché que si aucun relevé n'a échoué, « 0% » que si aucun n'a réussi ; sinon le
taux a une décimale (99,7%). (3) l'observation « أعطال » est remplacée par le nombre de relevés en échec, accordé
(عطل واحد، عطلان، 3 أعطال، 11 عطلا). Les autres chiffres ne changent pas.

2.5 : fiches des départements — cumul depuis le début de la veille (semaine du 27/11/2026) des publications Facebook,
des réactions, commentaires, partages et interactions provisoires (somme des valeurs hebdomadaires), des interactions
définitives (jusqu'à la semaine S−7), des publications des sites et des couvertures : champ "cumuls" de chaque
département (texte prêt à afficher), colonne « التراكمي منذ 27/11 » des fiches (generer_rapport.js 3.13). Chaque
semaine est mesurée avec les règles de valeurs_semaine ; si un indicateur n'a pas été mesuré toutes les semaines, la
somme des semaines mesurées est suivie de « (الأسابيع المقيسة: k من n) » ; aucune semaine mesurée -> « ناقصة ».
Aucun chiffre existant ne change.

2.4 : fiches des départements — variation hebdomadaire par département (semaine S comparée à S−7 jours) des
publications Facebook, des réactions, commentaires, partages et interactions provisoires, du وسيط نسبة التفاعل
provisoire, des interactions définitives et de leur وسيط (semaine S−7 comparée à S−14), des publications des sites
et des couvertures : champ "variations" de chaque département ({indicateur: {"abs", "pct"}}, en points pour les
وسيط) et "tauxConsolideDelta" ; colonne « التغيّر الأسبوعي » des fiches (generer_rapport.js 3.12). La semaine
précédente est mesurée avec les règles de bilan_semaine (pages complètes, sites couverts) ; une mesure manquante
d'un côté ou de l'autre donne « ناقصة », une semaine antérieure à la veille « غ.م ». Aucun chiffre existant ne change.

2.3 : annulation — une ligne de collecte_rimnow.jsonl portant "annule": true retire du compte toute couverture de même
titre, même source et même département (titre hors périmètre), sans modifier les lignes existantes ; la ligne
d'annulation n'est elle-même jamais comptée.

2.2 : intérim — nombre des couvertures d'activités menées par un ministre assurant l'intérim du département :
lignes de collecte_rimnow.jsonl portant "interim": true (une ligne de « marquage » de même titre, même source et même
département suffit) -> champ "couvInterim" de chaque département concerné (absent s'il vaut 0), sous-ligne
« منها أنشطة الوزير بالوكالة عن وزير آخر » du tableau comparatif et de la fiche (generer_rapport.js 3.11).

2.1 : département 6 — nombre des couvertures d'activités des autorités régionales (walis, hakems, chefs
d'arrondissement, maires, conseils régionaux) : lignes de collecte_rimnow.jsonl portant "autorite_regionale": true
(une ligne de « marquage » de même titre, même source et même département suffit) -> champ "couvRegionales" du
département 6, sous-ligne « منها أنشطة للسلطات الجهوية » du tableau comparatif (generer_rapport.js 3.10).

2.0 : sites — un article relevé plusieurs fois est daté par sa plus ancienne observation datée, et non par la plus
précise : un article revu après la clôture de la semaine ne change plus de semaine (les totaux d'une semaine close
restent stables d'une compilation à l'autre).

1.9 : sites — un article déjà relevé avant le début de la semaine (même département, même titre normalisé,
titre d'au moins deux mots) puis revu sous une nouvelle adresse n'est plus compté comme publication nouvelle ;
ces liens sont signalés dans les limites.

1.8 : sites — liens de navigation et de langue écartés (« FR », « عربية », « المزيد », « التفاصيل »…) ;
liste d'au moins 8 liens découverts d'un coup par comparaison des liens (sans date du site) tenue pour
l'historique de la page, non pour des publications ; site hors ligne toute la semaine -> « ناقصة »,
site redirigé vers un autre domaine toute la semaine -> « غ.م » ; indicateur bilingue suspendu (« غ.م »)
faute d'appariement fiable des versions arabe et française ; accord des nombres dans les limites.

1.7 : annulations_fb.jsonl (facultatif) écarte des lignes de collecte_fb.jsonl reconnues fausses
({semaine, post_url, motif}), sans les modifier ; une page est aussi « complète » pour une semaine W
si une capture du mercredi postérieure à W (entre W+7 j et W+14 j) a atteint le début de W (statut ok).

1.6 : couvertures du département 0 réparties par date de réunion du Conseil (champ "conseil_du"
des lignes de collecte_rimnow.jsonl) : "conseil" -> "par_reunion".

1.5 : département 0 « الاجتماع الأسبوعي لمجلس الوزراء » (couverture seule, champ "conseil") ;
une ligne de collecte_rimnow.jsonl portant "remplace_dept" annule le rattachement du même titre
(même titre et même source) aux départements indiqués, sans modifier les lignes existantes.

1.4 : une publication Facebook réunit tous les post_url qui la désignent (champ
ref_enregistrement, puis appariement par identifiant numérique, date et réactions),
car les liens /posts/pfbid… changent d'une session de capture à l'autre.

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
import re
import statistics
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

VERSION = "3.1"
COMITES_MARQUES_DEPUIS = datetime(2027, 1, 2, tzinfo=timezone.utc)   # v3.0 : comités marqués par la veille
BASE_ECARTS = datetime(2026, 12, 4, tzinfo=timezone.utc)   # v2.9 : semaine de base des écarts cumulés
JOURS = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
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


def date_ar(d: datetime, annee: bool = True) -> str:
    j = "فاتح" if d.day == 1 else f"{d.day:02d}"          # v2.9 : « فاتح يناير »
    return f"{j} {MOIS[d.month - 1]}" + (f" {d.year}" if annee else "")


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


# --- identité des publications (v1.4) : les liens /posts/pfbid… changent d'une session à l'autre
PRECISIONS = {"minute": 0, "heure": 1, "jour": 2}
TOLERANCE = {0: timedelta(minutes=5), 1: timedelta(hours=3)}     # « jour » : même date à ±1 jour


def url_norm(u) -> str:
    u = re.sub(r"^https?://(?:www\.|web\.|m\.)?facebook\.com", "https://www.facebook.com", str(u or "").strip())
    return u.rstrip("/")


def ident_num(u: str):
    """Identifiant numérique stable (reel, videos, photo fbid, story_fbid), sinon None."""
    m = re.search(r"/(?:reel|videos)/(\d+)", u) or re.search(r"[?&](?:fbid|story_fbid)=(\d+)", u)
    return m.group(1) if m else None


def precision(l: dict) -> int:
    p = PRECISIONS.get(str(l.get("precision", "")).strip().lower())
    if p is None:
        p = 2 if len(str(l.get("date_post", "")).strip()) <= 10 else 0
    return p


def meilleure_date(lignes: list[dict]):
    """Ligne portant la date la plus précise (à précision égale : la mesure la plus récente)."""
    ds = [l for l in lignes if l.get("date_post")]
    return max(ds, key=lambda l: (-precision(l), str(l.get("date_iso", "")))) if ds else None


def compatibles(a: dict, b: dict):
    """Clé de proximité de deux dates de publication, ou None si elles ne peuvent désigner le même post."""
    if not a.get("date_post") or not b.get("date_post"):
        return None
    da, db = from_iso(a["date_post"]), from_iso(b["date_post"])
    p = max(precision(a), precision(b))
    if p == 2:
        j = abs((da.date() - db.date()).days)
        return j if j <= 1 else None
    e = abs(da - db)
    return e.total_seconds() if e <= TOLERANCE[p] else None


class Identites:
    """Regroupe les post_url qui désignent la même publication (union-find par département et semaine) :
    1) lien explicite ref_enregistrement écrit par la capture, sauf s'il contredit un lien identique
       (cible revue elle-même à la clôture, ou publication déjà enregistrée sous son propre lien) ;
    2) appariement d'une publication enregistrée lors d'une capture antérieure et absente de la
       capture de clôture avec une publication de la clôture non encore rattachée à une capture antérieure :
       même identifiant numérique (deux identifiants numériques différents excluent l'appariement),
       sinon même date (5 min en précision minute, 3 h en précision heure, ±1 jour en précision jour),
       à condition que la publication de clôture ait paru avant l'enregistrement et que les réactions
       enregistrées ne dépassent pas 1,25 fois celles de la clôture plus 5 ; puis réactions enregistrées
       ≤ réactions de clôture et les plus proches. Une égalité parfaite entre deux candidates laisse la
       publication non appariée ; elle reste comptée (elle a été publiée) et signalée dans les limites."""

    def __init__(self, collecte: list[dict]):
        self.parent: dict = {}
        self.non_apparies: set = set()
        self.refs_ignores = 0
        # Le lien identique prime : un ref_enregistrement est ignoré si sa cible a sa propre mesure de
        # clôture la même semaine (c'est une autre publication), ou si la publication qui le porte était
        # déjà enregistrée sous ce même lien lors d'une capture antérieure.
        prov, enr = defaultdict(list), defaultdict(list)
        for l in collecte:
            n = dept_de(l)
            if n is None or not l.get("post_url"):
                continue
            k = (n, str(l.get("semaine", ""))[:10], url_norm(l["post_url"]))
            if l.get("role") == "provisoire":
                prov[k].append(l)
            elif l.get("role") == "enregistrement":
                enr[k].append(l)
        for l in collecte:
            n, r = dept_de(l), l.get("ref_enregistrement")
            if n is None or not l.get("post_url") or not r:
                continue
            w, u, r = str(l.get("semaine", ""))[:10], url_norm(l["post_url"]), url_norm(r)
            if u == r:
                continue
            deja = l.get("date_iso") and any(e.get("date_iso") and from_iso(e["date_iso"]) < from_iso(l["date_iso"]) - timedelta(hours=6)
                                              for e in enr[(n, w, u)])
            if prov[(n, w, r)] or deja:
                self.refs_ignores += 1
                continue
            self.union((n, u), (n, r))
        groupes: dict = defaultdict(lambda: defaultdict(list))
        for l in collecte:
            n = dept_de(l)
            if n is None or not l.get("post_url") or not l.get("role"):
                continue
            groupes[(n, str(l.get("semaine", ""))[:10])][self.find((n, url_norm(l["post_url"])))].append(l)
        for (n, _), noeuds in groupes.items():
            self._apparier(n, noeuds)

    def find(self, k):
        racine = k
        while self.parent.get(racine, racine) != racine:
            racine = self.parent[racine]
        while k != racine:
            self.parent[k], k = racine, self.parent.get(k, k)
        return racine

    def union(self, a, b):                        # b (le lien existant) devient la référence
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb

    def _apparier(self, n, noeuds):
        cloture, orphelins = {}, {}
        for k, ls in noeuds.items():
            prov = [l for l in ls if l.get("role") == "provisoire"]
            if prov:
                t0 = from_iso(min(str(l["date_iso"]) for l in prov if l.get("date_iso"))) \
                    if any(l.get("date_iso") for l in prov) else None
                anterieur = t0 is not None and any(
                    l.get("role") == "enregistrement" and l.get("date_iso")
                    and from_iso(l["date_iso"]) < t0 - timedelta(hours=6) for l in ls)
                if not anterieur:
                    cloture[k] = (ls, prov[0])
            elif any(l.get("role") == "enregistrement" for l in ls):
                orphelins[k] = ls
        if not orphelins or not any(any(l.get("role") == "provisoire" for l in ls) for ls in noeuds.values()):
            return                                    # pas de mesure de clôture : rien à apparier
        if not cloture:
            self.non_apparies.update(orphelins)
            return
        paires = []
        for ko, lo in orphelins.items():
            eo = next(l for l in lo if l.get("role") == "enregistrement")
            num_o = {ident_num(url_norm(l["post_url"])) for l in lo} - {None}
            t_enr = min(str(l.get("date_iso", "")) for l in lo)
            cands = []
            for kc, (lc, pv) in cloture.items():
                if str(pv.get("date_iso", "")) <= t_enr:
                    continue                          # la clôture doit être postérieure à l'enregistrement
                num_c = {ident_num(url_norm(l["post_url"])) for l in lc} - {None}
                if num_o and num_c:
                    if num_o & num_c:
                        cands.append(((-1, 0, 0), kc))
                    continue                          # deux identifiants numériques différents : posts distincts
                dc = meilleure_date(lc) or pv
                prox = compatibles(meilleure_date(lo) or eo, dc)
                if prox is None:
                    continue
                if t_enr and dc.get("date_post"):        # la publication existait lors de l'enregistrement
                    tp, te = from_iso(dc["date_post"]), from_iso(t_enr)
                    if (tp.date() > te.date()) if precision(dc) == 2 else (tp > te + timedelta(hours=1)):
                        continue
                ro, rc = entier(eo.get("reactions")) or 0, entier(pv.get("reactions")) or 0
                if ro > 1.25 * rc + 5:
                    continue                          # beaucoup plus de réactions qu'à la clôture : autre post
                cands.append(((prox, 0 if ro <= rc else 1, abs(rc - ro)), kc))
            cands.sort(key=lambda x: x[0])
            if not cands or (len(cands) > 1 and cands[0][0] == cands[1][0]):
                continue                              # aucune candidate, ou égalité : non apparié
            paires += [(cle, ko, kc) for cle, kc in cands]
        paires.sort(key=lambda x: x[0])
        pris_o, pris_c = set(), set()
        for _, ko, kc in paires:
            if ko in pris_o or kc in pris_c:
                continue
            pris_o.add(ko)
            pris_c.add(kc)
            self.union(kc, ko)                        # le lien de la capture antérieure reste la référence
        for ko in orphelins:
            if ko not in pris_o:
                self.non_apparies.add(ko)

    def cle(self, n, url):
        return self.find((n, url_norm(url)))


def publications_fb(collecte: list[dict], semaine: datetime, ids: "Identites | None" = None) -> dict[int, dict[str, dict]]:
    """Pour la semaine : {dept: {publication: {date_post, enregistrement, provisoire, consolide, derniere, disparu}}}.
    v1.4 : une publication réunit tous les post_url qui la désignent (voir Identites)."""
    ids = ids or Identites(collecte)
    cle = semaine.strftime("%Y-%m-%d")
    lignes: dict[int, dict] = defaultdict(lambda: defaultdict(list))
    for l in collecte:
        if not l.get("post_url") or str(l.get("semaine", ""))[:10] != cle:
            continue                                   # anciennes lignes sans rôle : hors méthode
        n = dept_de(l)
        if n is None:
            continue
        lignes[n][ids.cle(n, l["post_url"])].append(l)
    res: dict[int, dict[str, dict]] = defaultdict(dict)
    for n, pubs in lignes.items():
        for k, ls in pubs.items():
            p = res[n].setdefault(k[1], {})
            p["urls"] = len({url_norm(l["post_url"]) for l in ls})
            if k in ids.non_apparies and not any(l.get("role") == "provisoire" for l in ls):
                p["non_apparie"] = True
            md = meilleure_date(ls)
            if md:
                p["date_post"] = md["date_post"]
            for l in ls:
                role = l.get("role", "")
                if role == "disparu":
                    p["disparu"] = True
                    continue
                if l.get("a_verifier"):
                    p["a_verifier"] = True
                if role in ("enregistrement", "provisoire", "consolide"):
                    p.setdefault(role, l)             # une seule mesure par rôle (la première)
                if "reactions" in l and ("derniere" not in p or l.get("date_iso", "") >= p["derniere"].get("date_iso", "")):
                    p["derniere"] = l
    return res


def interactions(l: dict) -> int:
    return sum(entier(l.get(k)) or 0 for k in ("reactions", "comments", "partages"))


def pages_completes(couv: list[dict], semaine: datetime) -> set[int]:
    """v1.7 : pages lues jusqu'au début de la semaine W, par la capture de référence du vendredi
    ou par une capture du mercredi de la semaine suivante (qui remonte jusqu'à W)."""
    ok = {n for n, l in couverture_fb(couv, semaine).items() if l.get("statut") == "ok"}
    debut, fin = semaine + timedelta(days=7), semaine + timedelta(days=14)
    for l in couv:
        if l.get("capture") != "mercredi" or l.get("statut") != "ok":
            continue
        try:
            t = from_iso(l.get("date_iso", ""))
        except (ValueError, TypeError):
            continue
        n = dept_de(l)
        if n is not None and debut <= t < fin:
            ok.add(n)
    return ok


def annuler(collecte: list[dict], dossier: Path) -> tuple[list[dict], int]:
    """v1.7 : retire les lignes désignées dans annulations_fb.jsonl (même semaine, même post_url)."""
    ann = {(str(a.get("semaine", ""))[:10], a.get("post_url")) for a in lire_jsonl(dossier / "annulations_fb.jsonl") if a.get("post_url")}
    if not ann:
        return collecte, 0
    garde = [l for l in collecte if (str(l.get("semaine", ""))[:10], l.get("post_url")) not in ann]
    return garde, len(collecte) - len(garde)


def couverture_fb(couv: list[dict], semaine: datetime) -> dict[int, dict]:
    cle = semaine.strftime("%Y-%m-%d")
    res = {}
    for l in couv:
        if l.get("capture") == "vendredi" and str(l.get("semaine_close", ""))[:10] == cle:
            n = dept_de(l)
            if n is not None:
                res[n] = l
    return res


def _cle_rim(n, l):
    return (n, " ".join(str(l.get("titre", "")).split()), str(l.get("source", "")).strip())


def reprises_rimnow(lignes: list[dict], debut: datetime, fin: datetime, par_reunion: dict | None = None,
                    regionales: dict | None = None, interims: dict | None = None) -> tuple[dict[int, int], int]:
    vus, compte, a_verif = set(), defaultdict(int), 0
    annules = set()                                    # v1.5 : rattachements remplacés par une ligne plus récente
    marques = set()                                    # v2.1 : couvertures d'activités des autorités régionales
    marques_int = set()                                # v2.2 : couvertures d'activités menées par intérim
    for l in lignes:
        n_ = dept_de(l)
        if l.get("annule") is True and n_ is not None:        # v2.3 : couverture retirée (hors périmètre)
            annules.add(_cle_rim(n_, l))
        if l.get("autorite_regionale") is True and n_ is not None:
            marques.add(_cle_rim(n_, l))
        if l.get("interim") is True and n_ is not None:
            marques_int.add(_cle_rim(n_, l))
        r = l.get("remplace_dept")
        if r is None:
            continue
        for x in (r if isinstance(r, list) else [r]):
            try:
                annules.add(_cle_rim(int(x), l))
            except (TypeError, ValueError):
                pass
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
        k = _cle_rim(n, l)
        if k in vus or k in annules:
            continue
        vus.add(k)
        compte[n] += 1
        if regionales is not None and k in marques:
            regionales[n] = regionales.get(n, 0) + 1
        if interims is not None and k in marques_int:
            interims[n] = interims.get(n, 0) + 1
        if n == 0 and par_reunion is not None:            # v1.6 : répartition par réunion du Conseil
            cd = str(l.get("conseil_du") or "")[:10]
            par_reunion[cd] = par_reunion.get(cd, 0) + 1
        if l.get("a_verifier"):
            a_verif += 1
    return compte, a_verif


PRIMATURE = 1
TAAZOUR = 30


def couvertures(lignes: list[dict], debut: datetime, fin: datetime, noms: dict | None = None) -> dict:
    """v2.9 : couvertures de la semaine, chaque article (même titre, même source) compté une seule fois.
    Rattachements retenus après annulations (annule, remplace_dept) ; puis, pour un article rattaché à
    plusieurs départements, dans cet ordre :
      1) département 0 (Conseil des ministres) parmi eux -> département 0 seul ;
      2) article marqué "interim" pour l'un d'eux -> ce département (tenu par intérim) seul ;
      3) Primature (n°1) parmi eux -> Primature seule (activité présidée par le Premier ministre) ;
      4) sinon -> activité commune à ces départements : comptée à part (couvCommunes de chacun),
         une seule fois dans le total et dans le tableau des activités communes.
    Un article rattaché à un seul département est une couverture de ses activités propres (solo)."""
    annules, marques, marques_int = set(), set(), set()
    comites, distinctes = set(), set()                  # v3.0 : clés (titre, source)
    for l in lignes:
        n_ = dept_de(l)
        if l.get("comite_ministeriel") is True and n_ is not None:
            comites.add(_cle_rim(n_, l)[1:])
        if l.get("activites_distinctes") is True and n_ is not None:
            distinctes.add(_cle_rim(n_, l)[1:])
        if l.get("annule") is True and n_ is not None:
            annules.add(_cle_rim(n_, l))
        if l.get("autorite_regionale") is True and n_ is not None:
            marques.add(_cle_rim(n_, l))
        if l.get("interim") is True and n_ is not None:
            marques_int.add(_cle_rim(n_, l))
        r = l.get("remplace_dept")
        if r is None:
            continue
        for x in (r if isinstance(r, list) else [r]):
            try:
                annules.add(_cle_rim(int(x), l))
            except (TypeError, ValueError):
                pass
    art: dict[tuple, dict] = {}                  # (titre, source) -> {depts, date, conseil_du, a_verifier}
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
        k = _cle_rim(n, l)
        if k in annules:
            continue
        a = art.setdefault(k[1:], {"depts": set(), "date": t, "conseil_du": "", "a_verifier": False})
        a["depts"].add(n)
        a["date"] = min(a["date"], t)
        if n == 0 and l.get("conseil_du"):
            a["conseil_du"] = str(l.get("conseil_du"))[:10]
        a["a_verifier"] = a["a_verifier"] or bool(l.get("a_verifier"))
    res = {"solo": defaultdict(int), "communes": defaultdict(int), "total": 0, "communes_total": 0,
           "par_reunion": {}, "regionales": defaultdict(int), "comites": 0, "interims": defaultdict(int), "a_verif": 0,
           "activites": [], "detail": defaultdict(list)}
    groupes: dict[frozenset, list] = defaultdict(list)
    for (titre, source), a in art.items():
        ds = a["depts"]
        res["total"] += 1
        res["a_verif"] += 1 if a["a_verifier"] else 0
        int_ = [n for n in ds if (n, titre, source) in marques_int]
        if 0 in ds:
            res["solo"][0] += 1
            res["par_reunion"][a["conseil_du"]] = res["par_reunion"].get(a["conseil_du"], 0) + 1
        elif int_:
            n = min(int_)
            res["solo"][n] += 1
            res["interims"][n] += 1
        elif (titre, source) in distinctes:          # v3.0 : activités distinctes -> propres à chaque secteur
            for n in ds:
                res["solo"][n] += 1
                if (n, titre, source) in marques:
                    res["regionales"][n] += 1
        elif len(ds) == 1 or PRIMATURE in ds:
            n = PRIMATURE if PRIMATURE in ds else next(iter(ds))
            res["solo"][n] += 1
            if (n, titre, source) in marques:
                res["regionales"][n] += 1
            if n == PRIMATURE and ((titre, source) in comites
                                   or (len(ds) > 1 and a["date"] < COMITES_MARQUES_DEPUIS)):
                res["comites"] += 1                   # v3.0 : sous-ligne « منها لجان وزارية »
        else:
            res["communes_total"] += 1
            for n in ds:
                res["communes"][n] += 1
            groupes[frozenset(ds)].append((a["date"], titre, source))
    # activités communes : mêmes départements, articles parus à moins de 3 jours d'écart
    acts = []
    for ds, items in groupes.items():
        items.sort()
        paquet = [items[0]]
        for it in items[1:]:
            if (it[0] - paquet[-1][0]) > timedelta(days=3):
                acts.append((ds, paquet))
                paquet = [it]
            else:
                paquet.append(it)
        acts.append((ds, paquet))
    acts.sort(key=lambda x: (x[1][0][0], sorted(x[0])))
    for i, (ds, paquet) in enumerate(acts, 1):
        lst = sorted(ds)
        d0 = paquet[0][0]
        res["activites"].append({
            "m": i, "date": d0.strftime("%Y-%m-%d"), "date_ar": date_ar(d0), "depts": lst,
            "noms": " و".join((noms or {}).get(n, str(n)) for n in lst),
            "couvertures": len(paquet), "nature": "",
            "titres_pour_redaction": [t for _, t, _ in paquet[:5]]})
        for n in lst:
            res["detail"][n].append({"activite": i, "avec": [x for x in lst if x != n], "couvertures": len(paquet)})
    return res


NAV_TITRES = {"fr", "ar", "en", "français", "francais", "english", "عربية", "العربية", "عربي", "المزيد", "اقرأ المزيد",
              "المزيد من الأخبار", "التفاصيل", "تفاصيل", "اتصل بنا", "مواقع", "الرئيسية", "accueil", "plus", "lire la suite",
              "en savoir plus", "voir plus", "suite", "more", "read more", "details", "détails"}
SITES_ECARTES: dict = {"navigation": [], "listes": [], "deja_vus": [], "vus": set(), "incidents": set()}
SITES_RELEVES: set = set()   # v2.7 : sites sur lesquels au moins un article a été relevé depuis le début du suivi
INCIDENT_MIN_SITES = 3    # v2.6 : sites habituellement disponibles en échec au même relevé -> incident de mesure
SEUIL_ACCES = 98         # v2.9 : problème d'accès = disponibilité globale inférieure à 98 %
SEUIL_HABITUEL = 0.9      # v2.6 : « habituellement disponible » = en ligne dans au moins 90 % des relevés


def ecarter_incidents(mesures: list[dict]) -> list[dict]:
    """v2.6 : retire les relevés (même minute) où au moins INCIDENT_MIN_SITES sites habituellement disponibles
    sont en échec : l'échec simultané vient de l'outil de mesure, non des sites."""
    tot, ok = defaultdict(int), defaultdict(int)
    for m in mesures:
        tot[m["n"]] += 1
        ok[m["n"]] += 1 if m["en_ligne"] else 0
    habituels = {n for n in tot if ok[n] >= SEUIL_HABITUEL * tot[n]}
    # une « tournée » de relevés interroge les sites l'un après l'autre et peut chevaucher deux minutes :
    # les relevés séparés de moins de 2 minutes appartiennent à la même tournée, datée par son premier relevé.
    tournee, debut_t, prec = {}, None, None
    for m in sorted(mesures, key=lambda m: from_iso(m["t"])):
        t = from_iso(m["t"])
        if prec is None or (t - prec).total_seconds() > 120:
            debut_t = str(m["t"])[:16]
        tournee[id(m)] = debut_t
        prec = t
    echecs = defaultdict(set)
    for m in mesures:
        if not m["en_ligne"] and m["n"] in habituels:
            echecs[tournee[id(m)]].add(m["n"])
    incidents = {t for t, ns in echecs.items() if len(ns) >= INCIDENT_MIN_SITES}
    SITES_ECARTES["incidents"] |= incidents
    return [m for m in mesures if tournee[id(m)] not in incidents]


def taux_dispo(ok: int, tot: int) -> str:
    """v2.6 : « 100% » seulement sans aucun échec, « 0% » seulement sans aucune réussite ; sinon une décimale."""
    if ok == tot:
        return "100%"
    if ok == 0:
        return "0%"
    s = f"{100 * ok / tot:.1f}"
    s = "99.9" if s == "100.0" else "0.1" if s == "0.0" else s
    return s.replace(".", ",") + "%"


def nb_pannes(n: int) -> str:
    return accord(n, "عطل واحد", "عطلان", "أعطال", "عطلا", "عطل")


def titre_cle(t: str) -> str:
    """v1.9 : forme normalisée d'un titre (sans voyelles brèves, tatwil, ponctuation ni espaces multiples)."""
    t = re.sub(r"[\u064B-\u0652\u0640]", "", str(t or ""))
    t = re.sub(r"[«»\"'.,،:؛!?…\-–|()]", " ", t)
    return " ".join(t.split()).lower()
SEUIL_LISTE = 8          # liens découverts d'un coup sans date du site : historique de la page, pas des publications


def titre_navigation(t: str) -> bool:
    t = " ".join(str(t or "").split()).strip(" .:»«|-").lower()
    return t in NAV_TITRES or (0 < len(t) <= 3)


def etat_site_semaine(mesures: list[dict], n: int) -> str:
    """v1.8 : « ok » si le site du département a répondu au moins une fois par lui-même dans la semaine,
    « redirection » s'il n'a répondu qu'en renvoyant vers un autre domaine, « panne » sinon."""
    ms = [m for m in mesures if m.get("n") == n]
    if any(m.get("en_ligne") and not m.get("redirige_vers") for m in ms):
        return "ok"
    if any(m.get("en_ligne") and m.get("redirige_vers") for m in ms):
        return "redirection"
    return "panne"


def accord(n: int, un: str, deux: str, pluriel: str, accusatif: str, cent: str) -> str:
    r = n % 100
    if r == 1:
        return f"{milliers(n)} {un}"
    if r == 2:
        return f"{milliers(n)} {deux}"
    if 3 <= r <= 10:
        return f"{milliers(n)} {pluriel}"
    if 11 <= r <= 99:
        return f"{milliers(n)} {accusatif}"
    return f"{milliers(n)} {cent}"


def nb_posts(n: int) -> str:
    return accord(n, "منشور واحد", "منشوران", "منشورات", "منشورا", "منشور")


def nb_couv(n: int) -> str:
    return accord(n, "تغطية واحدة", "تغطيتان", "تغطيات", "تغطية", "تغطية")


def sites(depot: Path, debut: datetime, fin: datetime):
    """Publications et disponibilité des sites, lues dans le dépôt GitHub (sites_veille.py)."""
    if not (depot / "sites_veille.py").exists():
        return None
    sys.path.insert(0, str(depot))
    import sites_veille as sv                       # noqa: E402

    arts = sv.lire(sv.ARTICLES, debut - timedelta(days=1))
    # v1.8 : liens de navigation, puis listes découvertes d'un coup (historique de la page)
    nav = [a for a in arts if titre_navigation(a.get("titre"))]
    arts = [a for a in arts if not titre_navigation(a.get("titre"))]
    lots: dict[tuple, list[dict]] = defaultdict(list)
    for a in arts:
        if not a.get("date_site") and str(a.get("methode", "")).startswith("liens"):
            lots[(a["n"], a["vu_le"])].append(a)
    gros = {id(a) for ls in lots.values() if len(ls) >= SEUIL_LISTE for a in ls}
    for cle_e, ls_e in (("navigation", nav), ("listes", [a for a in arts if id(a) in gros])):
        for a in ls_e:                                   # cumul sur tous les appels, sans doublon
            k = (a.get("id"), a.get("vu_le"))
            if k not in SITES_ECARTES["vus"]:
                SITES_ECARTES["vus"].add(k)
                SITES_ECARTES[cle_e].append(a)
    arts = [a for a in arts if id(a) not in gros]
    groupes: dict[str, list[dict]] = defaultdict(list)
    for a in arts:
        groupes[a["cle"]].append(a)
    # v1.9 : un article déjà relevé avant le début de la semaine (même département, même titre) et revu
    # sous une nouvelle adresse n'est pas une publication nouvelle. Les titres d'un seul mot (« إعلان », « Avis »)
    # sont trop génériques pour ce contrôle.
    anciens = {(a["n"], titre_cle(a.get("titre"))) for a in sv.lire(sv.ARTICLES)
               if a.get("titre") and from_iso(a["vu_le"]) < debut and not titre_navigation(a.get("titre"))}
    pubs: dict[int, list[dict]] = defaultdict(list)
    frontiere = 0
    for cle, vs in groupes.items():
        if all(v["historique"] and not v.get("date_site") for v in vs):
            continue
        # v2.0 : la date retenue est la plus ANCIENNE observation datée (date du site ou apparition entre deux
        # visites), et non la plus précise : un article revu après la clôture ne doit pas changer de semaine.
        dats = [x for x in (sv.datation(v) for v in vs) if x[1]]
        dat = min(dats, key=lambda x: from_iso(x[0])) if dats else (vs[0]["vu_le"], 0, "")
        if dat[1] == 0:
            continue                                  # date inconnue : premier passage
        t = from_iso(dat[0])
        if not (debut <= t < fin):
            continue
        titre = next((v["titre"] for v in vs if v["titre"]), "")
        tc = titre_cle(titre)
        if len(tc.split()) >= 2 and (vs[0]["n"], tc) in anciens:
            k = ("deja_vu", vs[0]["n"], tc, t.strftime("%Y-%m-%dT%H:%M:%SZ"))
            if k not in SITES_ECARTES["vus"]:
                SITES_ECARTES["vus"].add(k)
                SITES_ECARTES["deja_vus"].append({"n": vs[0]["n"], "titre": titre, "vu_le": t.strftime("%Y-%m-%dT%H:%M:%SZ")})
            continue
        if dat[1] > 1 and sv.crosses_friday(t - timedelta(minutes=dat[1]), t):
            frontiere += 1
        pubs[vs[0]["n"]].append({"date": t, "langues": {v["langue"] for v in vs},
                                 "titre": next((v["titre"] for v in vs if v["titre"]), "")})

    SITES_RELEVES.update(a["n"] for a in sv.lire(sv.ARTICLES))                     # v2.7
    mesures = ecarter_incidents([m for m in sv.lire(sv.DISPO, debut) if debut <= from_iso(m["t"]) < fin])   # v2.6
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
        b.update(posts=NA, prov=NA, final=NA, sites=NA, couv=NA, final_manque=0, couv_communes=0)
        return b
    ab = abonnes_semaine(audience, W)
    ok_ab = [n for n in nb_fb if ab.get(n, {}).get("exact") and entier(ab[n].get("followers")) is not None]
    b["abonnes"] = sum(entier(ab[n]["followers"]) for n in nb_fb) if len(ok_ab) == len(nb_fb) else NAQSA
    fb, cv = publications_fb(collecte, W), couverture_fb(couv_all, W)
    completes = pages_completes(couv_all, W)                 # v1.7
    complet = all(n in completes for n in nb_fb)
    posts = [p for n in nb_fb for p in fb.get(n, {}).values()]
    b["posts"] = len(posts) if complet else NAQSA
    mes = [p.get("provisoire") or p.get("derniere") for p in posts]
    b["prov"] = sum(interactions(x) for x in mes if x) if complet else NAQSA
    # v2.9 : somme des publications mesurées après six jours, même si certaines ne l'ont pas été (nombre à part)
    cons_w = [p for p in posts if p.get("consolide")]
    b["final"] = sum(interactions(p["consolide"]) for p in cons_w) if (complet and (cons_w or not posts)) else NAQSA
    b["final_manque"] = len(posts) - len(cons_w) if complet else 0
    st = sites(depot, W, W + timedelta(days=7))
    avec_site = [d["n"] for d in ref if d.get("site")]
    if st is None:
        b["sites"] = NAQSA
    else:
        pubs, mes_w, debut_site, methode, _, _ = st
        couverts = [n for n in avec_site if n in SITES_RELEVES and debut_site.get(n) is not None and (debut_site[n] <= W or methode.get(n) == "rss")
                    and etat_site_semaine(mes_w, n) != "panne"]
        b["sites"] = sum(len(pubs.get(n, [])) for n in avec_site) if len(couverts) == len(avec_site) else NAQSA
    cv_w = couvertures(rim_lignes, W, W + timedelta(days=7))               # v2.9 : chaque article une fois
    b["couv"] = cv_w["total"]
    b["couv_communes"] = cv_w["communes_total"]
    return b


# ------------------------------------------------------------------ v2.4 : variations par département
_SITES_CACHE: dict = {}


def _sites_cache(depot: Path, W: datetime):
    if W not in _SITES_CACHE:
        _SITES_CACHE[W] = sites(depot, W, W + timedelta(days=7))
    return _SITES_CACHE[W]


def valeurs_semaine(W, ref, audience, zero, collecte, couv_all, rim_lignes, depot, completes=None, ids=None) -> dict[int, dict]:
    """Valeurs brutes par département pour la semaine W (entier ou flottant si mesuré, None sinon), avec les
    règles de bilan_semaine. completes : pages tenues pour complètes (par défaut pages_completes)."""
    res = {d["n"]: {} for d in ref}
    if W < DEBUT_VEILLE:
        return res
    ab = abonnes_semaine(audience, W)
    fb = publications_fb(collecte, W, ids)
    if completes is None:
        completes = pages_completes(couv_all, W)
    st = _sites_cache(depot, W)
    cvw = couvertures(rim_lignes, W, W + timedelta(days=7))               # v2.9
    for d in ref:
        n, v = d["n"], res[d["n"]]
        v["couvertures"] = cvw["solo"].get(n, 0)
        v["couvCommunes"] = cvw["communes"].get(n, 0)
        m_ab = ab.get(n)
        if m_ab and m_ab.get("exact") and entier(m_ab.get("followers")) is not None:
            v["abonnes"] = entier(m_ab.get("followers"))
        jours_fb_w, jours_site_w, fb_ok, site_ok = set(), set(), not d.get("fb"), not d.get("site")
        if d.get("fb") and n in completes:
            posts = list(fb.get(n, {}).values())
            mes = [x for x in (p.get("provisoire") or p.get("derniere") for p in posts) if x]
            v["nbPosts"] = len(posts)
            v["reactions"] = sum(entier(x.get("reactions")) or 0 for x in mes)
            v["comments"] = sum(entier(x.get("comments")) or 0 for x in mes)
            v["shares"] = sum(entier(x.get("partages")) or 0 for x in mes)
            v["interactions"] = sum(interactions(x) for x in mes)
            m = ab.get(n)
            base = entier(m.get("followers")) if m and m.get("exact") else (zero.get(n) if W < DEBUT_VEILLE + timedelta(days=1) else None)
            if base and mes:
                v["taux"] = 100 * statistics.median(interactions(x) / base for x in mes)
            cons = [p["consolide"] for p in posts if p.get("consolide")]
            if cons or not posts:                     # v2.9 : somme des publications mesurées après six jours
                v["final"] = sum(interactions(x) for x in cons)
                v["finalManque"] = len(posts) - len(cons)
                if base and cons:
                    v["tauxFinal"] = 100 * statistics.median(interactions(x) / base for x in cons)
            fb_ok = True
            jours_fb_w = {from_iso(p["date_post"]).date() for p in posts if p.get("date_post")}
        if d.get("site") and st is not None:
            pubs, mes_w, debut_site, methode, _, _ = st
            etat = etat_site_semaine(mes_w, n)
            if etat != "redirection" and n in SITES_RELEVES and debut_site.get(n) is not None and (debut_site[n] <= W or methode.get(n) == "rss") and etat == "ok":
                v["sitePosts"] = len(pubs.get(n, []))
                jours_site_w = {p["date"].date() for p in pubs.get(n, [])}
                site_ok = True
            ms = [x for x in mes_w if x["n"] == n]
            pt = [x for x in ms if from_iso(x["t"]).hour in (10, 20)]
            if ms:
                v["dispo"] = 100 * sum(x["en_ligne"] for x in ms) / len(ms)
            if pt:
                v["dispoPointe"] = 100 * sum(x["en_ligne"] for x in pt) / len(pt)
        if fb_ok and site_ok and (d.get("fb") or d.get("site")):
            v["joursSans"] = len({(W + timedelta(days=i)).date() for i in range(7)} - jours_fb_w - jours_site_w)
    return res


def bilingue(p: dict) -> bool:
    """v2.9 : article relevé dans ses deux versions, arabe et française."""
    ls = set()
    for x in p.get("langues", set()):
        ls |= set(str(x).split("+"))
    return {"ar", "fr"} <= ls


def cumul(valeurs: list) -> str:
    """v2.5 : somme des valeurs hebdomadaires mesurées (None = semaine non mesurée)."""
    mes = [x for x in valeurs if isinstance(x, int)]
    if not valeurs:
        return NA
    if not mes:
        return NAQSA
    txt = milliers(sum(mes))
    if len(mes) < len(valeurs):
        txt += f" (الأسابيع المقيسة: {len(mes)} من {len(valeurs)})"
    return txt


def variation(a, b, avant_veille: bool) -> dict:
    """Écart d'un entier a (semaine) à b (semaine précédente), au format des abonnés : abs et pct séparés."""
    if isinstance(a, int) and isinstance(b, int):
        return {"abs": signe_entier(a - b) if a != b else "0", "pct": pct(100 * (a - b) / b, 1) if b else NA}
    return {"abs": NA if avant_veille else NAQSA, "pct": NA}


def variation_points(a, b, avant_veille: bool) -> str:
    """Écart de deux وسيط, en points de pourcentage (deux décimales)."""
    if isinstance(a, float) and isinstance(b, float):
        x = round(float(f"{a:.2f}") - float(f"{b:.2f}"), 2)      # écart des valeurs affichées
        s = f"{abs(x):.2f}".replace(".", ",")
        return (("+" if x > 0 else "−") + s if x != 0 else s) + " نقطة"
    return NA if avant_veille else NAQSA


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
    collecte, n_annul = annuler(lire_jsonl(dossier / "collecte_fb.jsonl"), dossier)   # v1.7
    if n_annul:
        print(f"annulations : {n_annul} lignes de collecte_fb.jsonl écartées (annulations_fb.jsonl)", file=sys.stderr)
    ids = Identites(collecte)
    fb_S, fb_prec = publications_fb(collecte, S, ids), publications_fb(collecte, Sm1, ids)
    fus = sum(1 for d_ in fb_S.values() for p in d_.values() if p.get("urls", 1) > 1)
    print(f"identités : {ids.refs_ignores} liens ref_enregistrement contradictoires ignorés ; "
          f"{fus} publications de la semaine réunissent plusieurs liens ; "
          f"{sum(1 for d_ in fb_S.values() for p in d_.values() if p.get('non_apparie'))} non appariées", file=sys.stderr)
    couv = couverture_fb(lire_jsonl(dossier / "couverture_fb.jsonl"), S)
    conseil_reu: dict[str, int] = {}
    regionales: dict[int, int] = {}
    interims: dict[int, int] = {}
    noms_ref = {d["n"]: d["ar"] for d in ref}
    CV = couvertures(lire_jsonl(dossier / "collecte_rimnow.jsonl"), S, F, noms_ref)       # v2.9
    rimnow, rim_verif = CV["solo"], CV["a_verif"]
    conseil_reu.update(CV["par_reunion"])
    regionales.update(CV["regionales"])
    interims.update(CV["interims"])
    par_reunion = []
    for cd in sorted(k for k in conseil_reu if k) + ([""] if "" in conseil_reu else []):
        try:
            lib = date_ar(datetime.strptime(cd, "%Y-%m-%d"))
        except ValueError:
            lib = ""
        par_reunion.append({"date": cd, "date_ar": lib, "couvertures": conseil_reu[cd], "couvertures_txt": milliers(conseil_reu[cd])})
    st = sites(depot, S, F)

    depts, limites = [], []
    tot_ab, tot_posts, tot_site, exacts, avf_fb, disparus, non_apparies = 0, 0, 0, 0, 0, 0, 0
    tot_sans_mesure, tot_bil = 0, 0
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
            non_apparies += sum(1 for p in posts.values() if p.get("non_apparie"))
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
        elif not cons:
            r["interactionsPrecConsolide"] = r["tauxPrecConsolide"] = NAQSA      # aucune mesure après six jours
        else:                                     # v2.9 : somme des mesurées, nombre des autres à part
            r["interactionsPrecConsolide"] = milliers(sum(interactions(x) for x in cons))
            r["tauxPrecConsolide"] = pct(100 * statistics.median(interactions(x) / bp for x in cons), 2, False) if bp else NAQSA
            r["precSansMesure"] = len(pp) - len(cons)
            tot_sans_mesure += len(pp) - len(cons)

        # --- sites
        jours_site = set()
        if not d.get("site"):
            r.update(sitePosts=NA, siteBilingues=NA, siteTitres=[], dispoGlobale="لا موقع", dispoPointe="لا موقع")
        elif st is None:
            r.update(sitePosts=NAQSA, siteBilingues=NAQSA, siteTitres=[], dispoGlobale=NAQSA, dispoPointe=NAQSA)
        else:
            pubs, mesures, debut_site, methode, _, _ = st
            sp = pubs.get(n, [])
            etat = etat_site_semaine(mesures, n)                                  # v1.8
            couvert = n in SITES_RELEVES and debut_site.get(n) is not None and (debut_site[n] <= S or methode.get(n) == "rss") and etat == "ok"
            if etat == "redirection":
                r.update(sitePosts=NA, siteBilingues=NA, siteTitres=[])
            elif couvert:
                r["sitePosts"] = len(sp)
                r["siteBilingues"] = NA        # v1.8 (maintenu en 2.9) : versions AR/FR non appariables de façon fiable
                lg = defaultdict(int)
                for p in sp:
                    lg["ar+fr" if bilingue(p) else "+".join(sorted(x for x in p["langues"] if x in ("ar", "fr"))) or "inconnue"] += 1
                r["siteLangues"] = dict(lg)
                r["siteTitres"] = [p["titre"] for p in sorted(sp, key=lambda p: p["date"]) if p["titre"]][:12]
                tot_site += len(sp)
                jours_site = {p["date"].date() for p in sp}
            else:
                r.update(sitePosts=NAQSA, siteBilingues=NAQSA, siteTitres=[])
            ms = [x for x in mesures if x["n"] == n]
            pt = [x for x in ms if from_iso(x["t"]).hour in (10, 20)]
            r["dispoGlobale"] = taux_dispo(sum(x["en_ligne"] for x in ms), len(ms)) if ms else "غير مقيس"
            r["dispoPointe"] = taux_dispo(sum(x["en_ligne"] for x in pt), len(pt)) if pt else "غير مقيس"

        # --- jours sans publication, tous canaux confondus
        fb_connu = (not d.get("fb")) or capture_ok
        site_connu = (not d.get("site")) or isinstance(r.get("sitePosts"), int)
        if fb_connu and site_connu and (d.get("fb") or d.get("site")):
            jours = {(S + timedelta(days=i)).date() for i in range(7)}
            r["joursSans"] = len(jours - jours_fb - jours_site)
        else:
            r["joursSans"] = NAQSA

        r["couvertures"] = rimnow.get(n, 0)              # v2.9 : activités propres du secteur
        r["couvCommunes"] = CV["communes"].get(n, 0)      # v2.9 : activités communes (comptées à part)
        r["communesDetail"] = CV["detail"].get(n, [])
        # v2.9 : données pour la rédaction (formes, langues, jours), jamais affichées telles quelles
        fmt, lgs = defaultdict(int), defaultdict(int)
        sans_texte = 0
        for p in posts.values():
            e = p.get("enregistrement") or {}
            fmt[e.get("format") or "inconnu"] += 1
            lg = e.get("langue")
            if lg == "":                                 # v3.1 : publication sans texte de la page,
                sans_texte += 1                          # ni arabe, ni française, ni bilingue
            else:                                        # champ absent ou illisible : non relevée
                lgs[lg or "inconnue"] += 1
        r["pourRedaction"] = {"formatsFb": dict(fmt), "languesFb": dict(lgs), "sansTexteFb": sans_texte,
                              "joursFb": [JOURS[j.weekday()] for j in sorted(jours_fb)],
                              "joursSite": [JOURS[j.weekday()] for j in sorted(jours_site)]}
        if n == PRIMATURE:                               # v3.0 : sous-ligne des comités ministériels
            r["couvComites"] = CV["comites"]
        if n == 6:                                       # v2.1 : sous-ligne des autorités régionales
            r["couvRegionales"] = regionales.get(6, 0)
        if interims.get(n):                              # v2.2 : sous-ligne de l'intérim
            r["couvInterim"] = interims[n]
        r["constat"] = ""
        depts.append(r)

    # --- annexe disponibilité
    dispo = {"lignes": []}
    if st is not None:
        _, mesures, _, _, frontiere_sites, sv = st
        heures = len({m["t"][:13] for m in mesures})
        dispo["resume"] = f"شمل القياس في هذا العدد {accord(heures, 'ساعة واحدة', 'ساعتين', 'ساعات', 'ساعة', 'ساعة')} من أصل 168 ساعة في الأسبوع."
        dispo["heures"] = heures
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
                cert = "-".join(reversed(c["expire"][:10].split("-")))          # v2.9 : JJ-MM-AAAA
            elif c:
                cert = "غير صالحة"
            elif any(m["en_ligne"] for m in ms) and str(d["site"]).startswith("http://"):
                cert = "لا HTTPS"
            else:
                cert = "-"
            # v2.9 : « صيانة » ; « أعطال » sous 98 % ; « انقطاع عابر » de 98 % à moins de 100 %
            anom = []
            taux_g = 100 * len(up) / len(ms) if ms else None
            if any(m.get("erreur") == "page de maintenance" for m in ms):
                anom.append("صيانة")
            elif taux_g is not None and taux_g < SEUIL_ACCES:
                anom.append("أعطال")
            elif taux_g is not None and taux_g < 100:
                anom.append("انقطاع عابر")
            if cert == "غير صالحة":
                anom.append("شهادة غير صالحة")
            redir = sorted({m["redirige_vers"] for m in ms if m.get("redirige_vers")})
            if redir:
                anom.append("يحيل إلى " + "، ".join(redir))
            dispo["lignes"].append({
                "n": n, "nom": d["ar"], "site": str(d["site"]).split("://")[-1].removeprefix("www.").rstrip("/"),
                "releves": len({m["t"][:13] for m in ms}),                  # v2.9 : heures mesurées
                "probleme_acces": bool(ms) and 100 * len(up) / len(ms) < SEUIL_ACCES,
                "globale": taux_dispo(len(up), len(ms)) if ms else "غير مقيس",
                "pointe": taux_dispo(sum(m["en_ligne"] for m in pt), len(pt)) if pt else "غير مقيس",
                "temps": (f"{sum(m['secondes'] for m in up) / len(up):.1f}".replace(".", ",") + " ث") if up else "-",
                "certificat": cert, "anomalies": "؛ ".join(anom) or "-"})
        if frontiere_sites:
            limites.append(f"{nb_posts(frontiere_sites)} على المواقع ظهر في ساعة تتقاطع مع حد الأسبوع، وتُرك تصنيفها للمراجعة.")
        ec_nav = [a for a in SITES_ECARTES["navigation"] if S <= from_iso(a["vu_le"]) < F]
        ec_lst = [a for a in SITES_ECARTES["listes"] if S <= from_iso(a["vu_le"]) < F]
        nb_lien = lambda k: accord(k, "رابط واحد", "رابطان", "روابط", "رابطا", "رابط")
        ec_dv = [a for a in SITES_ECARTES["deja_vus"] if S <= from_iso(a["vu_le"]) < F]
        parts = []
        if ec_nav:
            parts.append(f"{nb_lien(len(ec_nav))} للتنقل أو لتغيير اللغة")
        if ec_lst:
            parts.append(f"{nb_lien(len(ec_lst))} ظهرت دفعة واحدة في صفحة رئيسية (قوائم قديمة)")
        if ec_dv:
            parts.append(f"{nb_lien(len(ec_dv))} لمقالات رُصدت في أسبوع سابق ثم ظهرت من جديد تحت رابط آخر")
        if parts:
            limites.append("المواقع: استُبعد من عدّ المنشورات الجديدة " + "، و".join(parts) + ".")
        jamais = [d_["n"] for d_ in sorted(ref, key=lambda x: x["n"]) if d_.get("site") and d_["n"] not in SITES_RELEVES
                  and etat_site_semaine(mesures, d_["n"]) == "ok"]                                    # v2.7
        if jamais:
            limites.append("المواقع: لم يُرصد أي مقال منذ بدء المتابعة على مواقع القطاعات ذات الأرقام "
                           + " و".join(str(x) for x in jamais) + "، مع أنها متاحة؛ فعُدّ عدد منشوراتها «ناقصة» لا صفرا.")
        inc = sorted(t for t in SITES_ECARTES["incidents"] if S <= from_iso(t + ":00Z") < F)   # v2.6
        if inc:
            limites.append("الإتاحة: استُبعدت من القياس جولات " + "، ".join(f"{t[8:10]}/{t[5:7]} الساعة {t[11:16]}" for t in inc)
                           + f"، لتعذّر الوصول فيها في الوقت نفسه إلى {INCIDENT_MIN_SITES} مواقع أو أكثر متاحة عادة.")
    else:
        limites.append("بيانات المواقع (المنشورات والإتاحة) غير متاحة هذا الأسبوع.")

    # --- couverture et limites (faits, sans appréciation)
    nb_fb = sum(1 for d in ref if d.get("fb"))
    ok = sum(1 for v in couv.values() if v.get("statut") == "ok")
    inc = sum(1 for v in couv.values() if v.get("statut") == "incomplete")
    ech = nb_fb - ok - inc
    couverture = [f"فيسبوك: رُصدت {ok} صفحة رصدا كاملا من أصل {nb_fb}، و{inc} رصدا غير مكتمل، و{ech} لم تُرصد؛ "
                  f"ومنها {exacts} صفحة بعدد متابعين دقيق."]
    if avf_fb:
        limites.append(f"{nb_posts(avf_fb)} على فيسبوك يحتاج تاريخه إلى تحقق لقربه من حد الأسبوع.")
    if non_apparies:
        limites.append(f"{nb_posts(non_apparies)} على فيسبوك سُجّل في رصد سابق خلال الأسبوع ولم يُعثر على ما يطابقه عند الإغلاق، "
                       f"وقد احتُسب بقياسه الأول.")
    if disparus:
        limites.append(f"{nb_posts(disparus)} رُصد خلال الأسبوع ثم لم يعد ظاهرا، وقد احتُسب لأنه نُشر فعلا.")
    if rim_verif:
        limites.append(f"{nb_couv(rim_verif)} على المواقع الإخبارية الموريتانية الخاصة تحتاج تاريخها إلى تحقق.")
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
        {"cle": "abonnes", "libelle": "مجموع متابعي الصفحات القطاعية على فيسبوك، مقيسا يوم الجمعة نحو الساعة 04:00", "S": affiche(bS["abonnes"]), "S1": affiche(b1["abonnes"]),
         **evolution(bS["abonnes"], b1["abonnes"]),
         "dpct": (pct(100 * (bS["abonnes"] - b1["abonnes"]) / b1["abonnes"], 2)
                  if isinstance(bS["abonnes"], int) and isinstance(b1["abonnes"], int) and b1["abonnes"] else NA)},
        {"cle": "posts", "libelle": "عدد منشورات الصفحات القطاعية على فيسبوك", "S": affiche(bS["posts"]), "S1": affiche(b1["posts"]), **evolution(bS["posts"], b1["posts"])},
        {"cle": "prov", "libelle": "إجمالي التفاعلات المؤقتة مع هذه المنشورات، مقيسة يوم الجمعة نحو الساعة 04:00", "S": affiche(bS["prov"]), "S1": affiche(b1["prov"]),
         **evolution(bS["prov"], b1["prov"])},
        {"cle": "final", "libelle": "إجمالي التفاعلات النهائية مع منشورات الأسبوع السابق على فيسبوك", "S": affiche(b1["final"]),
         "S1": affiche(b2["final"]), **evolution(b1["final"], b2["final"]),
         "sans_mesure": b1.get("final_manque", 0), "sans_mesure_S1": b2.get("final_manque", 0)},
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
            if champ == "nom_conforme" and n_ == TAAZOUR and n_ in vals:
                vals[n_] = False                   # v3.0 : nom de page différent du nom officiel complet
        if len(vals) < len(nb_fb_l):
            return NAQSA
        return f"{sum(1 for n_, x in vals.items() if x is False and n_ not in exception)} من أصل {len(nb_fb_l)}"
    avec_site = [d for d in ref if d.get("site")]
    hote = lambda u: str(u).split("://")[-1].split("/")[0].lower()
    if st is not None:                             # v2.9 : disponibilité globale inférieure à 98 %
        pb = sum(1 for l in dispo["lignes"] if l.get("probleme_acces"))
        acces = f"{pb} من أصل {len(avec_site)}"
    else:
        pb, acces = None, NAQSA
    structure = [
        {"libelle": "عدد صفحات فيسبوك القطاعية غير الموثقة بالشارة الزرقاء", "valeur": compte_fb("verifie")},
        {"libelle": "عدد صفحات فيسبوك القطاعية التي تحمل اسما مغايرا للتسمية الرسمية للقطاع", "valeur": compte_fb("nom_conforme")},
        {"libelle": "عدد القطاعات التي لا تملك موقعا إلكترونيا مؤسسيا", "valeur": f"{len(ref) - len(avec_site)} من أصل {len(ref)}"},
        {"libelle": "عدد المواقع الإلكترونية للقطاعات التي تقل نسبة إتاحتها الإجمالية عن 98%", "valeur": acces},
        {"libelle": "عدد المواقع الإلكترونية للقطاعات الواقعة خارج النطاق الحكومي «gov.mr»\u200f",
         "valeur": f"{sum(1 for d in avec_site if not hote(d['site']).endswith('.gov.mr'))} من أصل {len(avec_site)}"},
    ]

    # --- v2.9 : chiffres du résumé en points clés
    nbp = [r["nbPosts"] for r in depts if isinstance(r.get("nbPosts"), int)]
    vals_v = compte_fb("verifie")
    vals_n = compte_fb("nom_conforme")
    structure_chiffres = {
        "pages": len(nb_fb_l),
        "non_verifiees": int(vals_v.split()[0]) if vals_v != NAQSA else None,
        "nom_different": int(vals_n.split()[0]) if vals_n != NAQSA else None,
        "secteurs": len(ref), "sans_site": len(ref) - len(avec_site), "sites": len(avec_site),
        "hors_gov": sum(1 for d in avec_site if not hote(d["site"]).endswith(".gov.mr")),
        "acces": pb}
    totaux_plus = {
        "moyenne_posts": (f"{tot_posts / len(nb_fb_l):.1f}".replace(".", ",") if len(nbp) == len(nb_fb_l) and nb_fb_l else NAQSA),
        "pages_sans_post": sum(1 for x in nbp if x == 0), "pages_un_post": sum(1 for x in nbp if x == 1),
        "posts_sites_bilingues": NA, "couv_total": CV["total"], "couv_communes": CV["communes_total"],
        "nb_activites": len(CV["activites"]), "final_sans_mesure": tot_sans_mesure,
        "sites_mesures": sum(1 for r in depts if isinstance(r.get("sitePosts"), int))}

    # --- v2.8 : heure réelle des relevés d'abonnés (semaine S et S-7)
    def heure_mediane(ab):
        hs = sorted((from_iso(l["date_iso"]) - (from_iso(l["date_iso"]).replace(hour=0, minute=0, second=0, microsecond=0))).total_seconds()
                    / 60 for l in ab.values() if l.get("exact") and l.get("date_iso"))
        return hs[len(hs) // 2] if hs else None
    h0, h1 = heure_mediane(ab_S), heure_mediane(ab_prec)
    avert = ""
    if h0 is not None and h1 is not None and abs(h0 - h1) > 60:
        q = lambda m: int(round(m / 15) * 15) % 1440
        hh = lambda m: f"{q(m) // 60:02d}:{q(m) % 60:02d}"
        ecart_h = int(round(abs(h0 - h1) / 60))
        avert = (f"قيس المتابعون والتفاعلات المؤقتة هذا الأسبوع يوم الجمعة نحو الساعة {hh(h0)}، "
                 f"وفي الأسبوع السابق نحو الساعة {hh(h1)}؛ فتشمل الفوارق المذكورة أعلاه سبعة أيام و"
                 + accord(ecart_h, "ساعة واحدة", "ساعتين", "ساعات", "ساعة", "ساعة") + " تقريبا.")
    out = {"numero": str(numero), "avertissement_horaire": avert, "reference": f"{numero:04d}", "emission": F.strftime("%d/%m/%Y"),
           "suivant": {"numero": str(numero + 1), "du": date_ar(F), "au": date_ar(F + timedelta(days=6)),
                       "du_court": date_ar(F, F.year != (F + timedelta(days=6)).year)}, "du": date_ar(S), "au": date_ar(F - timedelta(days=1)),
           "حصر": date_ar(F) + "، الساعة 00:05", "semaine_debut": S.strftime("%Y-%m-%d"),
           "totaux": {"abonnes_exacts": milliers(tot_ab), "pages_exactes": exacts, "posts_fb": tot_posts,
                      "posts_sites": tot_site, "reprises_rimnow": CV["total"], **totaux_plus},
           "structure_chiffres": structure_chiffres, "activites": CV["activites"], "contenu": "",
           "emission_ar": date_ar(F), "base_ecarts": BASE_ECARTS.strftime("%d/%m"),
           "base_du": date_ar(BASE_ECARTS, False), "base_au": date_ar(BASE_ECARTS + timedelta(days=6)),
           "prec_du": date_ar(Sm1, Sm1.year != (S - timedelta(days=1)).year), "prec_au": date_ar(S - timedelta(days=1)),
           "conseil": {"n": 0, "nom": "الاجتماع الأسبوعي لمجلس الوزراء", "couvertures": rimnow.get(0, 0), "par_reunion": par_reunion},
           "synthese": [], "evolution": evo, "structure": structure, "version_calculs": VERSION, "depts": depts, "disponibilite": dispo, "couverture": couverture, "limites": limites}
    # --- v2.4 : variations hebdomadaires par département (fiches)
    Sm2 = Sm1 - timedelta(days=7)
    ok_S = {n_ for n_, l in couv.items() if l.get("statut") == "ok"}             # mêmes pages que les fiches
    V0 = valeurs_semaine(S, ref, audience, zero, collecte, couv_all, rim_lignes, depot, ok_S, ids)
    V1 = valeurs_semaine(Sm1, ref, audience, zero, collecte, couv_all, rim_lignes, depot, None, ids)
    V2 = valeurs_semaine(Sm2, ref, audience, zero, collecte, couv_all, rim_lignes, depot, None, ids)
    for r in depts:
        n_ = r["n"]
        a0, a1, a2 = V0[n_], V1[n_], V2[n_]
        av1, av2 = Sm1 < DEBUT_VEILLE, Sm2 < DEBUT_VEILLE
        var = {}
        for k in ("nbPosts", "reactions", "comments", "shares", "interactions", "sitePosts", "couvertures"):
            if r.get(k) == NA:                                 # pas de page ou pas de site
                continue
            var[k] = variation(a0.get(k), a1.get(k), av1)
        if r.get("taux") not in (NA, AUCUN):
            var["taux"] = {"abs": variation_points(a0.get("taux"), a1.get("taux"), av1), "pct": NA}
        if r.get("interactionsPrecConsolide") != NA:
            var["interactionsPrecConsolide"] = variation(a1.get("final"), a2.get("final"), av2)
        if r.get("tauxPrecConsolide") not in (NA, AUCUN):
            r["tauxConsolideDelta"] = variation_points(a1.get("tauxFinal"), a2.get("tauxFinal"), av2)
        r["variations"] = var
    # --- v2.9 : écarts avec la semaine précédente et avec la semaine de base (fiches)
    Vb = valeurs_semaine(BASE_ECARTS, ref, audience, zero, collecte, couv_all, rim_lignes, depot, None, ids) \
        if BASE_ECARTS < S else None
    def e_ent(a, b):
        return (signe_entier(a - b) if a != b else "0") if isinstance(a, int) and isinstance(b, int) else NAQSA
    def e_pts(a, b, dec=2):
        if not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
            return NAQSA
        x = round(float(f"{a:.{dec}f}") - float(f"{b:.{dec}f}"), dec)
        t = f"{abs(x):.{dec}f}".replace(".", ",")
        return ("+" if x > 0 else "−") + t if x != 0 else t
    def ecarts(r, a, b, a_fin, b_fin):
        if b is None:
            return {k: NA for k in ("abonnes", "nbPosts", "sitePosts", "siteBilingues", "joursSans", "final",
                                    "tauxFinal", "couvertures", "couvCommunes", "dispo")}
        e = {}
        ab_a, ab_b = a.get("abonnes"), b.get("abonnes")
        e["abonnes"] = pct(100 * (ab_a - ab_b) / ab_b, 2) if isinstance(ab_a, int) and isinstance(ab_b, int) and ab_b else NAQSA
        for k in ("nbPosts", "sitePosts", "joursSans", "couvertures", "couvCommunes"):
            e[k] = e_ent(a.get(k), b.get(k))
        e["siteBilingues"] = NA
        e["final"] = e_ent(a_fin.get("final"), b_fin.get("final"))
        e["tauxFinal"] = e_pts(a_fin.get("tauxFinal"), b_fin.get("tauxFinal"))
        g, pt_ = e_pts(a.get("dispo"), b.get("dispo"), 1), e_pts(a.get("dispoPointe"), b.get("dispoPointe"), 1)
        e["dispo"] = NAQSA if NAQSA in (g, pt_) else f"{g} / {pt_}"
        if r.get("nbPosts") == NA:
            for k in ("nbPosts", "final", "tauxFinal"):
                e[k] = NA
        if r.get("sitePosts") == NA:
            for k in ("sitePosts", "siteBilingues"):
                e[k] = NA
        if r.get("dispoGlobale") == "لا موقع":
            e["dispo"] = NA
        if r.get("tauxPrecConsolide") == AUCUN:
            e["tauxFinal"] = NA
        return e
    for r in depts:
        n_ = r["n"]
        r["ecartsSemaine"] = ecarts(r, V0[n_], V1[n_], V1[n_], V2[n_])
        r["ecartsSemaine"]["abonnes"] = (f"{r['abDeltaAbs']} ({r['abDeltaPct']})"
                                         if r.get("abDeltaAbs") not in (None, NAQSA) else NAQSA)
        r["ecartsBase"] = ecarts(r, V0[n_], Vb[n_] if Vb else None, V1[n_], Vb[n_] if Vb else {})

    # --- v2.5 : cumuls depuis le début de la veille (fiches)
    VW = {S: V0, Sm1: V1, Sm2: V2}
    semaines, w = [], DEBUT_VEILLE
    while w <= S:
        semaines.append(w)
        if w not in VW:
            VW[w] = valeurs_semaine(w, ref, audience, zero, collecte, couv_all, rim_lignes, depot, None, ids)
        w += timedelta(days=7)
    for r in depts:
        n_ = r["n"]
        cu = {}
        for k in ("nbPosts", "reactions", "comments", "shares", "interactions", "sitePosts", "couvertures"):
            if r.get(k) == NA:
                continue
            cu[k] = cumul([VW[w_][n_].get(k) for w_ in semaines])
        if r.get("interactionsPrecConsolide") != NA:
            cu["interactionsPrecConsolide"] = cumul([VW[w_][n_].get("final") for w_ in semaines if w_ < S])
        r["cumuls"] = cu
    for r in depts:
        r.pop("synthese_pour_redaction", None)
    Path(a.sortie).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"OK : semaine {S:%Y-%m-%d} (n°{numero}), {exacts}/{nb_fb} pages exactes, "
          f"{tot_posts} publications Facebook, {tot_site} publications de sites.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
