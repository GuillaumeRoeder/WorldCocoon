# Roadmap — Cocoon v2

Fonctionnalités prévues après la v1.9.2, découpées en phases. Phase 1 réalisée (branche `vibe/glossary-v2-fd5c8b`, PR #34).

## Phase 1 — Glossaire v2 : modèle de données ✅ (fait)

- `glossary` dans `project.json` : liste de chaînes → entrées `{"term", "description"}` (description optionnelle, termes multi-mots autorisés).
- Migration à la volée à la lecture des cocons existants ; forme normalisée persistée à la prochaine modification.
- Onglet Glossaire : champ « Description du terme (optionnelle) » sous la liste, persisté à l'édition.
- `get_glossary()` conservé (termes seuls) : autocomplétion et correcteur inchangés.

## Phase 2 — Tooltip glossaire dans l'éditeur

- Survol d'un terme du glossaire → tooltip avec sa description (terme multi-mots = plus long match autour du curseur).
- **Un seul QLabel partagé avec le tooltip de commentaire** : priorité **commentaire > glossaire**, délai anti-clignotement (~300-400 ms), masquage sur frappe / scroll / changement de document / popup d'autocomplétion ouverte.
- Option : surlignage discret des termes du glossaire dans le texte (désactivable).

## Phase 3 — Export du glossaire en document dictionnaire

- `core/exporters.py` : `export_glossary_pdf/docx/odt` (réutilise la pipeline existante) — entrées triées alphabétiquement (insensible à la casse), terme en vedette, description en dessous, termes sans description affichés seuls.
- Menu « Exporter le glossaire… » à côté de l'export manuscrit, sélecteur de format.

## Phase 4 — Chat IA intégré (Mistral)

- Provider Mistral uniquement pour l'instant (endpoint + modèle + clé configurables, structure prête pour d'autres fournisseurs).
- **Clé API jamais dans le cocon** : trousseau système (keyring) si disponible, sinon fichier hors cocon (`~/.config/cocoon/keys.json`, indexé par chemin de projet).
- Panneau chat en bas à droite, à côté de l'onglet Glossaire ; **grisé si clé absente, invalide ou non fonctionnelle** (test de connexion), indicateur d'état.
- **Historique éphémère** : en mémoire uniquement, fermer le projet ferme la session, « nouvelle session » efface la précédente. Aucune persistance disque.

## Phase 5 — Intégration et release

- Tests de non-régression, maj README/SPECIFICATION, bump de version, builds PyInstaller Linux + Windows via la CI.

## Backlog / quick wins

- [ ] **Titres des actions des menus contextuels trop longs, coupés à la fin** : raccourcir les libellés des actions des menus clic droit (arbre, éditeur, glossaire, etc.) ou activer l'elide au milieu / widen les menus, pour que l'action reste lisible en entier.
