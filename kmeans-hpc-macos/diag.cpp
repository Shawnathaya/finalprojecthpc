// diag.cpp - diagnosis kenapa speedup di p = 4 jauh di bawah 4.
// Data dan algoritma sama dengan kmeans.cpp, ditambah:
//   1) overhead satu region paralel kosong
//   2) waktu kerja tiap thread (tanpa waktu menunggu)
//   3) tiga mode: static (sama dengan kmeans.cpp), dynamic, qos (macOS: minta P-core)
// Usage: diag N K threads mode run      mode = static | dynamic | qos
// Output CSV: mode,N,K,threads,run,t_total_ms,overhead_region_us,busy_min_ms,busy_max_ms,busy_ratio,wcss,busy_all_ms
// busy_all_ms = waktu kerja tiap thread (ms), urut thread 0, 1, 2, ..., dipisah titik koma
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <random>
#include <algorithm>
#include <string>
#include <omp.h>
#ifdef __APPLE__
#include <pthread/qos.h>
#endif

int main(int argc, char** argv) {
    if (argc < 6) {
        printf("Usage: diag N K threads mode run   (mode: static | dynamic | qos)\n");
        return 1;
    }
    const int N = atoi(argv[1]);
    const int K = atoi(argv[2]);
    const int P = atoi(argv[3]);
    const char* mode = argv[4];
    const int RUN = atoi(argv[5]);
    const int D = 2;
    const int ITER = 100;
    const bool dyn = strcmp(mode, "dynamic") == 0;
    const bool qos = strcmp(mode, "qos") == 0;
    if (!dyn && !qos && strcmp(mode, "static") != 0) {
        printf("Error: mode harus static, dynamic, atau qos\n");
        return 1;
    }
    if (N < K || K < 1 || P < 1) {
        printf("Error: butuh N >= K >= 1 dan threads >= 1\n");
        return 1;
    }
    omp_set_dynamic(0);
    omp_set_num_threads(P);
    if (dyn) omp_set_schedule(omp_sched_dynamic, 4096);
    else omp_set_schedule(omp_sched_static, 0);

    // Data sintetis, sama persis dengan kmeans.cpp
    std::mt19937 rng(42);
    std::uniform_real_distribution<double> uc(0.0, 100.0);
    std::normal_distribution<double> nd(0.0, 5.0);
    std::vector<double> centers(K * D);
    for (auto& c : centers) c = uc(rng);
    std::vector<double> x((size_t)N * D);
    for (int i = 0; i < N; ++i) {
        int c = i % K;
        for (int d = 0; d < D; ++d)
            x[(size_t)i * D + d] = centers[c * D + d] + nd(rng);
    }

    // Mode qos: minta macOS menjalankan thread OpenMP dengan prioritas tertinggi (cenderung di P-core)
    #pragma omp parallel
    {
#ifdef __APPLE__
        if (qos) pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
#endif
    }

    // 1) Overhead region paralel kosong (rata-rata 1000 kali)
    volatile int sink = 0;   // supaya compiler tidak membuang region kosong
    double o0 = omp_get_wtime();
    for (int i = 0; i < 1000; ++i) {
        #pragma omp parallel
        {
            if (omp_get_thread_num() == 0) sink = sink + 1;
        }
    }
    const double overhead_us = (omp_get_wtime() - o0) / 1000.0 * 1e6;

    std::vector<int> label(N, 0);
    std::vector<double> cent(K * D), sum(K * D);
    std::vector<long long> cnt(K);
    std::vector<double> busy(P, 0.0);

    double t0 = omp_get_wtime();
    for (int k = 0; k < K; ++k)
        for (int d = 0; d < D; ++d) cent[k * D + d] = x[(size_t)k * D + d];

    for (int it = 0; it < ITER; ++it) {
        std::fill(sum.begin(), sum.end(), 0.0);
        std::fill(cnt.begin(), cnt.end(), 0);
        #pragma omp parallel
        {
            const int tid = omp_get_thread_num();
            std::vector<double> ls(K * D, 0.0);
            std::vector<long long> lc(K, 0);
            const double s = omp_get_wtime();
            #pragma omp for schedule(runtime) nowait
            for (int i = 0; i < N; ++i) {
                int best = 0;
                double bd = 1e300;
                for (int k = 0; k < K; ++k) {
                    double dist = 0.0;
                    for (int d = 0; d < D; ++d) {
                        double diff = x[(size_t)i * D + d] - cent[k * D + d];
                        dist += diff * diff;
                    }
                    if (dist < bd) { bd = dist; best = k; }
                }
                label[i] = best;
                for (int d = 0; d < D; ++d) ls[best * D + d] += x[(size_t)i * D + d];
                lc[best]++;
            }
            busy[tid] += omp_get_wtime() - s;   // waktu kerja thread ini saja
            #pragma omp critical
            {
                for (int j = 0; j < K * D; ++j) sum[j] += ls[j];
                for (int k = 0; k < K; ++k) cnt[k] += lc[k];
            }
        }
        for (int k = 0; k < K; ++k)
            if (cnt[k] > 0)
                for (int d = 0; d < D; ++d) cent[k * D + d] = sum[k * D + d] / cnt[k];
    }
    const double t_total_ms = (omp_get_wtime() - t0) * 1e3;

    double wcss = 0.0;
    for (int i = 0; i < N; ++i)
        for (int d = 0; d < D; ++d) {
            double diff = x[(size_t)i * D + d] - cent[label[i] * D + d];
            wcss += diff * diff;
        }
    const double bmin = *std::min_element(busy.begin(), busy.end()) * 1e3;
    const double bmax = *std::max_element(busy.begin(), busy.end()) * 1e3;
    std::string all;
    char buf[32];
    for (int t = 0; t < P; ++t) {
        snprintf(buf, sizeof(buf), "%s%.3f", t ? ";" : "", busy[t] * 1e3);
        all += buf;
    }
    printf("%s,%d,%d,%d,%d,%.3f,%.2f,%.3f,%.3f,%.2f,%lld,%s\n",
           mode, N, K, P, RUN, t_total_ms, overhead_us, bmin, bmax,
           bmin > 0 ? bmax / bmin : 0.0, llround(wcss), all.c_str());
    return 0;
}
