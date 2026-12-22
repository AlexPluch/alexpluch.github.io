#!/usr/bin/env python3
"""Génère la page d'accueil de mes sites (Python stdlib, aucune dépendance).

Deux pages à partir de deux sources séparées :
  liens-publics.json            -> docs/index.html   (publique, GitHub Pages)
  liens-publics.json + prive/liens.json -> prive/index.html (locale, tout)

La séparation est faite par FICHIER, pas par un drapeau : un lien privé ne peut
pas finir sur la page publique par erreur. En plus, la page publique est refusée
si un de ses liens pointe vers localhost, une IP privée ou un domaine Digitiz.

Usage :
  python3 -I site.py --dry-run      affiche ce qui serait écrit
  python3 -I site.py                écrit les deux pages
  python3 -I site.py --verifier     liste les sites trouvés dans ~/projets/*/About.md
                                    qui ne sont dans aucune des deux listes
"""
import argparse
import html
import ipaddress
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ICI = Path(__file__).resolve().parent
SOURCE_PUBLIQUE = ICI / "liens-publics.json"
SOURCE_PRIVEE = ICI / "prive" / "liens.json"
SORTIE_PUBLIQUE = ICI / "docs" / "index.html"
SORTIE_PRIVEE = ICI / "prive" / "index.html"
GABARIT = ICI / "assets" / "gabarit.html"
PROJETS = ICI.parent

# Ce qui ne doit jamais apparaître sur la page publique.
HOTES_INTERDITS = ("localhost", "digitiz", "freshdesk", "pages.dev", "docs.google.com", "claude.ai")


def charger(chemin):
    with open(chemin, encoding="utf-8") as f:
        donnees = json.load(f)
    for cat in donnees["categories"]:
        if not cat.get("nom") or not isinstance(cat.get("liens"), list):
            sys.exit(f"{chemin.name} : catégorie sans nom ou sans liste de liens")
        for lien in cat["liens"]:
            for champ in ("titre", "url"):
                if not lien.get(champ):
                    sys.exit(f"{chemin.name} : lien sans « {champ} » dans « {cat['nom']} »")
            if urlparse(lien["url"]).scheme not in ("http", "https"):
                sys.exit(f"{chemin.name} : URL non http(s) : {lien['url']}")
    return donnees["categories"]


def raison_non_publique(url):
    """Renvoie pourquoi une URL ne peut pas être publique, ou None si elle peut."""
    hote = (urlparse(url).hostname or "").lower()
    for mot in HOTES_INTERDITS:
        if mot in hote:
            return f"hôte contenant « {mot} »"
    try:
        ip = ipaddress.ip_address(hote)
        if ip.is_private or ip.is_loopback:
            return "adresse IP privée"
    except ValueError:
        pass
    if urlparse(url).scheme != "https":
        return "pas en https"
    return None


def controler_publique(categories):
    erreurs = [
        f"  {lien['titre']} ({lien['url']}) : {raison}"
        for cat in categories
        for lien in cat["liens"]
        if (raison := raison_non_publique(lien["url"]))
    ]
    if erreurs:
        sys.exit("Page publique refusée, liens non publiables dans liens-publics.json :\n" + "\n".join(erreurs))


def date_sources(*chemins):
    """Date de la dernière modification des fichiers de liens (et non la date du jour) :
    relancer site.py sans avoir touché aux liens redonne exactement la même page."""
    return date.fromtimestamp(max(c.stat().st_mtime for c in chemins if c.exists())).isoformat()


def rendre(categories, titre, sous_titre, maj):
    e = html.escape
    blocs = []
    for cat in categories:
        cartes = []
        for lien in cat["liens"]:
            hote = urlparse(lien["url"]).netloc
            local = ' data-local="1"' if lien.get("local") else ""
            texte = " ".join([lien["titre"], lien.get("desc", ""), hote, cat["nom"]]).lower()
            cartes.append(
                f'<a class="carte" href="{e(lien["url"])}"{local} data-texte="{e(texte)}">'
                f'<span class="pastille" aria-hidden="true">{e(lien["titre"][0].upper())}</span>'
                f'<span class="corps"><span class="titre">{e(lien["titre"])}'
                f'{"<span class=etat title=Vérification…></span>" if lien.get("local") else ""}</span>'
                f'<span class="desc">{e(lien.get("desc", ""))}</span>'
                f'<span class="hote">{e(hote)}</span></span></a>'
            )
        blocs.append(
            f'<section class="cat"><h2>{e(cat["nom"])}</h2>'
            f'<div class="grille">{"".join(cartes)}</div></section>'
        )
    gabarit = GABARIT.read_text(encoding="utf-8")
    return (
        gabarit.replace("{{TITRE}}", e(titre))
        .replace("{{SOUS_TITRE}}", e(sous_titre))
        .replace("{{CATEGORIES}}", "\n".join(blocs))
        .replace("{{DATE}}", maj)
    )


def nombre(categories):
    return sum(len(c["liens"]) for c in categories)


def verifier(publiques, privees):
    connues = {l["url"].rstrip("/") for c in publiques + privees for l in c["liens"]}
    motif = re.compile(r"https://[a-z0-9-]+\.(?:github\.io|pages\.dev)(?:/[A-Za-z0-9._~-]+)?/?")
    trouvees = {}
    for about in sorted(PROJETS.glob("*/About.md")):
        for url in motif.findall(about.read_text(encoding="utf-8", errors="replace")):
            if url.rstrip("/") not in connues:
                trouvees.setdefault(url.rstrip("/"), about.parent.name)
    if not trouvees:
        print("Tous les sites trouvés dans les About.md sont déjà dans les listes.")
    for url, projet in trouvees.items():
        print(f"Absent des listes : {url}  (vu dans {projet}/About.md)")


def main():
    p = argparse.ArgumentParser(description="Génère la page d'accueil de mes sites.")
    p.add_argument("--dry-run", action="store_true", help="n'écrit rien, affiche ce qui serait fait")
    p.add_argument("--verifier", action="store_true", help="cherche les sites des About.md absents des listes")
    args = p.parse_args()

    publiques = charger(SOURCE_PUBLIQUE)
    privees = charger(SOURCE_PRIVEE) if SOURCE_PRIVEE.exists() else []
    if args.verifier:
        verifier(publiques, privees)
        return
    controler_publique(publiques)

    pages = [
        (SORTIE_PUBLIQUE, rendre(publiques, "AlexPluch", "Mes sites et projets", date_sources(SOURCE_PUBLIQUE)), nombre(publiques)),
        (SORTIE_PRIVEE, rendre(publiques + privees, "Accueil", "Tous mes sites, perso et Digitiz",
                              date_sources(SOURCE_PUBLIQUE, SOURCE_PRIVEE)),
         nombre(publiques) + nombre(privees)),
    ]
    for chemin, contenu, n in pages:
        rel = chemin.relative_to(ICI)
        if args.dry_run:
            print(f"[simulation] {rel} : {n} liens, {len(contenu)} octets")
            continue
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(contenu, encoding="utf-8")
        print(f"Écrit {rel} : {n} liens")
    if not privees:
        print("Note : prive/liens.json absent, la page locale ne contient que les liens publics.")


if __name__ == "__main__":
    main()
