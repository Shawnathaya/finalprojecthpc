# When More Cores Stop Helping

**Amdahl's Law versus Measured Speedup in Parallel K-Means with OpenMP on Hybrid CPUs**

Final Project — High Performance Computing (HPC)

## Team Members

| Name | Student ID (NIM) |
|---|---|
| Bagasta Muhammad Nitya | 25/569854/PA/24012 |
| Gavin Tsaqif Raspati | 25/554722/PA/23225 |
| Rofi Kasyidi Darmanto | 25/558667/PA/23476 |
| Shawn Athaya | 25/554701/PA/23222 |

## Overview

This project parallelizes K-Means clustering with OpenMP and compares the speedup
predicted by Amdahl's Law with the speedup actually measured on two hybrid CPUs
(performance + efficiency cores):

| Platform | CPU | Compiler |
|---|---|---|
| macOS | Apple M4 (10 threads) | Apple clang 21 + libomp |
| Windows | Intel Core 7 240H (16 threads) | g++ 16.2.0 (MSYS2 UCRT64) |

Definitions used throughout:

- Measured speedup: `S = T(1) / T(p)`
- Efficiency: `S / p`
- Serial fraction: `f = (t_init + t_seq) / t_total` at `p = 1`
- Amdahl speedup: `S_Amdahl = 1 / (f + (1 - f) / p)`

## Experiments

| ID | Varied | Fixed |
|---|---|---|
| A | Threads `p = 1 … P_MAX` | N = 1,000,000, K = 5, 5 runs |
| B | Data size N = 10k, 100k, 1M, 10M | K = 5, p = 1, 2, 4, P_MAX |
| C | Clusters K = 2, 5, 10, 20, 50 | N = 1,000,000, p = 1, 2, 4, P_MAX |
| D | Run-to-run variation (20 runs) | N = 1,000,000, K = 5, p = 1 and P_MAX |

Key finding: the measured serial fraction is tiny (f < 0.01%), so Amdahl predicts
near-linear speedup, yet measured speedup flattens at roughly 2–2.6× once the
efficiency cores come into play. The gap comes from load imbalance across
heterogeneous cores and memory bandwidth limits, not from serial code.

## Charts

Chart labels are in Indonesian (*S terukur* = measured speedup, *jumlah thread* = number of threads).

### Experiment A — Thread count

| Apple M4 (macOS) | Intel Core 7 240H (Windows) |
|---|---|
| ![A1 speedup macOS](kmeans-hpc-macos/grafik/A1_speedup.png) | ![A1 speedup Windows](kmeans-hpc-windows/grafik/A1_speedup.png) |
| ![A2 efficiency macOS](kmeans-hpc-macos/grafik/A2_efisiensi.png) | ![A2 efficiency Windows](kmeans-hpc-windows/grafik/A2_efisiensi.png) |
| ![A3 time macOS](kmeans-hpc-macos/grafik/A3_waktu.png) | ![A3 time Windows](kmeans-hpc-windows/grafik/A3_waktu.png) |

### Experiment B — Data size

| Apple M4 (macOS) | Intel Core 7 240H (Windows) |
|---|---|
| ![B1 speedup macOS](kmeans-hpc-macos/grafik/B1_speedup.png) | ![B1 speedup Windows](kmeans-hpc-windows/grafik/B1_speedup.png) |
| ![B2 serial fraction macOS](kmeans-hpc-macos/grafik/B2_f.png) | ![B2 serial fraction Windows](kmeans-hpc-windows/grafik/B2_f.png) |

### Experiment C — Number of clusters K

| Apple M4 (macOS) | Intel Core 7 240H (Windows) |
|---|---|
| ![C1 speedup macOS](kmeans-hpc-macos/grafik/C1_speedup.png) | ![C1 speedup Windows](kmeans-hpc-windows/grafik/C1_speedup.png) |
| ![C2 f and speedup macOS](kmeans-hpc-macos/grafik/C2_f_speedup.png) | ![C2 f and speedup Windows](kmeans-hpc-windows/grafik/C2_f_speedup.png) |

### Experiment D — Run-to-run variation

| Apple M4 (macOS) | Intel Core 7 240H (Windows) |
|---|---|
| ![D1 distribution macOS](kmeans-hpc-macos/grafik/D1_sebaran.png) | ![D1 distribution Windows](kmeans-hpc-windows/grafik/D1_sebaran.png) |

### Diagnostics (Apple M4 only)

Relative speed of each thread versus single-thread execution with `schedule(static)`.
Red bars mark the slower threads, which explain the load imbalance at higher `p`:

![E1 per-thread speed](kmeans-hpc-macos/grafik/E1_kecepatan_thread.png)

`schedule(static)` versus `schedule(dynamic, 4096)`. Dynamic scheduling helps at
`p = 4` (2.28 vs 1.97) but both still flatten near 2.4 at `p = 10`:

![E2 static vs dynamic](kmeans-hpc-macos/grafik/E2_static_dynamic.png)

## Repository Structure

```
kmeans-hpc-macos/          Apple M4 version
  diag.cpp                 Per-thread timing diagnostics (schedule static vs dynamic)
  jalankan_diag*_mac.sh    Runs the diagnostics
kmeans-hpc-windows/        Intel Core 7 240H version
  wtime_qpc.cpp            High-resolution timer replacement (see below)
  verifikasi_excel.ps1     Recalculates the workbooks in Microsoft Excel

Both folders:
  kmeans.cpp               Parallel K-Means (OpenMP)
  omp_test.cpp             OpenMP sanity check
  jalankan_benchmark_*.sh  Runs experiments A–D, writes results_*.csv
  buat_workbook.py         Builds analisis_*.xlsx (speedup, efficiency, Amdahl) from the CSVs
  buat_grafik.py           Generates the charts in grafik/
  grafik/                  Result charts
```

Raw results (`results_*.csv`) and analysis workbooks (`analisis_*.xlsx`) are not
committed; run the benchmark script and then `buat_workbook.py` / `buat_grafik.py`
to regenerate them.

## Build & Run

**macOS** (requires `brew install libomp`):

```bash
cd kmeans-hpc-macos
clang++ -O2 -std=c++17 -Xpreprocessor -fopenmp \
  -I"$(brew --prefix libomp)/include" -L"$(brew --prefix libomp)/lib" -lomp \
  kmeans.cpp -o kmeans
bash jalankan_benchmark_mac.sh 10
```

**Windows** (MSYS2 UCRT64 shell):

```bash
cd kmeans-hpc-windows
g++ -O2 -std=c++17 -fopenmp -static kmeans.cpp wtime_qpc.cpp -o kmeans.exe
bash jalankan_benchmark_windows.sh 16
```

`wtime_qpc.cpp` replaces `omp_get_wtime()` with a `QueryPerformanceCounter`-based
timer, because MinGW's libgomp timer only has 1 ms resolution.

Program usage: `./kmeans N K threads run` prints one CSV row
(`N,K,threads,run,t_init_ns,t_par_ns,t_seq_ns,t_total_ns,wcss`).
