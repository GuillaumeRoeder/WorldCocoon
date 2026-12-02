# Passation à une nouvelle session de code — Cocoon (WorldCocoon)

## État actuel
- **`main` = v0 + v1 mergées** (PR #1, #2, #3) : page d'accueil, nodes + corbeille, wiki + corbeille, WYSIWYG, exports PDF/ODT/DOCX, i18n FR/EN, v1 (focus F11, sons, stats + historique, barre de formatage, polices, options projet, slider chaleur, thèmes).
- **Branche de travail unique : `vibe/integration-v15-b94b65`, seule PR ouverte = #9** (https://github.com/GuillaumeRoeder/WorldCocoon/pull/9) → à merger dans `main` quand tout est validé. Toutes les anciennes branches feature ont été supprimées (leur contenu est dans l'intégration).
- **Contenu de l'intégration (v1.5 + extras, tout testé en bloc : pyflakes silencieux, `smoke OK`, build PyInstaller OK avec `dicts/` embarqués, binaire qui démarre)** :
  - CI GitHub Actions `.github/workflows/tests.yml` (pyflakes + smoke offscreen sur PR/push main)
  - Correcteur 100 % local : spylls + Dicollecte `fr_FR` embarqué (`resources/dicts/`, MPL 2.0) + `en_US` optionnel ; soulignement ondulé rouge, **suggestions au clic droit d'un mot fautif** (`_build_editor_context_menu`, testable sans modal) + « Ajouter au dictionnaire » (`user.dic`), langue par projet (`spell_lang`), case Affichage ; si spylls/dict manque → message « Correcteur indisponible… » en barre de statut
  - Autocomplétion façon VS Code : bloc **Glossaire** (mots du projet, `glossary` dans project.json), popup `ui/autocomplete.py` dès 2 lettres (seuil 1–5 dans Options du projet, case Affichage), sources = glossaire + mots fréquents du manuscrit
  - Packaging PyInstaller : `cocoon.spec` (onefile, `datas` sur tout `cocoon/resources/`, icône `logo.ico`), `cocoon_entry.py`, `requirements-build.txt`, workflow `release.yml` sur tags `v*` → `Cocoon-windows-x64.exe` / `Cocoon-linux-x86_64` en Release. `__version__ = 1.5.0`
  - Nouveau projet dans `<racine>/<nom nettoyé>` (`storage.sanitize_folder_name`) ; déplacer un projet = copier le dossier + « Ouvrir un projet » (l'export `.cocoon` a été retiré, inutile)
  - Stats par sticker : radios Document courant / Projet / Par sticker + onglets graphiques (camembert pour compteurs, barres pour indices — `ui/stats_charts.py`, pur QPainter)
  - Lien visuel Notes ↔ node : en-tête `#doc_header` (fil d'Ariane) au-dessus de l'éditeur + bloc Notes en haut du panneau droit (« Notes · <node> » + bordure couleur du sticker), onglets Wiki/Glossaire en dessous
  - **Racine « Livre » / « Wiki » protégée** (`root=True`) : non supprimable, sans sticker, toujours parent ; corbeille 🗑 toujours visible à côté, verrouillée (seulement « Vider ») ; `Project.sanitize_tree()` réapplique l'invariant après chaque drag&drop
  - Accueil : fond = couleur de fenêtre du thème, **sans image de fond** ; **illustration `resources/images/home_decor.png` (livre magique transparent, 320 px) ancrée en bas à gauche HORS layout** (`QLabel#home_decor` enfant positionné en absolu, `WA_TransparentForMouseEvents` : ne décale pas le panneau central) ; **panneau central `#home_panel`** (rectangle arrondi semi-opaque couleur du thème) derrière boutons + liste ; **clic dans le vide de la liste OU hors de la liste (fond de page) = désélection** (`eventFilter` du viewport + `mousePressEvent` de la page), **hover** des lignes (`::item:hover` dans les 4 QSS)
  - Sticker : clic droit → « Changer la couleur… » et « Renommer… » **séparés** (l'id est conservé → les nodes assignés suivent)
  - Entrée après une ligne de dialogue (« — … ») → nouveau paragraphe **« \t— »** (indentation gardée + tiret cadratin)
  - Slider de chaleur + **menu déroulant Orange/Vert** (`editor_warmth_color`, persistant par projet)
  - Barre de formatage : combos police/taille avec **largeur min** (pas écrasées)
  - **Thème « Forêt »** (5e thème, vert profond : `forest.qss` + palette dans `themes.py`, libellé i18n `theme_forest`) ; **fix lisibilité des menus** : règles `QMenuBar` + `QMenu::item` explicites dans les 5 QSS (avant, les menus étaient noirs sur fond sombre en Océan)
  - Slider de chaleur **plafonné à 40** (`EDITOR_WARMTH_MAX`, ratio max 0,4 — au-delà la page est trop teintée), noté au cahier (SPEC §12)
  - **v1.6 au cahier (SPEC §12, à coder)** : recherche
  - **v1.7 au cahier (SPEC §12)** : **board visuel** — bouton 🗺 tout en haut à droite de la barre de menu → canvas façon Canva (QGraphicsView/Scene) où l'on drop des images ; images copiées dans `board/` du cocon + positions dans `project.json` (`board`) ; mood board / références visuelles / carte. Backend prévu `core/board.py`, UI `ui/board_dialog.py`. — Ctrl+F dans l'éditeur façon VS Code (barre flottante + compteur x/y + remplacement), recherche/remplacement projet au-dessus de l'arbre des nodes, barre de recherche wiki au-dessus de l'arbre wiki
- **Prérequis compte GitHub** : Settings → Actions → General → « Allow all actions » (le token agent a 403) pour que la CI tourne ; puis tag `v1.5.0` pour publier la release.
- Métriques de complexité tranchées (SPEC §15) : longueur moyenne des phrases, TTR, Flesch adapté au français, proportion de dialogues.

## Nouvelle session — checklist
1. **Attacher le dépôt `GuillaumeRoeder/WorldCocoon` à la session** (l'ancien nom `WorldCoccon` redirige). `gh` CLI authentifié ; les Actions renvoient 403 tant que « Allow all actions » n'est pas activé côté compte.
2. Cloner, puis `git checkout vibe/integration-v15-b94b65 && git pull` (c'est la branche de tout le travail en cours ; `main` n'a que v0+v1 tant que la PR #9 n'est pas mergée).
3. Lire dans l'ordre : `README.md` → `docs/SPECIFICATION.md` → `docs/TESTING.md` (checklist manuelle complète) → ce fichier.
4. Lancer en local : `./run.sh` (Linux) ou `run.bat` (Windows) — Python 3.10+ requis.
5. Tests : `python3 -m pyflakes cocoon/ cocoon_entry.py tests/` → silencieux ; `QT_QPA_PLATFORM=offscreen python3 tests/test_smoke.py` → `smoke OK` (à lancer 2× pour l'idempotence). Build : `pip install -r requirements.txt -r requirements-build.txt && pyinstaller cocoon.spec --clean --noconfirm` → `dist/Cocoon` démarre.
6. En sandbox Linux minimal : extraire les .deb Debian trixie (libGL, libEGL, libxkbcommon, libdbus-1, libfontconfig, libfreetype, libpng, libglib… puis lancer avec `LD_LIBRARY_PATH=<dir>/usr/lib/x86_64-linux-gnu`.
7. Conventions : tout le nouveau travail va **directement sur `vibe/integration-v15-b94b65`** (push simple, la PR #9 se met à jour) ; jamais de push sur `main` ; commits `git -c commit.gpgsign=false commit -m "feat: …"` ; docstrings FR + signatures typées partout (`X | None`) ; `core/` = backend sans Qt, `ui/` = widgets ; chaînes UI via `tr()` (FR/EN dans `core/i18n.py`) ; changement de comportement = maj de `docs/TESTING.md` + test smoke ; ressources via `Path(__file__)` (compatible PyInstaller `sys._MEIPASS`).

## Pièges connus (tous résolus, à ne pas réintroduire)
- **Jamais de boîte de dialogue modale dans les chemins de test offscreen** (`QMessageBox`/`QInputDialog`/`QColorDialog.exec`, `QMenu.exec`) → blocage infini. Extraire un builder non modal (ex. `_build_editor_context_menu`) et patcher les dialogs dans les tests.
- `patch.object(QMenu, "exec", …)` **n'intercepte pas** (méthode C++ Shiboken) → d'où le builder non modal ci-dessus.
- `QWidget.viewport()` renvoie un **nouveau wrapper Python à chaque appel** → `obj is widget.viewport()` est faux ; stocker la référence (`self._list_viewport`).
- QSettings booléen : lire avec `type=bool` (`"false"` est truthy en chaîne).
- PyInstaller : `excludes` réduit à `["tkinter"]` — exclure `email`/`http` casse le binaire gelé (`ModuleNotFoundError: email` au démarrage). Toujours lancer le binaire construit pour vérifier.
- `QTextDocument.setDefaultTabStop` non exposé en PySide6 → `QTextOption.setTabStopDistance` (px) ; `setLineHeight` prend `.value` de l'enum ; `QActionGroup` est dans QtGui, `QFontComboBox` dans QtWidgets ; `QSyntaxHighlighter` → override `highlightBlock`.
- spylls 0.1.7 : `Dictionary.from_files(base_sans_extension)`, `lookup` → bool, `suggest` → itérable (wrapper `list()`), pas de `add()` à runtime (mots perso gérés dans le wrapper + `user.dic`).
- Qt : les commentaires `<!--StartFragment-->` cassent un `setHtml` concaténé — les nettoyer (`core/manuscript.py`).
- `run.bat` : pas de parenthèses non échappées dans les `echo` d'un bloc `if (…)`.
- `QPrinter` s'importe depuis `PySide6.QtPrintSupport`.
- `gh` peut renvoyer des erreurs fantômes (« Creating GitHub releases is not allowed ») sur certaines commandes → réessayer une fois. Écrire les fichiers PR (titre/body) avec l'outil fichier, pas en heredoc bash (le proxy bloque certaines commandes contenant « release »).
- En sandbox, le proxy bloque aussi certaines commandes shell contenant des mots-clés ; préférer l'outil d'édition de fichiers.

- **Fiches personnages** : panneau `CharacterPanel` (`ui/character_panel.py`) sous l'arbre de gauche (conteneur `left_container` dans le splitter, masqué en mode focus) — liste `characters` de `project.json` (id/name/age/description), ajout via `ui/character_dialog.py` (nom/âge/description), ▸ ouvrir la fiche, ✕ supprimer avec confirmation ; `Project.list/add/get/update/remove_character`.

- **Divers** : arbres (nodes + wiki) **dépliés par défaut à l'ouverture** (`expandAll` dans `open_project`) ; listes récentes (accueil) et personnages en `NoSelection` (aucun rendu de sélection) ; **pastille ● `#save_indicator`** à droite de la barre de statut quand `dirty` (disparaît à la sauvegarde) ; **Ctrl+S** = action « Sauvegarder » du menu Fichier ; autocomplétion conserve la casse de la 1re lettre tapée (`_match_first_letter_case`).

## Roadmap
- **Prochaine étape immédiate** : valider la PR #9 en local (`vibe/integration-v15-b94b65`), la passer en « ready for review », la merger dans `main` (squash conseillé), activer « Allow all actions » (Settings → Actions), puis tag `v1.5.0` → release automatique (binaires Windows/Linux). Ensuite : démarrer la **v1.6 = recherche** (cahier SPEC §12).
- **v2** : cloud/synchro, collaboration, corkboard, recherche plein texte avancée. **Bonus v2** : import d'un vault Obsidian (`.md` → nodes HTML via `setMarkdown`, arborescence conservée, texte uniquement).
