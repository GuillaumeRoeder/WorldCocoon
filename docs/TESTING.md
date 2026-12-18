# Checklist de test — v0 de Cocoon

Prérequis : **Python 3.10+** (voir README). Si un venv `.venv` cassé existe déjà, supprimez-le avant de relancer `run.sh` / `run.bat`.

Lancer l'application depuis les sources (voir README, section « Tester la v0 en local »), puis :

Tests automatisés offscreen : `for f in tests/test_*.py; do QT_QPA_PLATFORM=offscreen python3 "$f"; done` (test_smoke.py = noyau, puis test_search / test_board / test_characters / test_autocomplete / test_ui_misc par thème ; helper commun : tests/helpers.py).

**Fichier → Nouveau projet…** et choisir un dossier vide → un projet vierge est créé ; ajouter ensuite des nodes par clic droit dans l'arborescence.

## À vérifier

- [ ] Au lancement sans projet : page d'accueil avec « Nouveau projet… », « Ouvrir un projet… » et « Projets récents »
- [ ] Créer un projet depuis la page d'accueil → l'éditeur s'ouvre, le projet rejoint « Projets récents » **et un node « Première note » existe déjà dans l'arborescence**
- [ ] **Double-clic** sur une ligne de « Projets récents » → le projet se rouvre
- [ ] **Clic droit** sur une ligne de « Projets récents » → « Supprimer ce projet… » → popup de confirmation (Non par défaut) ; si Oui, le dossier du projet est supprimé du disque et la ligne disparaît des récents ; si Non, rien ne change
- [ ] **Bouton château** (coin supérieur gauche de la barre de menu) → retour à la page d'accueil ; si des modifications non sauvegardées existent (mode contrôlé) **ou si un backup est ouvert mais pas encore sauvegardé** → popup Sauvegarder / Ignorer / Annuler ; « Sauvegarder » depuis un backup enchaîne sur la double popup de confirmation d'override ; « Ignorer » ferme sans rien écrire sur le disque — idem à la fermeture de l'UI (croix fenêtre)
- [ ] L'arborescence à gauche montre les nodes (chaque node = un fichier éditable)
- [ ] Cliquer sur un node l'ouvre dans l'éditeur central (contenu visible)
- [ ] Mise en forme WYSIWYG : sélectionner du texte, `Ctrl+B` gras, `Ctrl+I` italique, `Ctrl+U` souligné, changer la police/taille dans la barre d'outils implicite (ou menu Format si présent), aligner à droite/centrer/justifier
- [ ] Taper `---` (trois tirets) → remplacé automatiquement par un tiret cadratin —
- [ ] Appuyer sur Entrée → nouveau paragraphe immédiat (pas besoin de ligne vide)
- [ ] **Entrée après une ligne de dialogue** (qui commence par « — ») → le nouveau paragraphe garde **l'indentation (tabulation 1,25 cm) puis démarre par un tiret cadratin « — »** : « \t— » (le paragraphe du dialogue est conservé et continue)
- [ ] Panneau droit, onglet **Notes** : la note du node courant est éditable et persiste au rechargement
- [ ] Panneau droit, onglet **Wiki** : **clic droit** (zone vide → wikinode racine ; sur un wikinode → enfant / même niveau) ajoute des wikinodes ; renommer / supprimer disponibles au clic droit ; la note reste éditable après rechargement du projet ; **pas de pastilles** dans le wiki ; **corbeille en bas** de l'arbre wiki (clic droit → « Vider la corbeille »)
- [ ] Sans projet ouvert, les boutons et menus affichent un avertissement au lieu de ne rien faire
- [ ] Barre de statut : radios « dynamique / contrôlée » ; en mode « contrôlée », taper du texte n'écrit rien sur disque (indicateur « non sauvegardé »), puis Fichier → Sauvegarder (Ctrl+S) écrit tout ; le mode est mémorisé dans le projet (`project.json`) : fermer/rouvrir conserve le mode, et un nouveau projet démarre en « dynamique »
- [ ] Bouton « Backup » (barre de statut) : fige le projet dans `backups/` ; Fichier → « Ouvrir un backup » liste les backups ; « Gérer les backups… » ouvre le gestionnaire (clic droit = écraser / supprimer un backup)
- [ ] **Backups automatiques** dans « Gérer les backups… » : case d'activation + « toutes les N sauvegardes » + « nombre max de backups auto » (persistés dans `project.json`) → tous les N sauvegardes, un backup **marqué `[AUTO]`** (label « Auto — … ») est créé ; au-delà du max, **le plus vieux backup auto est supprimé** (ex. max 5 → le 6e auto remplace le 1er) ; **les backups manuels ne sont jamais supprimés par la rotation** (ils restent dans la liste en plus des auto)
- [ ] Page d'accueil : **fond uni = couleur de fenêtre du thème, sans image** ; **illustration `resources/images/home_decor.png` (livre magique, 320 px) ancrée en bas à gauche sans décaler le panneau central** (hors layout) et **en couche inférieure : elle passe sous la liste des projets récents, jamais dessus** ; le rendu s'adapte au thème choisi (clair/sombre/sépia/océan/forêt)
- [ ] **Désélection à l'accueil** : clic sur une ligne de récent = sélection ; **clic dans la zone vide de la liste OU à côté de la liste (fond de page) = la ligne est désélectionnée** ; le clic sur une ligne fonctionne toujours
- [ ] Si spylls/dictionnaire manquant alors que le correcteur est activé → message « Correcteur indisponible… » dans la barre de statut (sinon fautes ondulées rouges + suggestions au clic droit)
- [ ] Page d'accueil : chaque ligne de « Projets récents » a un label **« Backups »** puis un bouton **▸ aligné à droite** (grisé si le projet n'a aucun backup) → clic → menu des backups du projet → choisir un backup = le freeze s'ouvre **en mémoire** par-dessus le projet : rien n'est écrit sur disque ; fermer sans sauvegarder → rouvrir le projet retrouve l'ancienne dernière sauvegarde ; sauvegarder ensuite (double popup) en fait la nouvelle dernière sauvegarde ; le backup reste conservé tel quel
- [ ] Projet ouvert depuis un backup, puis première sauvegarde (dynamique ou Ctrl+S) → double popup (« écraser la dernière sauvegarde du projet ? » puis « Tu es sûr ? ») avec **« Non » comme bouton par défaut** (Entrée = Ne pas écraser) ; Non = rien n'est écrit (et plus de popup) ; Oui/Oui = écrit dans le projet, le backup inchangé
- [ ] « Gérer les backups… » → « Nouveau projet depuis ce backup… » → dossier vide → nouveau projet ouvert avec le contenu du backup comme état initial
- [ ] Barre de statut en bas : compteur de mots et de caractères qui évolue en tapant
- [ ] Clic droit dans l'arborescence (zone vide) : ajouter un node racine
- [ ] Clic droit sur un node : ajouter un node enfant, ajouter un node au même niveau, renommer, **supprimer (le node part dans la corbeille en bas de l'arbre)** ; **le node nouvellement ajouté est sélectionné par défaut et ouvert** (éditeur + notes du node, comme un clic ; idem pour un node parent créé autour d'une sélection)
- [ ] **Racine « Livre »** en haut de l'arbre : clic droit dessus → seulement « ajouter un enfant » et « renommer » (pas de supprimer/pastille/parent) ; `move_to_trash`/`set_node_sticker`/`wrap_in_parent` la refusent ; les nouveaux nodes « racine » partent sous « Livre » ; après un drag&drop, tout reste sous « Livre »
- [ ] **Corbeille** 🗑 toujours visible à côté de « Livre » (même vide) : clic droit → uniquement « Vider la corbeille » ; pas de pastille, pas de renommage, pas de suppression du dossier ; un node glissé dessus y part ; la racine ne peut pas y aller
- [ ] Wiki : racine **« Wiki »** avec les mêmes protections (enfant + renommer seulement), corbeille wiki en dessous
- [ ] **Corbeille** en bas de l'arbre : suppression par clic droit sur un node → « Supprimer » (sélection multiple → toute la sélection part en corbeille) ; clic droit sur la corbeille → « Vider la corbeille » ; cliquer sur un node dans la corbeille ne l'ouvre pas
- [ ] Clic droit → ajouter un node, puis valider un nom **vide ou uniquement des espaces** → aucun node n'est créé (idem wikinode et renommage)
- [ ] Sélectionner plusieurs nodes puis clic droit → « créer un node parent pour la sélection » → les nodes sélectionnées passent sous le nouveau node parent
- [ ] Clic droit sur un node → « Pastille ▸ » → « Gérer les pastilles… » → « Ajouter une couleur… » (sélecteur de couleur + nom) → retour au sous-menu Pastille → choisir la couleur : coche sur l'action active + pastille colorée sur le titre du node dans l'arbre ; « Aucun pastille » retire la pastille
- [ ] **Menu contextuel des nodes** : tous les labels tiennent en largeur (libellés courts, ex. « Créer un parent pour la sélection ») ; un nom de pastille très long est **tronqué à 40 caractères (« … »)** dans le sous-menu avec le **nom complet en tooltip** → aucun label coupé dans le menu
- [ ] Dans « Gérer les pastilles… », clic droit sur une pastille → **deux actions séparées** : « Changer la couleur… » (seulement la couleur change) et « Renommer… » (seulement le nom change) — les nodes assignés suivent dans les deux cas (même id)
- [ ] Accueil : **clic dans le vide** de la liste des récents → le projet sélectionné est **désélectionné** ; **survol** d'une ligne de projet → fond surligné comme les boutons « Nouveau projet… » (règle `::item:hover` du thème)
- [ ] Dans « Gérer les pastilles… », clic droit sur une pastille → « Supprimer cette pastille » → il disparaît de la liste ET de tous les nodes qui l'avaient
- [ ] Glisser-déposer un node pour changer l'ordre → fermer et rouvrir le projet → l'ordre est conservé
- [ ] **À l'ouverture d'un projet, les arborescences (nodes et wiki) sont dépliées par défaut** (`expandAll` dans `open_project`)
- [ ] **Liste des récents à l'accueil : aucun changement visuel au clic** (sélection désactivée, `NoSelection`, comme la liste des personnages) ; le double-clic rouvre toujours le projet
- [ ] **Ctrl+S** (menu Fichier → « Sauvegarder ») écrit bien sur disque en mode contrôlé ; **pastille ● orange à droite de la barre de statut** quand le projet a des modifications non sauvegardées — elle disparaît dès la sauvegarde
- [ ] Changer de document → le contenu précédent est bien sauvegardé (fichier `documents/<id>.html` modifié sur disque)
- [ ] Menu **Exporter → « Exporter le manuscrit… »** : la popup s'ouvre avec **ODT** sélectionné par défaut (PDF/DOCX au choix) → les trois fichiers se génèrent et s'ouvrent (Lecteur PDF, LibreOffice, Word)
- [ ] Popup d'export, **délimiteur entre les nodes** : « Titre du node » (titre en Heading 1, comme avant) / « Espace » (spin box = nombre d'espaces insérés) / « Personnalisé » (texte libre + cases « espace avant/après ») / « Aucun délimiteur » → le manuscrit compilé reflète le choix (vérifier dans le DOCX/ODT exporté)
- [ ] Popup d'export, case **« Police et alignement uniformes »** : le panneau s'active/désactive avec la case ; police + taille + alignement (gauche/centré/droite/justifié) s'appliquent à tout le manuscrit exporté
- [ ] Menu **Langue** : passer en English → toute l'interface passe en anglais (redémarrer si besoin)
- [ ] Le dossier du projet contient bien `project.json` + `documents/*.html`, lisibles dans un navigateur/éditeur de texte

## v1 — à vérifier en plus

- [ ] Menu **Affichage → Mode sans distraction** (ou F11) : plein écran, arbre/panneau/menus/barres masqués, seul l'éditeur reste ; Échap ou F11 restaure tout (tailles du splitter conservées)
- [ ] Menu **Affichage → Sons de machine à écrire** : décoché par défaut ; coché → un clic se joue à chaque frappe (touche/espace/retour), silence sinon ; le réglage persiste au redémarrage
- [ ] Menu **Affichage → Statistiques…** : **radios** « Document courant » / « Projet entier » / « Par pastille » (mots, caractères, phrases, longueur moyenne des phrases, richesse lexicale %, lisibilité 0–100, proportion de dialogues %) + table d'historique alimentée par `stats.json` (1 snapshot/min à la sauvegarde)
- [ ] Stats **« Par pastille »** : un onglet par métrique ; **camembert** pour mots/caractères/phrases (parts = pastilles, légende colorée avec valeur), **barres horizontales** pour les indices ; un node compte dans chaque pastille qu'il porte ; aucun pastille posé → message « Aucun node n'a de pastille »
- [ ] Barre de statut : compteur du document courant **+ total du projet** (mots)
- [ ] Barre de formatage au-dessus de l'éditeur : sélectionner du texte → B/I/U appliquent gras/italique/souligné, la combo applique la taille, le bouton « A » ouvre le sélecteur de couleur et applique la couleur de texte (persistée dans le HTML du document)
- [ ] Onglet **Wiki** : flèche **◂/▸** en haut à gauche → clic masque l'arborescence (elle se rétracte sur le côté, la page wiki prend toute la largeur) et la flèche devient ▸ ; reclic → arbre réaffiché avec ses tailles d'avant
- [ ] Onglet **Wiki** : barre de formatage au-dessus de l'éditeur wiki en mode **caractères uniquement** (gras/italique/souligné/police/taille/couleur — pas d'alignements ni de menu ¶) ; la note wiki s'enregistre en HTML (gras etc. conservés au rechargement ; ancien texte brut relu tel quel)
- [ ] Menu **Projet → Options du projet…** : renommer le projet → `name` mis à jour dans `project.json`, titre de fenêtre et ligne des récents mis à jour
- [ ] Slider **Chaleur** en bas de l'éditeur : 0 = page blanche, 100 = orange chaud ; la valeur persiste par projet (`editor_warmth` dans `project.json`) au rechargement
- [ ] Menu **Affichage → Thème** : Clair / Sombre / Sépia / Océan → toute l'interface (palette + menus + tooltips) change ; le choix persiste au redémarrage (QSettings global)
- [ ] Le dossier `cocoon/resources/` contient `logos/logo.png`, `icons/`, `images/`, `styles/*.qss` ; si le logo est absent, le château dessiné en QPainter prend le relais
- [ ] **Accueil** : contenu centré, boutons « Nouveau projet… / Ouvrir un projet… » larges ; **aucune barre de statut** en bas (compteurs/sauvegarde/backup) tant qu'aucun projet n'est ouvert ; elle réapparaît à l'ouverture d'un projet ; lignes de récents : gros titre du projet + chemin en petit, label Backups + ▸ à droite
- [ ] Menu **Fichier → Ouvrir un backup** grisé quand le projet n'a aucun backup ; actif dès qu'un backup existe
- [ ] Menu **Son** (dédié, hors Affichage) : checkbox « Sons de machine à écrire » persistée
- [ ] Slider de chaleur **plafonné à 40** (ratio max 0,4 — au-delà la page est trop teintée) + **menu déroulant de couleur** à côté (Orange / Vert) : changer la couleur → la page vire au vert ; valeur et couleur persistées par projet (`editor_warmth`, `editor_warmth_color`) et restaurées à la réouverture
- [ ] Thèmes : 5 disponibles (Clair, Sombre, Sépia, Océan, **Forêt**) ; en Océan, les menus (barre + déroulants) restent **lisibles** (texte clair) ; chaque thème a son QSS + sa QPalette
- [ ] Tant qu'aucun node n'est ouvert : éditeur et Notes **grisés**, barre de formatage (formatage + police) et slider de chaleur **masqués** ; clic sur un node → tout réapparaît ; idem wiki tant qu'aucun wikinode n'est ouvert (barre wiki masquée). **Clic dans la zone vide de l'arbre (désélection du node) → document fermé, barre de formatage masquée** ; idem dans l'arbre wiki (désélection du wikinode → barre wiki masquée) En mode sans distraction (F11), les barres sont masquées même avec un node ouvert
- [ ] Barre de formatage : **alignements** (boutons ←/≡/→/☰ ou Ctrl+L/E/R/J) appliqués au paragraphe ; menu **¶** : retrait de première ligne ±, interligne (simple/1,15/1,5/double), espace après (0/6/12/18 pt)
- [ ] Tabulation par défaut = **1,25 cm** (retrait manuscrit) ; Projet → Options du projet → modifier la valeur (cm) → appliquée aux éditeurs et persistée (`tab_stop_cm` dans `project.json`)
- [ ] **Police par défaut** = Times New Roman (preset manuscrit) ; Projet → Options du projet → choisir une autre preset (Garamond, Courier New…) → appliquée aux éditeurs et persistée (`default_font` dans `project.json`)
- [ ] Barre de formatage : le sélecteur de police (à côté de la taille) liste les polices système, reflète la police courante et est **recherchable en tapant** (champ éditable + compléteur par sous-chaîne, ex. « garam » → Garamond) ; changer la police avec du texte sélectionné → appliqué (`font-family` dans le HTML)
- [ ] Appuyer sur **Entrée** → nouveau paragraphe qui démarre par une **tabulation** (retrait 1,25 cm) ; Projet → Options du projet → décocher « Entrée avec tabulation » → Entrée = paragraphe simple, sans tab ; option persistée (`enter_indent`)
- [ ] À l'accueil, le bouton **▸** des backups d'une ligne de récent prend la couleur du thème (et gris quand désactivé)
- [ ] **« Nouveau projet… »** : choisir un **dossier racine** → saisir le **nom** → le cocon est créé dans `<racine>/<nom nettoyé>` (ex. « Mon/Projet:*Test » → dossier « Mon_Projet__Test », `project.json` avec le nom d'origine) ; racine annulée ou nom vide → rien n'est créé ; sous-dossier déjà existant/non vide → avertissement, aucun écrasement
- [ ] Le troisième onglet du panneau droit s'appelle **« Glossaire »**

- [ ] **Déplacer un projet sur une autre machine** : copier le dossier du cocon à la main, puis « Ouvrir un projet… » sur l'autre machine → tout le contenu est là (nodes, wiki, notes, backups, stats) ; le menu Fichier ne propose **plus** d'export/import `.cocoon` (feature retirée : inutile, le cocon est un simple dossier)

- [ ] Menu **Affichage → Correcteur orthographique** (checkbox, activé par défaut, persisté) : fautes soulignées en **ondulé rouge** dans l'éditeur ; décocher → plus de soulignement
- [ ] Menu **Affichage → Langue du correcteur ▸** : Français (défaut) / English — persisté par projet (`spell_lang` dans `project.json`) ; rouvrir le projet conserve la langue
- [ ] **Clic droit sur un mot souligné** → menu avec les suggestions en tête (clic = remplace le mot) + « Ajouter au dictionnaire » → le mot n'est plus souligné et est écrit dans `user.dic` à la racine du cocon
- [ ] **Les mots du glossaire sont ignorés par le correcteur** : un mot ajouté à l'onglet Mots n'est plus souligné en rouge dans l'éditeur ; retiré du glossaire, il est à nouveau souligné s'il est fautif
- [ ] **Clic droit sur un mot** (même correct) → si confusion connue (a/à, sa/ça, ou/où, peu/peut…) : proposition avec indice en tête du menu (ex. « Je vais a Paris » → « à ») ; clic = remplace le mot
- [ ] Menu **Projet → Gérer les pastilles…** (sans passer par le clic droit d'un node) → gestionnaire de pastilles ; sans projet ouvert → avertissement

- [ ] Onglet **Glossaire** (panneau droit, onglet sous le bloc Notes, à côté de Wiki) : champ + bouton d'ajout → le mot apparaît dans la liste, dans `glossary` de `project.json` et dans les sources de l'autocomplétion ; clic droit sur un mot → « Supprimer » → il disparaît
- [ ] Onglet **Glossaire** : la liste est **triée par ordre alphabétique** et un mot **déjà présent est ignoré silencieusement** (aucun popup, insensible à la casse) ; une **barre de recherche toujours visible en haut** de l'onglet filtre la liste en direct (sous-chaîne, insensible à la casse), vider le champ réaffiche tout
- [ ] Onglet **Glossaire v2** : les termes peuvent être des **expressions de plusieurs mots** (« Tour Sombre », « L'épée de cristal ») ; chaque terme a une **description optionnelle** éditable dans le champ sous la liste (sélectionner le terme charge sa description, la modifier la persiste dans `project.json`) ; `glossary` est persisté sous forme normalisée `[{term, description}]` et **l'ancien format (liste de chaînes) est migré à la volée** à l'ouverture d'un cocon existant ; **sans terme sélectionné, le champ description est grisé**
- [ ] **Tooltip glossaire dans l'éditeur** : survoler un terme du glossaire (multi-mots accepté, plus long match) avec description affiche un tooltip « **terme en gras** : description en dessous » après un court délai ; survol ailleurs / frappe / scroll le masque ; sur une **zone commentée**, le tooltip affiche le **commentaire puis, juste en dessous, la définition** du terme du glossaire s'il y en a un
- [ ] **Termes du glossaire en bleu dans l'éditeur** : chaque occurrence d'un terme du glossaire est colorée en bleu (frontières de mot respectées, insensible à la casse) — que le terme ait été inséré par l'autocomplétion ou tapé à la main
- [ ] **Mode concentration (F11) et plein écran** : Échap quitte le mode concentration ; si la fenêtre était **déjà en plein écran** avant d'y entrer, elle **reste en plein écran** à la sortie (sinon retour fenêtré)
- [ ] **Manuel utilisateur dans l'app** : menu **Aide → Manuel utilisateur…** (F1) ouvre le guide embarqué (`cocoon/resources/user_guide*.md`, FR/EN selon la langue) rendu en HTML ; le guide couvre toutes les fonctionnalités (glossaire v2, export dictionnaire, mode concentration…)
- [ ] **Menus contextuels lisibles** : libellés raccourcis (« Nettoyer le texte… », « Créer un parent ») **et largeur du menu adaptée au plus long libellé d'action** (`fit_menu_to_actions`) pour qu'aucun titre ne soit coupé
- [ ] **Export du glossaire en dictionnaire** (menu Exporter → « Exporter le glossaire… », format PDF/ODT/DOCX au choix) : document avec titre « Glossaire » en vedette, entrées **triées alphabétiquement** (insensible à la casse), **terme en gras**, « : description » si présente, vedette seule sinon
- [ ] **Commentaires sur sélection dans l'éditeur** : clic droit sur une sélection → **« Ajouter un commentaire… »** (texte demandé, couleur au choix via « Couleur du commentaire ▸ », **jaune par défaut**) → le texte est **surligné en désopacifié** (discret) ; au **survol**, le commentaire s'affiche en **tooltip à côté** ; clic droit sur la zone surlignée → **« Supprimer ce commentaire »** ; les commentaires sont **persistés par node** (`comments` dans `project.json`, offsets `{start, end, text, color}`) et leurs offsets **suivent les éditions** du texte
- [ ] La **scrollbar verticale de l'éditeur est collée au bord droit de la feuille**, à droite de la marge d'une distance égale à la marge (28 px) : la marge de 28 px est appliquée via les **viewport margins** de l'éditeur, pas via le `padding` QSS (qui insettrait aussi la scrollbar) ; la barre de **chaleur** est à sa place d'origine (marge 6 px)
- [ ] **Lien visuel Notes ↔ node** : en-tête au-dessus de l'éditeur avec le fil d'Ariane du node ouvert (« Chapitre 1 › Scène 1.1 ») ; bloc Notes en haut à droite avec en-tête « Notes · <titre du node> » ; si le node a une pastille, l'en-tête Notes a une bordure de la couleur de la pastille ; sans node ouvert → en-tête et bloc Notes masqués
- [ ] Taper **2 lettres** d'un mot du **glossaire** dans l'éditeur → popup de suggestions sous le curseur ; un mot fréquent du manuscrit mais absent du glossaire ne propose **rien** ; **↑/↓** naviguer, **Entrée/Tab** insère (remplace le préfixe tapé), **Échap** ferme ; un préfixe inconnu → pas de popup ; **élision** : le matching porte sur le segment après la dernière apostrophe ou le dernier tiret, et **le seuil compte les lettres après le séparateur** — « l' » et « l'a » seuls n'ouvrent rien, « l'ar » propose « arbre » et insère « l'arbre », « d'Ae » insère « d'Aeliana », « porte-mo » insère « porte-monnaie »
- [ ] Menu **Affichage → Autocomplétion** (checkbox persistée, activée par défaut) : décocher → plus de popup ; **Projet → Options du projet → seuil** (défaut 2 lettres, réglable 1–5) : avec 3, « ma » ne propose rien
- [ ] **Texte des dialogues à 10 pt** (5 thèmes) : options du projet, pastilles, statistiques (labels, listes, tableaux, onglets) et **sélecteur de fichier d'export** (dialogue Qt non natif, donc stylé par le QSS — `QFileDialog` à 10 pt)

## Fiches personnages — à vérifier

- [ ] Sous l'arborescence de gauche, le panneau **« Personnages »** liste les fiches du projet (ligne = « nom (âge) ») ; sans fiche : « Aucun personnage » ; sans projet ouvert : liste vide et bouton « Ajouter » grisé
- [ ] **« Ajouter un personnage… »** crée une fiche (nom par défaut) et ouvre aussitôt la fiche ; **Annuler** supprime la fiche créée ; **OK** applique nom/âge/description
- [ ] Bouton **▸** d'une ligne → rouvre la fiche pré-remplie ; modification + OK → persistée (recharger le projet = valeurs conservées, `characters` dans `project.json`)
- [ ] Fiche personnage **scrollable** (QScrollArea) ; bouton **« Ajouter un champ » en bas** → **petite popup** (nom + taille **Petit/Grand**) ; à la validation le champ s'ajoute avec un **label** (le nom) et le **widget correspondant** : **Petit = champ ligne** (comme le nom), **Grand = grande zone** (comme la description) ; le bouton **✕** d'un champ demande d'abord un **warning de confirmation** (Non par défaut) avant de supprimer ; OK → persisté dans `fields` de la fiche (`characters` dans `project.json`), rechargé à la réouverture
- [ ] Bouton **✕** d'une ligne → popup de confirmation (Non par défaut) ; Non = rien ne change, Oui = la fiche disparaît de la liste et du `project.json`
- [ ] Les lignes de la liste personnages **ne changent pas d'aspect au clic** (sélection désactivée, `NoSelection`) : le clic sert uniquement aux boutons ▸ / ✕
- [ ] **Pastille sur un personnage** : clic droit sur une ligne → « Pastille ▸ » → pastille choisie = pastille colorée affichée à côté du nom + `sticker` dans `project.json` ; « Aucune pastille » la retire ; la fiche (bouton ▸) a aussi un champ **Pastille** avec le même choix

## Recherche et remplacement (v1.6) — à vérifier

- [ ] **Ctrl+F** (ou Affichage → Rechercher dans l'éditeur) avec un node ouvert → barre flottante **en bas à droite** de l'éditeur, pré-remplie avec le mot sous le curseur ; taper une recherche → toutes les occurrences surlignées, l'occurrence courante en couleur vive, compteur « x/y »
- [ ] Barre de recherche éditeur : **▲/▼** (ou Entrée) = occurrence suivante/précédente (boucle) ; bouton **Aa** = recherche sensible à la casse ; **Échap** ferme la barre et efface les surlignages
- [ ] Barre de recherche éditeur : déplier le remplacement (flèche ▸) → champ « remplacer par » + **Remplacer** (occurrence courante) / **Tout remplacer** (tout le document, compteur mis à jour)
- [ ] **Ctrl+Maj+F** (ou Affichage → Rechercher dans le projet) → panneau au-dessus de l'arborescence des nodes ; taper → résultats « node (nb occurrences) — extrait » ; **cliquer un résultat ouvre le node** dans l'éditeur **et le sélectionne dans l'arbre**
- [ ] Panneau projet : champ « remplacer par » + **Tout remplacer** → tous les documents sont modifiés (disque en mode dynamique, mémoire + pastille non-sauvegardé en mode contrôlé), message « N remplacement(s) dans M document(s) » en barre de statut, le document courant rechargé si touché ; relancer la recherche ne trouve plus rien
- [ ] Onglet **Wiki** : champ de recherche au-dessus de l'arbre wiki → résultats dans les contenus des wikinodes, **clic = ouvre le wikinode** dans l'éditeur wiki
- [ ] Sans projet ouvert, Ctrl+F / Ctrl+Maj+F ne font rien

## Board visuel (v1.7) — à vérifier

- [ ] Bouton **🗺 en haut à droite** de la barre de menu : **grisé sans projet ouvert**, actif avec un projet ; clic → fenêtre du board (non modale)
- [ ] **Ajouter une image…** (sélection multiple) ou **glisser-déposer** des images depuis l'explorateur → images copiées dans `board/` du cocon + entrées `{id, file, x, y, scale}` dans `project.json` (`board`), items visibles sur le canvas
- [ ] **Déplacer** une image à la souris → position persistée (rouvrir le board = même position) ; **redimensionner UNIQUEMENT à la poignée** (carré blanc en bas à droite de la sélection — et toute la zone du coin fonctionne même sans sélection préalable, images et cadres ; un clic dans le coin ne déplace PAS l'item) — aucun bouton Taille dans la barre ; **clic droit / Suppr** supprime (fichier `board/` supprimé aussi)
- [ ] **Texte** : bouton **Ajouter un texte…** (icône T) → bloc au centre, **double-clic = édition**, déplacer = position persistée, **clic droit / Suppr** supprime (`board_texts` dans `project.json`)
- [ ] **Encadrements** : bouton **Ajouter un cadre…** (icône) ou **G** sur une sélection d'images → cadre englobant ; déplacer le cadre déplace les images groupées ; glisser une image dans un cadre l'ajoute (cadre ajusté au contenu, **titre toujours en haut à gauche**)
- [ ] **Barre d'outils contextuelle** : sélectionner un cadre → section avec **color picker** (pastille cliquable) + **combo style de bordure avec icônes dessinées** (ligne pleine / pointillés) + **spinbox taille du titre** (8–72, persisté) ; sélection d'une image ou rien → section masquée
- [ ] **Double-clic sur le titre d'un cadre** = édition inline du titre (persisté)
- [ ] **Alt + clic glissé** dans le canvas = pan (barres de défilement bougent)
- [ ] Les 3 boutons d'ajout (image / cadre / texte) affichent des **icônes** → cadre avec titre, couleur et bordure (pointillée en option via clic droit) persistés dans `project.json` (`board_frames`) ; déplaçable/redimensionnable à la souris comme une image ; clic droit → renommer / couleur / pointillé / supprimer
- [ ] **Molette = zoom** ; combo fond **uni / quadrillé**
- [ ] Rouvrir le projet (ou un autre poste, le cocon = un dossier copiable) → le board est identique

## Synchro cloud (v3) — à vérifier

- [ ] **Barre de statut, bas à gauche** : boutons **Push** / **Pull** + état (« Cloud non configuré » / « Cloud à jour » / « Modifs locales non pushées » / « Cloud plus récent : Pull »), **visibles uniquement avec un projet ouvert** (masqués sur l'accueil)
- [ ] **Options du projet → section Cloud** : dossier cloud synchronisé (Parcourir…) + mot de passe de chiffrement (stocké en clair dans `project.json`, vide = demandé à chaque Push/Pull ; changé = rechiffré au prochain Push)
- [ ] **Push** : crée un seul `<cloud_id>.cocon.enc` chiffré (AES-256-GCM, PBKDF2) dans le dossier cloud — le nom du projet n'apparaît pas dans le nom de fichier ; avertissement si le cloud semble plus récent que le dernier Push/Pull
- [ ] **Pull** : récupère et déchiffre le conteneur ; **bloqué si des modifs locales non pushées** (boîte « Pousser d'abord » / « Récupérer quand même » — le local est alors archivé dans `backups/cloud-pull-*.zip`) ; mauvais mot de passe → avertissement
- [ ] Le contenu du projet reste **illisible côté cloud** (en-tête clair = id + timestamp + empreinte uniquement)
- [ ] `python3 tests/test_cloud.py` → `cloud OK`

## UI compacte (v3) — à vérifier

- [ ] En plein écran, les textes d'interface sont réduits : boutons 9pt, bouton « Ajouter un personnage » 8pt, arborescences (QTreeWidget/QListWidget) 9pt avec items moins hauts, titres de panneaux 9pt — sur **les 5 thèmes** (dark, light, forest, ocean, sepia)
- [ ] Le texte du manuscrit (éditeur) reste à sa taille de projet (13pt) et le titre du document (`#doc_header`) reste à 13pt
- [ ] Zoom Ctrl++/Ctrl+-/Ctrl+0 toujours fonctionnel par-dessus

## Surlignage des noms de personnages (v3) — à vérifier

- [ ] Barre de formatage de l'éditeur : bouton **Aa** (coché par défaut, infobulle « Noms de personnages du glossaire en bleu ») — coché : les termes du glossaire qui sont des noms de personnages apparaissent en bleu ; décoché : le bleu est retiré de ces noms (les autres termes du glossaire restent bleus)
- [ ] Le bouton fonctionne aussi bien sur un nom tapé à la main que inséré par autocomplétion

## Autocomplétion (v3) — à vérifier

- [ ] **Échap ferme la liste de suggestions** (le raccourci Échap de la fenêtre ne doit pas juste quitter le focus : il ferme d'abord le popup)
- [ ] En **bas de page**, la liste de suggestions reste dans la zone visible (remonte au-dessus de la ligne courante si besoin)
- [ ] La feuille éditeur a une **marge basse** (55 px) : on peut lire/écrire la dernière ligne sans qu'elle soit collée au bord
- [ ] Barre de recherche **Ctrl+F** : large dès l'ouverture (min 360 px), même quand la ligne « remplacer » est repliée

## Majuscule automatique (v3) — à vérifier

- [ ] Frapper une lettre en **début de phrase** (début de paragraphe, ou après « . »/« ! »/« ? » + espace) la passe automatiquement en majuscule (« bonjour. et » → « Bonjour. Et »)
- [ ] Milieu de mot / mot déjà en majuscule : aucun changement

## Chat IA (v3) — à vérifier

- [ ] **Espace en bas de la conversation** : 28 px de marge sous la dernière bulle (« L'IA répond… » / « L'IA réfléchit… »), même quand la réponse arrive en bas de panneau

## Personnages : prénom + nom (v3) — à vérifier

- [ ] Fiche personnage : champ **Prénom** puis champ **Nom** en dessous (labels FR/EN)
- [ ] Liste des personnages : affichage « **Prénom Nom** » (le nom juste à côté du prénom)
- [ ] Glossaire fonctionnel : **prénom et nom sont deux entités séparées** — taper l'un OU l'autre seul le trouve (autocomplétion + surlignage bleu + correcteur) ; le nom complet « Prénom Nom » aussi

## Barre de recherche (v3) — à vérifier

- [ ] Boutons de la barre Ctrl+F (▸ remplacer, Aa, ↑, ↓, ✕, Remplacer, Tout remplacer) avec **fond opaque** (plus de fond transparent), sur tous les thèmes

## Feuille éditeur & recherche projet (v3) — à vérifier

- [ ] La **marge sous l'éditeur** a la même couleur que le fond de la feuille (y compris après changement de « chauffe » orange/vert)
- [ ] **Ctrl+Maj+F** : cliquer un résultat ouvre le node ET **sélectionne le mot recherché** dans le texte (scrollé dessus)

## Signaler un bug

Ouvrir une issue sur le dépôt GitHub (titre court, étapes pour reproduire, comportement attendu vs observé).

## Packaging (binaires standalone)

- [ ] `pip install -r requirements.txt -r requirements-build.txt` puis `pyinstaller cocoon.spec --clean --noconfirm` → `dist/Cocoon(.exe)` existe et démarre sans erreur
- [ ] Dans le binaire gelé, logo + thèmes QSS + dictionnaires du correcteur sont trouvés (chemins `Path(__file__)` → `sys._MEIPASS`) : ouvrir un projet, changer de thème, activer le correcteur FR → fautes soulignées en rouge
- [ ] Tag `v*` poussé → workflow `release.yml` build les artefacts et crée la Release GitHub (nécessite « Allow all actions » dans Settings → Actions → General) :
  - Windows : `Cocoon-windows-x64-setup.exe` (installateur Inno Setup) + `Cocoon-windows-x64.exe` (standalone)
  - Linux : `Cocoon-linux-x86_64.AppImage` (AppImage proper avec AppRun, .desktop, icône)

## Déploiement et mises à jour

- [ ] Installateur Windows : `ISCC.exe installer\cocoon.iss` produit `dist\Cocoon-windows-x64-setup.exe` ; installation dans `Program Files`, raccourcis créés, entrée « Ajout/Suppression de programmes », désinstallation propre
- [ ] AppImage Linux : `./appimagetool Cocoon.AppDir` produit un `.AppImage` exécutable directement (clic ou `./Cocoon-linux-x86_64.AppImage`), avec icône et menu desktop
- [ ] Mise à jour auto (binaire gelé) : Fichier → Mettre à jour… détecte une version plus récente → bouton « Télécharger et installer » télécharge `<exe>.new` → au redémarrage, `apply_pending_update()` remplace l'ancien binaire
- [ ] `updater.apply_pending_update()` en mode non gelé (dev) retourne False sans erreur ; `updater.find_asset_url()` retourne l'URL du bon asset selon la plateforme

