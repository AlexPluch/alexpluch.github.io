# accueil

Page d'accueil de mes sites : une page locale complète (Digitiz compris) et une page publique sur https://alexpluch.github.io/ (Python stdlib).

## Commandes
- Générer : `python3 -I site.py --dry-run`, puis `python3 -I site.py` → `docs/index.html` (publique) et `prive/index.html` (locale).
- Sites oubliés : `python3 -I site.py --verifier` (cherche les URL `*.github.io` et `*.pages.dev` des `~/projets/*/About.md` absentes des listes).
- Page locale : ouvrir `file:///home/alexandre/projets/accueil/prive/index.html` (page d'accueil du navigateur).

## Règles
- Lien public → `liens-publics.json` (versionné). Lien privé, Digitiz ou local → `prive/liens.json` (jamais dans Git). La séparation se fait par fichier, pas par drapeau.
- `site.py` refuse la page publique si un lien public pointe vers localhost, une IP privée, un hôte Digitiz/Freshdesk/pages.dev/Google Docs/claude.ai, ou n'est pas en https (`HOTES_INTERDITS`).
- `"local": true` sur un lien = point vert/rouge selon que le service répond.
- Mise en page : `assets/gabarit.html` (CSS et JS inclus, aucune ressource externe, pas de favicon tiers : la liste des liens ne sort pas du PC).
- `docs/` est généré : modifier les JSON ou le gabarit, puis relancer `site.py`.

## Interdits
- Jamais de secret dans un fichier. Ne pas lire les fichiers `.env*`.
- Jamais de lien privé dans `liens-publics.json`, jamais `prive/` dans Git.

## Suivi
- Suivi : `About.md` dans ce dossier (état, décisions et leur raison).
