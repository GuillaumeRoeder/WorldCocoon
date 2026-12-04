"""Correcteur orthographique 100 % local : Hunspell via spylls (MPL 2.0) + dictionnaires embarqués
(`cocoon/resources/dicts/`) + mots perso par projet (`user.dic` dans le cocon).

Si spylls ou le dictionnaire manque, le correcteur est inactif et tout est considéré comme correct (dégradé gracieux).
"""

import re
import threading
from pathlib import Path

from PySide6.QtCore import QSettings

RESOURCES_DIR = Path(__file__).resolve().parent.parent / "resources"
DICTS_DIR = RESOURCES_DIR / "dicts"


def spell_enabled() -> bool:
    """Retourne True si le correcteur est activé (persisté globalement, True par défaut)."""
    return bool(QSettings("WorldCocoon", "Cocoon").value("spell_enabled", True, type=bool))


def set_spell_enabled(enabled: bool) -> None:
    """Active/désactive le correcteur orthographique (persisté globalement)."""
    QSettings("WorldCocoon", "Cocoon").setValue("spell_enabled", bool(enabled))

DEFAULT_LANG = "fr"
LANG_DICTS = {"fr": "fr_FR", "en": "en_US"}

_WORD_RE = re.compile(r"[A-Za-zÀ-ÿŒœÆæ]+(?:['’\-][A-Za-zÀ-ÿ]+)*")


def available_languages() -> list:
    """Retourne les langues dont le dictionnaire embarqué est présent (ex. ['fr', 'en'])."""
    langs = []
    for lang, prefix in LANG_DICTS.items():
        if (DICTS_DIR / f"{prefix}.dic").exists() and (DICTS_DIR / f"{prefix}.aff").exists():
            langs.append(lang)
    return langs


def dict_base_path(lang: str) -> str | None:
    """Retourne le chemin de base (sans extension) du dictionnaire de la langue, ou None si absent."""
    prefix = LANG_DICTS.get(lang)
    if not prefix:
        return None
    base = DICTS_DIR / prefix
    if (DICTS_DIR / f"{prefix}.dic").exists() and (DICTS_DIR / f"{prefix}.aff").exists():
        return str(base)
    return None


def split_words(text: str) -> list:
    """Découpe un texte en mots : retourne une liste de (mot, début, longueur)."""
    return [(m.group(0), m.start(), len(m.group(0))) for m in _WORD_RE.finditer(text or "")]


class SpellChecker:
    """Vérifie et suggère via spylls (Hunspell) ; les mots perso (user.dic) sont toujours acceptés."""

    def __init__(self, lang: str = DEFAULT_LANG, user_words: list | None = None):
        """Charge le dictionnaire embarqué de la langue ; inactif si spylls ou le dictionnaire manque."""
        self.lang = lang if lang in LANG_DICTS else DEFAULT_LANG
        self.user_words = {w.strip().lower() for w in (user_words or []) if w.strip()}
        self._dict = None
        try:
            from spylls.hunspell import Dictionary

            base = dict_base_path(self.lang)
            if base is not None:
                self._dict = Dictionary.from_files(base)
        except Exception:
            self._dict = None

    @property
    def active(self) -> bool:
        """True si le moteur Hunspell est chargé (sinon tout est considéré comme correct)."""
        return self._dict is not None

    def check(self, word: str) -> bool:
        """True si le mot est correct (dictionnaire + mots perso) ; True aussi si le correcteur est inactif."""
        word = (word or "").strip()
        if not word:
            return True
        if word.lower() in self.user_words:
            return True
        if not self.active:
            return True
        return bool(self._dict.lookup(word))

    def suggest(self, word: str) -> list:
        """Retourne la liste des suggestions Hunspell pour un mot fautif (vide si inactif)."""
        if not self.active or not (word or "").strip():
            return []
        return list(self._dict.suggest(word.strip()))

    def add_user_word(self, word: str) -> None:
        """Ajoute un mot aux mots perso de la session (la persistance dans user.dic est faite par le projet)."""
        word = (word or "").strip()
        if word:
            self.user_words.add(word.lower())


def normalize_word_for_suggest(word: str) -> str:
    """Normalise un mot pour la suggestion : minuscules, on garde le plus long segment alphabétique
    (évite les cas pathologiques type « s'éffraient » qui font exploser le temps de spylls), tronqué à 24 caractères."""
    parts = re.split(r"[^0-9a-zà-ÿœæ]+", (word or "").lower())
    best = max(parts, key=len) if parts else ""
    return best[:24]


def suggest_with_timeout(checker, word: str, timeout: float = 4.0, limit: int = 8) -> list:
    """Suggestions Hunspell d'un mot fautif, exécutées dans un thread avec timeout borné :
    retourne [] si le calcul dépasse `timeout` secondes (spylls, 100 % Python, peut bloquer très longtemps
    sur certains mots — ex. avec apostrophe — et figer l'UI au clic droit)."""
    if checker is None or not getattr(checker, "active", False) or not (word or "").strip():
        return []
    holder: dict = {}

    def work() -> None:
        try:
            holder["s"] = checker.suggest(word)[:limit]
        except Exception:
            holder["s"] = []

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    thread.join(timeout)
    return holder.get("s", [])
