"""
Builds the additional figures of the RSOS manuscript from the scored outputs.

Inputs:  reports/v3/*.csv, src/outputs/v3/frames/*.parquet, data/external/imdc_results/dengue_state.csv.gz
Outputs: generated/fig_fan.pdf, fig_components.pdf, fig_coverage.pdf, fig_seeds.pdf

Usage (from paper/):  python make_figures.py
"""
import os

import matplotlib

matplotlib.use("pdf")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
REPORTS = os.path.join(ROOT, "reports", "v3")
FRAMES = os.path.join(ROOT, "src", "outputs", "v3", "frames")
TRUTH = os.path.join(ROOT, "data", "external", "imdc_results", "dengue_state.csv.gz")
OUT = os.path.join(HERE, "generated")
VALIDATIONS = [2022, 2023, 2024]

# Validated categorical slots (light surface): blue, orange, aqua. Neutrals for context models.
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"], "font.size": 9,
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "pdf.fonttype": 42, "legend.frameon": False,
})

UF_CODE = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA", 22: "PI", 23: "CE",
           24: "RN", 25: "PB", 26: "PE", 27: "AL", 28: "SE", 29: "BA", 31: "MG", 32: "ES", 33: "RJ", 35: "SP",
           41: "PR", 42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF"}


def rho_for(model, year):
    r = pd.read_csv(os.path.join(REPORTS, "rho_by_cut.csv"), index_col=0)["rho"]
    return float(r[f"{model}|{year}"])


def frame(model, year):
    df = pd.read_parquet(os.path.join(FRAMES, f"{model}_{year}_state_{rho_for(model, year)}.parquet"))
    return df.assign(date=pd.to_datetime(df["date"]))


def thousands(x, _):
    return f"{x / 1000:.0f}k" if x >= 1000 else f"{x:.0f}"


def figure_fan():
    truth = pd.read_csv(TRUTH, parse_dates=["date"])
    truth["unit"] = truth["adm_1"].map(UF_CODE)
    epidemic = frame("c2", 2023)[["unit", "date"]].merge(truth, on=["unit", "date"])
    states = epidemic.groupby("unit")["casos"].sum().nlargest(3).index.tolist()
    fig, axes = plt.subplots(len(states), len(VALIDATIONS), figsize=(6.6, 5.4), sharex="col")
    for j, year in enumerate(VALIDATIONS):
        c2, c1 = frame("c2", year), frame("c1", year)
        for i, uf in enumerate(states):
            ax = axes[i, j]
            f, g = c2[c2["unit"] == uf], c1[c1["unit"] == uf]
            obs = truth[(truth["unit"] == uf) & truth["date"].between(f["date"].min(), f["date"].max())]
            ax.fill_between(f["date"], f["lower_95"], f["upper_95"], color=BLUE, alpha=0.16, lw=0, label="C2, 95% interval")
            ax.fill_between(f["date"], f["lower_50"], f["upper_50"], color=BLUE, alpha=0.34, lw=0, label="C2, 50% interval")
            ax.plot(f["date"], f["pred"], color=BLUE, lw=1.6, label="C2, median")
            ax.plot(g["date"], g["pred"], color=ORANGE, lw=1.2, ls="--", label="C1 (TFT), median")
            ax.plot(obs["date"], obs["casos"], "o", color=INK, ms=2.0, label="Observed")
            ax.yaxis.set_major_formatter(FuncFormatter(thousands))
            ax.grid(axis="y", color=GRID, lw=0.6)
            ax.set_ylim(bottom=0)
            if i == 0:
                ax.set_title(f"{year}/{str(year + 1)[2:]}", fontsize=9)
            if j == 0:
                ax.set_ylabel(f"{uf}\nweekly cases")
            if i == len(states) - 1:
                ax.set_xticks([f["date"].min() + pd.Timedelta(weeks=int(k)) for k in (0, 17, 34, 51)])
                ax.set_xticklabels(["EW41", "EW06", "EW23", "EW40"], fontsize=8)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(os.path.join(OUT, "fig_fan.pdf"))
    plt.close(fig)
    return states


def figure_components():
    comp = pd.read_csv(os.path.join(REPORTS, "intervals_state.csv")).set_index("model")
    order = ["b1", "b2", "b3", "c1", "c2", "c3", "c4", "c5"]
    comp = comp.loc[order]
    fig, ax = plt.subplots(figsize=(6.3, 2.7))
    y = np.arange(len(order))
    left = np.zeros(len(order))
    for col, color, name in [("under", BLUE, "Underprediction"), ("dispersion", AQUA, "Dispersion"), ("over", ORANGE, "Overprediction")]:
        ax.barh(y, comp[col], left=left, color=color, height=0.62, label=name, edgecolor="white", linewidth=1)
        left += comp[col].to_numpy()
    for k, total in enumerate(comp["wis"]):
        ax.text(total + 25, k, f"{total:,.0f}", va="center", fontsize=8, color=MUTED)
    ax.set_yticks(y, [m.upper() for m in order])
    ax.set_ylim(len(order) - 0.4, -0.6)
    ax.set_xlabel("Mean WIS across states, 2022/23 to 2024/25 (weekly cases)")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_components.pdf"))
    plt.close(fig)


def figure_coverage():
    cov = pd.read_csv(os.path.join(REPORTS, "intervals_by_validation_state.csv"))
    cov = cov[cov["cut_year"].isin(VALIDATIONS)]
    nominal = [50, 80, 90, 95]
    styles = {"c2": (BLUE, "-", "o", "C2"), "c1": (ORANGE, "--", "s", "C1 (TFT)"), "b3": (MUTED, ":", "^", "B3"),
              "c5": (AQUA, "-.", "D", "C5 (Chronos)")}
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.8), gridspec_kw={"width_ratios": [1, 1.25]})
    ax = axes[0]
    ax.plot([45, 100], [45, 100], color=GRID, lw=1.2)
    for m, (color, ls, mk, name) in styles.items():
        vals = [cov[cov["model"] == m][f"cov{n}"].mean() for n in nominal]
        ax.plot(nominal, vals, ls=ls, marker=mk, color=color, lw=1.6, ms=4.5, label=name)
    ax.set_xlabel("Nominal coverage (%)")
    ax.set_ylabel("Empirical coverage (%)")
    ax.set_xlim(45, 100)
    ax.set_ylim(20, 100)
    ax.set_title("(a) all three validations", fontsize=9, loc="left")
    ax.legend(fontsize=7.5, loc="upper left")
    ax = axes[1]
    width = 0.2
    for k, (m, (color, _, _, name)) in enumerate(styles.items()):
        vals = [cov[(cov["model"] == m) & (cov["cut_year"] == y)]["cov95"].mean() for y in VALIDATIONS]
        ax.bar(np.arange(3) + (k - 1.5) * width, vals, width * 0.9, color=color, label=name)
    ax.axhline(95, color=INK, lw=0.8, ls="--")
    ax.text(2.55, 96, "nominal", fontsize=7.5, color=MUTED, ha="right", va="bottom")
    ax.set_xticks(range(3), [f"{y}/{str(y + 1)[2:]}" for y in VALIDATIONS])
    ax.set_ylabel("Empirical 95% coverage (%)")
    ax.set_ylim(0, 105)
    ax.set_title("(b) 95% interval, by season", fontsize=9, loc="left")
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_coverage.pdf"))
    plt.close(fig)


def figure_seeds():
    s = pd.read_csv(os.path.join(REPORTS, "sementes_por_temporada.csv"))
    s = s[s["cut_year"] != "todas"].copy()
    s["year"] = s["cut_year"].astype(int)
    x = np.arange(len(s))
    fig, ax = plt.subplots(figsize=(6.3, 2.9))
    seeds = [f"tft_v3_s{k}" for k in (1, 2, 3, 4, 42)]
    vals = s[seeds].astype(float).to_numpy()
    ax.vlines(x, vals.min(axis=1), vals.max(axis=1), color=GRID, lw=5, zorder=1)
    for k, col in enumerate(seeds):
        ax.plot(x + (k - 2) * 0.06, s[col].astype(float), "o", color="#9a9a92", ms=3, zorder=2,
                label="Single TFT seed" if k == 0 else None)
    ax.plot(x, s["c1"].astype(float), "-s", color=ORANGE, lw=1.4, ms=4, label="C1 (mean of 5 seeds)", zorder=3)
    ax.plot(x, s["c2"].astype(float), "-o", color=BLUE, lw=2, ms=5, label="C2", zorder=4)
    ax.axhline(1, color=INK, ls="--", lw=0.8)
    ax.text(len(s) - 0.5, 1.01, "B3", fontsize=8, color=MUTED, va="bottom", ha="right")
    ax.set_xticks(x, [f"{y}/{str(y + 1)[2:]}" for y in s["year"]], fontsize=8)
    ax.set_ylabel("WIS relative to B3, states")
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(ncol=3, fontsize=8, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_seeds.pdf"))
    plt.close(fig)


def imdc_ranking():
    """Posição de C2, B3 e da submissão original entre as previsões do IMDC 2026 com as três validações
    (2022/23 a 2024/25), pela média geométrica da razão oficial de WIS contra o baseline de cada nível."""
    out = {}
    for level, tag in [("state", "State"), ("city", "City")]:
        t = pd.read_csv(os.path.join(REPORTS, f"official_ratio_{level}.csv")).set_index("model")
        cols = [f"R_{y}" for y in VALIDATIONS]
        t = t[t[cols].notna().all(axis=1)]
        g = np.exp(np.log(t[cols].astype(float)).mean(axis=1))
        imdc = [m for m in g.index if m.startswith("3rd_imdc") or m.startswith("mosqlimate")]
        ranked = g[imdc + ["c2", "b3"]].sort_values()
        others = g[imdc].sort_values()
        out[f"IMDC{tag}N"] = str(len(imdc))
        out[f"IMDC{tag}RankCTwo"] = str(int((others < g["c2"]).sum()) + 1)
        out[f"IMDC{tag}Better"] = str(int((others < g["c2"]).sum()))
        out[f"IMDC{tag}Best"] = f"{others.iloc[0]:.3f}"
        out[f"IMDC{tag}RankSubmitted"] = str(int(list(others.index).index("3rd_imdc_fgv_pattern-blue")) + 1)
        out[f"IMDC{tag}Submitted"] = f"{g['3rd_imdc_fgv_pattern-blue']:.3f}"
        out[f"IMDC{tag}BelowOne"] = str(int((others < 1).sum()))
        out[f"IMDC{tag}CTwo"] = f"{g['c2']:.3f}"
    return out


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    states = figure_fan()
    figure_components()
    figure_coverage()
    figure_seeds()
    comp = pd.read_csv(os.path.join(REPORTS, "intervals_state.csv")).set_index("model")
    cov = pd.read_csv(os.path.join(REPORTS, "intervals_by_validation_state.csv"))
    cov = cov[cov["cut_year"].isin(VALIDATIONS)]
    cov95 = lambda m: cov[cov["model"] == m]["cov95"].mean()
    values = {
        "FanStates": "%s and %s" % (", ".join(states[:-1]), states[-1]),
        "MeanWisCTwo": f"{comp.loc['c2', 'wis']:,.0f}", "MeanWisBThree": f"{comp.loc['b3', 'wis']:,.0f}",
        "MeanWisBTwo": f"{comp.loc['b2', 'wis']:,.0f}",
        "OverCTwo": f"{comp.loc['c2', 'over'] / comp.loc['c2', 'wis'] * 100:.1f}",
        "UnderBThree": f"{comp.loc['b3', 'under'] / comp.loc['b3', 'wis'] * 100:.0f}",
        "CovCTwo": f"{cov95('c2'):.1f}", "CovBThree": f"{cov95('b3'):.1f}", "CovCOne": f"{cov95('c1'):.1f}",
    }
    values |= imdc_ranking()
    with open(os.path.join(OUT, "figures.tex"), "w", encoding="utf-8") as fh:
        fh.write("% Generated by make_figures.py. Do not edit.\n")
        for k, v in values.items():
            fh.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
    print("fan states:", states)
