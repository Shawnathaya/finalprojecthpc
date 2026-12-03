#include <cstdio>
#include <omp.h>

int main() {
    printf("Max threads: %d\n", omp_get_max_threads());
    #pragma omp parallel
    {
        #pragma omp critical
        printf("Halo dari thread %d\n", omp_get_thread_num());
    }
    return 0;
}
