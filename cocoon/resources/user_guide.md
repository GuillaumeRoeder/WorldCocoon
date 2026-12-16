# Manuel utilisateur — Cocoon

Cocoon est un logiciel d'écriture longue façon Scrivener, **100 % local** : chaque projet est un simple dossier (le « cocon ») que vous possédez entièrement — copiable, versionnable, sans cloud ni abonnement. Disponible sur **Linux et Windows**.

## 1. Lancer Cocoon

- Ouvrez Cocoon : la **page d'accueil** s'affiche (bouton château dans la barre de menu pour y revenir à tout moment). Sur l'accueil, seuls restent visibles les menus utiles sans projet : **Fichier, Langue, Affichage (thèmes), Aide** — Projet, IA, Exporter, Son et Cloud apparaissent à l'ouverture d'un projet.
- **Créer un projet** : choisissez d'abord un dossier racine, puis un nom — le cocon est créé dans `<racine>/<nom>`.
- **Ouvrir un projet** : sélectionnez le dossier d'un cocon existant (aucune archive nécessaire).
- **Projets récents** : liste en page d'accueil, avec backups (bouton ▸) et clic droit pour supprimer un projet du disque.

## 2. L'arborescence du manuscrit

- Racine **« Livre »** (parent de tous les nodes, non supprimable) + **corbeille 🗑** toujours visible.
- Ajoutez des nodes (racine, enfant, au-dessus/en-dessous), créez un **parent pour une sélection**, réorganisez par **glisser-déposer**. **Double-clic ou F2** sur un node = renommage en ligne directement dans l'arbre.
- Clic droit : renommer, supprimer (vers la corbeille), poser une **pastille** de couleur.
- Un nouveau projet démarre avec un node « Première note ».

## 3. Écrire

- Éditeur **WYSIWYG** : gras, italique, souligné, alignements, police et taille, vrais paragraphes.
- Raccourcis d'écrivain : `---` devient un tiret cadratin (—) ; Entrée crée un nouveau paragraphe (tabulation de retrait façon manuscrit, réglable).
- Compteurs de mots/caractères en barre de statut (document courant + projet entier).
- **Mode concentration** (F11 ou menu Affichage) : plein écran, seul l'éditeur reste visible. **Échap en quitte** — et si la fenêtre était déjà en plein écran, elle **y reste**.
- Sons de machine à écrire optionnels (menu Affichage).

## 4. Commentaires

- Clic droit sur une **sélection** → « Ajouter un commentaire… » (texte + couleur, jaune par défaut) : le texte est surligné.
- **Survol** d'une zone commentée : le commentaire s'affiche en tooltip. S'il contient aussi un **terme du glossaire**, sa définition s'affiche juste en dessous.
- Clic droit sur la zone → « Supprimer ce commentaire ». Persistés par node, leurs positions suivent les éditions du texte.

## 5. Personnages

- Panneau « Personnages » sous l'arbre : ajouter une fiche (nom, âge, description, pastille), ouvrir avec ▸, supprimer avec ✕ (confirmation).
- Les noms des personnages sont **connus du glossaire fonctionnel** : autocomplétion, correcteur, **surlignage bleu dans l'éditeur**, et au **survol du nom**, la tooltip affiche la **fiche** (« Âge : … — description »).

## 6. Notes et Wiki (vrac)

- Bloc **Notes du node courant** en haut du panneau droit (onglets nommés, « + » pour ajouter).
- Onglet **Wiki** : mini-arborescence de wikinodes (vrac) avec son propre éditeur, clics droits pour créer/renommer/supprimer.

## 7. Glossaire

- Onglet **Glossaire** (panneau droit) : champ + « Ajouter » pour un nouveau **terme** (mot ou expression multi-mots, ex. « un lapin ») ; clic droit → « Supprimer ce mot ».
- **Description optionnelle** : sélectionnez un terme, remplissez le champ en dessous — persisté dans le projet (champ grisé tant qu'aucun terme n'est sélectionné).
- **Dans l'éditeur** : les termes du glossaire apparaissent **en bleu** (tapés ou autocomplétés) ; au **survol**, un tooltip affiche « **terme** : description ».
- **Autocomplétion** façon éditeur de code : dès 2 lettres, popup de propositions (glossaire uniquement) ; ↑/↓ + Entrée/Tab pour insérer, Échap pour fermer.
- **Export dictionnaire** : menu **Exporter → « Exporter le glossaire… »** → PDF, ODT ou DOCX : titre en vedette, **liste des définitions** (termes triés, en gras, « : description »), puis **une ligne vide de séparation** et la section **« Termes sans définition »** listant à part les termes qui n'en ont pas.
- Le glossaire est **ignoré par le correcteur** (pas de soulignement rouge).

## 8. Correcteur orthographique (100 % local)

- Fautes soulignées en rouge ; **clic droit** sur un mot : suggestions en tête, puis « Ajouter au dictionnaire » (dictionnaire personnel du projet).
- Mini-correcteur de confusions fréquentes (a/à, sa/ça, ou/où, peu/peut…) avec indice contextuel.
- Langue du correcteur choisie par projet (menu Affichage → Langue du correcteur ▸ : FR par défaut, EN…).

## 9. Recherche

- Barre de recherche dans l'éditeur (menu Affichage) + recherche dans tout le projet.

## 10. Statistiques

- Menu Affichage → Statistiques… : mots, caractères, phrases, richesse lexicale, indice de lisibilité (français), dialogues, répartition par pastille ; historique horodaté dans le cocon.

## 11. Sauvegardes et backups

- **Sauvegarde dynamique** (à chaque changement, par défaut) ou **contrôlée** (Ctrl+S) — mode mémorisé par projet.
- **Backups** : bouton « Backup » fige le projet dans `backups/` ; rouvrir un backup le charge en mémoire sans toucher au disque tant que vous ne sauvegardez pas.

## 12. Exporter

- **Manuscrit** : menu Exporter → « Exporter le manuscrit… » → **« Aperçu… »** pour prévisualiser le rendu avec les réglages choisis, puis PDF, ODT ou DOCX. **Vos réglages (format, délimiteur, police uniforme) sont mémorisés** d'une fois sur l'autre. Seules les options utiles au délimiteur choisi sont affichées. Les **tabulations** (indentations de dialogues/paragraphes) sont conservées à l'export.
- **Glossaire** : « Exporter le glossaire… » (voir §7).

## 13. Transférer un projet / confidentialité

- Un cocon est un dossier : copiez-le pour le transférer sur une autre machine, puis « Ouvrir un projet… ».
- **Aucune donnée ne quitte votre machine** (hors chat IA si vous y collez volontairement du texte — voir §14).
- **Partage par code** (menu Cloud) : « **Pousser un partage par code…** » envoie le projet **chiffré** (AES-256-GCM) dans `<dossier cloud>/shares/<CODE>` et affiche un code `XXXX-XXXX`. Ce code est **aussi le mot de passe de chiffrement** : transmettez-le en privé. « **Récupérer un projet par code…** » (disponible même depuis l'accueil) retrouve le projet depuis le dossier cloud, vérifie l'intégrité (SHA-256) et le déchiffre.

## 14. Chat IA (Mistral)

- Onglet **« Chat IA »** dans le panneau droit, en bas à côté du glossaire.
- **Clé API personnelle** : renseignée dans **IA → Config…** (champ clé + choix du modèle). Elle est stockée **hors du cocon** (trousseau système, sinon `~/.config/cocoon/keys.json`) — **jamais dans `project.json`**, donc jamais versionnée avec le projet.
- L'onglet est **grisé** si la clé est absente, invalide ou non fonctionnelle (la clé est validée à l'ouverture du projet) ; un message d'état explique pourquoi.
- Tapez une question, **Envoyer** (ou Entrée) : votre message apparaît en **bulle bleue à droite**, un indicatif animé **« L'IA réfléchit… »** s'affiche pendant la requête (saisie bloquée), puis la réponse arrive en **bulle grise à gauche**, avec son **Markdown interprété** (gras, titres, listes, tableaux lisibles) et un lien **« Copier »** dans la bulle pour la mettre dans le presse-papiers. Vos messages restent en texte brut. **« Nouvelle session »** efface la conversation **après confirmation** (l'historique est éphémère).
- L'historique est **éphémère** : en mémoire uniquement, perdu à la fermeture du projet, jamais écrit sur le disque.

## 15. Raccourcis principaux

| Raccourci | Action |
|---|---|
| Ctrl+S | Sauvegarder (mode manuel) |
| F11 | Mode concentration |
| Échap | Quitter le mode concentration / fermer la recherche |
| Ctrl+Z / Ctrl+Maj+Z (ou Ctrl+Y) | Annuler / refaire dans l'éditeur |
| Ctrl++ / Ctrl+- / Ctrl+0 | Zoom de l'interface |
| ↑/↓ + Entrée/Tab | Naviguer/insérer dans l'autocomplétion |
