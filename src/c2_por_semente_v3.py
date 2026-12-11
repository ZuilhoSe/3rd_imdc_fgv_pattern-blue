"""
Robustez do C2 à semente do TFT: refaz o C2 (média de quantis de B2, B3 e TFT) com cada semente sozinha
no lugar do C1 (média das 5 sementes) e compara, com a mesma avaliação do artigo (rho escolhido com cortes
<= Y-2, WIS relativo ao B3 com bootstrap de temporadas).

Uso (de src/):  python c2_por_semente_v3.py   ->  reports/v3/c2_por_semente.csv
"""
import glob
import os

import numpy as np
import pandas as pd

import evaluate_v3 as E
import rolling_eval as R

F = E.OUT + "/frames"
OUTD = E.OUT + "/frames_c2_semente"
REPORT = "../reports/v3/c2_por_semente.csv"
YEARS = range(2015, 2025)
VARIANTS = {f"c2_s{s}": f"tft_v3_s{s}" for s in E.SEEDS}


def build_frames():
    os.makedirs(OUTD, exist_ok=True)
    for y in YEARS:
        for name, tft in VARIANTS.items():
            for level, rho in [("city", None)] + [("state", r) for r in E.RHOS]:
                E.average_frames([f"{R.OUT}/direct/b2_{y}_{level}.parquet", f"{F}/b3_{y}_{level}_{rho}.parquet",
                                  f"{F}/{tft}_{y}_{level}_{rho}.parquet"], f"{OUTD}/{name}_{y}_{level}_{rho}.parquet")


def scores():
    truth = E.load_truth()
    keep = ["c1", "c2", "b3"] + E.SEED_MODELS
    paths = [p for p in glob.glob(f"{F}/*.parquet") if os.path.basename(p).rsplit("_", 3)[0] in keep]
    rows = []
    for p in sorted(paths + glob.glob(f"{OUTD}/*.parquet")):
        m, y, lev, rho = os.path.basename(p)[:-8].rsplit("_", 3)
        if int(y) in YEARS:
            rows.append(E.score(pd.read_parquet(p), truth[lev]).assign(
                model=m, cut_year=int(y), level=lev, rho=None if rho == "None" else float(rho)))
    return pd.concat(rows, ignore_index=True)


if __name__ == "__main__":
    build_frames()
    sc = scores()
    sel = E.apply_rho(sc, E.select_rho(sc))
    rel = R.relative_table(sel)
    per = sel[sel.level == "state"].groupby(["model", "cut_year", "unit"], as_index=False)["wis"].mean()
    wide = per.pivot_table(index=["cut_year", "unit"], columns="model", values="wis")
    by = np.exp(np.log(wide + 1).sub(np.log(wide["b3"] + 1), axis=0).groupby("cut_year").mean())
    rel["temporadas_<1"] = [int((by[m] < 1).sum()) if n == "state" else np.nan for n, m in zip(rel["nivel"], rel["modelo"])]
    rel["largura_ic"] = rel["ic95_sup"] - rel["ic95_inf"]
    rel.to_csv(REPORT, index=False)
    print(rel.sort_values(["nivel", "modelo"]).round(3).to_string(index=False))
