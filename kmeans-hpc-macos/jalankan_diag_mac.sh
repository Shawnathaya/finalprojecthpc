#!/bin/bash
# Diagnosis speedup p <= 4 di Mac. Jalankan di ~/kmeans-hpc:  bash jalankan_diag_mac.sh
# Hasil: diag.csv
set -e
clang++ -O2 -std=c++17 -Xpreprocessor -fopenmp -I"$(brew --prefix libomp)/include" -L"$(brew --prefix libomp)/lib" -lomp diag.cpp -o diag
./diag 1000000 5 1 static 0 > /dev/null   # pemanasan
echo "mode,N,K,threads,run,t_total_ms,overhead_region_us,busy_min_ms,busy_max_ms,busy_ratio,wcss" > diag.csv
for mode in static dynamic qos; do
  for p in 1 2 4; do
    for r in 1 2 3 4 5; do
      ./diag 1000000 5 $p $mode $r >> diag.csv
      echo "$mode p=$p run=$r"
    done
  done
done
echo "SELESAI: $(($(wc -l < diag.csv) - 1)) baris data di diag.csv (harus 45)"
