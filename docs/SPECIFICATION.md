# Spécification fonctionnelle — Cocoon (WorldCocoon)

## 1. Vision

Cocoon est un logiciel d'écriture longue, 100 % local, pour Linux et Windows. Chaque projet est un « cocon » : un dossier autonome contenant des fichiers texte lisibles, sans cloud, sans compte, sans lock-in. L'interface est disponible en français et en anglais.

## 2. Modèle de données (le « cocon »)

Un projet est un dossier classique :

```
mon-projet/
  project.json          # métadonnées du projet, arborescence, mini-wiki
  documents/
    <id>.html           # un node = un fichier HTML éditable
```

- Chaque document est stocké en **HTML minimal** produit/consommé nativement par `QTextDocument` (`toHtml()` / `setHtml()`), donc lisible dans n'importe quel navigateur et éditable à la main.
- `project.json` contient : nom du projet, langue, version du format, l'arborescence (nodes imbriqués avec ordre ; chaque node possède un fichier HTML), les notes latérales par node, et le mini-wiki global (catégories → notes).
- Conséquence : le projet reste lisible, diffable et versionnable avec git, même sans Cocoon.

## 3. Écran principal

- **Page d'accueil** (affichée tant qu'aucun projet n'est ouvert) : « Nouveau projet… », « Ouvrir un projet… », liste des **projets récents** (QSettings local, max 10, clic = réouverture directe). Menu Fichier → « Fermer le projet » ramène à cette page.
- **Gauche** : arborescence du projet en **nodes** (chaque node est un fichier éditable, avec enfants possibles), réorganisable par glisser-déposer. Clic droit : ajouter un node (racine, enfant, même niveau), créer un node parent pour la sélection, renommer, supprimer.
- **Centre** : éditeur WYSIWYG.
- **Droite** : panneau latéral avec deux vues (onglets, extensible à l'empilement) :
  - **Notes** : notes associées au node courant ;
  - **Wiki** : mini-wiki global, toujours disponible, organisé en catégories → notes (mini-arborescence latérale : ex. étymologies, noms propres, règles du monde) ; boutons « Nouvelle catégorie » / « Nouvelle note » (crée « Général » si aucune catégorie n'existe). Les actions nécessitant un projet affichent un avertissement si aucun projet n'est ouvert.
- **Bas** : barre de statut avec compteur de mots et de caractères (document courant + total projet).

## 4. Édition WYSIWYG

- Gras, italique, souligné, alignements (gauche/centre/droite/justifié), police, taille, interligne, paragraphes.
- Raccourcis typographiques d'écrivain :
  - taper trois tirets `---` produit automatiquement le tiret cadratin — ;
  - un saut de ligne simple (Entrée) crée un nouveau paragraphe (pas besoin de ligne vide, comportement traitement de texte, pas Markdown).

## 5. Exports du manuscrit

- **PDF** : impression native Qt (`QPrinter` / `QTextDocument.print`).
- **DOCX** : génération via python-docx en parcourant le `QTextDocument`.
- **ODT** : génération du XML OpenDocument (content.xml + styles.xml).
- L'export assemble les documents dans l'ordre de l'arborescence du projet.

## 6. v1 — confort d'écriture

- **Mode sans distraction** : plein écran, seul l'éditeur reste visible.
- **Sons** : bruit de machine à écrire ou de clavier en fond, optionnel, désactivé par défaut (mode silence).
- **Statistiques de complexité** : par document et agrégées sur tout le livre, avec historique de l'évolution. Métriques à définir précisément avant développement (candidats : longueur moyenne des phrases, richesse lexicale type-token, indice de lisibilité adapté au français, proportion de dialogues). Les mesures seront stockées dans le cocon (ex. `stats.json`) pour suivre l'évolution.

## 7. Internationalisation

Interface en français et en anglais (fichiers de traduction Qt, sélecteur de langue dans les préférences).

## 8. Build et distribution

- Packaging **PyInstaller** (onefile) : `.exe` Windows x64, AppImage Linux.
- **GitHub Actions** sur le dépôt : build automatique des deux installateurs à chaque release, publiés dans la page Releases. L'utilisateur télécharge et exécute, aucune tâche manuelle.

## 9. Hors scope de la v0

Cloud, synchronisation, collaboration multi-utilisateurs, corkboard, recherche plein texte avancée, correcteur orthographique intégré (hors correcteur système éventuel), import de projets externes.
