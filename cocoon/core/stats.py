"""Statistiques de complexité de l'écriture (pur Python, testable hors UI) + historique `stats.json` dans le cocon.

Métriques retenues pour la v1 :
- mots, caractères, phrases ;
- longueur moyenne des phrases (mots / phrase) ;
- richesse lexicale : type-token ratio (mots uniques / mots totaux) ;
- indice de lisibilité adapté au français : Flesch 207 − 1,015 × (mots/phrase) − 84,6 × (syllabes/mot),
  borné 0–100, avec syllabes comptées en français (groupes de voyelles, « e » muet final et « -ent » non comptés) ;
- proportion de dialogues (segments commençant par « - — " ou contenant « » / " ).
"""

import html as html_module
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Iterator

STATS_FILE = "stats.json"
MIN_SNAPSHOT_INTERVAL_SECONDS = 60
MAX_HISTORY = 500

VOWELS = set("aeiouyàâäéèêëîïôöùûüÿœæ")

_WORD_RE = re.compile(r"[A-Za-zÀ-ÿ0-9œæ]+(?:['’\-][A-Za-zÀ-ÿ]+)*")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+")
_TAG_RE = re.compile(r"(?s)<[^>]+>")


def html_to_text(html_text: str) -> str:
    """Convertit un fragment HTML (QTextDocument) en texte brut : balises supprimées, sauts de paragraphe conservés."""
    if not html_text:
        return ""
    text = re.sub(r"(?is)<(script|style)\b.*?>.*?</\1>", " ", html_text)
    text = re.sub(r"(?is)<br\s*/?>", "\n", text)
    text = re.sub(r"(?is)</(p|div|h[1-6]|li|tr|blockquote)>", "\n", text)
    text = _TAG_RE.sub(" ", text)
    text = html_module.unescape(text)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    return text.strip()


def count_words(text: str) -> int:
    """Compte les mots d'un texte (séquences alphanumériques, apostrophes et tirets internes inclus)."""
    return len(_WORD_RE.findall(text or ""))


def count_syllables_fr(word: str) -> int:
    """Estime le nombre de syllabes d'un mot français (groupes de voyelles ; « e » final muet et « -ent » ignorés)."""
    w = re.sub(r"[^a-zàâäéèêëîïôöùûüÿœæ]", "", word.lower())
    if not w:
        return 0
    groups = 0
    prev_vowel = False
    for ch in w:
        is_vowel = ch in VOWELS
        if is_vowel and not prev_vowel:
            groups += 1
        prev_vowel = is_vowel
    if groups > 1 and w.endswith("e"):
        groups -= 1
    if groups > 1 and w.endswith("ent"):
        groups -= 1
    return max(groups, 1)


def _split_sentences(text: str) -> list:
    """Découpe un texte en phrases : paragraphes (sauts de ligne) puis coupure après . ! ? …"""
    sentences = []
    for paragraph in (text or "").split("\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        for segment in _SENTENCE_SPLIT_RE.split(paragraph):
            segment = segment.strip()
            if segment and _WORD_RE.search(segment):
                sentences.append(segment)
    return sentences


def _is_dialogue(segment: str) -> bool:
    """Heuristique : un segment est un dialogue s'il commence par « - — " ou contient des guillemets."""
    stripped = segment.lstrip()
    if stripped.startswith(("«", '"', "-", "—", "–")):
        return True
    return "«" in segment or '"' in segment


def analyze_text(text: str) -> dict:
    """Calcule toutes les métriques de complexité sur un texte brut et les retourne dans un dict."""
    text = text or ""
    words = _WORD_RE.findall(text)
    sentences = _split_sentences(text)
    word_count = len(words)
    sentence_count = len(sentences)
    unique_words = len({w.lower() for w in words})
    syllables = sum(count_syllables_fr(w) for w in words)
    avg_sentence_len = (word_count / sentence_count) if sentence_count else 0.0
    avg_syllables = (syllables / word_count) if word_count else 0.0
    readability = 0.0
    if word_count and sentence_count:
        readability = 207 - 1.015 * avg_sentence_len - 84.6 * avg_syllables
        readability = max(0.0, min(100.0, readability))
    dialogue_count = sum(1 for s in sentences if _is_dialogue(s))
    return {
        "words": word_count,
        "chars": len(text),
        "sentences": sentence_count,
        "unique_words": unique_words,
        "avg_sentence_len": round(avg_sentence_len, 2),
        "ttr": round(unique_words / word_count, 4) if word_count else 0.0,
        "syllables": syllables,
        "avg_syllables_per_word": round(avg_syllables, 3),
        "readability": round(readability, 1),
        "dialogue_ratio": round(dialogue_count / sentence_count, 4) if sentence_count else 0.0,
    }


def analyze_html(html_text: str) -> dict:
    """Calcule les métriques sur un contenu HTML (converti d'abord en texte brut)."""
    return analyze_text(html_to_text(html_text))


def iter_nodes(nodes: list) -> Iterator[dict]:
    """Itère sur tous les nodes de l'arborescence en profondeur d'abord."""
    for node in nodes:
        yield node
        yield from iter_nodes(node.get("children", []))


def project_text(project, overrides: dict | None = None) -> str:
    """Concatène le texte brut de tous les documents du manuscrit (overrides = contenus non encore écrits, ex. pending_docs)."""
    overrides = overrides or {}
    parts = []
    for node in iter_nodes(project.data.get("tree", [])):
        html = overrides.get(node["id"])
        if html is None:
            html = project.load_document(node["id"])
        part = html_to_text(html)
        if part:
            parts.append(part)
    return "\n".join(parts)


def project_stats(project, overrides: dict | None = None) -> dict:
    """Statistiques de complexité agrégées sur tout le manuscrit du projet."""
    return analyze_text(project_text(project, overrides))


def node_stats(project, doc_id: str, overrides: dict | None = None) -> dict:
    """Statistiques de complexité d'un seul document (node)."""
    overrides = overrides or {}
    html = overrides.get(doc_id)
    if html is None:
        html = project.load_document(doc_id)
    return analyze_html(html)


def stats_by_sticker(project, overrides: dict | None = None) -> dict:
    """Agrège les métriques par sticker : retourne {sticker_id: {"label", "color", "nodes", "stats"}}.

    Le texte de tous les nodes portant un sticker est concaténé puis analysé (les métriques
    sont donc calculées sur l'ensemble, pas moyennées). Un node compte dans chaque sticker
    qu'il porte. Les stickers sans aucun node sont ignorés.
    """
    overrides = overrides or {}
    stickers = {s["id"]: s for s in project.data.get("stickers", [])}
    texts: dict = {sid: [] for sid in stickers}
    counts: dict = {sid: 0 for sid in stickers}
    for node in iter_nodes(project.data.get("tree", [])):
        sid = node.get("sticker")
        if not sid or sid not in stickers:
            continue
        html = overrides.get(node["id"])
        if html is None:
            html = project.load_document(node["id"])
        part = html_to_text(html)
        if part:
            texts[sid].append(part)
            counts[sid] += 1
    result = {}
    for sid, sticker in stickers.items():
        if counts[sid] == 0:
            continue
        result[sid] = {
            "label": sticker.get("label") or sid[:8],
            "color": sticker.get("color", "#888888"),
            "nodes": counts[sid],
            "stats": analyze_text("\n".join(texts[sid])),
        }
    return result


def stats_file(root: str | Path) -> Path:
    """Retourne le chemin du fichier d'historique `stats.json` à la racine du cocon."""
    return Path(root) / STATS_FILE


def load_history(root: str | Path) -> list:
    """Charge l'historique des snapshots (liste de dicts horodatés) ; liste vide si absent ou illisible."""
    path = stats_file(root)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (TypeError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    return [entry for entry in data if isinstance(entry, dict)]


def record_snapshot(root: str | Path, stats: dict) -> list:
    """Ajoute un snapshot horodaté à l'historique (au plus un par minute, plafonné à MAX_HISTORY) et retourne l'historique."""
    history = load_history(root)
    now = datetime.now()
    if history:
        try:
            last_date = datetime.fromisoformat(history[-1].get("date", ""))
        except (TypeError, ValueError):
            last_date = None
        if last_date is not None and (now - last_date).total_seconds() < MIN_SNAPSHOT_INTERVAL_SECONDS:
            return history
    entry = {"date": now.isoformat(timespec="seconds")}
    entry.update(stats)
    history.append(entry)
    history = history[-MAX_HISTORY:]
    path = stats_file(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    return history
