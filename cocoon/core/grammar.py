"""Mini-correcteur de confusions fréquentes en français (grammaire/orthographe de mots), 100 % local et testable.

Ce n'est PAS un analyseur grammatical complet (LanguageTool nécessiterait un serveur Java, exclu du « 100 % local ») :
une table de règles heuristiques sur les confusions les plus courantes (a/à, sa/ça, ou/où, peu/peut, etc.),
filtrées par un mini-contexte (mot précédent / suivant) pour limiter les faux positifs. Les suggestions
apparaissent au clic droit sur un mot, à côté des suggestions orthographiques du correcteur (spylls)."""

PRONOMS_SUJETS = {"je", "tu", "il", "elle", "on", "nous", "vous", "ils", "elles"}

# Chaque règle : mot (en minuscules, sans ponctuation), suggestions, hint affiché, et `when(prev, next)` optionnel.
CONFUSIONS = [
    {"word": "a", "suggest": ["à"], "hint": "préposition « à » (« a » = verbe avoir, seulement après un pronom sujet)",
     "when": lambda p, n: p not in PRONOMS_SUJETS},
    {"word": "sa", "suggest": ["ça"], "hint": "« ça va » prend un cédilla", "when": lambda p, n: n == "va"},
    {"word": "ou", "suggest": ["où"], "hint": "« où » (lieu/temps) vs « ou » (ou bien)"},
    {"word": "ces", "suggest": ["ses"], "hint": "« ces » (démonstratif) vs « ses » (possessif)"},
    {"word": "cest", "suggest": ["c'est"], "hint": "ellipse : « c'est »"},
    {"word": "c'est", "suggest": ["ces"], "hint": "« ces » + nom (démonstratif)", "when": lambda p, n: bool(n)},
    {"word": "peu", "suggest": ["peut"], "hint": "« il/elle/on peu » → « peut » (verbe pouvoir)",
     "when": lambda p, n: p in {"il", "elle", "on"}},
    {"word": "la", "suggest": ["l'a"], "hint": "« il/elle la + participe » → « l'a » (verbe avoir)",
     "when": lambda p, n: p in {"il", "elle", "on", "je"} and n.endswith(("é", "ée", "és", "ées", "i", "it", "u"))},
    {"word": "leur", "suggest": ["leurs"], "hint": "« leurs » devant un nom pluriel", "when": lambda p, n: bool(n)},
    {"word": "sur", "suggest": ["sûr"], "hint": "« je suis sûr » (adjectif) vs « sur » (préposition)",
     "when": lambda p, n: p in PRONOMS_SUJETS},
    {"word": "mes", "suggest": ["mets"], "hint": "« je/tu mes » → « je/tu mets » (verbe mettre)",
     "when": lambda p, n: p in {"je", "tu"}},
    {"word": "mieux", "suggest": ["meilleur"], "hint": "« meilleur » (adjectif + nom) vs « mieux » (adverbe)",
     "when": lambda p, n: bool(n)},
    {"word": "d'avantage", "suggest": ["davantage"], "hint": "« davantage » s'écrit en un seul mot"},
    {"word": "parmis", "suggest": ["parmi"], "hint": "« parmi » ne prend pas de -s"},
    {"word": "tache", "suggest": ["tâche"], "hint": "« tâche » prend un accent circonflexe"},
]

_WORD_STRIP = ".,;:!?«»\"'()"


def grammar_suggestions(word: str, prev_word: str = "", next_word: str = "") -> list:
    """Suggestions de correction pour `word` (mot sous le curseur) : liste de (suggestion, hint).

    `prev_word` / `next_word` = mots voisins dans le paragraphe (mini-contexte pour filtrer les règles).
    """
    w = (word or "").strip().strip(_WORD_STRIP).lower()
    if not w:
        return []
    prev = (prev_word or "").strip(_WORD_STRIP).lower()
    nxt = (next_word or "").strip(_WORD_STRIP).lower()
    out = []
    for rule in CONFUSIONS:
        if rule["word"] != w:
            continue
        when = rule.get("when")
        if when is None or when(prev, nxt):
            for suggestion in rule["suggest"]:
                out.append((suggestion, rule["hint"]))
    return out


def neighbors_at(block_text: str, start: int, length: int) -> tuple:
    """Retourne (mot_précédent, mot_suivant) autour de la plage [start, start+length) dans `block_text`."""
    before = block_text[:start].split()
    after = block_text[start + length:].split()
    return (before[-1] if before else ""), (after[0] if after else "")
