from PySide6.QtCore import QSettings

STRINGS = {
    "fr": {
        "app_title": "Cocoon",
        "menu_file": "&Fichier",
        "menu_language": "&Langue",
        "new_project": "Nouveau projet…",
        "open_project": "Ouvrir un projet…",
        "quit": "Quitter",
        "add_node": "Ajouter un node",
        "add_child_node": "Ajouter un node enfant",
        "add_sibling_node": "Ajouter un node au même niveau",
        "wrap_selection": "Créer un node parent pour la sélection",
        "node_name": "Nom du node :",
        "rename": "Renommer",
        "delete": "Supprimer",
        "tab_notes": "Notes",
        "tab_wiki": "Wiki",
        "new_category": "Nouvelle catégorie",
        "new_note": "Nouvelle note",
        "words": "mots",
        "chars": "caractères",
        "untitled": "Sans titre",
        "project_name": "Nom du projet :",
        "item_title": "Titre :",
        "category_name": "Nom de la catégorie :",
        "note_title": "Titre de la note :",
        "choose_folder": "Choisir le dossier du projet",
        "project_exists": "Un projet existe déjà dans ce dossier.",
        "no_project": "Ouvrez ou créez d'abord un projet.",
        "default_category": "Général",
        "home_title": "Bienvenue dans Cocoon",
        "recent_projects": "Projets récents",
        "no_recents": "Aucun projet récent",
        "close_project": "Fermer le projet",
        "not_a_project": "Ce dossier ne contient pas de projet Cocoon (project.json manquant).",
        "menu_export": "&Exporter",
        "export_pdf": "Exporter en PDF…",
        "export_odt": "Exporter en ODT…",
        "export_docx": "Exporter en DOCX…",
        "export_done": "Export terminé : {}",
    },
    "en": {
        "app_title": "Cocoon",
        "menu_file": "&File",
        "menu_language": "&Language",
        "new_project": "New project…",
        "open_project": "Open project…",
        "quit": "Quit",
        "add_node": "Add node",
        "add_child_node": "Add child node",
        "add_sibling_node": "Add node at same level",
        "wrap_selection": "Wrap selection in a parent node",
        "node_name": "Node name:",
        "rename": "Rename",
        "delete": "Delete",
        "tab_notes": "Notes",
        "tab_wiki": "Wiki",
        "new_category": "New category",
        "new_note": "New note",
        "words": "words",
        "chars": "characters",
        "untitled": "Untitled",
        "project_name": "Project name:",
        "item_title": "Title:",
        "category_name": "Category name:",
        "note_title": "Note title:",
        "choose_folder": "Choose the project folder",
        "project_exists": "A project already exists in this folder.",
        "no_project": "Open or create a project first.",
        "default_category": "General",
        "home_title": "Welcome to Cocoon",
        "recent_projects": "Recent projects",
        "no_recents": "No recent projects",
        "close_project": "Close project",
        "not_a_project": "This folder does not contain a Cocoon project (project.json missing).",
        "menu_export": "&Export",
        "export_pdf": "Export as PDF…",
        "export_odt": "Export as ODT…",
        "export_docx": "Export as DOCX…",
        "export_done": "Export done: {}",
    },
}


def current_language():
    return QSettings("WorldCocoon", "Cocoon").value("language", "fr")


def set_language(lang):
    QSettings("WorldCocoon", "Cocoon").setValue("language", lang)


def tr(key):
    lang = current_language()
    table = STRINGS.get(lang, STRINGS["fr"])
    return table.get(key, STRINGS["fr"].get(key, key))
