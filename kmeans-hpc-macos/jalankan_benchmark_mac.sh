#!/bin/bash
# Menjalankan semua eksperimen A, B, C, D sekaligus (alternatif dari langkah manual di panduan).
# Taruh file ini di ~/kmeans-hpc (sama dengan program kmeans), lalu di Terminal jalankan:
#   bash jalankan_benchmark_mac.sh 10
# Angka 10 = jumlah thread maksimum Mac M4. Hasil: results_A.csv, results_B.csv, results_C.csv, results_D.csv
MAX=${1:-10}
EXE=./kmeans
HEADER="N,K,threads,run,t_init_ns,t_par_ns,t_seq_ns,t_total_ns,wcss"

mulai() { echo "$HEADER" > "$1"; }
tambah() {  # tambah FILE N K P RUN
  "$EXE" "$2" "$3" "$4" "$5" >> "$1"
  echo "$1 N=$2 K=$3 p=$4 run=$5"
}

# A: variasi thread
mulai results_A.csv
for p in $(seq 1 "$MAX"); do
  for r in 1 2 3 4 5; do tambah results_A.csv 1000000 5 "$p" "$r"; done
done

# B: variasi data
mulai results_B.csv
for n in 10000 100000 1000000 10000000; do
  for p in 1 2 4 "$MAX"; do
    for r in 1 2 3 4 5; do tambah results_B.csv "$n" 5 "$p" "$r"; done
  done
done

# C: variasi K
mulai results_C.csv
for k in 2 5 10 20 50; do
  for p in 1 2 4 "$MAX"; do
    for r in 1 2 3 4 5; do tambah results_C.csv 1000000 "$k" "$p" "$r"; done
  done
done

# D: variasi run
mulai results_D.csv
for p in 1 "$MAX"; do
  for r in $(seq 1 20); do tambah results_D.csv 1000000 5 "$p" "$r"; done
done
echo "SELESAI"
