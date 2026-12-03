#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <random>
#include <algorithm>
#include <omp.h>

// Usage: kmeans N K threads run
// Output (1 baris CSV, semua bilangan bulat):
// N,K,threads,run,t_init_ns,t_par_ns,t_seq_ns,t_total_ns,wcss

int main(int argc, char** argv) {
    if (argc < 5) {
        printf("Usage: kmeans N K threads run\n");
        return 1;
    }
    const int N = atoi(argv[1]);
    const int K = atoi(argv[2]);
    const int P = atoi(argv[3]);
    const int RUN = atoi(argv[4]);
    const int D = 2;
    const int ITER = 100;

    if (N < K || K < 1 || P < 1) {
        printf("Error: butuh N >= K >= 1 dan threads >= 1\n");
        return 1;
    }

    omp_set_dynamic(0);
    omp_set_num_threads(P);

    // Data sintetis dengan seed tetap (tidak diukur)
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

    std::vector<int> label(N, 0);
    std::vector<double> cent(K * D);
    std::vector<double> sum(K * D);
    std::vector<long long> cnt(K);

    double t0 = omp_get_wtime();

    // Tahap 1: inisialisasi centroid (sekuensial)
    for (int k = 0; k < K; ++k)
        for (int d = 0; d < D; ++d)
            cent[k * D + d] = x[(size_t)k * D + d];
    double t_init = omp_get_wtime() - t0;

    double t_par = 0.0, t_seq = 0.0;

    for (int it = 0; it < ITER; ++it) {
        double s0 = omp_get_wtime();

        // Tahap 3a: reset akumulator (sekuensial)
        std::fill(sum.begin(), sum.end(), 0.0);
        std::fill(cnt.begin(), cnt.end(), 0);

        double a = omp_get_wtime();

        // Tahap 2: assignment + akumulasi lokal per thread (paralel)
        #pragma omp parallel
        {
            std::vector<double> ls(K * D, 0.0);
            std::vector<long long> lc(K, 0);

            #pragma omp for schedule(static)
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
                for (int d = 0; d < D; ++d)
                    ls[best * D + d] += x[(size_t)i * D + d];
                lc[best]++;
            }

            #pragma omp critical
            {
                for (int j = 0; j < K * D; ++j) sum[j] += ls[j];
                for (int k = 0; k < K; ++k) cnt[k] += lc[k];
            }
        }

        double b = omp_get_wtime();

        // Tahap 3b: update centroid (sekuensial)
        for (int k = 0; k < K; ++k)
            if (cnt[k] > 0)
                for (int d = 0; d < D; ++d)
                    cent[k * D + d] = sum[k * D + d] / cnt[k];

        double c = omp_get_wtime();

        t_par += b - a;
        t_seq += (a - s0) + (c - b);
    }

    double t_total = omp_get_wtime() - t0;

    // WCSS untuk validasi (tidak diukur)
    double wcss = 0.0;
    for (int i = 0; i < N; ++i)
        for (int d = 0; d < D; ++d) {
            double diff = x[(size_t)i * D + d] - cent[label[i] * D + d];
            wcss += diff * diff;
        }

    printf("%d,%d,%d,%d,%lld,%lld,%lld,%lld,%lld\n",
           N, K, P, RUN,
           llround(t_init * 1e9), llround(t_par * 1e9),
           llround(t_seq * 1e9), llround(t_total * 1e9),
           llround(wcss));
    return 0;
}
