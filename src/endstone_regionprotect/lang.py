"""Small JSON based localization helper for player facing plugin text."""

import json
from importlib.resources import files

_language = "en"
_catalogues: dict[str, dict[str, str]] = {}


def set_language(language: str) -> str:
    """Select a supported language and return the selected language code."""
    global _language
    requested = language.strip().lower().replace("-", "_")
    _language = "fr" if requested in {"fr", "fr_fr", "french", "français"} else "en"
    return _language


def _catalogue(language: str) -> dict[str, str]:
    if language not in _catalogues:
        resource = files("endstone_regionprotect").joinpath("lang", f"{language}.json")
        _catalogues[language] = json.loads(resource.read_text(encoding="utf-8"))
    return _catalogues[language]


def tr(key: str, **values: object) -> str:
    """Translate a key, falling back to English if a translation is missing."""
    text = _catalogue(_language).get(key, _catalogue("en").get(key, key))
    return text.format(**values)
