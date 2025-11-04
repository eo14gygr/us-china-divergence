# Chart: Working-age population (15–64) level & share — United States vs China
# Source: UN World Population Prospects 2024 (UNdata download)
# Outputs: charts/03_working_age_population_us_china.{png,svg}

from __future__ import annotations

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

INFILE = DATA_DIR / "wpp_un_working_age_2000_2100.csv"

LOCATION_MAP = {
    "840": "United States",
    "United States of America": "United States",
    "United States": "United States",
    "USA": "United States",
    "156": "China",
    "China": "China",
    "People's Republic of China": "China",
    "China, mainland": "China",
}

SERIES_TOTAL = "Population mid-year estimates (millions)"
SERIES_CHILD = "Population aged 0 to 14 years old (percentage)"
SERIES_SENIOR = "Population aged 60+ years old (percentage)"


def read_un_table(path: Path) -> pd.DataFrame:
    """Load the UNdata CSV with series descriptors."""
    if not path.exists():
        raise FileNotFoundError(
            f"Expected input CSV at {path}. Export it from UNdata using the same columns."
        )

    df = pd.read_csv(path, encoding="utf-8-sig", skiprows=1)

    default_header = [
        "Region/Country/Area",
        "",
        "Year",
        "Series",
        "Value",
        "Footnotes",
        "Source",
    ]
    if list(df.columns[: len(default_header)]) == default_header:
        df.columns = [
            "location_id",
            "location",
            "year",
            "series",
            "value",
            "footnotes",
            "source",
        ]
    else:
        df.rename(
            columns={
                df.columns[0]: "location_id",
                df.columns[1]: "location",
                df.columns[2]: "year",
                df.columns[3]: "series",
                df.columns[4]: "value",
            },
            inplace=True,
        )

    df["location"] = df["location"].astype(str).str.strip()
    df["location_id"] = df["location_id"].astype(str).str.strip()
    df["country"] = df["location"].map(LOCATION_MAP).fillna(df["location_id"].map(LOCATION_MAP))
    df = df[df["country"].isin({"United States", "China"})]
    if df.empty:
        raise RuntimeError("UNdata export did not include United States or China rows.")

    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df = df.dropna(subset=["year"])
    df["value"] = (
        df["value"]
        .astype(str)
        .str.replace(",", "", regex=False)
        .str.replace(" ", "", regex=False)
    )
    df["value"] = pd.to_numeric(df["value"], errors="coerce")

    subset = df[df["series"].isin({SERIES_TOTAL, SERIES_CHILD, SERIES_SENIOR})]
    if subset.empty:
        available = ", ".join(sorted(df["series"].unique())[:10])
        raise RuntimeError(
            "Required series not found in CSV. "
            f"Expected {SERIES_TOTAL}, {SERIES_CHILD}, {SERIES_SENIOR}. "
            f"Available series: {available or 'none'}"
        )

    pivot = (
        subset.pivot_table(index=["country", "year"], columns="series", values="value", aggfunc="first")
        .reset_index()
        .sort_values(["country", "year"])
    )
    return pivot


def compute_working_age(pivot: pd.DataFrame) -> pd.DataFrame:
    """Derive working-age level and share from total + age-percentage series."""
    tidy = pivot.rename(
        columns={
            SERIES_TOTAL: "total_millions",
            SERIES_CHILD: "pct_child_0_14",
            SERIES_SENIOR: "pct_senior_60_plus",
        }
    )
    for col in ["total_millions", "pct_child_0_14", "pct_senior_60_plus"]:
        if col not in tidy:
            raise RuntimeError(f"Column '{col}' missing after pivot; check CSV content.")

    tidy["wa_share_pct"] = 100 - tidy["pct_child_0_14"] - tidy["pct_senior_60_plus"]
    tidy["wa_millions"] = tidy["total_millions"] * tidy["wa_share_pct"] / 100
    tidy = tidy.dropna(subset=["wa_millions"])
    tidy = tidy.sort_values(["country", "year"])
    tidy = tidy[(tidy["year"] >= 2000) & (tidy["year"] <= 2100)]
    return tidy[["country", "year", "total_millions", "wa_millions", "wa_share_pct"]]


def plot_working_age(tidy: pd.DataFrame, *, downloaded_on: str) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(10, 7.5), sharex=True)

    for country in ["United States", "China"]:
        sub = tidy[tidy["country"] == country]
        axes[0].plot(sub["year"], sub["wa_millions"], label=country)
    theme_title(
        axes[0],
        "Working-Age Population (15–64), Millions",
        "UN WPP (UNdata derived) · Medium/Median variant",
        subtitle_loc="below",
    )
    theme_glow(axes[0])
    axes[0].set_ylabel("Millions")
    axes[0].legend()

    for country in ["United States", "China"]:
        sub = tidy[tidy["country"] == country]
        axes[1].plot(sub["year"], sub["wa_share_pct"], label=country)
    theme_title(
        axes[1],
        "Working-Age Population as Share of Total (%)",
        subtitle_loc="below",
    )
    theme_glow(axes[1])
    axes[1].set_ylabel("% of population")
    axes[1].set_xlabel("Year")
    axes[1].legend()

    fig.tight_layout(rect=[0, 0.04, 1, 0.94])
    caption = format_caption("Source: UN World Population Prospects 2024", downloaded=downloaded_on)
    theme_caption(fig, caption)

    filename = "03_working_age_population_us_china"
    savefig(fig, filename, formats=("png", "svg"), dpi=200)
    plt.close(fig)
    for ext in ("png", "svg"):
        print(f"[saved] {CHARTS_DIR / f'{filename}.{ext}'}")


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    pivot = read_un_table(INFILE)
    tidy = compute_working_age(pivot)

    out_csv = DATA_DIR / "03_working_age_population_us_china.csv"
    tidy.to_csv(out_csv, index=False)
    print(f"[saved] {out_csv}")

    plot_working_age(tidy, downloaded_on=today_iso())


if __name__ == "__main__":
    main()
