#!/bin/bash
# Diagnosis lanjutan: waktu kerja SEMUA thread. Jalankan di ~/kmeans-hpc:  bash jalankan_diag2_mac.sh
# Hasil: diag2.csv (diag.csv lama tidak disentuh)
set -e
clang++ -O2 -std=c++17 -Xpreprocessor -fopenmp -I"$(brew --prefix libomp)/include" -L"$(brew --prefix libomp)/lib" -lomp diag.cpp -o diag
./diag 1000000 5 1 static 0 > /dev/null   # pemanasan
echo "mode,N,K,threads,run,t_total_ms,overhead_region_us,busy_min_ms,busy_max_ms,busy_ratio,wcss,busy_all_ms" > diag2.csv
for mode in static dynamic; do
  for p in 1 2 4 10; do
    for r in 1 2 3 4 5; do
      ./diag 1000000 5 $p $mode $r >> diag2.csv
      echo "$mode p=$p run=$r"
    done
  done
done
echo "SELESAI: $(($(wc -l < diag2.csv) - 1)) baris data di diag2.csv (harus 40)"
