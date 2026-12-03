# Consignes de travail — Cocoon (WorldCocoon)

## Branches et merge sur main

- **Toujours créer une branche dédiée pour travailler** : `vibe/<sujet>-3091e2` (ex. `vibe/search-v16-3091e2`), jamais de commit de feature directement sur `main`.
- **Mais merger ensuite directement sur `main`** : ouvrir une PR (draft tant que le travail est en cours), la passer en ready quand c'est testé, puis merger sur `main` (merge commit) et supprimer la branche feature après merge.
- Ne jamais push de force sur `main` ; en cas de réécriture d'historique d'une PR, utiliser `--force-with-lease` sur la branche feature uniquement.

## Conventions de code (rappel)

- Python 3.10+, PySide6 ; docstrings en français, signatures typées (`X | None`) ; `core/` = backend testable hors UI, `ui/` = widgets ; chaînes UI via `tr()` (FR/EN dans `core/i18n.py`).
- Changement de comportement = maj de `docs/TESTING.md` + test dans `tests/test_smoke.py`.
- Tests : `python3 -m pyflakes cocoon/ cocoon_entry.py tests/` (silencieux) puis `QT_QPA_PLATFORM=offscreen python3 tests/test_smoke.py` → `smoke OK` (lancer 2× pour l'idempotence).
- Ne jamais ouvrir de boîte de dialogue modale dans les chemins de test offscreen (`QMessageBox.exec`, `QInputDialog`, `QMenu.exec` bloquent) : les patcher dans les tests.
- Ressources via `Path(__file__)` (compatible PyInstaller `sys._MEIPASS`).

## Releases

- Tag `v*` sur `main` → workflow `.github/workflows/release.yml` build les binaires (`Cocoon-windows-x64.exe`, `Cocoon-linux-x86_64`) et publie la Release GitHub. Préalable côté compte : Settings → Actions → General → « Allow all actions » + Workflow permissions « Read and write ».
