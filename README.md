# WorldCocoon — Cocoon

![Logo Cocoon](cocoon/resources/logo.png)

Logiciel d'écriture longue façon Scrivener, **100 % local**, pour **Linux et Windows**.

> Créer son monde dans un cocon : chaque projet est un dossier autonome, lisible et versionnable, qui vous appartient entièrement.

## Cible

Romanciers — notamment d'imaginaire — écrivant en français et/ou en anglais, qui veulent organiser chapitres et scènes comme une arborescence de fichiers et dossiers, avec un vrai traitement de texte (gras, souligné, alignements, polices), sans cloud ni abonnement.

## Stack technique et mode d'exécution

| Choix | Valeur |
|---|---|
| Langage | Python 3 |
| Interface | PySide6 (Qt) — édition WYSIWYG native (`QTextEdit` / `QTextDocument`) |
| Exécution | Application desktop autonome ; aucune donnée n'est transmise |
| Stockage | Un dossier « cocon » par projet : un fichier `.html` par document + `project.json` |
| Export | PDF (natif Qt via `QPrinter`), DOCX (python-docx), ODT (XML généré) |
| Packaging | PyInstaller ; builds Windows (`.exe`) et Linux (AppImage) automatisés par GitHub Actions |
| Langues d'interface | Français + anglais |

## Fonctionnalités

### v0 — cœur (MVP)

- Page d'accueil au lancement : créer un nouveau projet, ouvrir un projet, liste des projets récents (stockée en local) avec label « Backups » + bouton ▸ par ligne (grisé sans backup) et **clic droit → supprimer le projet** (popup de confirmation, dossier supprimé du disque) ; **bouton logo château** en barre de menu pour revenir à l'accueil (popup de sauvegarde si besoin)
- Arborescence en **nodes** : chaque node est un fichier éditable pouvant contenir des nodes enfants ; ajout de node racine / enfant / même niveau, création d'un node parent pour une sélection, réorganisation par glisser-déposer ; **corbeille en bas de l'arbre** (suppression par clic droit) ; tout nouveau projet démarre avec un node **« Première note »**
- Éditeur WYSIWYG : gras, italique, souligné, alignements, police et taille, vrais paragraphes
- Panneau latéral droit : notes du document courant + **mini-wiki global en wikinodes** (création par clics droits, corbeille dédiée), façon mini-arborescence
- Compteur de mots et de caractères en barre de statut (document courant et projet)
- Raccourcis typographiques d'écrivain : `---` → tiret cadratin (—) ; un saut de ligne simple crée un nouveau paragraphe
- Export du manuscrit en PDF, ODT et DOCX
- Sauvegarde **dynamique** (par défaut pour tout nouveau projet, à chaque changement) ou **contrôlée** (Ctrl+S manuel) — radios en barre de statut, mode **mémorisé par projet** dans `project.json`, indicateur « non sauvegardé »
- **Backups** = freezes dans `backups/` : bouton « Backup » fige le projet ; l'ouvrir (menu Fichier ou bouton ▸ sur la ligne du projet à l'accueil) le **charge en mémoire** par-dessus le projet — le disque n'est modifié que si tu sauvegardes (double popup à la 1re) — le backup n'est jamais modifié ; écraser/supprimer uniquement via « Gérer les backups… » (clic droit)

### v1 — confort d'écriture

- Mode sans distraction plein écran
- Sons de machine à écrire ou de clavier en fond (optionnels ; silence par défaut)
- Statistiques de complexité de l'écriture par chapitre et sur tout le livre, avec évolution dans le temps (métriques à définir : longueur moyenne des phrases, richesse lexicale, indice de lisibilité adapté au français)

## Différentiel face à novelWriter

novelWriter (gratuit, local, multi-OS) couvre déjà l'arborescence, le mode focus, les compteurs et les exports. Cocoon apporte ce qu'il n'a pas :

1. l'édition WYSIWYG (novelWriter impose le Markdown) ;
2. les sons de machine à écrire ;
3. le mini-wiki latéral toujours visible (catégories → notes) ;
4. la conversion live `---` → — ;
5. le saut de ligne simple comme nouveau paragraphe ;
6. les statistiques de complexité/lisibilité avec évolution.

## Tester la v0 en local (depuis les sources)

Prérequis : **Python 3.10 ou plus récent** installé (Windows : cochez « Add python.exe to PATH » à l'installation, le lanceur `py` gère plusieurs versions ; Linux : paquets `python3` et `python3-venv`). `run.sh` / `run.bat` choisissent automatiquement un interpréteur compatible, recréent le venv s'il est cassé et mettent pip à jour.

Dépannage : si l'installation échoue (ex. « No matching distribution found » avec un vieux Python 3.8), installez Python 3.11+, supprimez le dossier `.venv`, puis relancez.

- **Linux** : `./run.sh` (ou manuellement : `python3 -m venv .venv`, `. .venv/bin/activate`, `pip install -r requirements.txt`, `python -m cocoon`). Sur une installation minimale, des libs Qt peuvent manquer : `sudo apt install libgl1 libegl1 libxkbcommon0 libdbus-1-3 libfontconfig1` (Debian/Ubuntu).
- **Windows** : double-clic sur `run.bat` (ou manuellement : `python -m venv .venv`, `.\.venv\Scripts\activate`, `pip install -r requirements.txt`, `python -m cocoon`). Aucune lib système requise.

Une fois lancée : **Fichier → Nouveau projet…**, choisir un dossier vide, ajouter des nodes par clic droit dans l'arborescence, puis suivre la checklist dans [docs/TESTING.md](docs/TESTING.md). Un bug ? Ouvrez une issue sur ce dépôt.

## Installation

Télécharger le dernier exécutable depuis la page **Releases** (builds automatiques CI) : `.exe` pour Windows, AppImage pour Linux. Aucune compilation manuelle.

## Organisation du dépôt

- `docs/SPECIFICATION.md` : cahier des charges complet ; `docs/TESTING.md` : checklist de test manuel ; `docs/HANDOVER.md` : passation à une nouvelle session
- Code dans `cocoon/`, séparé en **backend** `cocoon/core/` (stockage, projet, manuscrit, exports, backups — aucune widget Qt) et **interface** `cocoon/ui/` (fenêtres, arbre, éditeur, dialogues) ; empaqueté via PyInstaller
