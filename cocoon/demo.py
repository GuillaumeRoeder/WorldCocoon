from . import storage
from .project import Project

DEMO_LANGUAGE = {
    "fr": {
        "name": "Démo Cocoon",
        "folder": "Acte I",
        "ch1": "Chapitre 1 — L'aube",
        "ch1_body": "<p>Il était une fois un monde né dans un cocon…</p><p>Écrivez ici. Tapez trois tirets --- pour obtenir un tiret cadratin, et Entrée crée directement un nouveau paragraphe.</p>",
        "ch2": "Chapitre 2 — La forêt",
        "ch2_body": "<p>Le deuxième chapitre commence ici.</p>",
        "ch1_notes": "<p>Note de chapitre : la protagoniste s'appelle <b>Aeliana</b>.</p>",
        "wiki_cat": "Noms propres",
        "wiki_note_title": "Aeliana",
        "wiki_note": "Elfe de la forêt de Velmora, née en l'an 1204 du calendrier du Cocon.",
    },
    "en": {
        "name": "Cocoon Demo",
        "folder": "Act I",
        "ch1": "Chapter 1 — Dawn",
        "ch1_body": "<p>Once upon a time, a world was born in a cocoon…</p><p>Write here. Type three dashes --- for an em dash, and Enter directly creates a new paragraph.</p>",
        "ch2": "Chapter 2 — The forest",
        "ch2_body": "<p>The second chapter starts here.</p>",
        "ch1_notes": "<p>Chapter note: the protagonist is <b>Aeliana</b>.</p>",
        "wiki_cat": "Proper names",
        "wiki_note_title": "Aeliana",
        "wiki_note": "Elf of the Velmora forest, born in the year 1204 of the Cocoon calendar.",
    },
}


def create_demo(root, language="fr"):
    strings = DEMO_LANGUAGE.get(language, DEMO_LANGUAGE["fr"])
    project = Project.create(root, strings["name"], language)
    folder = project.add_folder()
    project.rename(folder["id"], strings["folder"])
    ch1 = project.add_document(folder["id"])
    project.rename(ch1["id"], strings["ch1"])
    storage.write_document(root, ch1["id"], strings["ch1_body"])
    ch2 = project.add_document(folder["id"])
    project.rename(ch2["id"], strings["ch2"])
    storage.write_document(root, ch2["id"], strings["ch2_body"])
    project.set_notes(ch1["id"], strings["ch1_notes"])
    category = project.add_wiki_category(strings["wiki_cat"])
    note = project.add_wiki_note(category["id"], strings["wiki_note_title"])
    project.set_wiki_note(category["id"], note["id"], strings["wiki_note"])
    return project
