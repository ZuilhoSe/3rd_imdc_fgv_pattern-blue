"""
Depósito das previsões 2026/27 (protocolo congelado, seção 8; emenda E8).

Corte final: dados até EW25/2026; temporada EW41/2026 a EW40/2027. Usa as mesmas funções dos 10 cortes de
desenvolvimento, só com o ano 2026. Nada aqui lê dado posterior ao corte nem envia nada à plataforma.

Uso (a partir de src/):
  python deposito_2026_27.py locais     # B1, B2, B3, C4 e C5 (não dependem do HPC)
  python deposito_2026_27.py tft        # quadros das sementes do HPC, C1, C2 e C3 (depois do job no HPC)
  python deposito_2026_27.py exportar   # grava reports/deposito_2026_27/ com o manifesto SHA-256
"""
import hashlib
import os
import sys

import pandas as pd

import build_submissions as B
import common as C
import common_v3 as V
import imdc_submission as S
import evaluate_v3 as E
import rolling_eval as R

YEAR = 2026
C.SEASON_TAGS.setdefault(YEAR, "final")   # o corte final fica fora de SEASON_TAGS em common.py
SEASON = [str(d)[:10] for d in S.season_sundays(YEAR)]
DEPOSIT = "../reports/deposito_2026_27"
# modelo do depósito -> (fonte, tipo). "frames": outputs/v3/frames com rho; "direct": outputs/rolling/direct.
MODELS = {
    "b1": "direct", "b2": "direct", "b3": "frames",
    "c1": "frames", "c2": "frames", "c3": "frames", "c4": "frames", "c5": "direct",
    "tft_v3_s1": "frames", "tft_v3_s2": "frames", "tft_v3_s3": "frames", "tft_v3_s4": "frames", "tft_v3_s42": "frames",
    "tft_v3": "frames",   # o "final" antigo (semente 42, RTX 3050): sensibilidade ao hardware, não é candidato
}
PARAM_MODELS = ["b3", "c4", "tft_v3"] + E.SEED_MODELS + [E.C3]


def baselines():
    os.makedirs(f"{R.OUT}/direct", exist_ok=True)
    targets = pd.read_parquet(V.TARGETS_PATH)
    b3_path = os.path.join(B.PARAMS_DIR, f"params_b3_{YEAR}.parquet")
    if not os.path.exists(b3_path):
        R.b3_params(YEAR, targets).to_parquet(b3_path, index=False)
    truth = R.load_truth()
    for level, df in truth.items():
        assert df["date"].max() <= pd.Timestamp("2026-06-21"), "base passa do corte EW25/2026"
        for name, fn in [("b1", R.b1_frames), ("b2", R.b2_frames)]:
            out = f"{R.OUT}/direct/{name}_{YEAR}_{level}.parquet"
            if not os.path.exists(out):
                frames = fn(df, YEAR)
                pd.concat([f.assign(unit=u) for u, f in frames.items()], ignore_index=True).to_parquet(out, index=False)
    print("b1, b2, b3 ok", flush=True)


def frames(models):
    """Quadros semanais por cidade e por UF (cada rho da grade), como em evaluate_v3.write_frames."""
    os.makedirs(f"{E.OUT}/frames", exist_ok=True)
    E.ensure_derived(YEAR, pd.read_parquet(V.TARGETS_PATH))
    paths = E.params_paths(YEAR)
    for model in models:
        path = paths[model]
        if not os.path.exists(path):
            print(f"{model}: faltam os parâmetros ({path})", flush=True)
            continue
        city = f"{E.OUT}/frames/{model}_{YEAR}_city_None.parquet"
        todo = [r for r in E.RHOS if not os.path.exists(f"{E.OUT}/frames/{model}_{YEAR}_state_{r}.parquet")]
        if os.path.exists(city) and not todo:
            continue
        rows = E.read_rows(path)
        if not os.path.exists(city):
            f = B.city_frames(rows, YEAR)
            pd.concat([d.assign(unit=u) for u, d in f.items()], ignore_index=True).to_parquet(city, index=False)
        for rho in todo:
            f = B.state_frames(rows, YEAR, rho)
            pd.concat([d.assign(unit=u) for u, d in f.items()], ignore_index=True).to_parquet(
                f"{E.OUT}/frames/{model}_{YEAR}_state_{rho}.parquet", index=False)
        print(f"{model} {YEAR} ok", flush=True)


def locais():
    baselines()
    import c4_boosting
    c4_boosting.main([YEAR])
    import c5_chronos
    c5_chronos.main([YEAR])
    frames(["b3", "c4", "tft_v3"])


def tft():
    frames(E.SEED_MODELS + [E.C3])
    E.write_c1(YEAR)
    E.write_c2(YEAR)


def rho_for(model):
    """rho do corte 2026, escolhido só com cortes <= 2024 (reports/v3/rho_by_cut.csv)."""
    table = pd.read_csv("../reports/v3/rho_by_cut.csv", index_col=0)["rho"]
    return float(table.get(f"{model}|{YEAR}", E.DEFAULT_RHO))


def source(model, level):
    if MODELS[model] == "direct":
        return f"{R.OUT}/direct/{model}_{YEAR}_{level}.parquet", None
    rho = None if level == "city" else rho_for(model)
    return f"{E.OUT}/frames/{model}_{YEAR}_{level}_{rho}.parquet", rho


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def exportar():
    os.makedirs(DEPOSIT, exist_ok=True)
    rows, missing = [], []
    for model in MODELS:
        for level in ("state", "city"):
            src, rho = source(model, level)
            if not os.path.exists(src):
                missing.append(src)
                continue
            df = pd.read_parquet(src)
            df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
            df = df[["unit", "date"] + E.QUANTILE_COLS].sort_values(["unit", "date"])
            assert sorted(df["date"].unique()) == SEASON, (src, df["date"].min(), df["date"].max())
            assert df[E.QUANTILE_COLS].notna().all().all(), src
            n_units = df["unit"].nunique()
            assert n_units == (26 if level == "state" else len(B.CITIES)), (src, n_units)
            name = f"{model}_{level}.csv"
            df.to_csv(os.path.join(DEPOSIT, name), index=False, float_format="%.6g")
            rows.append({"file": name, "model": model, "level": level, "rho": rho, "units": n_units,
                         "weeks": df["date"].nunique(), "first_week": df["date"].min(), "last_week": df["date"].max()})
    pd.DataFrame(rows).to_csv(os.path.join(DEPOSIT, "index.csv"), index=False)
    names = sorted(r["file"] for r in rows) + ["index.csv", "README.md"]
    with open(os.path.join(DEPOSIT, "MANIFEST.sha256"), "w", encoding="utf-8", newline="\n") as f:
        for name in names:
            f.write(f"{sha256(os.path.join(DEPOSIT, name))}  {name}\n")
    print(f"{len(rows)} arquivos em {DEPOSIT}")
    if missing:
        print("FALTAM:\n  " + "\n  ".join(missing))


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    {"locais": locais, "tft": tft, "exportar": exportar}[sys.argv[1]]()
