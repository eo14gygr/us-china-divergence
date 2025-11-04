# Chart: Structural snapshot table — United States vs China
# Combines the latest values from scripts 01–04 into a single table image.

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from utils import CHARTS_DIR, DATA_DIR, configure_theme, format_caption, today_iso

THEME = configure_theme()
theme_title = THEME.title
theme_caption = THEME.caption

GDP_CSV = DATA_DIR / "01_gdp_per_capita_ppp_us_china.csv"
MCAP_CSV = DATA_DIR / "02_equity_marketcap_pct_gdp_us_china.csv"
WPP_CSV = DATA_DIR / "03_working_age_population_us_china.csv"
WID_CSV = DATA_DIR / "04_wealth_to_income_us_china.csv"


def require_file(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(
            f"Expected data file at {path}. Generate it by running the corresponding script."
        )


def latest_by_country(
    df: pd.DataFrame,
    value_col: str,
    *,
    country_col: str = "country",
    year_col: str = "year",
) -> pd.DataFrame:
    df = df.dropna(subset=[value_col, year_col])
    idx = df.groupby(country_col)[year_col].idxmax()
    return df.loc[idx, [country_col, year_col, value_col]].set_index(country_col)


def load_inputs() -> pd.DataFrame:
    require_file(GDP_CSV)
    require_file(MCAP_CSV)
    require_file(WPP_CSV)
    require_file(WID_CSV)

    gdp = pd.read_csv(GDP_CSV)
    mcap = pd.read_csv(MCAP_CSV)
    wpp = pd.read_csv(WPP_CSV)
    wid = pd.read_csv(WID_CSV)

    gdp_latest = latest_by_country(gdp, "value").rename(columns={"year": "year_gdp", "value": "gdp_pc_ppp"})
    mcap_latest = latest_by_country(mcap, "value").rename(columns={"year": "year_mcap", "value": "mcap_pct_gdp"})
    wealth_latest = latest_by_country(wid, "wealth_ppp").rename(columns={"year": "year_wealth"})
    wpp_latest = latest_by_country(wpp, "wa_share_pct").rename(columns={"year": "year_wpp"})

    tbl = gdp_latest.join([mcap_latest, wealth_latest, wpp_latest], how="outer")
    tbl = tbl.loc[["United States", "China"]]
    tbl["gdp_pc_ppp"] = tbl["gdp_pc_ppp"].round(0).astype("Int64")
    tbl["mcap_pct_gdp"] = tbl["mcap_pct_gdp"].round(1)
    tbl["wealth_ppp"] = tbl["wealth_ppp"].round(0).astype("Int64")
    tbl["wa_share_pct"] = tbl["wa_share_pct"].round(1)
    return tbl


def _format_number(value) -> str:
    if pd.isna(value):
        return "—"
    if isinstance(value, (int, float, pd.Int64Dtype.type)):
        if float(value).is_integer():
            return f"{int(value):,}"
        return f"{value:,.1f}"
    return str(value)


def render_snapshot(tbl: pd.DataFrame, *, downloaded_on: str) -> None:
    fig = plt.figure(figsize=(9.0, 3.4), constrained_layout=True)
    gs = fig.add_gridspec(2, 1, height_ratios=[0.16, 0.84], hspace=0.02)
    ax_title = fig.add_subplot(gs[0])
    ax_table = fig.add_subplot(gs[1])
    ax_title.axis("off")
    ax_table.axis("off")

    theme_title(
        ax_title,
        "United States vs China — Structural Snapshot",
        "Latest available values (year shown per metric)",
        subtitle_loc="below",
    )

    year_gdp = tbl.loc["United States", "year_gdp"]
    year_mcap = tbl.loc["United States", "year_mcap"]
    year_wealth = tbl.loc["United States", "year_wealth"]
    year_wpp = tbl.loc["United States", "year_wpp"]

    headers = [
        "Country",
        f"GDP per capita\n (PPP)\n(year {int(year_gdp) if pd.notna(year_gdp) else '—'})",
        f"Equity market cap\n (% GDP)\n(year {int(year_mcap) if pd.notna(year_mcap) else '—'})",
        f"Per-adult wealth \n (PPP)\n(year {int(year_wealth) if pd.notna(year_wealth) else '—'})",
        f"Working-age\n share\n (% population)\n(year {int(year_wpp) if pd.notna(year_wpp) else '—'})",
    ]

    row_text = [
        [
            country,
            _format_number(tbl.loc[country, "gdp_pc_ppp"]),
            _format_number(tbl.loc[country, "mcap_pct_gdp"]),
            _format_number(tbl.loc[country, "wealth_ppp"]),
            _format_number(tbl.loc[country, "wa_share_pct"]),
        ]
        for country in ["United States", "China"]
    ]

    col_widths = [0.22, 0.20, 0.22, 0.22, 0.14]
    table = ax_table.table(
        cellText=row_text,
        colLabels=headers,
        cellLoc="center",
        loc="center",
        colWidths=col_widths,
        bbox=[0.0, 0.08, 1.0, 0.92],
    )

    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1.0, 1.3)

    txt_color = plt.rcParams["text.color"]
    panel_color = plt.rcParams["axes.facecolor"]
    edge_color = plt.rcParams.get("grid.color", txt_color)

    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor(edge_color)
        cell.set_facecolor(panel_color)
        cell.get_text().set_color(txt_color)
        if row == 0:
            cell.get_text().set_weight("bold")
            if col == 0:
                cell.get_text().set_ha("left")
                cell.PAD = 0.02
        else:
            if col == 0:
                cell.get_text().set_ha("left")
                cell.PAD = 0.04

    caption = format_caption("Sources: World Bank WDI · WID.world · UN WPP", downloaded=downloaded_on)
    theme_caption(fig, caption)

    filename = "05_us_china_snapshot_table"
    save_path_png = CHARTS_DIR / f"{filename}.png"
    save_path_svg = CHARTS_DIR / f"{filename}.svg"
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(save_path_png, dpi=200, bbox_inches="tight")
    fig.savefig(save_path_svg, bbox_inches="tight")
    plt.close(fig)
    print(f"[saved] {save_path_png}")
    print(f"[saved] {save_path_svg}")


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    tbl = load_inputs()
    tbl.to_csv(DATA_DIR / "05_us_china_snapshot_latest.csv", index=True)
    print(f"[saved] {DATA_DIR / '05_us_china_snapshot_latest.csv'}")

    render_snapshot(tbl, downloaded_on=today_iso())


if __name__ == "__main__":
    main()
