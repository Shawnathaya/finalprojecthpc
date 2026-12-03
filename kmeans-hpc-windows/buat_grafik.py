"""Membuat 8 grafik PNG untuk laporan dari results_A.csv ... results_D.csv,
lalu mencocokkan angkanya dengan nilai sheet Analisis di workbook.

Pemakaian: python buat_grafik.py [folder_workbook_untuk_dicocokkan]
Default folder workbook = folder skrip ini. Workbook harus sudah dihitung Excel
(jalankan verifikasi_excel.ps1) supaya nilai selnya tersimpan.
"""
import csv
import os
import sys
from collections import defaultdict
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, PercentFormatter

KM = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(KM, "grafik")
WB_DIR = sys.argv[1] if len(sys.argv) > 1 else KM

HITAM, ABU, MERAH, HIJAU, ORANYE = "#000000", "#404040", "#B5442B", "#1E6B32", "#E07B00"
WARNA = [HITAM, ABU, MERAH, HIJAU, ORANYE]
MARKER = ["o", "s", "^", "D", "v"]

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Calibri", "Carlito", "Liberation Sans", "Arial", "DejaVu Sans"],
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.edgecolor": "#606060",
    "axes.grid": True,
    "grid.color": "#D9D9D9",
    "grid.linewidth": 0.6,
    "legend.frameon": False,
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
    "savefig.dpi": 200,
})
UKURAN = (6.3, 3.9)  # inci, sekitar 16 x 10 cm


def ribuan(x):
    return f"{x:,.0f}".replace(",", ".")


def koma(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


def baca(exp):
    with open(os.path.join(KM, f"results_{exp}.csv"), newline="") as f:
        rows = list(csv.DictReader(f))
    g = defaultdict(list)
    for r in rows:
        g[(int(r["N"]), int(r["K"]), int(r["threads"]))].append({k: int(v) for k, v in r.items()})
    return g


def stat(g, n, k, p):
    rs = g[(n, k, p)]
    r1 = g[(n, k, 1)]
    T = mean(r["t_total_ns"] for r in rs) / 1e6
    T1 = mean(r["t_total_ns"] for r in r1) / 1e6
    f = (mean(r["t_init_ns"] for r in r1) + mean(r["t_seq_ns"] for r in r1)) / mean(r["t_total_ns"] for r in r1)
    S = T1 / T
    return {
        "T": T, "S": S, "E": S / p, "f": f, "A": 1 / (f + (1 - f) / p),
        "min": min(r["t_total_ns"] for r in rs) / 1e6, "max": max(r["t_total_ns"] for r in rs) / 1e6,
        "runs": [r["t_total_ns"] / 1e6 for r in rs],
    }


def simpan(fig, nama):
    os.makedirs(OUT, exist_ok=True)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, nama))
    plt.close(fig)
    print("dibuat:", os.path.join("grafik", nama))


def sumbu_p(ax, ticks):
    ax.set_xticks(ticks)
    ax.set_xlabel("Jumlah thread p")


PL = [1, 2, 4, 16]
NS = [10000, 100000, 1000000, 10000000]
KS = [2, 5, 10, 20, 50]
gA, gB, gC, gD = baca("A"), baca("B"), baca("C"), baca("D")
A = {p: stat(gA, 1000000, 5, p) for p in range(1, 17)}
B = {(n, p): stat(gB, n, 5, p) for n in NS for p in PL}
C = {(k, p): stat(gC, 1000000, k, p) for k in KS for p in PL}
D = {p: stat(gD, 1000000, 5, p) for p in (1, 16)}

# ---------------- Pencocokan dengan workbook ----------------
def cocokkan():
    try:
        import openpyxl
    except ImportError:
        print("openpyxl tidak ada, pencocokan dilewati")
        return True
    kol = {"T": 4, "S": 5, "E": 6, "f": 7, "A": 8, "min": 13, "max": 14}
    daftar = [
        ("analisis_A_thread.xlsx", [((1000000, 5, p), A[p]) for p in range(1, 17)]),
        ("analisis_B_data.xlsx", [((n, 5, p), B[(n, p)]) for n in NS for p in PL]),
        ("analisis_C_K.xlsx", [((1000000, k, p), C[(k, p)]) for k in KS for p in PL]),
        ("analisis_D_run.xlsx", [((1000000, 5, p), D[p]) for p in (1, 16)]),
    ]
    total = salah = kosong = 0
    for fname, items in daftar:
        ws = openpyxl.load_workbook(os.path.join(WB_DIR, fname), data_only=True)["Analisis"]
        baris = {(ws.cell(r, 1).value, ws.cell(r, 2).value, ws.cell(r, 3).value): r for r in range(2, ws.max_row + 1)}
        for key, st in items:
            r = baris[key]
            for nama, c in kol.items():
                v = ws.cell(r, c).value
                if v is None:
                    kosong += 1
                    continue
                total += 1
                ref = st[nama]
                rel = abs(v - ref) / max(abs(ref), 1e-300)
                if rel > 1e-6:
                    salah += 1
                    print(f"TIDAK COCOK {fname} {key} {nama}: workbook={v} grafik={ref}")
    if kosong:
        print(f"{kosong} sel belum punya nilai tersimpan. Jalankan verifikasi_excel.ps1 lalu ulangi.")
    print(f"Pencocokan: {total} sel dicek, {salah} tidak cocok.")
    return salah == 0 and kosong == 0


if not cocokkan():
    sys.exit("Berhenti: angka grafik belum cocok dengan workbook.")

# ---------------- A1: speedup ----------------
P = list(range(1, 17))
fig, ax = plt.subplots(figsize=UKURAN)
ax.axvspan(6.5, 10.5, color="#EDEDED", zorder=0, lw=0)
ax.axvspan(10.5, 16.5, color="#F7F7F7", zorder=0, lw=0)
ax.plot(P, [A[p]["A"] for p in P], color=MERAH, marker="^", ms=6, lw=0, label="S Amdahl (hampir berimpit dengan Ideal)")
ax.plot(P, P, color=ABU, ls="--", lw=1.2, label="Ideal", zorder=3)
ax.plot(P, [A[p]["S"] for p in P], color=HITAM, marker="o", ms=4.5, lw=1.8, label="S terukur")
ax.text(8.5, 6.2, "p = 7–10\nmulai E-core", ha="center", va="top", fontsize=8, color=ABU)
ax.text(13.5, 6.2, "p = 11–16\nhyper-threading", ha="center", va="top", fontsize=8, color=ABU)
sumbu_p(ax, P)
ax.set_xlim(0.5, 16.5)
ax.set_ylim(0, 16.5)
ax.set_ylabel("Speedup")
ax.set_title("Eksperimen A: speedup terhadap jumlah thread (N = 1.000.000, K = 5)")
ax.legend(loc="upper left", fontsize=9)
simpan(fig, "A1_speedup.png")

# ---------------- A2: efisiensi ----------------
fig, ax = plt.subplots(figsize=UKURAN)
ax.axvspan(6.5, 10.5, color="#EDEDED", zorder=0, lw=0)
ax.axvspan(10.5, 16.5, color="#F7F7F7", zorder=0, lw=0)
ax.axhline(1, color=ABU, ls="--", lw=1, label="Ideal (100%)")
ax.plot(P, [A[p]["E"] for p in P], color=HITAM, marker="o", ms=4.5, lw=1.8, label="Efisiensi terukur")
sumbu_p(ax, P)
ax.set_xlim(0.5, 16.5)
ax.set_ylim(0, 1.08)
ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
ax.set_ylabel("Efisiensi (S/p)")
ax.set_title("Eksperimen A: efisiensi terhadap jumlah thread")
ax.legend(loc="upper right", fontsize=9)
simpan(fig, "A2_efisiensi.png")

# ---------------- A3: waktu dengan rentang min–maks ----------------
fig, ax = plt.subplots(figsize=UKURAN)
T = [A[p]["T"] for p in P]
lo = [A[p]["T"] - A[p]["min"] for p in P]
hi = [A[p]["max"] - A[p]["T"] for p in P]
ax.errorbar(P, T, yerr=[lo, hi], color=HITAM, marker="o", ms=4.5, lw=1.6, capsize=3,
            ecolor=MERAH, elinewidth=1.1, label="Rata-rata 5 run (batang: min–maks)")
sumbu_p(ax, P)
ax.set_xlim(0.5, 16.5)
ax.set_ylim(0, max(A[p]["max"] for p in P) * 1.1)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: ribuan(v)))
ax.set_ylabel("Waktu T(p) (ms)")
ax.set_title("Eksperimen A: waktu eksekusi terhadap jumlah thread")
ax.legend(loc="upper right", fontsize=9)
simpan(fig, "A3_waktu.png")

# ---------------- B1: speedup per N ----------------
fig, ax = plt.subplots(figsize=UKURAN)
ax.plot(PL, PL, color=ABU, ls="--", lw=1, label="Ideal")
for i, n in enumerate(NS):
    c = [HITAM, ABU, MERAH, HIJAU][i]
    ax.plot(PL, [B[(n, p)]["S"] for p in PL], color=c, marker=MARKER[i], ms=5, lw=1.6, label=f"N = {ribuan(n)}")
sumbu_p(ax, PL)
ax.set_xlim(0.5, 16.5)
ax.set_ylim(0, 16.5)
ax.set_ylabel("Speedup")
ax.set_title("Eksperimen B: speedup per ukuran data N (K = 5)")
ax.legend(loc="upper left", fontsize=9)
simpan(fig, "B1_speedup.png")

# ---------------- B2: f terhadap N ----------------
fig, ax = plt.subplots(figsize=UKURAN)
fB = [B[(n, 1)]["f"] for n in NS]
ax.plot(NS, fB, color=MERAH, marker="o", ms=5, lw=1.8)
for n, f in zip(NS, fB):
    ax.annotate(f"{koma(f * 100, 4)}%", (n, f), textcoords="offset points", xytext=(7, 5), ha="left", fontsize=8.5)
ax.set_xscale("log")
ax.set_xticks(NS)
ax.set_xticklabels([ribuan(n) for n in NS])
ax.minorticks_off()
ax.set_xlim(5000, 20000000)
ax.set_ylim(0, max(fB) * 1.25)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{koma(v * 100, 2)}%"))
ax.set_xlabel("Jumlah data N (skala log)")
ax.set_ylabel("Fraksi sekuensial f")
ax.set_title("Eksperimen B: fraksi sekuensial f terhadap N (p = 1, K = 5)")
simpan(fig, "B2_f.png")

# ---------------- C1: speedup per K ----------------
fig, ax = plt.subplots(figsize=UKURAN)
ax.plot(PL, PL, color=ABU, ls=(0, (4, 3)), lw=1, label="Ideal")
for i, k in enumerate(KS):
    ax.plot(PL, [C[(k, p)]["S"] for p in PL], color=WARNA[i], marker=MARKER[i], ms=5, lw=1.6, label=f"K = {k}")
sumbu_p(ax, PL)
ax.set_xlim(0.5, 16.5)
ax.set_ylim(0, 16.5)
ax.set_ylabel("Speedup")
ax.set_title("Eksperimen C: speedup per jumlah cluster K (N = 1.000.000)")
ax.legend(loc="upper left", fontsize=9, ncol=2)
simpan(fig, "C1_speedup.png")

# ---------------- C2: f dan speedup p = 16 terhadap K ----------------
fig, ax = plt.subplots(figsize=UKURAN)
fC = [C[(k, 1)]["f"] for k in KS]
sC = [C[(k, 16)]["S"] for k in KS]
l1 = ax.plot(KS, fC, color=MERAH, marker="o", ms=5, lw=1.8, label="f (sumbu kiri)")
ax.set_ylim(0, max(fC) * 1.3)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{koma(v * 100, 3)}%"))
ax.set_ylabel("Fraksi sekuensial f", color=MERAH)
ax.tick_params(axis="y", colors=MERAH)
ax.set_xlabel("Jumlah cluster K")
ax.set_xticks(KS)
ax2 = ax.twinx()
ax2.grid(False)
l2 = ax2.plot(KS, sC, color=HITAM, marker="s", ms=5, lw=1.8, label="Speedup p = 16 (sumbu kanan)")
ax2.set_ylim(0, max(sC) * 1.25)
ax2.set_ylabel("Speedup pada p = 16")
ax.set_title("Eksperimen C: f dan speedup (p = 16) terhadap K")
ax.legend(l1 + l2, [l.get_label() for l in l1 + l2], loc="lower center", fontsize=9, ncol=2,
          bbox_to_anchor=(0.5, 0.02))
simpan(fig, "C2_f_speedup.png")

# ---------------- D1: sebaran 20 run ----------------
fig, axs = plt.subplots(1, 2, figsize=UKURAN)
for ax, p, c in zip(axs, (1, 16), (HITAM, MERAH)):
    runs = D[p]["runs"]
    ax.boxplot(runs, widths=0.45, showfliers=False,
               medianprops={"color": c, "lw": 1.6}, boxprops={"color": ABU},
               whiskerprops={"color": ABU}, capprops={"color": ABU})
    xs = [1 + (i % 5 - 2) * 0.05 for i in range(len(runs))]
    ax.scatter(xs, runs, color=c, s=14, zorder=3, alpha=0.85, label="Tiap run")
    ax.axhline(D[p]["T"], color=ABU, ls="--", lw=1, label=f"Rata-rata {koma(D[p]['T'], 1)} ms")
    rent = (D[p]["max"] - D[p]["min"]) / D[p]["T"]
    ax.set_xticks([1])
    ax.set_xticklabels([f"p = {p}\nrentang relatif {koma(rent * 100, 2)}%"])
    ax.set_ylabel("Waktu T (ms)")
    ax.legend(loc="upper right", fontsize=8)
    lo_, hi_ = min(runs), max(runs)
    pad = (hi_ - lo_) * 0.35
    ax.set_ylim(lo_ - pad, hi_ + pad * 1.6)
fig.suptitle("Eksperimen D: sebaran waktu 20 run (N = 1.000.000, K = 5)", fontsize=12, fontweight="bold")
simpan(fig, "D1_sebaran.png")
print("SELESAI")
