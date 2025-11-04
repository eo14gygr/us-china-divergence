# Chart: GDP per capita (PPP, constant international $) — United States vs China
# Source: World Bank WDI (open CSV CSV download)
# Outputs: charts/01_gdp_per_capita_ppp_us_china.{png,svg}

from __future__ import annotations

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from utils import (
    CHARTS_DIR,
    DATA_DIR,
    configure_theme,
    fetch_world_bank_indicator,
    format_caption,
    savefig,
    today_iso,
)

THEME = configure_theme()
theme_title = THEME.title
theme_glow = THEME.glow
theme_caption = THEME.caption

INDICATOR = "NY.GDP.PCAP.PP.KD"


def tidy_us_china(df: pd.DataFrame) -> pd.DataFrame:
    """
    Keep United States (USA) and China (CHN), melt years to long format,
    and return tidy columns: country, year, value.
    """
    id_cols = ["Country Name", "Country Code"]
    for c in id_cols:
        if c not in df.columns:
            raise RuntimeError(f"Expected column '{c}' not found in World Bank CSV.")

    df2 = df[df["Country Code"].isin(["USA", "CHN"])].copy()

    year_cols = [c for c in df2.columns if re.fullmatch(r"\d{4}", str(c))]
    if not year_cols:
        raise RuntimeError("No year columns found in World Bank CSV.")

    long = df2.melt(id_vars=id_cols, value_vars=year_cols, var_name="year", value_name="value")
    long["year"] = pd.to_numeric(long["year"], errors="coerce")
    long["value"] = pd.to_numeric(long["value"], errors="coerce")

    code_to_name = {"USA": "United States", "CHN": "China"}
    long["country"] = long["Country Code"].map(code_to_name)
    long = long.dropna(subset=["year"])
    long = long[(long["year"] >= 1990)]
    return long[["country", "year", "value"]].sort_values(["country", "year"])


def make_chart(tidy: pd.DataFrame, *, downloaded_on: str) -> None:
    fig, ax = plt.subplots(figsize=(10.5, 6.2))

    for country in ["United States", "China"]:
        sub = tidy[tidy["country"] == country]
        ax.plot(sub["year"], sub["value"], label=country)

    theme_title(
        ax,
        "GDP per Capita, PPP — United States vs China",
        "World Bank WDI · constant international $",
        subtitle_loc="below",
    )
    theme_glow(ax)
    ax.set_xlabel("Year")
    ax.set_ylabel("PPP dollars per person")
    ax.margins(x=0.02)
    leg = ax.legend(
    loc="upper left",
    bbox_to_anchor=(0.0, 1.0),   # pin to top-left of the axes
    borderaxespad=0.6,           # small inset from the edge
    frameon=False
)
    for txt in leg.get_texts():
        txt.set_alpha(0.95)

    fig.tight_layout(rect=[0.02, 0.06, 0.98, 0.97])
    caption = format_caption("Source: World Bank WDI", downloaded=downloaded_on)
    theme_caption(fig, caption)

    filename = "01_gdp_per_capita_ppp_us_china"
    savefig(fig, filename, formats=("png", "svg"), dpi=200)
    plt.close(fig)
    for ext in ("png", "svg"):
        print(f"[saved] {CHARTS_DIR / f'{filename}.{ext}'}")


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    zip_path = DATA_DIR / f"{INDICATOR}.zip"
    fresh_download = not zip_path.exists()

    df_raw = fetch_world_bank_indicator(INDICATOR)
    if fresh_download and zip_path.exists():
        print(f"[saved] {zip_path}")
    elif zip_path.exists():
        print(f"[cache] {zip_path}")

    tidy = tidy_us_china(df_raw)
    out_csv = DATA_DIR / "01_gdp_per_capita_ppp_us_china.csv"
    tidy.to_csv(out_csv, index=False)
    print(f"[saved] {out_csv}")

    make_chart(tidy, downloaded_on=today_iso())


if __name__ == "__main__":
    main()
