# Passation à une nouvelle session de code — Cocoon (WorldCocoon)

## État actuel
- v0 finalisée (1.0.0) sur `main` (PR #1 mergée).
- **v1 FAITE et mergée** (PR #2, `vibe/v1-writing-comfort-b94b65`) + PR #3 (`vibe/font-choice-b94b65`) : mode sans distraction (F11), sons de machine à écrire optionnels, stats de complexité + historique `stats.json`, barre de formatage commune + couleur + alignements/paragraphe (tabulation manuscrit 1,25 cm réglable, Entrée avec tab optionnelle), polices preset manuscrit + sélecteur recherchable (Times New Roman par défaut), options du projet, slider de chaleur de page, thèmes clair/sombre/sépia/océan (QPalette + QSS dans `cocoon/resources/styles/`), barres d'outils **cachées** quand aucun node/wikinode sélectionné, onglet Wiki repliable (◂/▸), dossier `cocoon/resources/` structuré, docstrings FR + signatures typées sur tout `cocoon/`.
- **v1.5 en cours** : PR #4 CI GitHub Actions (draft), PR #5 export/import `.cocoon` (draft, `vibe/transfer-b94b65`), PR #6 correcteur spylls (draft, `vibe/spellcheck-b94b65`), branche courante `vibe/autocomplete-b94b65` = **autocomplétion FAITE** (voir roadmap ci-dessous) ; reste : packaging PyInstaller + workflow release.
- Métriques de complexité tranchées (SPEC §15) : longueur moyenne des phrases, type-token ratio, Flesch adapté au français (syllabes FR), proportion de dialogues.
- **Piège QSettings** : un booléen persisté se relit en chaîne (`"false"` est truthy) → toujours lire avec `type=bool` (voir `core/sound.py`).
- v0 finalisée (version `1.0.0`) sur la branche `vibe/cocoon-scaffold-b94b65`, PR #1 (ready for review) : https://github.com/GuillaumeRoeder/WorldCocoon/pull/1
- `main` = cadrage (README, cahier des charges, .gitignore).
- **Fusion manuelle requise** (le merge via CLI est bloqué dans le sandbox agent : « Merging pull requests via CLI is not allowed ») : ouvrir la PR #1 → « Ready for review » → « Merge pull request » (squash conseillé). Ensuite `main` contient la v0 ; la branche `vibe/...` peut être supprimée.

## Nouvelle session — checklist
1. **Attacher le dépôt `GuillaumeRoeder/WorldCocoon` à la session** (liste des repos autorisés ; sinon les push sont refusés avec « not in this session »). L'ancien nom `WorldCoccon` redirige automatiquement.
2. Cloner le dépôt, `git checkout main && git pull` (après merge de la PR #1) — ou reprendre la branche `vibe/...` si la PR n'est pas encore mergée.
3. Lire dans l'ordre : `README.md` → `docs/SPECIFICATION.md` (cahier des charges) → `docs/TESTING.md`.
4. Lancer en local : `./run.sh` (Linux) ou `run.bat` (Windows) — nécessite **Python 3.10+** (sur Windows, `py -3.14`…`py -3.10` sont sondés automatiquement ; garder 3.8 comme `python` par défaut est OK).
5. Tests : `QT_QPA_PLATFORM=offscreen python3 tests/test_smoke.py` → doit afficher `smoke OK`. Lint : `python3 -m pyflakes cocoon/ tests/` → silencieux.
6. En sandbox Linux minimal, PySide6 a besoin de libs système absentes (libGL, libEGL, libxkbcommon, libdbus-1, libfontconfig, libfreetype, libpng, libX11…) : télécharger les .deb Debian (trixie) et les extraire dans un dossier local, puis lancer avec `LD_LIBRARY_PATH=<dir>/usr/lib/x86_64-linux-gnu`.
7. Conventions : branche `vibe/<sujet>-b94b65` + PR **draft** vers `main` ; jamais de push direct sur `main` ; commits avec `git -c commit.gpgsign=false commit …` (signature cassée dans le sandbox) ; pas de secrets dans le dépôt ; chaînes UI via `tr()` ; changements de comportement = maj de `docs/TESTING.md` + test smoke.

## Pièges connus
- Ne jamais ouvrir de boîte de dialogue modale (`QMessageBox`, `QInputDialog`) dans un chemin appelé par les tests offscreen : blocage infini. Les réserver aux actions utilisateur directes.
- `run.bat` : pas de parenthèses non échappées dans les `echo` à l'intérieur d'un bloc `if (…)` (sinon « était inattendu »).
- `QPrinter` s'importe depuis `PySide6.QtPrintSupport`, pas `QtGui`.
- Qt : les commentaires `<!--StartFragment-->` cassent un `setHtml` concaténé — les nettoyer (voir `core/manuscript.py`).

## Roadmap
- **v1** : mode sans distraction plein écran ; sons de machine à écrire/clavier optionnels (silence par défaut) ; statistiques de complexité par node et projet avec historique (métriques à définir AVANT codage) ; compteur total projet en barre de statut ; **mise en forme v1** : couleur de texte dans les nodes + barre d'outils (gras/italique/souligné/taille/couleur) pour l'éditeur de nodes **et** le wiki (notes wiki en rich text HTML) ; **options du projet** (renommer le projet via « Options du projet ») ; **slider de chaleur** en bas de l'éditeur (page blanc → orange soir, persisté par projet) ; **thèmes d'UI** clair / sombre / plusieurs palettes.
- **v1.5** : packaging PyInstaller (`.exe` Windows + AppImage Linux, `--add-data` sur tout `cocoon/resources/`) + workflow GitHub Actions → Releases ; **correcteur orthographique local FAIT** (`vibe/spellcheck-b94b65` : spylls + dicts embarqués `resources/dicts/` — fr_FR Dicollecte MPL par défaut, en_US/en_GB optionnels ; QSyntaxHighlighter, suggestions clic droit, `user.dic` par projet, `spell_lang` dans project.json) ; **export/import de projet FAIT** (`vibe/transfer-b94b65` : archive `.cocoon` zip, Fichier → Exporter/Importer, `core/transfer.py`, anti zip-slip, testé en round-trip) ; **autocomplétion FAITE** (`vibe/autocomplete-b94b65` : onglet « Mots » sous Notes/Wiki, `glossary` dans project.json, `core/prefs.py` pour activation + seuil, `ui/autocomplete.py` = popup QListWidget ; dès 2 lettres par défaut, sources = glossaire + mots du manuscrit fréquents, ↑/↓/Entrée/Tab/Échap, seuil 1–5 dans Options du projet, case « Autocomplétion » dans Affichage). Prérequis compte GitHub : Settings → Actions → General → « Allow all actions » (le token agent ne peut pas le modifier, 403).
- **v2** : hors scope — cloud/synchro, collaboration, corkboard, recherche avancée, correcteur intégré. **Bonus v2** : import d'un vault Obsidian (`.md` → nodes HTML via `setMarkdown`, arborescence conservée, texte uniquement).
