# Tutoriel d'utilisation — Cocoon

Cocoon est un logiciel d'écriture longue **100 % local** (Linux/Windows) : chaque projet est un simple dossier que vous possédez.

## 1. Lancer

- Depuis les sources : `./run.sh` (Linux) ou `run.bat` (Windows) — nécessite Python 3.10+.
- Ou téléchargez l'exécutable de la page **Releases** (`.exe` Windows, binaire Linux) : aucune installation.

## 2. Créer / ouvrir un projet

- **Fichier → Nouveau projet…** : choisissez un dossier racine vide, puis tapez le nom du projet. Un node « Première note » est créé automatiquement.
- **Fichier → Ouvrir un projet…** ou double-clic sur un projet de la liste **« Projets récents »** de l'accueil.
- Le projet = un dossier « cocon » contenant `project.json` + `documents/*.html` : lisible, copiable, versionnable.

## 3. Écrire

- **Clic droit dans l'arbre de gauche** : ajouter un node (racine / enfant / même niveau), renommer, supprimer (→ corbeille en bas de l'arbre), créer un node parent pour une sélection, glisser-déposer pour réorganiser. Les arbres sont **dépliés par défaut** à l'ouverture.
- Cliquez sur un node pour l'ouvrir dans l'éditeur central (WYSIWYG) : gras/italique/souligné (Ctrl+B/I/U), alignements (Ctrl+L/E/R/J), police, taille, couleur, paragraphes (menu ¶).
- `---` → tiret cadratin — automatiquement. **Entrée** = nouveau paragraphe (avec retrait manuscrit par défaut).
- **Autocomplétion** : dès 2 lettres tapées, un popup propose des mots (**glossaire uniquement** : un mot supprimé du glossaire n'est plus proposé) ; ↑/↓ + Entrée/Tab pour insérer (la 1re lettre garde votre casse), Échap ferme. **Élisions** type « l' », « d' », « qu' » : « l'ar » complète en « l'arbre » (seul le texte après l'apostrophe est remplacé ; le seuil de 2 lettres compte après l'apostrophe, donc « l' » seul n'ouvre rien). Glossaire éditable dans l'onglet **Mots** du panneau droit — **les mots du glossaire sont ignorés par le correcteur** (jamais soulignés en rouge).
- **Correcteur** : fautes soulignées en rouge, suggestions au clic droit (orthographe + **confusions fréquentes** type a/à, sa/ça, ou/où avec indice), « ajouter au dictionnaire » (FR/EN, choix dans Affichage).
- **Gestion des pastilles** aussi dans le menu **Projet → Gérer les pastilles…** (pas besoin du clic droit sur un node).

## 4. Autour du texte

- **Panneau droit** : onglet **Notes** (du node courant) et **Wiki** (mini-wiki en wikinodes, rich text, flèche ◂/▸ pour replier l'arbre).
- **Panneau « Personnages » sous l'arbre de gauche** : bouton « Ajouter un personnage… » → fiche (nom, âge, description, **pastille** choisie dans la fiche) ; **clic droit sur une ligne** pour poser/retirer une pastille (pastille colorée affichée à côté du nom) ; ▸ rouvre la fiche, ✕ supprime (avec confirmation).
- **Statistiques** (Affichage → Statistiques…) : mots, lisibilité, etc. + historique.
- **Mode sans distraction** : F11 (plein écran, Échap pour sortir). Thèmes clair/sombre/sépia/océan/forêt dans Affichage.

## 5. Sauvegarder, backups

- **Ctrl+S** = sauvegarder. La barre de statut indique « dynamique » (auto) ou « contrôlée » ; en mode contrôlé, la **pastille ● orange** à droite signale un projet non sauvegardé (elle disparaît à la sauvegarde).
- **Backup** (bouton en barre de statut) : fige le projet dans `backups/` ; « Ouvrir un backup » / « Gérer les backups… » dans le menu Fichier.

## 6. Rechercher et remplacer

- **Ctrl+F** dans l'éditeur : barre flottante en bas à droite, pré-remplie avec le mot sous le curseur. Toutes les occurrences sont surlignées, la courante en orange ; **▲/▼** (ou Entrée) navigue, le compteur affiche « x/y », **Aa** respecte la casse, **Échap** ferme. Flèche ▸ pour déplier le remplacement : champ « remplacer par » + **Remplacer** / **Tout remplacer**.
- **Ctrl+Maj+F** : panneau de recherche au-dessus de l'arbre des nodes. Les résultats (« node (nb) — extrait ») se cliquent pour ouvrir le node. Champ « remplacer par » + **Tout remplacer** modifie tous les documents du projet.
- **Wiki** : champ de recherche au-dessus de l'arbre wiki, résultats cliquables dans les contenus des wikinodes.

## 7. Exporter

- **Exporter** : PDF, ODT ou DOCX du manuscrit complet (titres = chapitres).

## 8. Transférer un projet

Copiez simplement le dossier du cocon sur une autre machine (ou une clé USB) et rouvrez-le : tout est dans le dossier.

## 9. Board visuel (mood board, carte)

- Bouton **🗺 en haut à droite** de la barre de menu (grisé sans projet) → fenêtre du **board** : glissez-déposez des images depuis l'explorateur, ou **Ajouter une image…** (sélection multiple).
- Les images sont copiées dans `board/` du dossier projet et leurs positions dans `project.json` : déplacez-les à la souris, **redimensionnez-les à la poignée** (carré blanc en bas à droite de la sélection), **clic droit / Suppr** pour supprimer, molette pour zoomer, fond uni ou quadrillé.
- **Ajouter un texte…** (icône T) : bloc de texte éditable au **double-clic**, déplaçable, supprimable (clic droit / Suppr).
- **Ajouter un cadre…** (icône cadre) ou touche **G** avec des images sélectionnées : encadrement avec **titre** (éditable au **double-clic** directement sur le titre), **couleur** et **pointillé** au choix — sélectionnez le cadre, la barre d'outils affiche un **color picker**, un **combo pleine/pointillé avec icônes** et la **taille du titre** (clic droit aussi possible) ; déplacer le cadre déplace les images qu'il contient, et glisser une image dans un cadre l'y regroupe (le cadre s'ajuste).
- **Alt + clic glissé** : se déplacer dans le canvas (pan).

## 10. À venir


Un bug ? Ouvrez une issue sur le dépôt GitHub. Checklist détaillée : [TESTING.md](TESTING.md).
