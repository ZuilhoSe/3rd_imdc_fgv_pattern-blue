"""
Builds the paper's figures, tables and numbers from the CSV files in reports/v3/.
No result is typed by hand in main.tex: every value comes from generated/results.tex.

Usage (from paper/):  python make_results.py
"""
import itertools
import os

import matplotlib

matplotlib.use("pdf")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FormatStrFormatter

HERE = os.path.dirname(os.path.abspath(__file__))
REPORTS = os.path.join(HERE, "..", "reports", "v3")
OUT = os.path.join(HERE, "generated")
CANDIDATES = ["c1", "c2", "c3", "c4", "c5"]
VALIDATIONS = [2022, 2023, 2024]
BLUE, GREY = "#2a6fc9", "#9a9a92"

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"], "pdf.fonttype": 42, "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})


def num(v, n=3):
    return f"{v:.{n}f}"


def load(name):
    return pd.read_csv(os.path.join(REPORTS, name))


rel = load("rolling_relative.csv")
rel = rel[rel["referencia"] == "b3"].set_index(["nivel", "modelo"])
seasons = load("sementes_por_temporada.csv")
overall = seasons[seasons["cut_year"] == "todas"].iloc[0]
seasons = seasons[seasons["cut_year"] != "todas"].copy()
seasons["year"] = seasons["cut_year"].astype(int)
seasons["label"] = [f"{y}/{str(y + 1)[2:]}" for y in seasons["year"]]
official_state = load("official_ratio_state.csv").set_index("model")
official_city = load("official_ratio_city.csv").set_index("model")
by_validation = load("intervals_by_validation_state.csv")
by_validation = by_validation[by_validation["cut_year"].isin(VALIDATIONS)]
components = load("intervals_state.csv").set_index("model")
by_seed = load("c2_por_semente.csv")
by_seed = by_seed[by_seed["nivel"] == "state"].set_index("modelo")


def ratio_3val(table, model):
    """Geometric mean of the official WIS ratio over the validations that have every candidate."""
    return float(np.exp(np.log(table.loc[model, [f"R_{y}" for y in VALIDATIONS]].astype(float)).mean()))


def coverage(model, col="cov95"):
    return float(by_validation[by_validation["model"] == model][col].mean())


def permutation_tests():
    """Exact one-sided sign-flip tests on the per-season log ratio against B3."""
    L = np.log(seasons[CANDIDATES].astype(float).to_numpy())
    n = len(L)
    flips = np.array(list(itertools.product([1, -1], repeat=n)))
    S = flips[:, :, None] * L[None, :, :]
    means, observed = S.mean(axis=1), L.mean(axis=0)
    t = means / (S.std(axis=1, ddof=1) / np.sqrt(n))
    t_observed = observed / (L.std(axis=0, ddof=1) / np.sqrt(n))
    i = CANDIDATES.index("c2")
    raw = float((means[:, i] <= observed[i] + 1e-12).mean())
    return {
        "raw": raw,
        "bonferroni": min(1.0, raw * len(CANDIDATES)),
        "maxt": float((t.min(axis=1) <= t_observed[i] + 1e-12).mean()),
        "minmean": float((means.min(axis=1) <= observed[i] + 1e-12).mean()),
    }


def figure_candidates():
    order = ["c2", "c3", "c4", "c1", "c5"]
    names = {"c2": "C2: mean of B2, B3 and C1", "c3": "C3: C1 total, B3 shape", "c4": "C4: boosting, B3 shape",
             "c1": "C1: TFT, 5 seeds", "c5": "C5: Chronos-Bolt, zero-shot"}
    fig, ax = plt.subplots(figsize=(6.3, 2.5))
    for i, m in enumerate(order):
        r = rel.loc[("state", m)]
        color = BLUE if m == "c2" else GREY
        ax.plot([r["ic95_inf"], r["ic95_sup"]], [i, i], color=color, lw=2.2 if m == "c2" else 1.6)
        ax.plot(r["wis_rel"], i, "o", color=color, ms=6)
    ax.axvline(1, color="#555555", ls="--", lw=0.9)
    ax.set_yticks(range(len(order)), [names[m] for m in order])
    ax.set_ylim(len(order) - 0.4, -0.6)
    ax.set_xlabel("WIS relative to B3 across states (95% CI)")
    ax.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_candidates.pdf"))
    plt.close(fig)


def figure_seasons():
    fig, ax = plt.subplots(figsize=(6.3, 2.7))
    x = np.arange(len(seasons))
    ax.plot(x, seasons["c1"].astype(float), "-o", color=GREY, lw=1.5, ms=4, label="C1 (TFT)")
    ax.plot(x, seasons["c2"].astype(float), "-o", color=BLUE, lw=2.2, ms=5, label="C2")
    ax.axhline(1, color="#555555", ls="--", lw=0.9)
    ax.set_xticks(x, seasons["label"], fontsize=8)
    ax.set_ylabel("WIS relative to B3")
    ax.yaxis.set_major_formatter(FormatStrFormatter("%.2f"))
    ax.legend(frameon=False, ncol=2, loc="upper right")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_seasons.pdf"))
    plt.close(fig)


def ci_cell(level, m):
    r = rel.loc[(level, m)]
    return f"{num(r['wis_rel'])} ({num(r['ic95_inf'])}--{num(r['ic95_sup'])})"


def write_table(name, header, spec, rows):
    body = [rf"\begin{{tabular}}{{{spec}}}", r"\toprule", header + r" \\", r"\midrule"] + rows + [r"\bottomrule", r"\end{tabular}"]
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write("\n".join(body) + "\n")


def table_candidates():
    rows = []
    for m in ["c2", "c3", "c4", "c1", "c5", "b2", "b1"]:
        cells = [m.upper(), ci_cell("state", m), ci_cell("city", m), num(rel.loc[("state", m), "melhor_que_ref_%"], 0)]
        if m == "c2":
            cells = [rf"\textbf{{{c}}}" for c in cells]
        rows.append(" & ".join(cells) + r" \\")
    write_table("tab_candidates.tex", r"Model & States & Cities & Better than B3 (\%)", "@{}lccc@{}", rows)


def table_secondary():
    rows = []
    for m in ["c2", "c3", "c4", "c1", "c5", "b2", "b3"]:
        cells = [m.upper(), num(ratio_3val(official_state, m)), num(ratio_3val(official_city, m))]
        cells += [num(coverage(m, f"cov{n}"), 1) for n in (50, 80, 90, 95)]
        if m == "c2":
            cells = [rf"\textbf{{{c}}}" for c in cells]
        rows.append(" & ".join(cells) + r" \\")
    header = r"Model & Ratio, states & Ratio, cities & Cov. 50\% & Cov. 80\% & Cov. 90\% & Cov. 95\%"
    write_table("tab_secondary.tex", header, "@{}lcccccc@{}", rows)


def seed_macros():
    """C2 rebuilt with each single seed instead of C1 (reports/v3/c2_por_semente.csv)."""
    single = by_seed.loc[[f"tft_v3_s{s}" for s in (1, 2, 3, 4, 42)]]
    combo = by_seed.loc[[f"c2_s{s}" for s in (1, 2, 3, 4, 42)]]
    return {
        "SeedWidthMin": num(single["largura_ic"].min()), "SeedWidthMax": num(single["largura_ic"].max()),
        "COneWidth": num(by_seed.loc["c1", "largura_ic"]),
        "CTwoSeedMin": num(combo["wis_rel"].min()), "CTwoSeedMax": num(combo["wis_rel"].max()),
        "CTwoSeedBelowMin": str(int(combo["temporadas_<1"].min())), "CTwoSeedBelowMax": str(int(combo["temporadas_<1"].max())),
        "CTwoSeedCIBelow": str(int((combo["ic95_sup"] < 1).sum())),
    }


def macros():
    p = permutation_tests()
    seeds = [float(overall[f"tft_v3_s{s}"]) for s in (1, 2, 3, 4, 42)]
    wis = by_validation[by_validation["model"] == "c2"].set_index("cut_year")
    c1, c2 = seasons["c1"].astype(float), seasons["c2"].astype(float)
    state = lambda m, col="wis_rel": rel.loc[("state", m), col]
    under = [components.loc[m, "under"] / components.loc[m, "wis"] * 100 for m in ["c1", "c2", "c3", "c4"]]
    values = {
        "CTwoRel": num(state("c2")), "CTwoLow": num(state("c2", "ic95_inf")), "CTwoHigh": num(state("c2", "ic95_sup")),
        "COneRel": num(state("c1")), "COneLow": num(state("c1", "ic95_inf")), "COneHigh": num(state("c1", "ic95_sup")),
        "BTwoRel": num(state("b2")), "BTwoLow": num(state("b2", "ic95_inf")), "BTwoHigh": num(state("b2", "ic95_sup")),
        "CTwoBelow": str(int((c2 < 1).sum())), "COneBelow": str(int((c1 < 1).sum())),
        "CTwoWorst": num(c2.max()), "COneWorst": num(c1.max()),
        "SeedMin": num(min(seeds)), "SeedMax": num(max(seeds)), "SeedSD": num(float(overall["dp_sementes"])),
        "SeedSDMax": num(seasons["dp_sementes"].astype(float).max()), "COneGap": num(1 - state("c1")),
        "HwConsumer": num(float(overall["tft_v3_s42_rtx3050"])), "HwServer": num(float(overall["tft_v3_s42"])),
        "HwDiff": num(abs(float(overall["tft_v3_s42_rtx3050"]) - float(overall["tft_v3_s42"]))),
        "PRaw": num(p["raw"]), "PBonf": num(p["bonferroni"]), "PMaxT": num(p["maxt"]), "PMinMean": num(p["minmean"], 2),
        "UnderMin": num(min(under), 0), "UnderMax": num(max(under), 0),
        "WisEpidemic": f"{wis.loc[2023, 'wis']:,.0f}", "WisBefore": f"{wis.loc[2022, 'wis']:,.0f}", "WisAfter": f"{wis.loc[2024, 'wis']:,.0f}",
        "CovEpidemic": num(wis.loc[2023, "cov95"], 1),
        "RatioCTwo": num(ratio_3val(official_state, "c2")), "RatioBThree": num(ratio_3val(official_state, "b3")),
        **seed_macros(),
        "RatioSubmitted": num(float(official_state.loc["3rd_imdc_fgv_pattern-blue", "R"])),
    }
    with open(os.path.join(OUT, "results.tex"), "w", encoding="utf-8") as f:
        f.write("% Generated by make_results.py. Do not edit.\n")
        for key, value in values.items():
            f.write(f"\\newcommand{{\\{key}}}{{{value}}}\n")
    return values


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    figure_candidates()
    figure_seasons()
    table_candidates()
    table_secondary()
    for key, value in macros().items():
        print(f"{key:14s} {value}")
