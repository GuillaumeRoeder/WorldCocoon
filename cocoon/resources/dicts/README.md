# Dictionnaires du correcteur (embarqués)

Chargés par `cocoon/core/spell.py` via spylls (Hunspell). Embarqués au packaging PyInstaller avec le reste de `cocoon/resources/` (`--add-data`).

| Fichiers | Source | Licence |
|---|---|---|
| `fr_FR.dic` / `fr_FR.aff` | **Dicollecte** (dictionnaire français Hunspell, voir `fr_FR.README.txt`) | MPL 2.0 |
| `en_US.dic` / `en_US.aff` | SCOWL / Hunspell en_US | compatible GPL/LGPL/MPL |

Le dictionnaire anglais est **optionnel** (la langue se règle par projet, `spell_lang` dans `project.json`, FR par défaut).
Mots perso par projet : `user.dic` à la racine du cocon (un mot par ligne).
