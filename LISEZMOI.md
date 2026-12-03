# Veille rimnow sans dépêche perdue

## Le problème
La page d'accueil de rimnow.com n'affiche qu'environ 6 titres par site. Avec
environ 100 dépêches par heure, un titre peut quitter l'accueil bien avant
le rapport suivant, 4 heures plus tard.

## La solution
1. **Changer de page source.** `https://www.rimnow.com/now.html` (« آخر الأخبار »)
   liste toutes les dépêches de tous les sites dans l'ordre chronologique,
   100 par page, sur plus de 400 pages. Une dépêche n'y disparaît donc pas :
   elle descend simplement dans les pages.
2. **Séparer collecte et rapport.** Un petit collecteur gratuit (GitHub Actions)
   passe toutes les 30 minutes. Il lit les pages jusqu'à retrouver des dépêches
   qu'il connaît déjà et les ajoute sans doublon à `data/rimnow.jsonl`. Si une
   exécution saute, la suivante lit simplement plus de pages.
3. **Rapport inchangé, toutes les 4 heures.** La tâche planifiée de Claude ne
   lit plus le site : elle lit le fichier accumulé et prend la fenêtre exacte
   écoulée depuis le rapport précédent. Les fenêtres se suivent sans trou et
   sans chevauchement.

## Installation (une fois, environ 10 minutes)
1. Créez un dépôt GitHub, par exemple `rimnow-veille` (privé ou public), et
   déposez-y tout le contenu de ce dossier, y compris `.github/workflows/`.
2. Dans l'onglet **Actions** du dépôt, activez les workflows, ouvrez
   « Collecte rimnow » et cliquez sur **Run workflow**. Vérifiez ensuite que
   `data/rimnow.jsonl` apparaît dans le dépôt et que le journal contient des
   lignes comme `page 1: 100 dépêches, …`.
   - Si l'exécution échoue avec « seulement N dépêches reconnues », la page a
     une structure inattendue. Le fichier `data/debug_page1.html` est alors
     enregistré : transmettez-le à Claude pour ajuster l'analyse.
3. Si le dépôt est privé, ajoutez-le aux sources de la tâche planifiée pour
   que Claude puisse le cloner.
4. Remplacez la consigne de la tâche planifiée par celle ci-dessous.

## Nouvelle consigne pour la tâche planifiée
Remplacez `HH:MM` par l'heure réelle d'une des exécutions de la tâche, en UTC
(heure de Nouakchott). Par exemple, si la tâche tourne à 03:47, 07:47,
11:47…, indiquez `03:47`.

> Clone le dépôt GitHub `<ton-compte>/rimnow-veille` (`git clone --depth 1`),
> puis exécute dans le dossier cloné :
> `python3 rimnow_veille.py fenetre --heures 4 --ancre HH:MM > lot.md`
> Cette commande n'a pas besoin d'accès au site. Lis `lot.md` en entier :
> il contient toutes les dépêches parues depuis le rapport précédent. Fais-moi
> le rapport habituel sur les sujets suivants : [tes sujets]. Indique en tête
> la période couverte et le nombre de dépêches examinées. Si `lot.md` contient
> « ALERTE », signale-le en premier : le collecteur est peut-être arrêté.
> Pour le détail d'une dépêche, ouvre son lien.

Option : ajoutez `--mots-cles mots_cles.txt` pour présélectionner les titres
par mots-clés. Sans cette option, Claude reçoit toutes les dépêches de la
fenêtre (environ 400) et fait lui-même le tri par sujet, ce qui est plus sûr.

## Rattrapage manuel
```
python3 rimnow_veille.py fenetre --depuis 2026-12-03T00:00:00Z --jusqua 2026-12-03T12:00:00Z
```

## Bon à savoir
- Les dépêches sont rangées selon l'heure où le collecteur les a vues.
  Les heures de publication affichées sont approximatives, car le site
  n'indique que « منذ 3 ساعات ».
- Une dépêche vue moins de 20 minutes avant un rapport est rapportée dans le
  rapport suivant (`--decalage-minutes`). Cette marge évite de manquer une
  collecte en cours d'enregistrement.
- La même dépêche republiée sous une autre adresse par la même source n'est
  comptée qu'une fois (contrôle sur 48 heures).
- Le fichier garde 30 jours d'historique (`--retention-jours`).
- GitHub peut retarder une exécution planifiée de quelques minutes. Ce n'est
  pas grave : l'exécution suivante lit plus de pages.
