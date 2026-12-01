# Checklist de test — v0 de Cocoon

Prérequis : **Python 3.10+** (voir README). Si un venv `.venv` cassé existe déjà, supprimez-le avant de relancer `run.sh` / `run.bat`.

Lancer l'application depuis les sources (voir README, section « Tester la v0 en local »), puis :

**Fichier → Projet de démonstration…** et choisir un dossier vide → un projet exemple est créé.

## À vérifier

- [ ] L'arborescence à gauche montre le dossier « Acte I » et ses deux chapitres
- [ ] Cliquer sur un chapitre l'ouvre dans l'éditeur central (contenu visible)
- [ ] Mise en forme WYSIWYG : sélectionner du texte, `Ctrl+B` gras, `Ctrl+I` italique, `Ctrl+U` souligné, changer la police/taille dans la barre d'outils implicite (ou menu Format si présent), aligner à droite/centrer/justifier
- [ ] Taper `---` (trois tirets) → remplacé automatiquement par un tiret cadratin —
- [ ] Appuyer sur Entrée → nouveau paragraphe immédiat (pas besoin de ligne vide)
- [ ] Panneau droit, onglet **Notes** : la note du chapitre 1 est visible et éditable
- [ ] Panneau droit, onglet **Wiki** : catégorie « Noms propres » → note « Aeliana » éditable
- [ ] Barre de statut en bas : compteur de mots et de caractères qui évolue en tapant
- [ ] Clic droit dans l'arborescence : nouveau dossier / nouveau document / renommer / supprimer
- [ ] Glisser-déposer un chapitre pour changer l'ordre → fermer et rouvrir le projet → l'ordre est conservé
- [ ] Changer de document → le contenu précédent est bien sauvegardé (fichier `documents/<id>.html` modifié sur disque)
- [ ] Menu **Exporter** : PDF, ODT et DOCX → les trois fichiers se génèrent et s'ouvrent (Lecteur PDF, LibreOffice, Word)
- [ ] Menu **Langue** : passer en English → toute l'interface passe en anglais (redémarrer si besoin)
- [ ] Le dossier du projet contient bien `project.json` + `documents/*.html`, lisibles dans un navigateur/éditeur de texte

## Signaler un bug

Ouvrir une issue sur le dépôt GitHub (titre court, étapes pour reproduire, comportement attendu vs observé).
