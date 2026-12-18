# WorldCocoon — Cocoon

![Logo Cocoon](cocoon/resources/logos/logo.png)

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
| Packaging | PyInstaller + Inno Setup (Windows `.exe` installateur) + AppImage (Linux) ; builds automatisés par GitHub Actions ; mise à jour auto intégrée |
| Langues d'interface | Français + anglais |

## Architecture

Deux couches : **`core/` = backend sans widgets** (testable hors UI : projet, stockage, recherche, board, correcteur, stats…) et **`ui/` = widgets Qt** (PySide6). `MainWindow` s'appuie sur deux mixins (`SearchMixin`, `BoardMixin`).

![Diagramme de classes](cocoon/resources/diagrams/architecture.svg)

- Rendu SVG : [cocoon/resources/diagrams/architecture.svg](cocoon/resources/diagrams/architecture.svg) (source PlantUML : [architecture.puml](cocoon/resources/diagrams/architecture.puml), régénération : `python3 tools/generate_class_diagram.py`).
- Un cocon = un simple dossier (`project.json` + `documents/` + `board/` + `backups/`) : copiable, versionnable, 100 % local.

## Fonctionnalités

### v0 — cœur (MVP)

- Page d'accueil au lancement : créer un nouveau projet (**dossier racine choisi d'abord, puis nom du projet → le cocon est créé dans un sous-dossier `<racine>/<nom>`**, nom nettoyé pour le système de fichiers), ouvrir un projet (déplacer un projet sur une autre machine = copier le dossier du cocon, puis « Ouvrir un projet… » — aucune archive nécessaire), liste des projets récents (stockée en local) avec label « Backups » + bouton ▸ par ligne (grisé sans backup) et **clic droit → supprimer le projet** (popup de confirmation, dossier supprimé du disque) ; **bouton logo château** en barre de menu pour revenir à l'accueil (popup de sauvegarde si besoin)
- Arborescence en **nodes** avec racine **« Livre »** (toujours parent de tous les autres, non supprimable, sans pastille) et **corbeille 🗑** toujours visible à côté, non supprimable ; chaque node est un fichier éditable pouvant contenir des nodes enfants ; ajout de node racine / enfant / même niveau, création d'un node parent pour une sélection, réorganisation par glisser-déposer ; **corbeille en bas de l'arbre** (suppression par clic droit) ; tout nouveau projet démarre avec un node **« Première note »**
- Éditeur WYSIWYG : gras, italique, souligné, alignements, police et taille, vrais paragraphes
- **Panneau « Personnages » sous l'arborescence de gauche** : liste des fiches personnages du projet (ligne = nom + âge, bouton ▸ pour ouvrir la fiche, ✕ à droite pour supprimer **avec popup de confirmation**) ; bouton « Ajouter un personnage… » qui crée la fiche et ouvre le dialogue (annulé = fiche supprimée) ; la fiche = champs **nom / âge / description / pastille** ; **clic droit sur une ligne** pour poser une pastille ; persisté dans `project.json` (`characters`, champ `sticker`)
- En-tête au-dessus de l'éditeur avec le fil d'Ariane du node ouvert ; panneau latéral droit : bloc **Notes du node courant** en haut (en-tête « Notes · <node> » + couleur de son pastille) puis onglets Wiki/Glossaire en dessous ; **mini-wiki global en wikinodes** (création par clics droits, corbeille dédiée), façon mini-arborescence
- Compteur de mots et de caractères en barre de statut (document courant et projet)
- Raccourcis typographiques d'écrivain : `---` → tiret cadratin (—) ; un saut de ligne simple crée un nouveau paragraphe
- Export du manuscrit en PDF, ODT et DOCX
- Sauvegarde **dynamique** (par défaut pour tout nouveau projet, à chaque changement) ou **contrôlée** (Ctrl+S manuel) — radios en barre de statut, mode **mémorisé par projet** dans `project.json`, indicateur « non sauvegardé »
- **Backups** = freezes dans `backups/` : bouton « Backup » fige le projet ; l'ouvrir (menu Fichier ou bouton ▸ sur la ligne du projet à l'accueil) le **charge en mémoire** par-dessus le projet — le disque n'est modifié que si tu sauvegardes (double popup à la 1re) — le backup n'est jamais modifié ; écraser/supprimer uniquement via « Gérer les backups… » (clic droit)

### v2 — glossaire enrichi, chat IA et confort (v2.0.0)

- **Glossaire v2** : entrées `{term, description}` (termes multi-mots, description optionnelle), migration automatique des anciens cocons ; champ description dans l'onglet Glossaire (grisé sans sélection)
- **Dans l'éditeur** : termes du glossaire **en bleu** ; au survol, tooltip « **terme** : description » (sur zone commentée : commentaire puis définition en dessous)
- **Export du glossaire en dictionnaire** (menu Exporter → « Exporter le glossaire… », PDF/ODT/DOCX) : définitions d'abord, ligne vide, puis section « Termes sans définition » séparée ; extension ajoutée automatiquement au fichier
- **Chat IA Mistral** : onglet « Chat IA » en bas à droite (bulles façon messagerie, réponses en Markdown, indicatif « L'IA réfléchit… », « Nouvelle session » avec confirmation) ; config dans le menu **IA → Config…** ; clé API stockée **hors du cocon** (keyring ou `~/.config/cocoon/keys.json`), onglet grisé si clé absente/invalide ; historique éphémère
- **Raccourcis** : Ctrl+Maj+Z / Ctrl+Y refaire dans l'éditeur (avec Ctrl+Z annuler)
- **Fixes** : Échap quitte le mode concentration sans quitter le plein écran ; menus contextuels élargis à la longueur des titres ; arborescence du vrac plus fine au démarrage
- **Manuel utilisateur embarqué** : menu Aide → « Manuel utilisateur… » (F1), FR/EN, mis à jour à chaque release

### v2.2 — synchro cloud & confort (v2.2.0)

- **Synchro cloud chiffrée par projet** : un seul conteneur `<id>.cocon.enc` (AES-256-GCM, mot de passe par projet) poussé dans votre dossier synchronisé (Proton Drive, Google Drive, Dropbox…) — zéro serveur ; boutons **Push/Pull** en bas à gauche (uniquement avec un projet ouvert), config dans **Options du projet → Cloud** ; Pull bloqué si modifications locales non pushées (backup auto dans `backups/`) ; en-tête clair minimal (id + date + empreinte, jamais le nom du projet)
- **Fiches personnages Prénom + Nom** : deux champs séparés, affichage « Prénom Nom » dans la liste ; prénom et nom = entités glossaire distinctes (autocomplétion/surlignage bleu au choix via le bouton **Aa** de la barre de formatage) ; migration auto des anciennes fiches
- **Majuscule automatique en début de phrase** (début de paragraphe, après . ! ? + espace)
- **UI plus compacte** (boutons 9pt, arborescences 9pt, bouton personnage 8pt), marge basse de feuille réduite (55px) mais couleur de fond uniforme, barre Ctrl+F large dès l'ouverture (360px) avec boutons opaques
- **Autocomplétion** : Échap ferme la liste, popup toujours visible en bas de page ; **Ctrl+Maj+F** sélectionne le mot trouvé dans le node ouvert ; **chat IA** avec espace sous la dernière bulle

### v2.1 — confort d'écriture (v2.1.0)

- Au survol d'un **nom de personnage** dans l'éditeur, la tooltip affiche sa **fiche** (âge + description) — les personnages sont unifiés au glossaire fonctionnel (surlignage bleu inclus)
- **Aperçu…** dans le dialogue d'export du manuscrit pour prévisualiser le rendu avant de choisir le format
- **F2** = renommage en ligne du titre d'un node (avec le double-clic existant)
- Lien **« Copier »** dans chaque bulle de réponse IA
- Sur la **page d'accueil**, les menus exigeant un projet (Projet, IA, Exporter, Son) sont masqués

### v1.5 — distribution et outils locaux (complète, testée sur la branche d'intégration `vibe/integration-v15-b94b65`)

- **Packaging PyInstaller — fait** (`vibe/packaging-b94b65`) : `cocoon.spec` (onefile, `console=False`, icône `resources/logos/logo.ico`, **tout `cocoon/resources/` embarqué** via `datas` — logos, QSS des thèmes, dictionnaires FR/EN du correcteur), point d'entrée `cocoon_entry.py`, `requirements-build.txt` (pyinstaller, build uniquement). Build local : `pip install -r requirements.txt -r requirements-build.txt` puis `pyinstaller cocoon.spec --clean --noconfirm` → `dist/Cocoon.exe` (Windows) / `dist/Cocoon` (Linux). Release auto : tag `v*` → workflow `.github/workflows/release.yml` (matrice windows-latest + ubuntu-latest) → binaires `Cocoon-windows-x64.exe` / `Cocoon-linux-x86_64` publiés dans la page Releases. CI tests sur chaque PR : `.github/workflows/tests.yml` (PR #4)
- Correcteur orthographique **100 % local — fait** (`vibe/spellcheck-b94b65`) : moteur Hunspell via **spylls** (pur Python, MPL 2.0), dictionnaires embarqués dans `cocoon/resources/dicts/` — `fr_FR` **Dicollecte** (MPL 2.0) par défaut, `en_US`/`en_GB` optionnels ; fautes soulignées en rouge dans l'éditeur, suggestions au clic droit + **mini-correcteur de confusions fréquentes** (`core/grammar.py` : a/à, sa/ça, ou/où, peu/peut… avec indice contextuel), « ajouter au dictionnaire » (perso, par projet), langue choisie par projet (`spell_lang` dans `project.json`)
- **Autocomplétion façon VS Code — fait** (`vibe/autocomplete-b94b65`) : onglet « Glossaire » sous Notes/Wiki (liste de mots reconnus du projet, éditable, persistée dans `project.json` → `glossary`) — **ignorée par le correcteur** (pas de soulignement rouge) et source unique de l'autocomplétion ; dès 2 lettres tapées dans l'éditeur, popup de propositions (**glossaire UNIQUEMENT** — un mot retiré du glossaire n'est plus proposé**) ; ↑/↓ + Entrée/Tab pour insérer, Échap pour fermer

### v1 — confort d'écriture et mise en forme

- **Mode sans distraction** plein écran (F11 ou menu Affichage, Échap pour sortir) : arbre, panneau latéral, barres et menus masqués, seul l'éditeur reste visible
- **Sons de machine à écrire** optionnels (silence par défaut ; menu Affichage) : clics synthétisés (touche / espace / retour chariot) joués à chaque frappe
- **Statistiques de complexité** par document et sur tout le projet (menu Affichage → Statistiques…) : mots, caractères, phrases, longueur moyenne des phrases, richesse lexicale (types/mots), indice de lisibilité adapté au français (Flesch 207 − 1,015×mots/phrase − 84,6×syllabes/mot, borné 0–100, syllabes comptées en français), proportion de dialogues ; vue **« Par pastille »** avec camemberts (mots/caractères/phrases) et barres (indices) de la répartition par pastille ; **historique horodaté** dans `stats.json` à la racine du cocon (snapshot à chaque sauvegarde, au plus un par minute)
- **Compteur total du projet** (mots) ajouté à la barre de statut à côté du compteur du document courant
- **Barre de formatage** commune à l'éditeur de nodes et à l'éditeur wiki : gras, italique, souligné, taille de police, **couleur de texte** (sélecteur de couleur, `QTextCharFormat` foreground)
- **Wiki en rich text** : les notes wiki sont désormais stockées en HTML (gras, italique, souligné, taille, couleur) — l'ancien texte brut est relu tel quel à l'ouverture
- **Options du projet** (menu Projet) : renommer le projet (réécrit `name` dans `project.json`, met à jour le titre de fenêtre et la liste des récents)
- **Slider de « chaleur »** en bas de la zone d'édition : la page vire du blanc vers la couleur choisie — **orange chaud (mode soir) ou vert** via le menu déroulant à côté du slider — valeur 0–40 (plafond 0,4 : au-delà la page est trop teintée) et couleur persistées par projet (`editor_warmth`, `editor_warmth_color` dans `project.json`)
- **Thèmes d'interface** (menu Affichage → Thème) : clair, sombre, sépia, océan — `QPalette` appliquée à toute l'interface, choix persisté globalement (QSettings)
- Barre de formatage étendue : **alignements** (gauche/centre/droite/justifié, Ctrl+L/E/R/J) et **gestion de paragraphe** (retrait de première ligne, interligne simple/1,15/1,5/double, espace après le paragraphe) en plus de gras/italique/souligné/taille/couleur (alignements/paragraphe réservés à l'éditeur de nodes ; le wiki n'a que le formatage de caractères : gras/italique/souligné/police/taille/couleur)
- **Tabulation par défaut façon manuscrit** (retrait de première ligne 1,25 cm), réglable dans Projet → Options du projet (`tab_stop_cm` dans `project.json`, appliquée aux éditeurs en px selon le DPI)
- **Choix de police** : presets manuscrit/roman (Times New Roman, Garamond, Georgia, Cambria, Palatino, Courier New, Calibri, Arial…) comme police par défaut du projet (Projet → Options du projet, `default_font` dans `project.json`) + sélecteur de police **recherchable** dans la barre de formatage (`QFontComboBox` éditable + compléteur filtrant par sous-chaîne, insensible à la casse), appliqué à la sélection
- **Entrée = nouveau paragraphe avec tabulation** (retrait de première ligne) : option activée par défaut, désactivable dans Projet → Options du projet (`enter_indent` dans `project.json`)
- Menu **Son** dédié avec checkbox « Sons de machine à écrire » (hors du menu Affichage)
- **Page d'accueil façon VS Code** : contenu centré, gros boutons « Nouveau projet… / Ouvrir un projet… », récents avec gros titres + chemin en petit (styles dans `resources/styles/*.qss`) ; **barre de statut masquée à l'accueil** (compteurs, sauvegarde, backup uniquement avec un projet ouvert) ; fond = couleur du thème, sans image ; **illustration `resources/images/home_decor.png` (livre magique, PNG transparent) agrandie (320 px) et ancrée en bas à gauche, hors layout (elle ne décale pas le panneau central)** de la page ; **clic hors de la liste des récents = désélection**
- Tant qu'aucun node (resp. wikinode) n'est ouvert : éditeur, barre de formatage, slider de chaleur et notes (resp. éditeur wiki) **grisés** ; l'arbre reste actif
- Menu Fichier → « Ouvrir un backup » **grisé** quand le projet n'a aucun backup

### v1.6 — recherche et remplacement (100 % local)

- **Recherche dans l'éditeur (Ctrl+F)** façon VS Code : barre flottante en bas à droite de l'éditeur (champ + précédent/suivant ▲▼ + compteur « x/y » + bouton Aa pour la casse + Échap ferme, pré-remplie avec le mot sous le curseur) ; **toutes les occurrences surlignées**, l'occurrence courante en couleur vive ; **remplacement** (champ « remplacer par » + Remplacer / Tout remplacer)
- **Recherche/remplacement dans tout le projet (Ctrl+Maj+F)** : panneau au-dessus de l'arborescence des nodes (champ rechercher + champ remplacer + « tout remplacer ») ; résultats = liste « node (nb) — extrait » **cliquable** (ouvre le node) ; le remplacement parcourt tous les documents et respecte le mode de sauvegarde
- Backend testable hors UI : `core/search.py` (`find_positions`, `search_nodes`, `replace_in_html`, `replace_in_documents`) ; UI : `ui/find_bar.py` + `ui/search_panel.py`

### v1.7 — board visuel façon Canva (100 % local)

- Bouton **🗺 tout en haut à droite** de la barre de menu (coin droit, grisé sans projet ouvert) → ouvre le **board du projet** dans une fenêtre dédiée (non modale : on peut écrire en même temps)
- Canvas `QGraphicsView`/`QGraphicsScene` : **déposez des images** (drag&drop depuis l'explorateur de fichiers ou bouton **Ajouter une image…**, sélection multiple) ; images **copiées dans `board/` du cocon** et référencées dans `project.json` (`board` : `{id, file, x, y, scale}`) — le cocon reste un simple dossier copiable
- Sur le canvas : images **déplaçables** à la souris (position persistée), **redimensionnables à la souris** (poignée en bas à droite de la sélection ; boutons Taille ± aussi), **supprimables** (clic droit ou Suppr), **zoom molette**, fond **uni ou quadrillé**
- **Blocs de texte** : bouton **Ajouter un texte…** (icône T) → bloc éditable au double-clic, déplaçable, supprimable (clic droit / Suppr), persisté dans `project.json` (`board_texts`)
- **Encadrements** pour grouper des images : bouton **Ajouter un cadre…** (icône cadre) ou **G** avec des images sélectionnées → le cadre englobe la sélection et **déplacer le cadre déplace ses images** ; glisser une image dans un cadre l'y ajoute (le cadre s'ajuste au contenu)
- **Navigation** : **Alt + clic glissé** = pan dans le canvas (façon logiciel de compositing) ; les 3 boutons d'ajout (image / cadre / texte) sont des **icônes** → cadre avec **titre**, **couleur** et bordure **pointillée en option** (clic droit sur le cadre : renommer / couleur / pointillé / supprimer) ; déplaçable et redimensionnable à la souris, persisté dans `project.json` (`board_frames`)
- Usages : **mood board**, **références visuelles**, **carte** (grande image en fond + marqueurs par-dessus)
- Backend testable hors UI : `core/board.py` (`list_images`, `add_image`, `remove_image`, `set_image_geom`) + wrappers `Project` ; UI : `ui/board_dialog.py`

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

Télécharger le dernier installeur depuis la page **Releases** (builds automatiques CI) :

| Plateforme | Fichier | Installation |
|---|---|---|
| **Windows** | `Cocoon-windows-x64-setup.exe` | Double-clic → installeur Inno Setup (raccourcis, désinstallation propre). Le `.exe` standalone (`Cocoon-windows-x64.exe`) fonctionne aussi sans installation. |
| **Linux** | `Cocoon-linux-x86_64.AppImage` | `chmod +x Cocoon-linux-x86_64.AppImage && ./Cocoon-linux-x86_64.AppImage` — aucun paquet requis. |

**Mise à jour automatique** : Fichier → « Mettre à jour… » détecte les nouvelles versions, propose de les télécharger, et les applique au redémarrage (aucun serveur, vérification via l'API GitHub des releases).

## Organisation du dépôt

- `docs/TUTO.md` : **tutoriel d'utilisation** ; `docs/SPECIFICATION.md` : cahier des charges complet ; `docs/TESTING.md` : checklist de test manuel ; `docs/HANDOVER.md` : passation à une nouvelle session
- Code dans `cocoon/`, séparé en **backend** `cocoon/core/` (stockage, projet, manuscrit, stats, sons, exports, backups — aucune widget Qt) et **interface** `cocoon/ui/` (fenêtres, arbre, éditeur, dialogues, thèmes) ; empaqueté via PyInstaller
- Ressources statiques dans `cocoon/resources/` : `logos/` (logo), `icons/` (icônes), `images/` (illustrations), `styles/` (feuilles QSS par thème) — voir `cocoon/resources/README.md` ; au packaging PyInstaller, embarquer tout le dossier avec `--add-data`

## Conventions de code

- Toute méthode a une **docstring en français** et une **signature typée** (Python 3.10+, `X | None` pour l'optionnel) : le code doit se lire seul
- Docstrings des modules en tête de fichier ; backend `core/` testable hors UI ; toute chaîne UI passe par `tr()`
