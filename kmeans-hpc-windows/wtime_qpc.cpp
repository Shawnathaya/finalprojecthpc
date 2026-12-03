// Pengganti omp_get_wtime beresolusi tinggi (QueryPerformanceCounter) untuk MinGW
#include <windows.h>
extern "C" double omp_get_wtime(void) {
    static LARGE_INTEGER f = []{ LARGE_INTEGER x; QueryPerformanceFrequency(&x); return x; }();
    LARGE_INTEGER c; QueryPerformanceCounter(&c);
    return (double)c.QuadPart / (double)f.QuadPart;
}
