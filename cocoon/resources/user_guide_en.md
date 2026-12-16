# User guide — Cocoon

Cocoon is a long-form writing tool in the style of Scrivener, **100 % local**: each project is a plain folder (the "cocoon") that you fully own — copyable, versionable, no cloud, no subscription. Available on **Linux and Windows**.

## 1. Launching Cocoon

- Open Cocoon: the **home page** appears (castle button in the menu bar to get back to it anytime). On the home page, only the menus useful without a project remain visible: **File, Language, View (themes), Help** — Project, AI, Export, Sound and Cloud appear when a project is open.
- **Create a project**: pick a root folder first, then a name — the cocoon is created in `<root>/<name>`.
- **Open a project**: select an existing cocoon folder (no archive needed).
- **Recent projects**: list on the home page, with backups (▸ button) and right-click to delete a project from disk.

## 2. Manuscript tree

- **« Book »** root (parent of all nodes, cannot be deleted) + always-visible **trash 🗑**.
- Add nodes (root, child, above/below), create a **parent for a selection**, reorder by **drag & drop**. **Double-click or F2** on a node = inline rename right in the tree.
- Right-click: rename, delete (to trash), set a colored **sticker**.
- A new project starts with a « First note » node.

## 3. Writing

- **WYSIWYG** editor: bold, italic, underline, alignments, font and size, real paragraphs.
- Writer shortcuts: `---` becomes an em dash (—) ; Enter creates a new paragraph (manuscript-style indent, adjustable).
- Word/character counts in the status bar (current document + whole project).
- **Focus mode** (F11 or View menu): full screen, only the editor remains. **Esc exits it** — and if the window was already full screen, it **stays full screen**.
- Optional typewriter sounds (View menu).

## 4. Comments

- Right-click a **selection** → « Add a comment… » (text + color, yellow by default): the text is highlighted.
- **Hovering** a commented area shows the comment as a tooltip. If it also contains a **glossary term**, its definition appears right below.
- Right-click the area → « Delete this comment ». Stored per node, their positions follow text edits.

## 5. Characters

- « Characters » panel under the tree: add a sheet (name, age, description, sticker), open with ▸, delete with ✕ (confirmation).
- Character names are **known to the functional glossary**: autocompletion, spell checker, **blue highlight in the editor**, and on **hovering the name**, the tooltip shows the **sheet** (« Age: … — description »).

## 6. Notes and Wiki (vrac)

- **Notes of the current node** block at the top of the right panel (named tabs, « + » to add).
- **Wiki** tab: mini tree of wikinodes (vrac) with its own editor, right-clicks to create/rename/delete.

## 7. Glossary

- **Glossary** tab (right panel): field + « Add » for a new **term** (word or multi-word expression, e.g. « a rabbit »); right-click → « Delete this word ».
- **Optional description**: select a term, fill the field below — saved in the project (field greyed out while no term is selected).
- **In the editor**: glossary terms appear **in blue** (typed or autocompleted); on **hover**, a tooltip shows « **term** : description ».
- **Autocompletion** like a code editor: from 2 letters, a suggestions popup (glossary only); ↑/↓ + Enter/Tab to insert, Esc to close.
- **Dictionary export**: menu **Export → « Export the glossary… »** → PDF, ODT or DOCX: heading title, **definitions list** (sorted terms, bold, « : description »), then a **blank separating line** and the **« Terms without definition »** section listing separately the terms that have none.
- The glossary is **ignored by the spell checker** (no red underline).

## 8. Spell checker (100 % local)

- Mistakes underlined in red ; **right-click** a word: suggestions first, then « Add to dictionary » (per-project personal dictionary).
- Mini corrector for common confusions (a/à, sa/ça, ou/où, peu/peut…) with contextual hints.
- Spell checker language chosen per project (View menu → Spell checker language ▸ : FR by default, EN…).

## 9. Search

- Search bar in the editor (View menu) + search across the whole project.

## 10. Statistics

- View menu → Statistics…: words, characters, sentences, lexical richness, readability index (French), dialogue ratio, breakdown by sticker; timestamped history in the cocoon.

## 11. Saving and backups

- **Dynamic saving** (on every change, by default) or **manual** (Ctrl+S) — mode remembered per project.
- **Backups**: the « Backup » button freezes the project into `backups/` ; opening a backup loads it in memory without touching disk until you save.

## 12. Export

- **Manuscript**: menu Export → « Export manuscript… » → **« Preview… »** to preview the render with the chosen settings, then PDF, ODT or DOCX. **Your settings (format, delimiter, uniform font) are remembered** from one time to the next. Only the options relevant to the chosen delimiter are shown. **Tab indents** (dialogue/paragraph indentation) are preserved on export.
- **Glossary**: « Export the glossary… » (see §7).

## 13. Transferring a project / privacy

- A cocoon is a folder: copy it to move it to another machine, then « Open a project… ».
- **No data ever leaves your machine** (except the AI chat if you deliberately paste text into it — see §14).
- **Share by code** (Cloud menu): « **Push a share-by-code…** » sends the project **encrypted** (AES-256-GCM) into `<cloud folder>/shares/<CODE>` and displays a `XXXX-XXXX` code. This code is **also the encryption password**: share it privately. « **Retrieve a project by code…** » (available even from the home page) fetches the project from the cloud folder, checks integrity (SHA-256) and decrypts it.

## 14. AI chat (Mistral)

- **« AI chat »** tab in the right panel, at the bottom next to the glossary.
- **Personal API key**: entered in **AI → Config…** (key field + model choice). It is stored **outside the cocoon** (system keyring, else `~/.config/cocoon/keys.json`) — **never in `project.json`**, so never versioned with the project.
- The tab is **greyed out** if the key is missing, invalid or unreachable (the key is validated when the project opens); a status message explains why.
- Type a question, **Send** (or Enter): your message appears as a **blue bubble on the right**, an animated **« AI is thinking… »** indicator shows while waiting (input locked), then the answer arrives as a **grey bubble on the left**, with its **Markdown rendered** (readable bold, headings, lists, tables) and a **« Copy »** link inside the bubble to put it in the clipboard. Your messages stay plain text. **« New session »** clears the conversation **after confirmation** (history is ephemeral).
- The history is **ephemeral**: memory only, lost when the project closes, never written to disk.

## 15. Main shortcuts

| Shortcut | Action |
|---|---|
| Ctrl+S | Save (manual mode) |
| F11 | Focus mode |
| Esc | Exit focus mode / close search |
| Ctrl+Z / Ctrl+Shift+Z (or Ctrl+Y) | Undo / redo in the editor |
| Ctrl++ / Ctrl+- / Ctrl+0 | Interface zoom |
| ↑/↓ + Enter/Tab | Navigate/insert in autocompletion |
