# Chart: Per-adult wealth and wealth-to-income ratio — United States vs China
# Source: WID.world manual export (PPP, constant euros, adults)
# Outputs:
#   charts/04a_per_adult_wealth_us_china.{png,svg}
#   charts/04b_wealth_to_income_ratio_us_china.{png,svg}

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from utils import CHARTS_DIR, DATA_DIR, configure_theme, format_caption, savefig, today_iso

THEME = configure_theme()
theme_title = THEME.title
theme_glow = THEME.glow
theme_caption = THEME.caption

INFILE = DATA_DIR / "wid_wealth_income_us_china.csv"  # manual export

COL_CODES = {
    "USA": {
        "income": ("anninc_992_i_us", re.compile(r"^anninc_992_i_us", re.I)),
        "wealth": ("anweal_992_i_us", re.compile(r"^anweal_992_i_us", re.I)),
    },
    "China": {
        "income": ("anninc_992_i_cn", re.compile(r"^anninc_992_i_cn", re.I)),
        "wealth": ("anweal_992_i_cn", re.compile(r"^anweal_992_i_cn", re.I)),
    },
}


def read_wid_export(path: Path) -> pd.DataFrame:
    """Read a WID export that may be CSV or a zip containing a CSV."""
    if not path.exists():
        raise FileNotFoundError(f"WID export not found at {path}")

    encodings = ("utf-8", "utf-8-sig", "latin-1")

    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as zf:
            csv_members = [name for name in zf.namelist() if name.lower().endswith(".csv")]
            if not csv_members:
                raise RuntimeError(
                    "The supplied WID export appears to be a zipped Numbers/Excel workbook. "
                    "Please download a CSV export from wid.world."
                )
            csv_bytes = zf.read(csv_members[0])
        for encoding in encodings:
            try:
                return _read_wid_csv(io.BytesIO(csv_bytes), encoding)
            except UnicodeDecodeError:
                continue
        raise RuntimeError(
            "Unable to decode CSV contained in the ZIP. Tried encodings: utf-8, utf-8-sig, latin-1."
        )

    for encoding in encodings:
        try:
            return _read_wid_csv(path, encoding)
        except UnicodeDecodeError:
            continue

    raise RuntimeError("Unable to read WID export. Tried encodings: utf-8, utf-8-sig, latin-1.")


def _read_wid_csv(buffer, encoding: str) -> pd.DataFrame:
    """Read a WID CSV using the documented semicolon delimiter and tidy up headers."""
    df = pd.read_csv(
        buffer,
        encoding=encoding,
        sep=";",
        skiprows=1,
        engine="python",
    )

    cleaned_cols = []
    for col in df.columns:
        col_str = str(col).replace('"', "").strip()
        col_str = re.sub(r"\s+", " ", col_str)
        if col_str.lower().startswith(("anninc_", "anweal_")):
            col_str = col_str.split()[0]
        cleaned_cols.append(col_str)
    df.columns = cleaned_cols
    if "Percentile" in df.columns:
        df = df[df["Percentile"].astype(str).str.strip().str.lower() == "pall"]
        df = df.drop(columns=["Percentile"])

    return df.reset_index(drop=True)


def pick_column(df: pd.DataFrame, *, code_key: str, country: str) -> str:
    code, pattern = COL_CODES[country][code_key]
    matches = [c for c in df.columns if pattern.search(c)]
    if not matches:
        available = ", ".join(df.columns)
        raise ValueError(f"Could not find column '{code}' for {country}. Available columns: {available}")
    return matches[0]


def tidy_wid(df: pd.DataFrame) -> pd.DataFrame:
    year_col = "Year" if "Year" in df.columns else "year"
    rows = []
    for country_key in ["USA", "China"]:
        inc_col = pick_column(df, code_key="income", country=country_key)
        wealth_col = pick_column(df, code_key="wealth", country=country_key)
        sub = df[[year_col, inc_col, wealth_col]].copy()
        sub.rename(columns={inc_col: "income_ppp", wealth_col: "wealth_ppp"}, inplace=True)
        sub["country"] = "United States" if country_key == "USA" else "China"
        rows.append(sub)

    tidy = pd.concat(rows, ignore_index=True)
    tidy[year_col] = pd.to_numeric(tidy[year_col], errors="coerce")
    tidy = tidy.dropna(subset=[year_col])
    tidy["income_ppp"] = pd.to_numeric(tidy["income_ppp"], errors="coerce")
    tidy["wealth_ppp"] = pd.to_numeric(tidy["wealth_ppp"], errors="coerce")
    tidy = tidy[tidy[year_col] >= 1990]
    tidy["wealth_to_income"] = tidy["wealth_ppp"] / tidy["income_ppp"]
    tidy = tidy.sort_values(["country", year_col])
    tidy.rename(columns={year_col: "year"}, inplace=True)
    return tidy


def chart_per_adult_wealth(tidy: pd.DataFrame, *, downloaded_on: str) -> None:
    fig, ax = plt.subplots(figsize=(10, 6))
    for country in ["United States", "China"]:
        sub = tidy[tidy["country"] == country]
        ax.plot(sub["year"], sub["wealth_ppp"], label=country)

    theme_title(
        ax,
        "Per-Adult National Wealth (PPP, constant) — United States vs China",
        "WID.world export · PPP, constant (2024) euros",
        subtitle_loc="below",
    )
    theme_glow(ax)
    ax.set_xlabel("Year")
    ax.set_ylabel("Currency: PPP, constant (WID export)")
    ax.legend()
    ax.margins(x=0.02)
    fig.tight_layout(rect=[0, 0.04, 1, 0.92])
    caption = format_caption("Source: WID.world (2024 release)", downloaded=downloaded_on)
    theme_caption(fig, caption)

    filename = "04a_per_adult_wealth_us_china"
    savefig(fig, filename, formats=("png", "svg"), dpi=200)
    plt.close(fig)
    for ext in ("png", "svg"):
        print(f"[saved] {CHARTS_DIR / f'{filename}.{ext}'}")


def chart_wealth_to_income(tidy: pd.DataFrame, *, downloaded_on: str) -> None:
    fig, ax = plt.subplots(figsize=(10, 6))
    for country in ["United States", "China"]:
        sub = tidy[tidy["country"] == country]
        ax.plot(sub["year"], sub["wealth_to_income"], label=country)

    theme_title(
        ax,
        "Private Wealth-to-National Income Ratio — United States vs China",
        "Per-adult wealth ÷ per-capita national income (PPP, constant)",
        subtitle_loc="below",
    )
    theme_glow(ax)
    ax.set_xlabel("Year")
    ax.set_ylabel("Ratio (× income)")
    ax.legend()
    ax.margins(x=0.02)
    fig.tight_layout(rect=[0, 0.04, 1, 0.92])
    caption = format_caption("Source: WID.world (2024 release)", downloaded=downloaded_on)
    theme_caption(fig, caption)

    filename = "04b_wealth_to_income_ratio_us_china"
    savefig(fig, filename, formats=("png", "svg"), dpi=200)
    plt.close(fig)
    for ext in ("png", "svg"):
        print(f"[saved] {CHARTS_DIR / f'{filename}.{ext}'}")


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    df = read_wid_export(INFILE)
    tidy = tidy_wid(df)
    tidy.to_csv(DATA_DIR / "04_wealth_to_income_us_china.csv", index=False)
    print(f"[saved] {DATA_DIR / '04_wealth_to_income_us_china.csv'}")

    download_date = today_iso()
    chart_per_adult_wealth(tidy, downloaded_on=download_date)
    chart_wealth_to_income(tidy, downloaded_on=download_date)


if __name__ == "__main__":
    main()
