# Roadmap — Cocoon v2

Fonctionnalités prévues après la v1.9.2, découpées en phases. Phase 1 réalisée (branche `vibe/glossary-v2-fd5c8b`, PR #34).

## Phase 1 — Glossaire v2 : modèle de données ✅ (fait)

- `glossary` dans `project.json` : liste de chaînes → entrées `{"term", "description"}` (description optionnelle, termes multi-mots autorisés).
- Migration à la volée à la lecture des cocons existants ; forme normalisée persistée à la prochaine modification.
- Onglet Glossaire : champ « Description du terme (optionnelle) » sous la liste, persisté à l'édition.
- `get_glossary()` conservé (termes seuls) : autocomplétion et correcteur inchangés.

## Phase 2 — Tooltip glossaire dans l'éditeur ✅ (fait)

- Survol d'un terme du glossaire → tooltip « **terme en gras** : description » (terme multi-mots = plus long match autour du curseur) ; sur zone commentée : commentaire **puis définition en dessous** dans le même tooltip.
- **Un seul QLabel partagé avec le tooltip de commentaire**, délai anti-clignotement (350 ms), masquage sur frappe / sortie du viewport / popup d'autocomplétion ouverte.
- **Termes du glossaire colorés en bleu dans l'éditeur** (`GlossaryHighlighter`), par autocomplétion ou non.

## Phase 3 — Export du glossaire en document dictionnaire ✅ (fait)

- `core/exporters.py` : `build_glossary_document(entries)` (titre « Glossaire » en vedette, terme en gras par entrée, « : description » si présente) réutilisé par les trois exporteurs PDF/DOCX/ODT existants.
- Menu **Exporter → « Exporter le glossaire… »** avec sélecteur de format ; entrées triées alphabétiquement (insensible à la casse).

## Phase 4 — Chat IA intégré (Mistral) ✅ (fait)

- Onglet **« Chat IA »** en bas du panneau droit, à côté du glossaire.

- Provider Mistral uniquement pour l'instant (endpoint + modèle + clé configurables, structure prête pour d'autres fournisseurs).
- **Clé API jamais dans le cocon** : trousseau système (keyring) si disponible, sinon fichier hors cocon (`~/.config/cocoon/keys.json`, indexé par chemin de projet).
- Panneau chat en bas à droite, à côté de l'onglet Glossaire ; **grisé si clé absente, invalide ou non fonctionnelle** (test de connexion), indicateur d'état.
- **Historique éphémère** : en mémoire uniquement, fermer le projet ferme la session, « nouvelle session » efface la précédente. Aucune persistance disque.

## Phase 5 — Intégration et release

- Tests de non-régression, maj README/SPECIFICATION, bump de version, builds PyInstaller Linux + Windows via la CI.
- **Doc utilisateur complète et embarquée** ✅ (fait) : `cocoon/resources/user_guide.md` (FR) / `user_guide_en.md` (EN), 15 sections, accessible dans l'app via **Aide → Manuel utilisateur… (F1)** ; `docs/TUTO.md` pointe vers ces fichiers. À compléter avec le chat IA quand la Phase 4 sera faite.
- **Règle de process** : le manuel (`user_guide.md` / `user_guide_en.md`) est **toujours mis à jour dans la même branche/PR qui part sur `main` avec la release** — aucune fonctionnalité ne merge sans sa section dans le guide (FR + EN).
- **Fix plein écran + mode concentration** ✅ (fait) : Échap quitte le mode concentration mais **conserve le plein écran** si la fenêtre y était avant d'y entrer.

## Backlog / quick wins

- [x] **Titres des actions des menus contextuels trop longs, coupés à la fin** ✅ (fait) : libellés raccourcis (« Nettoyer le texte… », « Créer un parent ») **et** `fit_menu_to_actions()` élargit chaque menu contextuel (éditeur, arbre, vrac, glossaire) à la longueur de son plus long titre d'action.
- [ ] **Vrac : arborescence trop large qui écrase la zone de texte** : au démarrage, l'arbre du vrac (`vrac_splitter`) devrait occuper une colonne **plus fine** pour laisser plus de place à l'éditeur de droite.
