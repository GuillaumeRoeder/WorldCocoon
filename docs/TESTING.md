# Checklist de test — v0 de Cocoon

Prérequis : **Python 3.10+** (voir README). Si un venv `.venv` cassé existe déjà, supprimez-le avant de relancer `run.sh` / `run.bat`.

Lancer l'application depuis les sources (voir README, section « Tester la v0 en local »), puis :

**Fichier → Nouveau projet…** et choisir un dossier vide → un projet vierge est créé ; ajouter ensuite des nodes par clic droit dans l'arborescence.

## À vérifier

- [ ] Au lancement sans projet : page d'accueil avec « Nouveau projet… », « Ouvrir un projet… » et « Projets récents »
- [ ] Créer un projet depuis la page d'accueil → l'éditeur s'ouvre, le projet rejoint « Projets récents » **et un node « Première note » existe déjà dans l'arborescence**
- [ ] **Double-clic** sur une ligne de « Projets récents » → le projet se rouvre
- [ ] **Clic droit** sur une ligne de « Projets récents » → « Supprimer ce projet… » → popup de confirmation (Non par défaut) ; si Oui, le dossier du projet est supprimé du disque et la ligne disparaît des récents ; si Non, rien ne change
- [ ] **Bouton château** (coin supérieur gauche de la barre de menu) → retour à la page d'accueil ; si des modifications non sauvegardées existent (mode contrôlé), popup Sauvegarder / Ignorer / Annuler ; depuis un backup chargé, seul le double popup de confirmation s'affiche (pas de doublon)
- [ ] L'arborescence à gauche montre les nodes (chaque node = un fichier éditable)
- [ ] Cliquer sur un node l'ouvre dans l'éditeur central (contenu visible)
- [ ] Mise en forme WYSIWYG : sélectionner du texte, `Ctrl+B` gras, `Ctrl+I` italique, `Ctrl+U` souligné, changer la police/taille dans la barre d'outils implicite (ou menu Format si présent), aligner à droite/centrer/justifier
- [ ] Taper `---` (trois tirets) → remplacé automatiquement par un tiret cadratin —
- [ ] Appuyer sur Entrée → nouveau paragraphe immédiat (pas besoin de ligne vide)
- [ ] Panneau droit, onglet **Notes** : la note du node courant est éditable et persiste au rechargement
- [ ] Panneau droit, onglet **Wiki** : **clic droit** (zone vide → wikinode racine ; sur un wikinode → enfant / même niveau) ajoute des wikinodes ; renommer / supprimer disponibles au clic droit ; la note reste éditable après rechargement du projet ; **pas de stickers** dans le wiki ; **corbeille en bas** de l'arbre wiki (clic droit → « Vider la corbeille »)
- [ ] Sans projet ouvert, les boutons et menus affichent un avertissement au lieu de ne rien faire
- [ ] Barre de statut : radios « dynamique / contrôlée » ; en mode « contrôlée », taper du texte n'écrit rien sur disque (indicateur « non sauvegardé »), puis Fichier → Sauvegarder (Ctrl+S) écrit tout ; le mode est mémorisé dans le projet (`project.json`) : fermer/rouvrir conserve le mode, et un nouveau projet démarre en « dynamique »
- [ ] Bouton « Backup » (barre de statut) : fige le projet dans `backups/` ; Fichier → « Ouvrir un backup » liste les backups ; « Gérer les backups… » ouvre le gestionnaire (clic droit = écraser / supprimer un backup)
- [ ] Page d'accueil : chaque ligne de « Projets récents » a un label **« Backups »** puis un bouton **▸ aligné à droite** (grisé si le projet n'a aucun backup) → clic → menu des backups du projet → choisir un backup = le freeze s'ouvre **en mémoire** par-dessus le projet : rien n'est écrit sur disque ; fermer sans sauvegarder → rouvrir le projet retrouve l'ancienne dernière sauvegarde ; sauvegarder ensuite (double popup) en fait la nouvelle dernière sauvegarde ; le backup reste conservé tel quel
- [ ] Projet ouvert depuis un backup, puis première sauvegarde (dynamique ou Ctrl+S) → double popup (« écraser la dernière sauvegarde du projet ? » puis « Tu es sûr ? ») ; Non = rien n'est écrit (et plus de popup) ; Oui/Oui = écrit dans le projet, le backup inchangé
- [ ] « Gérer les backups… » → « Nouveau projet depuis ce backup… » → dossier vide → nouveau projet ouvert avec le contenu du backup comme état initial
- [ ] Barre de statut en bas : compteur de mots et de caractères qui évolue en tapant
- [ ] Clic droit dans l'arborescence (zone vide) : ajouter un node racine
- [ ] Clic droit sur un node : ajouter un node enfant, ajouter un node au même niveau, renommer, **supprimer (le node part dans la corbeille en bas de l'arbre)**
- [ ] **Corbeille** en bas de l'arbre : suppression par clic droit sur un node → « Supprimer » (sélection multiple → toute la sélection part en corbeille) ; clic droit sur la corbeille → « Vider la corbeille » ; cliquer sur un node dans la corbeille ne l'ouvre pas
- [ ] Clic droit → ajouter un node, puis valider un nom **vide ou uniquement des espaces** → aucun node n'est créé (idem wikinode et renommage)
- [ ] Sélectionner plusieurs nodes puis clic droit → « créer un node parent pour la sélection » → les nodes sélectionnées passent sous le nouveau node parent
- [ ] Clic droit sur un node → « Sticker ▸ » → « Gérer les stickers… » → « Ajouter une couleur… » (sélecteur de couleur + nom) → retour au sous-menu Sticker → choisir la couleur : coche sur l'action active + pastille colorée sur le titre du node dans l'arbre ; « Aucun sticker » retire la pastille
- [ ] Dans « Gérer les stickers… », clic droit sur un sticker → « Supprimer ce sticker » → il disparaît de la liste ET de tous les nodes qui l'avaient
- [ ] Glisser-déposer un node pour changer l'ordre → fermer et rouvrir le projet → l'ordre est conservé
- [ ] Changer de document → le contenu précédent est bien sauvegardé (fichier `documents/<id>.html` modifié sur disque)
- [ ] Menu **Exporter** : PDF, ODT et DOCX → les trois fichiers se génèrent et s'ouvrent (Lecteur PDF, LibreOffice, Word)
- [ ] Menu **Langue** : passer en English → toute l'interface passe en anglais (redémarrer si besoin)
- [ ] Le dossier du projet contient bien `project.json` + `documents/*.html`, lisibles dans un navigateur/éditeur de texte

## Signaler un bug

Ouvrir une issue sur le dépôt GitHub (titre court, étapes pour reproduire, comportement attendu vs observé).
