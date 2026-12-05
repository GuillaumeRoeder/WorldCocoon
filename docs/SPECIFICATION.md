# Cahier des charges — Cocoon (WorldCocoon)

Document de référence du projet. Toute session (humaine ou agent) qui reprend le code doit partir de ce fichier + `README.md` + `docs/TESTING.md`.

## 1. Vision

Cocoon est un logiciel d'écriture longue façon Scrivener, **100 % local**, pour **Linux et Windows**. Chaque projet est un « cocon » : un dossier autonome contenant des fichiers texte lisibles, sans cloud, sans compte, sans lock-in. Interface en français et en anglais. Cible première : le romancier d'imaginaire (francophone/anglophone), l'auteur lui-même (dogfooding).

## 2. Stack et mode d'exécution (décidés)

| Choix | Valeur |
|---|---|
| Langage | Python 3.10+ |
| UI | PySide6 (Qt) — WYSIWYG natif via `QTextEdit`/`QTextDocument` |
| Dépendances runtime | `PySide6>=6.6`, `python-docx>=1.1` (`requirements.txt`) |
| Exécution | Application desktop autonome ; aucune donnée transmise |
| Stockage | Dossier « cocon » par projet : `project.json` + `documents/<id>.html` |
| Exports | PDF (natif Qt `QPrinter`), DOCX (python-docx), ODT (XML généré zippé) |
| Packaging | PyInstaller onefile → `.exe` Windows x64 + AppImage Linux, builds auto via GitHub Actions → page Releases |
| Lancement dev | `./run.sh` (Linux) / `run.bat` (Windows) : détecte Python 3.10+, recrée le venv si cassé, upgrade pip, installe, lance |

## 3. Modèle de données (le « cocon »)

```
mon-projet/
  project.json          # nom, langue, format, arborescence (nodes) + corbeille, notes par node, wiki (wikinodes) + corbeille wiki, + v1.5 : glossaire (mots reconnus) + spell_lang + editor_warmth
  documents/
    <id>.html           # un node = un fichier HTML éditable (QTextDocument toHtml/setHtml)
```

- **Tout est node** : chaque élément de l'arborescence est un fichier éditable, avec enfants possibles. Le nom du node = le nom du fichier.
- Le HTML est le format délibéré : lisible dans tout navigateur, round-trip natif Qt, aucun lock-in, versionnable avec git.
- Projets récents (page d'accueil) : stockés localement via `QSettings("WorldCocoon", "Cocoon")`, max 10.

## 4. Écran principal

- **Page d'accueil façon « welcome » VS Code** (tant qu'aucun projet n'est ouvert, `QStackedWidget`) : contenu **centré**, gros boutons « Nouveau projet… / Ouvrir un projet… », liste des récents avec **gros titre + chemin en petit** (styles `HomePage …` dans `cocoon/resources/styles/<thème>.qss`) : « Nouveau projet… », « Ouvrir un projet… », liste « Projets récents » (double-clic sur la ligne = réouverture) ; **chaque ligne de projet a un petit label « Backups » puis un bouton ▸ aligné à droite** (grisé/désactivé quand le projet n'a aucun backup) qui ouvre un menu contextuel listant les backups de ce projet (clic = ramène ce freeze dans le projet). **Clic droit sur une ligne → « Supprimer ce projet… »** : popup de confirmation (bouton par défaut = Non), supprime le dossier du projet du disque et retire la ligne des récents. **Menu Fichier → « Ouvrir un backup » **grisé quand le projet n'a aucun backup** (idem bouton ▸ à l'accueil). Bouton logo (château) en coin supérieur gauche de la barre de menu** (`cocoon/resources/logos/logo.png`, château dessiné en secours si le fichier manque ; aussi icône de fenêtre) → retour à cette page, avec popup Sauvegarder/Ignorer/Annuler si des modifications non sauvegardées (depuis un backup : seul le double popup de confirmation backup s'affiche, pas de doublon). « Nouveau projet… » : on choisit d'abord un **dossier racine**, puis on saisit le **nom du projet** ; le cocon est alors créé dans `<racine>/<nom nettoyé>` (`storage.sanitize_folder_name` retire séparateurs et caractères interdits, ex. « Mon/Projet » → « Mon_Projet ») — avertissement si ce sous-dossier existe déjà et est non vide. Fond de la page d'accueil : couleur de fenêtre du thème, sans image ; **illustration `resources/images/home_decor.png` (livre magique, PNG à fond transparent, hauteur 320 px) ancrée en bas à gauche hors layout** de la page (position absolue via `resizeEvent`/`_place_decor`, clic transparent : elle ne prend aucune place dans le centrage du panneau). Le rendu s'adapte aux thèmes (fond statique, s'adapte aux thèmes). **Clic hors de la liste des récents (zone vide de la liste ou fond de page) → désélection du projet courant.**
- **Gauche** : arborescence en nodes avec un **node racine « Livre »** (créé par défaut, marqué `root`, toujours parent de tous les autres : non supprimable, sans pastille, jamais enveloppée ; renommable ; les nouveaux nodes « racine » partent dessous). **Corbeille 🗑 toujours affichée en haut de l'arbre** (même vide), non supprimable, sans pastille, sans parent ni enfant volontaire — seul « Vider la corbeille » au clic droit ; un drag&drop dessus = mise à la corbeille, et `sanitize_tree` réapplique l'invariant racine après chaque drop. Glisser-déposer persisté. Clic droit zone vide → ajouter un node (sous « Livre ») ; clic droit sur un node → ajouter un node enfant / au même niveau / créer un node parent pour la sélection (sélection multiple) / renommer / **supprimer (envoie dans la corbeille)** / **sous-menu « Pastille ▸ »** : coche la couleur active sur le node (pastille colorée sur son titre dans l'arbre) + « Gérer les pastilles… » en tête (ouvre le gestionnaire : ajout d'une couleur via sélecteur de couleur, suppression via menu contextuel — retirée de **tous** les nodes qui l'avaient). **En bas de l'arbre : dossier « Corbeille »** (clic droit → « Vider la corbeille ») ; suppression par clic droit → « Supprimer » (sélection multiple → toute la sélection part en corbeille). **Nom vide ou composé uniquement d'espaces → le node/wikinode n'est pas créé** (règle appliquée dans l'UI et dans le modèle `Project`). **Nouveau projet** : un node « Première note » est créé automatiquement. **Sous l'arbre de gauche : panneau « Personnages »** (`ui/character_panel.py`) — liste des fiches personnages (`characters` dans `project.json` : id/name/age/description) ; bouton « Ajouter un personnage… » (crée la fiche puis ouvre le dialogue `ui/character_dialog.py` ; annulation = fiche supprimée) ; par ligne : label nom (âge), bouton ▸ « Ouvrir la fiche », ✕ « Supprimer » avec popup de confirmation (défaut Non) ; la fiche = champs nom, âge, description éditables (OK applique via `Project.update_character`).
- **Centre** : en-tête `#doc_header` avec le fil d'Ariane du node ouvert (« Chapitre 1 › Scène 1.1 », masqué sans node) au-dessus de l'éditeur WYSIWYG. Tant qu'aucun node n'est ouvert (sélectionné, hors corbeille) : l'éditeur et le panneau Notes sont **grisés**, la barre de formatage (formatage + police) et le slider de chaleur sont **masqués** (l'arbre reste actif pour sélectionner/créer) ; idem côté wiki tant qu'aucun wikinode n'est ouvert (éditeur grisé, barre de formatage wiki masquée). En mode sans distraction, les barres sont masquées même avec un node ouvert. Un clic dans la zone vide de l'arbre (désélection) ferme le document courant → barre masquée ; idem pour l'arbre wiki.
- **Droite** : bloc **Notes** en haut du panneau (en-tête « Notes · <titre du node ouvert> » + bordure de la couleur de la pastille du node — lien visuel explicite avec le node courant), puis onglets **Wiki** (mini-wiki global en **wikinodes** : arborescence avec **racine « Wiki »** protégée (mêmes règles que « Livre » : non supprimable, toujours parent, enfant+renommer seulement au clic droit), créée par clics droits — enfant / même niveau, renommer, supprimer — **sans pastilles** ici, juste des nodes ; contenu texte brut par wikinode ; **corbeille wiki en bas** (clic droit → « Vider la corbeille ») ; suppression par clic droit → « Supprimer »). Ancien format catégories/notes migré automatiquement vers des wikinodes. Actions sans projet ouvert → avertissement explicite. **v1 (implémenté)** : notes wiki en **rich text HTML** — gras, italique, souligné, taille de police, **couleur** — contenu stocké en HTML (migration douce : `setHtml` relit l'ancien texte brut) + barre d'outils de formatage pour l'éditeur wiki (`FormatBar` en mode caractères uniquement : gras, italique, souligné, police, taille, couleur — **sans alignements ni paragraphe**) ; le contenu du modèle est resynchronisé dans les items avant toute collecte (drag&drop). flèche **◂/▸** en haut de l'onglet Wiki pour **masquer/afficher l'arborescence** (repliée sur le côté, la page wiki ouverte prend toute la largeur ; tailles du splitter restaurées à la réouverture). **v1.5 (implémenté, `vibe/autocomplete-b94b65`)** : troisième onglet **« Glossaire »** dans le panneau droit (sous le bloc Notes, onglet « Wiki » puis « Glossaire ») : liste éditable des mots reconnus du projet (ajout via champ + bouton, suppression par clic droit), persistée dans `project.json` (`glossary`, liste triée de mots uniques).
- **Bas** : barre de statut, compteur mots/caractères du node courant **et total du projet** (v1). La barre de statut (compteurs, radios de sauvegarde, bouton Backup) est **masquée à l'accueil** tant qu'aucun projet n'est ouvert.
- **v1 confort d'écriture** (implémenté) : mode sans distraction plein écran (F11/Échap, menu Affichage) ; sons de machine à écrire optionnels (silence par défaut, WAV synthétisés joués via QSoundEffect, réglage global « typewriter_sound ») ; statistiques de complexité (menu Affichage → Statistiques…) : **radios** « Document courant / Projet entier / Par pastille » — la vue « Par pastille » montre un onglet par métrique avec un **camembert** (compteurs : mots, caractères, phrases) ou des **barres horizontales** (indices : lisibilité, TTR, dialogues) de la répartition par pastille (`ui/stats_charts.py` en QPainter pur, `core/stats.py::stats_by_sticker` ; un node compte dans chaque pastille qu'il porte) + historique `stats.json` ; barre de formatage commune (gras/italique/souligné/taille/couleur) pour l'éditeur de nodes et l'éditeur wiki ; menu Projet → « Options du projet » (renommer le projet) ; slider de chaleur de page en bas de l'éditeur (blanc → orange, 0–100 persisté par projet dans `editor_warmth`) ; thèmes d'interface clair/sombre/sépia/océan (QPalette + QSS embarquées dans `cocoon/resources/styles/`, persistés globalement).

## 5. Édition WYSIWYG et raccourcis typographiques

- Gras/italique/souligné (Ctrl+B/I/U), alignements, **police** (`QFontComboBox` dans la barre de formatage), taille, paragraphes. **Police par défaut du projet** : presets manuscrit/roman (`core/fonts.py` : Times New Roman, Garamond, Georgia, Cambria, Palatino, Courier New, Calibri, Arial…), choisie dans Projet → Options du projet (`default_font` dans `project.json`), appliquée via `QTextDocument.setDefaultFont` aux trois éditeurs riches.
- **v1 (implémenté)** : barre d'outils de formatage au-dessus de l'éditeur (`FormatBar`), partagée avec l'éditeur wiki : gras, italique, souligné, taille de police, **couleur de texte** (sélecteur de couleur, `QTextCharFormat` foreground) ; **alignements** gauche/centre/droite/justifié (Ctrl+L/E/R/J) ; **gestion de paragraphe** (menu ¶ : retrait de première ligne ±, interligne simple/1,15/1,5/double via `QTextBlockFormat.setLineHeight`, espace après en pt via `setBottomMargin`). **Tabulation par défaut façon manuscrit** : 1,25 cm (retrait de première ligne), réglable dans Projet → Options du projet (`tab_stop_cm` dans `project.json`, appliquée via `QTextOption.setTabStopDistance` converti en px selon le DPI — PySide6 n'expose pas `QTextDocument.setDefaultTabStop`). Menu **Son** dédié (checkbox sons de machine à écrire).
- `---` → tiret cadratin — (conversion live dans `Editor.keyPressEvent`).
- Entrée = nouveau paragraphe (comportement natif QTextEdit, façon traitement de texte). **v1 (implémenté)** : si l'option « Entrée avec retrait » est active (défaut), une **tabulation** est insérée en début du nouveau paragraphe (retrait de première ligne = la tabulation par défaut, 1,25 cm) — option par projet `enter_indent` dans `project.json`, réglable dans Projet → Options du projet.

## 6. Exports du manuscrit

- Manuscrit : PDF / ODT / DOCX via menu Exporter (voir ci-dessous).
- **Projet entier : pour passer sur une autre machine**, copier le dossier du cocon (`project.json` + `documents/` + …) puis « Ouvrir un projet… ». **Pas d'archive `.cocoon`** : la feature export/import a été retirée à la demande utilisateur (inutile, le cocon est un simple dossier copiable).

PDF / ODT / DOCX via menu Exporter. Le manuscrit assemble tous les nodes dans l'ordre de l'arborescence (titre du node en Heading 1 / `text:h`, contenu avec mise en forme conservée). Implémentation : `cocoon/manuscript.py` (assemblage, parcours des blocs/runs) + `cocoon/exporters.py`.

## 7. Internationalisation

Dictionnaire FR/EN dans `cocoon/i18n.py` (`tr(key)`), langue choisie dans le menu Langue, persistée via QSettings. Toute chaîne UI doit passer par `tr()`.

## 8. Architecture du code — backend (`core/`) séparé de l'interface (`ui/`)

```
cocoon/
  __main__.py         # point d'entrée : python -m cocoon
  resources/          # RESSOURCES EMBARQUÉES (voir resources/README.md)
    logos/logo.png    # logo du logiciel (bouton accueil + icône de fenêtre)
    icons/            # icônes d'interface additionnelles
    images/           # images d'illustration
    styles/<thème>.qss  # feuilles de style QSS appliquées par ui/themes.py (light/dark/sepia/ocean)
  core/               # BACKEND : aucune widget Qt, testable hors UI
    storage.py        # lecture/écriture project.json + documents/*.html
    project.py        # modèle projet : nodes, wrap_in_parent, notes, wiki, stickers, modes de sauvegarde, chaleur, stats totales
    stats.py          # métriques de complexité (phrases, TTR, lisibilité FR, dialogues) + historique stats.json
    sound.py          # sons de machine à écrire synthétisés (WAV) + réglage global
    manuscript.py     # assemblage du manuscrit (QTextDocument) + parcours blocs/runs
    exporters.py      # export_pdf / export_docx / export_odt
    backup.py         # backups : create/override/delete + chargement en mémoire (read_backup_data/view_dir) + nouveau projet depuis backup
    spell.py          # correcteur orthographique local (spylls + dicts embarqués + user.dic par projet) — v1.5
    recents.py        # projets récents (QSettings)
    prefs.py          # préférences globales QSettings : autocomplétion (activée + seuil de lettres) — v1.5
    i18n.py           # chaînes FR/EN + langue courante (QSettings)
  ui/                 # INTERFACE : widgets Qt uniquement
    main_window.py    # fenêtre principale : QStackedWidget (accueil/éditeur), menus, mode sans distraction, barre de statut
    home_page.py      # page d'accueil (nouveau/ouvrir/récents/backups)
    base_tree.py      # classe mère des arborescences : rôles, build avec corbeille, collecte, is_in_trash, find_item
    tree_widget.py    # ProjectTree / WikiTree (dérivent de BaseTree)
    icons.py          # logo (cocoon/resources/logos/logo.png) + château de secours dessiné en QPainter
    editor.py         # QTextEdit WYSIWYG + conversion --- → — + sons + compteurs
    format_bar.py     # barre d'outils de formatage commune (gras/italique/souligné/taille/couleur) nodes + wiki
    side_panel.py     # panneau droit : onglets Notes / Wiki (arbre wikinodes + éditeur rich text + FormatBar)
    themes.py         # thèmes d'interface (QPalette + QSS de resources/styles/), persistés en QSettings
    spell_highlighter.py  # souligné ondulé rouge des fautes dans l'éditeur (QSyntaxHighlighter)
    autocomplete.py   # popup d'autocomplétion sous le curseur (QListWidget en Popup) — v1.5
    project_options.py  # dialogue « Options du projet » (renommer)
    stats_dialog.py   # dialogue des statistiques (radios : document courant / projet / par sticker + historique)
    stats_charts.py   # graphiques par sticker : camembert (compteurs) + barres (indices), pur QPainter
    backup_dialog.py  # gestionnaire de backups (liste + menu contextuel écraser/supprimer)
    sticker_dialog.py # gestionnaire de stickers (ajout / « changer la couleur… » et « renommer… » séparés / suppression)
tests/               # tests offscreen : test_smoke.py (noyau) + test_search/test_board/test_characters/test_autocomplete/test_ui_misc + helpers.py
run.sh / run.bat      # lanceurs dev (venv auto)
```

Règle : `core/` n'importe jamais `ui/` ; `ui/` importe `core/` via `from ..core...`.
- Les ressources (`cocoon/resources/`) sont chargées via `Path(__file__)` ; en mode gelé PyInstaller elles vivent sous `sys._MEIPASS` — `cocoon.spec` les embarque via `datas=[("cocoon/resources", "cocoon/resources")]` — sinon `icons.py` retombe automatiquement sur le château dessiné en QPainter et `themes.py` sur la seule QPalette.
- **Convention de lisibilité** : docstring en français sur chaque module et chaque méthode, signatures typées (Python 3.10+, `X | None`). Le code doit se lire sans contexte externe.

## 9. État d'avancement

- **v1 en cours de finalisation (branche `vibe/v1-writing-comfort-b94b65`)** : confort d'écriture (mode sans distraction, sons optionnels, stats de complexité + historique, compteur total projet), mise en forme (barre de formatage commune + couleur, wiki en rich text HTML), options du projet (renommer), slider de chaleur de page, thèmes clair/sombre/sépia/océan ; dossier `cocoon/resources/` organisé (logos/icons/images/styles) ; docstrings FR + signatures typées sur tout `cocoon/`.
- **v0 finalisée (version 1.0.0)** : page d'accueil + récents (label « Backups » + ▸ grisé sans backup), **bouton château** retour accueil en barre de menu, arborescence nodes (ajout racine/enfant/même niveau, wrap sélection, drag&drop persisté, renommer/**supprimer→corbeille**, **expansion préservée à l'ajout d'un node**, **corbeille en bas**), **note « Première note » créée par défaut** dans tout nouveau projet, éditeur WYSIWYG + `---` → —, panneau Notes + **Wiki en wikinodes** (clics droits, corbeille wiki), compteur mots/caractères, autosave par frappe, exports PDF/ODT/DOCX, i18n FR/EN, lanceurs run.sh/run.bat, **pastilles de couleur sur les nodes** (sous-menu Pastille avec coche, pastille sur le titre, gestionnaire à sélecteur de couleur, suppression en cascade), **BaseTree** classe mère des deux arborescences.
- Branche de travail : `vibe/cocoon-scaffold-b94b65`, PR : https://github.com/GuillaumeRoeder/WorldCocoon/pull/1 (base `main`) — à fusionner dans `main` pour figer la v0.
- `main` = cadrage (README, spec, .gitignore) puis v0 fusionnée.

## 10. Tests et qualité

- Tests offscreen : `for f in tests/test_*.py; do QT_QPA_PLATFORM=offscreen python3 "$f"; done` → chaque fichier affiche `OK` (couvre : création/ouverture projet + note par défaut, nodes + wrap + corbeille + nom vide non créé, édition + `---` → —, wikinodes + corbeille wiki, persistance, exports PDF/DOCX/ODT valides, page d'accueil + récents + label Backups grisé, bouton château + retour accueil avec popup, backups, modes de sauvegarde, pastilles).
- Lint : `python3 -m pyflakes cocoon/ tests/` doit être silencieux.
- Dans un sandbox Linux minimal, PySide6 a besoin de libs système absentes (libGL, libEGL, libxkbcommon, libdbus, libfontconfig, libfreetype, libpng, libX11…) : les extraire de .deb Debian dans un dossier local et lancer avec `LD_LIBRARY_PATH=<dir>/usr/lib/x86_64-linux-gnu`.
- **Piège connu** : ne jamais ouvrir de boîte de dialogue modale (`QMessageBox`, `QInputDialog`) dans un chemin de code appelé par les tests offscreen — ça bloque à l'infini. Les garder uniquement dans les actions utilisateur directes.
- CI (à mettre en place) : job test (pyflakes + smoke offscreen, `ubuntu-latest`) sur chaque PR.

## 11. Conventions de développement

- Branches `vibe/<sujet>-b94b65`, PR **draft** vers `main`, jamais de push direct sur `main`, jamais de force-push.
- Commits conventionnels courts (`feat:`, `fix:`, `refactor:`, `docs:`). Dans ce sandbox, signer est cassé : commiter avec `git -c commit.gpgsign=false commit …`.
- Pas de secrets dans le dépôt (clés, tokens). Ne jamais imprimer de credentials.
- Pas de dépendances ajoutées sans raison ; rester sur PySide6 + stdlib + python-docx.
- Toute chaîne UI via `tr()` ; tout texte utilisateur en français dans les docs.
- Lisibilité du code : docstring en français sur chaque module/méthode + signatures typées (`X | None`, pas d'`Optional` legacy) ; ressources statiques dans `cocoon/resources/` (logos/, icons/, images/, styles/).
- Changements de comportement = mettre à jour `docs/TESTING.md` + le smoke test.

## 12. Roadmap

- **v1 — confort d'écriture (FAIT, branche `vibe/v1-writing-comfort-b94b65`)** : mode sans distraction plein écran (F11/Échap) ; sons de machine à écrire optionnels (silence par défaut, WAV synthétisés) ; statistiques de complexité par node et sur tout le livre avec historique `stats.json` (métriques retenues : longueur moyenne des phrases, richesse lexicale type-token, lisibilité Flesch adaptée au français, proportion de dialogues) ; compteur total projet en barre de statut.
- **v1 — mise en forme (FAIT)** : **couleur de texte** dans l'éditeur de nodes (sélecteur de couleur) ; barre d'outils de formatage commune (gras, italique, souligné, taille de police, couleur) pour l'éditeur de nodes **et** l'éditeur wiki ; notes wiki en **rich text HTML**.
- **v1 — options du projet et thèmes d'interface (FAIT)** :
  - boîte de dialogue **« Options du projet »** permettant de **renommer le projet** (réécrit `name` dans `project.json`, mis à jour dans le titre de fenêtre et la liste des récents) ;
  - option **« Entrée = nouveau paragraphe avec tabulation (retrait) »** (`enter_indent`, défaut oui) ;
  - **police par défaut** du projet parmi les presets manuscrit/roman (`default_font`) ;
  - **slider de « chaleur » en bas de la zone d'édition** : fait virer la couleur de la page éditée du blanc vers la couleur choisie (**orange chaud (mode soir)** ou **vert**) via un menu déroulant à côté du slider (`WARMTH_COLORS`/`WARMTH_TARGETS` dans `core/project.py`), valeur 0–40 (plafond 0,4 : seul le début du slider est utile, la page serait trop teintée) et couleur persistées par projet (`editor_warmth`, `editor_warmth_color` dans `project.json`) ;
  - **thèmes d'UI** : **clair**, **sombre**, et plusieurs palettes de couleurs d'interface (via `QPalette`/stylesheet Qt, choix persisté en QSettings global, appliqué à toute l'interface).
- **v1.5 — distribution + outils locaux (correcteur, autocomplétion)** : packaging PyInstaller — **FAIT (`vibe/packaging-b94b65`)** : `cocoon.spec` onefile (`Cocoon.exe` Windows / `Cocoon` Linux, `console=False`, icône `logo.ico`), tout `cocoon/resources/` embarqué via `datas` (logos, QSS, `dicts/`), point d'entrée `cocoon_entry.py`, `requirements-build.txt` ; workflow `.github/workflows/release.yml` sur tags `v*` → binaires `Cocoon-windows-x64.exe` / `Cocoon-linux-x86_64` publiés en Release. v1.5 testée en bloc sur la branche d'intégration `vibe/integration-v15-b94b65`. Prérequis côté compte GitHub : Settings → Actions → General → « Allow all actions » (le token de session ne peut pas le lire/modifier, 403).
  - **Correcteur 100 % local — FAIT (`vibe/spellcheck-b94b65`)** : moteur **spylls** (port pur Python de Hunspell, MPL 2.0 — seule dépendance pip ajoutée) + dictionnaires embarqués dans `cocoon/resources/dicts/` : `fr_FR` **Dicollecte** (MPL 2.0, variante modern/comprehensive) par défaut, `en_US`/`en_GB` optionnels. Implémentation : `core/spell.py` (`SpellChecker` : check/suggest via spylls + mots perso, testable hors UI) + `ui/spell_highlighter.py` (`QSyntaxHighlighter`, souligné ondulé rouge) ; menu contextuel de l'éditeur → suggestions + « Ajouter au dictionnaire » (`user.dic` dans le cocon) ; activation (QSettings global `spell_enabled`) + langue (par projet, `spell_lang`) dans le menu Affichage. Dictionnaires embarqués dans `cocoon/resources/dicts/` (voir son README, licences MPL 2.0 / SCOWL). Dégradé gracieux si spylls/dict absent. Fallback zéro-dépendance envisagé si besoin : pyspellchecker (MIT), qualité inférieure — non retenu pour le français. LanguageTool exclu (serveur Java, hors « 100 % local »).
  - **Autocomplétion façon éditeur de code (demande utilisateur, v1.5 — FAIT, `vibe/autocomplete-b94b65`)** : dès **2 caractères** tapés dans l'éditeur, popup de suggestions sous le curseur (implémentation : popup custom sur le `QTextEdit` — `QCompleter` ne cible que QLineEdit/QComboBox — ~100 lignes, aucune dépendance). Source unique : le glossaire « Glossaire » du projet (les mots du manuscrit ne sont plus utilisés ; un mot supprimé du glossaire n'est plus proposé), matching insensible à la casse sur le préfixe, plus précisément sur le **segment après la dernière apostrophe ou le dernier tiret** (« l'ar » → « l'arbre » ; le **seuil de lettres s'applique à ce segment** : « l' » seul n'ouvre rien, « l'ab » oui). ↑/↓ pour naviguer, Entrée/Tab pour insérer (remplace le segment courant, la partie avant l'apostrophe/tiret est conservée), Échap pour fermer ; seuil de 2 lettres paramétrable ; désactivable dans le menu Affichage. **La 1re lettre de la suggestion insérée garde la casse tapée** (« Ae » → « Aeliana », « ae » → « aeliana »). Stockage : `glossary` dans `project.json` ; lien avec le correcteur : « Ajouter aux mots » au clic droit d'un mot souligné.
- **v1.6 — recherche (demande utilisateur — FAIT)** :
  - **Recherche dans l'éditeur** ouvrable par **Ctrl+F**, façon VS Code : barre de recherche flottante en bas de l'éditeur (sous la zone de texte) (champ + boutons précédent/suivant + compteur « x/y » + Échap ferme), **remplacement** inclus (champ « remplacer par » + remplacer / tout remplacer), recherche dans le document courant, surlignage de toutes les occurrences + occurrence courante en évidence
  - **Recherche/remplacement à l'échelle du projet** : barre de recherche **au-dessus de l'arborescence** des nodes (champ rechercher + champ remplacer + « tout remplacer ») ; parcourt tous les documents (`documents/*.html`), résultats (node + extrait) dans une liste cliquable qui ouvre le node
- **v1.7 — board visuel « façon Canva » (demande utilisateur — FAIT)** : bouton **🗺 (symbole carte) tout en haut à droite** de la barre de menu (coin droit, opposé au logo château à gauche ; grisé sans projet ouvert) → ouvre le **board du projet**. Board = canvas type `QGraphicsView` + `QGraphicsScene` en panneau/fenêtre dédiée : on y **dépose des images** (drag&drop depuis l'explorateur de fichiers + bouton « Ajouter une image… » avec sélecteur multi-fichiers). Les images sont **copiées dans le cocon** (`board/<id>.<ext>` à la racine du projet) et référencées dans `project.json` (`board` : liste `{id, file, x, y, scale}`) — 100 % local, le cocon reste un simple dossier copiable. Sur le canvas : images **déplaçables** (drag), redimensionnables, supprimables (clic droit / Suppr), zoom molette, fond uni ou quadrillé. Usages : **mood board**, zone de **références visuelles**, ou **carte** (grande image de carte en fond + images/marqueurs par-dessus). Backend prévu testable hors UI : `core/board.py` (`list_images`, `add_image(root, src) -> entrée` (copie + id), `remove_image`, `move_image`/`set_image_geom`) ; UI prévue : `ui/board_dialog.py` (canvas + barre d'outils) ; chaînes i18n FR/EN (`board`, `board_add_image`, …).
- **v1.9 — FAIT (livrée en v1.8.6 → v1.8.11, demandes utilisateur)** :
  - **ajustements éditeur/glossaire — FAIT (v1.8.6, précisions v1.8.7–v1.8.9)** : la **scrollbar de l'éditeur est collée au bord droit de la feuille, à droite de la marge de 28 px** (`EDITOR_SHEET_PADDING` appliqué en **viewport margins**, pas en `padding` QSS qui insettrait la scrollbar ; le slider de chaleur reste à sa place d'origine, marge 6 px) ; **barre de recherche toujours ouverte en haut de l'onglet Glossaire** (`words_search`, filtre en direct) ; glossaire **trié alphabétiquement et dédoublonné silencieusement** ;
  - **fiches personnages à champs libres — FAIT (v1.8.10, retouché v1.8.12)** : bouton **« Ajouter un champ » en bas de la fiche** → **petite popup** (`CharacterFieldDialog`) avec **nom** et **taille Petit/Grand** (petit = champ ligne comme le nom, grand = grande zone comme la description) ; la fiche est **scrollable** (QScrollArea) ; à la validation, le champ s'ajoute avec un **label** + le widget correspondant ; **✕ avec popup de confirmation** (sécurité) pour supprimer chaque champ ; persistés dans `fields` de la fiche (`characters` de `project.json`) ;
  - **commentaires sur sélection dans l'éditeur — FAIT (v1.8.11)** : clic droit sur une sélection → **« Ajouter un commentaire… »** (couleur au choix via sous-menu, **jaune par défaut**) ; texte surligné **désopacifié** (alpha 80, `Editor.refresh_comment_selections`) ; au **survol**, le commentaire en **tooltip à côté** (`Editor.eventFilter`) ; **suppression** par clic droit sur la zone surlignée ; stockage par node dans `comments` de `project.json` (`{id, start, end, text, color}`), offsets décalés à chaque édition via `shift_comment_offsets` ;
- **v2 — cloud/synchro : FAIT (livré en v1.7.5)** : menu Cloud (Push/Pull grisés sans config), configuration cloud par projet + code optionnel, chiffrement AES-256-GCM côté client, id projet unique, backup proposé avant chaque pull, check de mises à jour au démarrage + Fichier → Mettre à jour.

## 13. Différentiel acté vs novelWriter

novelWriter couvre arborescence, focus mode, compteurs, exports, UI FR — mais pas : édition WYSIWYG (Markdown imposé), sons de machine à écrire, mini-wiki latéral toujours visible (catégories → notes), conversion live `---` → —, Entrée = nouveau paragraphe, statistiques de complexité/lisibilité avec évolution.

## 14. Reprise du projet dans une nouvelle session

1. Attacher le dépôt `GuillaumeRoeder/WorldCocoon` à la nouvelle session (liste des repos autorisés ; sinon les push sont refusés avec « not in this session »).
2. `git pull` sur `main` (ou cloner), lire `README.md`, ce fichier, `docs/TESTING.md`.
3. Lancer : `./run.sh` (Linux) / `run.bat` (Windows). Tests : voir section 10.
4. Reprendre le travail sur une branche `vibe/<sujet>-b94b65` + PR draft vers `main`.
5. Si le nom du dépôt a été renommé côté GitHub, les anciennes URL redirigent automatiquement.
6. Voir `docs/HANDOVER.md` pour la checklist opérationnelle détaillée (merge manuel de la PR #1, pièges connus, commandes de test).

## 16. Modes de sauvegarde et backups

- **Deux modes** (radios en barre de statut), **persistés dans le projet** (`project.json` → `save_mode`) : `auto` = dynamique, **défaut de tout nouveau projet**, chaque changement est écrit immédiatement ; `manual` = contrôlée (rien n'est écrit, indicateur « non sauvegardé », Fichier → Sauvegarder / Ctrl+S écrit tout ; à la fermeture, demande sauvegarder/ignorer/annuler). La valeur globale QSettings ne sert que de défaut aux nouveaux projets. En mode manuel, les documents modifiés restent en mémoire (`pending_docs`), visibles au rechargement d'un node, et inclus à l'export sans écrire.
- **Backups** : bouton « Backup » (barre de statut) ou Fichier → « Nouveau backup… » fige le projet (après sauvegarde) dans `backups/<id>/` (copie de `project.json` + `documents/`) avec index `backups/index.json`. Ouvrir un backup (menu « Ouvrir un backup », ou label « Backups » + bouton ▸ sur la ligne du projet récent à l'accueil, grisé si aucun backup) est **chargé en mémoire au-dessus du projet** (`view_dir` = dossier du backup : les documents sont lus depuis le backup, les écritures vont toujours dans le projet) — **le disque du projet n'est jamais touché au chargement** ; il ne l'est que sur sauvegarde (1re sauvegarde = double popup), qui fait de l'état du backup la nouvelle « dernière sauvegarde » ; fermer sans sauvegarder laisse l'ancienne dernière sauvegarde intacte. Le backup lui-même n'est jamais modifié. Écraser/supprimer un backup : uniquement via le menu contextuel du gestionnaire « Gérer les backups… » ; le gestionnaire permet aussi « Nouveau projet depuis ce backup… » (crée un nouveau projet ayant le backup sélectionné comme état initial). **Première sauvegarde dans un projet ouvert depuis un backup** : double popup de sécurité (« écraser la dernière sauvegarde du projet ? » puis « Tu es sûr ? ») — répondre Non bloque la sauvegarde sans redemander ; Oui/Oui autorise et n'affiche plus rien pour cette session.

## 15. Risques connus

- Différentiel étroit vs novelWriter/FocusWriter : le risque est l'exécution, pas l'idée.
- Export ODT/DOCX = génération manuelle (testée, mais à surveiller sur de gros manuscrits).
- Métriques de complexité retenues (v1, définies avant codage) : longueur moyenne des phrases, richesse lexicale (type-token), lisibilité Flesch adaptée au français (207 − 1,015×mots/phrase − 84,6×syllabes/mot, bornée 0–100), proportion de dialogues ; historique `stats.json` (1 snapshot/min max).
- Sessions longues : le contexte d'une session se dégrade — d'où la section 14 (le dépôt est la source de vérité, pas la session).
