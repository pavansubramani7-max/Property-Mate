"""Configuration loader for Property-Mate."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_yaml_simple(path: Path) -> Dict[str, Any]:
    try:
        import yaml  # type: ignore

        with path.open("r", encoding="utf-8") as fh:
            loaded = yaml.safe_load(fh)
            return loaded if isinstance(loaded, dict) else {}
    except ImportError:
        return {}


@lru_cache(maxsize=1)
def load_config() -> Dict[str, Any]:
    defaults: Dict[str, Any] = {
        "app": {
            "name": "Property-Mate",
            "tagline": "Understand your property. Know your documents. Make informed decisions.",
            "version": "1.0.0",
        },
        "privacy": {
            "temp_base_dir": "data/tmp",
            "temp_expiry_minutes": 30,
            "session_timeout_minutes": 30,
            "persist_documents": False,
            "log_sensitive_fields": False,
        },
        "ocr": {
            "default_languages": ["eng", "kan", "hin"],
            "low_confidence_threshold": 70,
            "render_dpi": 180,
            "enable_preprocessing": True,
        },
        "validation": {
            "fuzzy_name_threshold": 82,
            "min_survey_confidence": 65,
        },
        "auth": {
            "database_path": "data/property_mate.db",
            "allow_remember_me": False,
            "min_password_length": 8,
        },
    }
    cfg_path = PROJECT_ROOT / "config.yaml"
    if cfg_path.exists():
        loaded = _load_yaml_simple(cfg_path)
        for section, vals in loaded.items():
            if isinstance(vals, dict) and section in defaults:
                defaults[section].update(vals)
            else:
                defaults[section] = vals
    return defaults


def get_database_path() -> Path:
    cfg = load_config()
    rel = Path(cfg["auth"]["database_path"])
    return rel if rel.is_absolute() else PROJECT_ROOT / rel


def get_temp_base_dir() -> Path:
    cfg = load_config()
    rel = Path(cfg["privacy"]["temp_base_dir"])
    return rel if rel.is_absolute() else PROJECT_ROOT / rel
