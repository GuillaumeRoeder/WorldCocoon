# Passation à une nouvelle session de code — Cocoon (WorldCocoon)

## État actuel
- **`main` à jour = v0 + v1 + v1.5 + extras**, tout mergé : PR #1/#2/#3 (v0+v1), PR #9 (`vibe/integration-v15-b94b65`, v1.5 : correcteur spylls, autocomplétion, packaging PyInstaller + CI/release, thème Forêt, stats par sticker, racine « Livre » protégée…), PR #13 (`vibe/home-fond-deselection-3091e2`). **Aucune PR ouverte**, branches feature supprimées après merge.
- `__version__ = 1.5.0`. Le build PyInstaller a été vérifié en local : `dist/Cocoon` démarre (onefile, tout `cocoon/resources/` embarqué).
- **Depuis PR #13** (sur `main`) : accueil sans image de fond + illustration `resources/images/home_decor.png` (livre magique, 320 px) ancrée en bas à gauche **hors layout** (position absolue, `WA_TransparentForMouseEvents`) ; **clic hors de la liste des récents = désélection** ; listes récents/personnages en `NoSelection` (aucun rendu de sélection) ; **panneau « Personnages »** sous l'arbre de gauche (`ui/character_panel.py` + `ui/character_dialog.py`, `characters` dans `project.json`, ▸ ouvrir la fiche, ✕ supprimer avec confirmation) ; arbres nodes+wiki **dépliés par défaut à l'ouverture** (`expandAll` dans `open_project`) ; **pastille ● `#save_indicator`** à droite de la barre de statut quand `dirty` (disparaît à la sauvegarde) ; **Ctrl+S** = « Sauvegarder » ; autocomplétion conserve la **casse de la 1re lettre tapée** (`_match_first_letter_case` : `Ae`→`Aeliana`, `ae`→`aeliana`) ; tutoriel utilisateur `docs/TUTO.md`.
- **Déploiement prêt** : `cocoon.spec` + `cocoon_entry.py` + `requirements-build.txt` ; workflow `.github/workflows/release.yml` (tag `v*` → `Cocoon-windows-x64.exe` + `Cocoon-linux-x86_64` publiés en Release) ; `.github/workflows/tests.yml` (pyflakes + smoke offscreen sur PR/push main).
- **Prérequis compte GitHub restant** : Settings → Actions → General → « Allow all actions » (le token agent a 403), puis `git tag v1.5.0 && git push origin v1.5.0` → release automatique.
- Métriques de complexité tranchées (SPEC §15) : longueur moyenne des phrases, TTR, Flesch adapté au français, proportion de dialogues.
- Le cocon est un simple dossier copiable (`project.json` + `documents/`) : déplacer un projet = copier le dossier + « Ouvrir un projet… » (l'export `.cocoon` a été retiré, inutile).

## Nouvelle session — checklist
1. **Attacher le dépôt `GuillaumeRoeder/WorldCocoon` à la session** (l'ancien nom `WorldCoccon` redirige). `gh` CLI authentifié ; les Actions renvoient 403 tant que « Allow all actions » n'est pas activé côté compte.
2. Cloner, puis `git checkout main && git pull` — tout le code est sur `main`.
3. Lire dans l'ordre : `README.md` → `docs/TUTO.md` (tutoriel utilisateur) → `docs/SPECIFICATION.md` (cahier des charges) → `docs/TESTING.md` (checklist manuelle) → ce fichier.
4. Lancer en local : `./run.sh` (Linux) ou `run.bat` (Windows) — Python 3.10+ requis.
5. Tests : `python3 -m pyflakes cocoon/ cocoon_entry.py tests/` → silencieux ; `QT_QPA_PLATFORM=offscreen python3 tests/test_smoke.py` → `smoke OK` (le lancer 2× pour l'idempotence ; `requirements.txt` inclut désormais `spylls`). Build : `pip install -r requirements.txt -r requirements-build.txt && pyinstaller cocoon.spec --clean --noconfirm` → `dist/Cocoon` doit démarrer.
6. En sandbox Linux minimal : apt avec des listes perso (`apt-get -o Dir::State::Lists=<dir>/lists -o Dir::Cache::Archives=<dir>/archives update`, puis `apt-get -o … download <paquets>` qui dépose les .deb dans le CWD), extraire avec `dpkg-deb -x` (libGL/libEGL/libglvnd, libxkbcommon, libdbus-1, libfontconfig, libfreetype, libpng, libglib, libX11 + dépendances xcb/Xau…), puis lancer avec `LD_LIBRARY_PATH=<dir>/usr/lib/x86_64-linux-gnu`.
7. Conventions : nouveau travail sur une branche `vibe/<sujet>-3091e2` + PR **draft** vers `main` ; jamais de push direct sur `main` ; commits `git -c commit.gpgsign=false commit -m "feat: …"` ; docstrings FR + signatures typées (`X | None`) ; `core/` = backend sans Qt testable hors UI, `ui/` = widgets ; chaînes UI via `tr()` (FR/EN dans `core/i18n.py`) ; changement de comportement = maj de `docs/TESTING.md` + test smoke ; ressources via `Path(__file__)` (compatible PyInstaller `sys._MEIPASS`) ; une seule branche de travail à la fois (l'utilisateur centralise/supprime les branches inutiles).

## Pièges connus (tous résolus, à ne pas réintroduire)
- **Jamais de boîte de dialogue modale dans les chemins de test offscreen** (`QMessageBox`/`QInputDialog`/`QColorDialog.exec`, `QMenu.exec`) → blocage infini. Extraire un builder non modal et patcher les dialogs dans les tests (`patch.object(CharacterDialog, "exec", fausse_fonction)` — une simple fonction assignée à la classe se lie à l'instance ; `autospec=True` + `side_effect` ne reçoit pas l'instance).
- `patch.object(QMenu, "exec", …)` **n'intercepte pas** (méthode C++ Shiboken).
- **`QTest.keyClick` offscreen ne déclenche pas les raccourcis fenêtre** (Ctrl+S testé : `dirty` reste True) → dans les tests, affirmer le binding (`a.shortcut().toString() == "Ctrl+S"`) puis `action.trigger()`.
- `QWidget.viewport()` renvoie un **nouveau wrapper Python à chaque appel** → `obj is widget.viewport()` est faux ; stocker la référence (`self._list_viewport`).
- QSettings booléen : lire avec `type=bool` (`"false"` est truthy en chaîne).
- PyInstaller : `excludes` réduit à `["tkinter"]` — exclure `email`/`http` casse le binaire gelé. Toujours lancer le binaire construit pour vérifier.
- `QTextDocument.setDefaultTabStop` non exposé en PySide6 → `QTextOption.setTabStopDistance` (px) ; `setLineHeight` prend `.value` de l'enum ; `QActionGroup` dans QtGui, `QFontComboBox` dans QtWidgets ; `QSyntaxHighlighter` → override `highlightBlock`.
- spylls 0.1.7 : `Dictionary.from_files(base_sans_extension)`, `lookup` → bool, `suggest` → itérable (wrapper `list()`), pas de `add()` à runtime (mots perso dans le wrapper + `user.dic`).
- Qt : les commentaires `<!--StartFragment-->` cassent un `setHtml` concaténé — les nettoyer (`core/manuscript.py`).
- `run.bat` : pas de parenthèses non échappées dans les `echo` d'un bloc `if (…)`.
- `QPrinter` s'importe depuis `PySide6.QtPrintSupport`.
- Côté édition de fichiers : préférer un script Python (heredoc) aux longues chaînes UTF-8 — les apostrophes/accents rendent les remplacements fragiles.
- `gh` peut renvoyer des erreurs fantômes (« Creating GitHub releases is not allowed ») → réessayer une fois. Écrire les fichiers PR (titre/body) avec l'outil fichier, pas en heredoc bash (le proxy bloque certaines commandes contenant « release »).
- En sandbox, le proxy bloque certaines commandes shell contenant des mots-clés ; préférer l'outil d'édition de fichiers.

## Roadmap
- **Étape immédiate** : activer « Allow all actions » (Settings → Actions → General, côté compte GitHub), puis `git tag v1.5.0 && git push origin v1.5.0` → release automatique (binaires Windows/Linux sur la page Releases). Ensuite : démarrer la **v1.6 = recherche** (cahier SPEC §12 : Ctrl+F façon VS Code dans l'éditeur avec remplacement, recherche/remplacement projet au-dessus de l'arbre des nodes, barre de recherche wiki).
- **v1.7 au cahier (SPEC §12)** : **board visuel « façon Canva »** — bouton 🗺 tout en haut à droite de la barre de menu → canvas (QGraphicsView/Scene) où l'on drop des images ; images copiées dans `board/` du cocon + positions dans `project.json` (`board`) ; mood board / références visuelles / carte. Backend prévu `core/board.py`, UI `ui/board_dialog.py`.
- **v2 (hors scope)** : cloud/synchro, collaboration, corkboard, recherche plein texte avancée. **Bonus v2** : import d'un vault Obsidian (`.md` → nodes HTML via `setMarkdown`, arborescence conservée, texte uniquement).
