"""Sons de machine à écrire, synthétisés à la volée (aucun fichier audio embarqué).

Trois variantes (touche / espace / retour chariot) sont générées en WAV 16 bits dans un dossier
temporaire puis jouées via QSoundEffect. Désactivés par défaut (QSettings « typewriter_sound »).
"""

import math
import random
import struct
import tempfile
import wave
from pathlib import Path

from PySide6.QtCore import QSettings


def sounds_enabled() -> bool:
    """Retourne True si les sons de machine à écrire sont activés (False par défaut)."""
    return bool(QSettings("WorldCocoon", "Cocoon").value("typewriter_sound", False, type=bool))


def set_sounds_enabled(enabled: bool) -> None:
    """Active ou désactive les sons de machine à écrire (persisté globalement)."""
    QSettings("WorldCocoon", "Cocoon").setValue("typewriter_sound", bool(enabled))


def _cache_dir() -> Path:
    """Dossier temporaire mis en cache pour les WAV générés."""
    return Path(tempfile.gettempdir()) / "cocoon_sounds"


def _synth(path: Path, freq: float, duration: float, decay: float, noise: float) -> None:
    """Génère un « clic » de machine à écrire : bruit décroissant + sinus à `freq` Hz, écrit en WAV 16 bits mono."""
    rate = 22050
    frames = int(rate * duration)
    rng = random.Random(int(freq * 1000 + duration * 100))
    with wave.open(str(path), "w") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        data = bytearray()
        for i in range(frames):
            t = i / rate
            env = math.exp(-decay * t)
            sample = noise * rng.uniform(-1, 1) * env * 0.6 + math.sin(2 * math.pi * freq * t) * env * 0.7
            sample = max(-1.0, min(1.0, sample))
            data += struct.pack("<h", int(sample * 32767 * 0.8))
        wav.writeframes(bytes(data))


def ensure_sound_files() -> dict:
    """Génère les WAV de base s'ils manquent et retourne {variante: chemin}."""
    directory = _cache_dir()
    directory.mkdir(parents=True, exist_ok=True)
    specs = {
        "key": (1800.0, 0.045, 90.0, 0.9),
        "space": (900.0, 0.06, 60.0, 0.8),
        "return": (2400.0, 0.09, 40.0, 0.5),
    }
    paths = {}
    for name, (freq, duration, decay, noise) in specs.items():
        path = directory / f"{name}.wav"
        if not path.exists():
            _synth(path, freq, duration, decay, noise)
        paths[name] = str(path)
    return paths


class Typewriter:
    """Lecteur de sons de machine à écrire : un QSoundEffect par variante, volume aléatoire à chaque frappe."""

    def __init__(self):
        """Initialise le cache d'effets (vide) ; `_broken` désactive tout si QtMultimedia est indisponible."""
        self._effects: dict = {}
        self._broken = False

    def play(self, kind: str = "key") -> None:
        """Joue le son demandé (« key », « space », « return ») ; no-op silencieux si désactivé ou si l'audio est indisponible."""
        if self._broken or not sounds_enabled():
            return
        try:
            from PySide6.QtCore import QUrl
            from PySide6.QtMultimedia import QSoundEffect

            files = ensure_sound_files()
            if kind not in files:
                kind = "key"
            if kind not in self._effects:
                effect = QSoundEffect()
                effect.setSource(QUrl.fromLocalFile(files[kind]))
                self._effects[kind] = effect
            effect = self._effects[kind]
            effect.setVolume(random.uniform(0.25, 0.5))
            effect.play()
        except Exception:
            self._broken = True


_typewriter = None


def typewriter() -> Typewriter:
    """Retourne l'instance globale (singleton) du lecteur de sons."""
    global _typewriter
    if _typewriter is None:
        _typewriter = Typewriter()
    return _typewriter
