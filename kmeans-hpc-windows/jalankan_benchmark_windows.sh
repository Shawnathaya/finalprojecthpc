#!/usr/bin/env bash
# Benchmark Parallel K-Means (OpenMP) untuk Windows (jendela MSYS2 UCRT64 atau Git Bash)
# Pemakaian: bash jalankan_benchmark_windows.sh [P_MAX]
# P_MAX = jumlah thread maksimum (Intel Core 7 240H: 16). Default 16.

set -u
P_MAX="${1:-16}"
cd "$(dirname "$0")" || exit 1

if [ ! -f ./kmeans.exe ]; then
  echo "kmeans.exe tidak ditemukan. Compile dulu (langkah 11)."
  exit 1
fi

HEADER="N,K,threads,run,t_init_ns,t_par_ns,t_seq_ns,t_total_ns,wcss"

# Daftar thread untuk eksperimen B dan C: 1, 2, 4, P_MAX (tanpa duplikat)
PLIST=""
for p in 1 2 4 "$P_MAX"; do
  if [ "$p" -le "$P_MAX" ] && ! echo " $PLIST " | grep -q " $p "; then PLIST="$PLIST $p"; fi
done
NP=$(echo $PLIST | wc -w)

cek_baris() {
  local file="$1" harus="$2"
  local ada
  ada=$(wc -l < "$file" | tr -d ' ')
  if [ "$ada" -eq "$harus" ]; then
    echo "OK  $file: $ada baris"
  else
    echo "SALAH  $file: $ada baris, seharusnya $harus. Ulangi skrip."
    exit 1
  fi
}

echo "Pemanasan (hasil dibuang)..."
./kmeans.exe 1000000 5 1 0 > /dev/null

echo "Eksperimen A: p = 1 sampai $P_MAX, 5 run"
echo "$HEADER" > results_A.csv
for p in $(seq 1 "$P_MAX"); do
  for r in 1 2 3 4 5; do
    ./kmeans.exe 1000000 5 "$p" "$r" >> results_A.csv
    echo "A p=$p run=$r"
  done
done
cek_baris results_A.csv $((5 * P_MAX + 1))

echo "Eksperimen B: N = 10rb, 100rb, 1jt, 10jt; p =$PLIST; 5 run"
echo "$HEADER" > results_B.csv
for n in 10000 100000 1000000 10000000; do
  for p in $PLIST; do
    for r in 1 2 3 4 5; do
      ./kmeans.exe "$n" 5 "$p" "$r" >> results_B.csv
      echo "B N=$n p=$p run=$r"
    done
  done
done
cek_baris results_B.csv $((4 * NP * 5 + 1))

echo "Eksperimen C: K = 2, 5, 10, 20, 50; p =$PLIST; 5 run"
echo "$HEADER" > results_C.csv
for k in 2 5 10 20 50; do
  for p in $PLIST; do
    for r in 1 2 3 4 5; do
      ./kmeans.exe 1000000 "$k" "$p" "$r" >> results_C.csv
      echo "C K=$k p=$p run=$r"
    done
  done
done
cek_baris results_C.csv $((5 * NP * 5 + 1))

echo "Eksperimen D: p = 1 dan $P_MAX, 20 run"
echo "$HEADER" > results_D.csv
for p in 1 "$P_MAX"; do
  for r in $(seq 1 20); do
    ./kmeans.exe 1000000 5 "$p" "$r" >> results_D.csv
    echo "D p=$p run=$r"
  done
done
cek_baris results_D.csv 41

mkdir -p cadangan && cp results_*.csv cadangan/
echo "SELESAI. Cadangan ada di folder cadangan."
