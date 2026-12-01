# Ressources embarquées de Cocoon

Toutes les ressources statiques (non code) vivent ici, chargées via `Path(__file__)` depuis `cocoon/`.
Au packaging PyInstaller (v1.5), embarquer tout le dossier :
`--add-data "cocoon/resources:cocoon/resources"` (Windows) / `--add-data "cocoon/resources:cocoon/resources"` (Linux).

## Organisation

| Dossier | Contenu |
|---|---|
| `logos/` | logo du logiciel (`logo.png`) : bouton d'accueil, icône de fenêtre |
| `icons/` | icônes d'interface additionnelles (SVG/PNG), chargées par `cocoon/ui/icons.py` |
| `images/` | images d'illustration (page d'accueil, aide…) |
| `styles/` | feuilles de style QSS appliquées par thème (`<theme>.qss`), chargées par `cocoon/ui/themes.py` |

Si une ressource manque, le code retombe sur un rendu procédural (ex. : château dessinés en `QPainter` dans `icons.py` si le logo est absent).
