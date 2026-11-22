/*
 * stream_omp.c - STREAM-like bandwidth on many cores (OpenMP).
 *
 * Kernels (the four of STREAM, plus a read-only one):
 *     copy:   c[i] = a[i]                  1 read  + 1 write  (16 bytes per i)
 *     scale:  b[i] = s * c[i]              1 read  + 1 write  (16 bytes per i)
 *     add:    c[i] = a[i] + b[i]           2 reads + 1 write  (24 bytes per i)
 *     triad:  a[i] = b[i] + s * c[i]       2 reads + 1 write  (24 bytes per i)
 *     read:   sum += a[i] + b[i] + c[i]    3 reads, no write  (24 bytes per i)
 *
 * Measures the total BANDWIDTH with 1, step, 2*step, ... threads up to all
 * the cores of the machine (one thread per core). Every thread works on its
 * own piece of the arrays, of size <ws_per_core_KB> (a, b, c together;
 * copy and scale use only two of them).
 *
 * Usage:   OMP_PLACES=cores OMP_PROC_BIND=close ./stream_omp <size> [-step=N] [-kernel=K]
 *          <size> = -ws=KB                          working set per core, or
 *                   -tune=M -level=L               a level of machine M (see machines.h)
 *          ./stream_omp -tune=M -list               prints the levels of machine M
 *          M = grace|a64fx|sg2044|spr,  K = copy|scale|add|triad|read (default: triad)
 *          step = distance between two core counts (default: 1)
 *          (OMP_PROC_BIND=close: compact,  OMP_PROC_BIND=spread: distributed)
 * Output:  one line per thread count:  <threads> <mean_GB/s> <std_GB/s>
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <omp.h>
#include "machines.h"

#define BYTES_PER_THREAD (1L << 30)    /* ~1 GB of traffic per thread per trial */
#define TRIALS 3                       /* mean and std over 3 trials            */
#ifndef NACC
#define NACC   16                      /* partial sums of the read kernel (A64FX: 32) */
#endif

enum { COPY, SCALE, ADD, TRIAD, READ, NKERNELS };
const char *NAME[NKERNELS]  = { "copy", "scale", "add", "triad", "read" };
const int   BYTES[NKERNELS] = {  16,     16,      24,    24,      24    };   /* per element */

/* ---------------- the kernels (each thread calls them on its own piece) ---------------- */

void copy(double *c, const double *a, long n)
{
	for (long i = 0; i < n; i++)
		c[i] = a[i];
}

void scale(double *b, const double *c, double s, long n)
{
	for (long i = 0; i < n; i++)
		b[i] = s * c[i];
}

void add(double *c, const double *a, const double *b, long n)
{
	for (long i = 0; i < n; i++)
		c[i] = a[i] + b[i];
}

void triad(double *a, const double *b, const double *c, double s, long n)
{
	for (long i = 0; i < n; i++)
		a[i] = b[i] + s * c[i];
}

/*
 * A single "sum += ..." would wait, at every step, for the previous
 * addition: we would measure the latency of the adder, not the memory.
 * NACC independent partial sums can run at the same time.
 * n must be a multiple of NACC.
 */
double read_kernel(const double *a, const double *b, const double *c, long n)
{
	double acc[NACC] = {0};
	for (long i = 0; i < n; i += NACC)
		for (int k = 0; k < NACC; k++)
			acc[k] += a[i + k] + b[i + k] + c[i + k];

	double sum = 0;
	for (int k = 0; k < NACC; k++)
		sum += acc[k];
	return sum;
}

/* run kernel k once; returns the sum for read, 0 for the others */
double run_kernel(int k, double *a, double *b, double *c, long n)
{
	double s = 3.0;
	switch (k) {
	case COPY:  copy(c, a, n);        return 0;
	case SCALE: scale(b, c, s, n);    return 0;
	case ADD:   add(c, a, b, n);      return 0;
	case TRIAD: triad(a, b, c, s, n); return 0;
	default:    return read_kernel(a, b, c, n);
	}
}

/* ---------------- the measurement ---------------- */

void measure(int threads, long ws_kb, int k)
{
	omp_set_num_threads(threads);

	long n_thread = ws_kb * 1024 / (3 * sizeof(double)) / 64 * 64;   /* elements per thread, per array */
	long n        = threads * n_thread;                     /* elements per array             */
	long reps     = BYTES_PER_THREAD / (ws_kb * 1024);      /* kernel repetitions             */
	if (reps < 1)
		reps = 1;

	/* same trick as stream_mini.c: arrays at offsets 0, 1 KB, 2 KB in the page */
	long page  = 4096;
	long slot  = (n * sizeof(double) / page + 1) * page;
	char *buf  = aligned_alloc(page, 3 * slot + page);
	double *a  = (double *)(buf);
	double *b  = (double *)(buf + 1 * slot + 1024);
	double *c  = (double *)(buf + 2 * slot + 2048);
	double sum = 0;
	double gbs[TRIALS];

	/*
	 * Every thread always works on ITS OWN piece [first, first + n_thread):
	 *  - "first touch": a memory page is placed near the core that writes it
	 *    first, so initializing here puts the data in the thread's NUMA node
	 *  - the piece stays in that core's caches if it is small enough
	 * The repetitions are inside one parallel region: no barrier between
	 * them (a barrier would cost more than one kernel on 32 KB).
	 */
	#pragma omp parallel
	{
		long first = omp_get_thread_num() * n_thread;

		for (long i = first; i < first + n_thread; i++) {
			a[i] = 0.0;
			b[i] = 1.0;
			c[i] = 2.0;
		}
	}

	for (int t = -1; t < TRIALS; t++) {          /* t = -1 is a warm-up, not kept */
		sum = 0;
		double start = omp_get_wtime();

		#pragma omp parallel reduction(+:sum)
		{
			long first = omp_get_thread_num() * n_thread;

			for (long r = 0; r < reps; r++) {
				sum += run_kernel(k, a + first, b + first, c + first, n_thread);

				/* stop the compiler from running the kernel only once */
				__asm__ volatile("" ::: "memory");
			}
		}

		double time = omp_get_wtime() - start;
		if (t >= 0)
			gbs[t] = (double)BYTES[k] * n * reps / time / 1e9;
	}

	/* sanity check, with a = 0, b = 1, c = 2 at the start */
	double expected[NKERNELS] = { 0.0, 6.0, 1.0, 7.0, 0.0 };   /* value written by the kernel */
	double *written[NKERNELS] = { c,   b,   c,   a,   NULL };
	if ((k == READ && sum != 3.0 * n * reps) ||
	    (k != READ && written[k][n / 2] != expected[k]))
		fprintf(stderr, "ERROR: wrong result\n");

	/* mean and standard deviation of the trials */
	double mean = 0, var = 0;
	for (int t = 0; t < TRIALS; t++)
		mean += gbs[t] / TRIALS;
	for (int t = 0; t < TRIALS; t++)
		var += (gbs[t] - mean) * (gbs[t] - mean) / TRIALS;

	printf("%d %.1f %.1f\n", threads, mean, sqrt(var));
	fflush(stdout);
	free(buf);
}

int main(int argc, char **argv)
{
	const struct machine *m = tune(argc, argv);
	const char *ws     = option(argc, argv, "-ws=");
	const char *level  = option(argc, argv, "-level=");
	const char *step_s = option(argc, argv, "-step=");
	const char *kernel = option(argc, argv, "-kernel=");

	/* -list: print the levels of the machine (used by run/run.sh) */
	if (m && option(argc, argv, "-list") != NULL) {
		for (int i = 0; m->levels[i].name; i++)
			printf("%s ", m->levels[i].name);
		printf("\n");
		return 0;
	}

	/* working set per core: from -ws, or from the level of the machine */
	long ws_kb = ws ? atol(ws) : 0;
	for (int i = 0; m && level && m->levels[i].name; i++)
		if (strcmp(m->levels[i].name, level) == 0)
			ws_kb = m->levels[i].kb;
	if (ws_kb <= 0) {
		printf("usage: %s -ws=KB | -tune=grace|a64fx|sg2044|spr -level=NAME"
		       "  [-step=N] [-kernel=copy|scale|add|triad|read]\n"
		       "       %s -tune=MACHINE -list\n", argv[0], argv[0]);
		return 1;
	}

	int step  = step_s ? atoi(step_s) : 1;
	int cores = omp_get_num_procs();
	int k     = TRIAD;
	for (int j = 0; j < NKERNELS; j++)
		if (kernel && strcmp(kernel, NAME[j]) == 0)
			k = j;

	printf("# threads bandwidth_GBs_mean bandwidth_GBs_std  (%ld KB per core, %s)\n", ws_kb, NAME[k]);

	measure(1, ws_kb, k);
	int threads;
	for (threads = step; threads <= cores; threads += step)   /* step, 2*step, ... */
		if (threads > 1)
			measure(threads, ws_kb, k);

	if (threads - step != cores)                              /* always end with all cores */
		measure(cores, ws_kb, k);

	return 0;
}
