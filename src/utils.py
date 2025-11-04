from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable, Optional, Union

import pandas as pd
import requests


_SRC_DIR = Path(__file__).resolve().parent
ROOT_DIR = _SRC_DIR.parent
DATA_DIR = ROOT_DIR / "data"
CHARTS_DIR = ROOT_DIR / "charts"

_DEFAULT_USER_AGENT = "us-china-divergence/1.0 (+https://github.com/liamosullivan/us-china-divergence)"
_WB_API = "https://api.worldbank.org/v2/en/indicator"
_THEME_HANDLES: Optional["ThemeHandles"] = None


def _ensure_dir(path: Union[str, Path]) -> Path:
    """Create the directory if it doesn't exist and return it as a Path."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def savefig(fig, filename: str, *, directory: Union[str, Path] = CHARTS_DIR, formats: Iterable[str] = ("png",), **savefig_kwargs) -> None:
    """
    Save a Matplotlib figure to the charts directory (default as PNG).
    """
    directory_path = _ensure_dir(directory)
    dpi = savefig_kwargs.pop("dpi", 300)
    for ext in formats:
        ext = ext.lstrip(".")
        output_path = directory_path / f"{filename}.{ext}"
        fig.savefig(output_path, dpi=dpi, bbox_inches="tight", **savefig_kwargs)


@dataclass(frozen=True)
class ThemeHandles:
    title: callable
    glow: callable
    caption: callable


def configure_theme() -> ThemeHandles:
    """
    Import the shared theme exactly once and return callable handles.
    """
    global _THEME_HANDLES
    if _THEME_HANDLES is None:
        try:
            from theme import caption as theme_caption, glow as theme_glow, title as theme_title, use as theme_use
        except ModuleNotFoundError:  # pragma: no cover - CLI entrypoints
            from src.theme import caption as theme_caption, glow as theme_glow, title as theme_title, use as theme_use

        theme_use()
        _THEME_HANDLES = ThemeHandles(title=theme_title, glow=theme_glow, caption=theme_caption)
    return _THEME_HANDLES


def format_caption(source_text: str, *, downloaded: Optional[str] = None, signature: str = "@liamosullivan") -> str:
    """
    Build a consistent caption string for all charts.
    """
    parts = [source_text]
    if downloaded:
        parts.append(f"downloaded {downloaded}")
    parts.append(signature)
    return " · ".join(parts)


def today_iso() -> str:
    """Return today's date in ISO format (YYYY-MM-DD)."""
    return date.today().isoformat()


def fetch_world_bank_indicator(
    indicator: str,
    *,
    cache_dir: Union[str, Path] = DATA_DIR,
    session: Optional[requests.Session] = None,
    user_agent: str = _DEFAULT_USER_AGENT,
) -> pd.DataFrame:
    """
    Download (or reuse cached) World Bank WDI CSV data for a given indicator.
    """
    cache_dir = _ensure_dir(cache_dir)
    zip_path = Path(cache_dir) / f"{indicator}.zip"

    if zip_path.exists():
        content = zip_path.read_bytes()
    else:
        sess = session or requests.Session()
        url = f"{_WB_API}/{indicator}?downloadformat=csv"
        headers = {"User-Agent": user_agent}
        resp = sess.get(url, headers=headers, timeout=60)
        resp.raise_for_status()
        content = resp.content
        zip_path.write_bytes(content)

    return _read_world_bank_zip(content, indicator)


def _read_world_bank_zip(content: bytes, indicator: str) -> pd.DataFrame:
    """Extract the main data CSV from a World Bank ZIP payload."""
    prefix = f"API_{indicator}".lower()
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        data_name = None
        for name in zf.namelist():
            lower = name.lower()
            if lower.startswith(prefix) and lower.endswith(".csv") and "metadata" not in lower:
                data_name = name
                break
        if data_name is None:
            raise RuntimeError(f"Could not find data CSV for indicator {indicator} in ZIP bundle.")

        with zf.open(data_name) as fh:
            return pd.read_csv(fh, skiprows=4)


__all__ = [
    "ROOT_DIR",
    "DATA_DIR",
    "CHARTS_DIR",
    "savefig",
    "configure_theme",
    "format_caption",
    "today_iso",
    "fetch_world_bank_indicator",
]
