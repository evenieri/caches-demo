/*
 * stream_mini.c - minimal STREAM-like bandwidth test on ONE core.
 *
 * Kernels (the four of STREAM, plus a read-only one):
 *     copy:   c[i] = a[i]                  1 read  + 1 write  (16 bytes per i)
 *     scale:  b[i] = s * c[i]              1 read  + 1 write  (16 bytes per i)
 *     add:    c[i] = a[i] + b[i]           2 reads + 1 write  (24 bytes per i)
 *     triad:  a[i] = b[i] + s * c[i]       2 reads + 1 write  (24 bytes per i)
 *     read:   sum += a[i] + b[i] + c[i]    3 reads, no write  (24 bytes per i)
 *
 * Measures the BANDWIDTH for working sets from 4 KB to 1 GB (doubling).
 * The working set is the TOTAL memory of the three arrays a, b, c
 * (copy and scale use only two of them).
 *
 * Usage:   ./stream_mini [-tune=grace|a64fx|sg2044|spr] [-kernel=K] [-min=KB] [-max=KB] [-steps=N]
 *          K = copy|scale|add|triad|read (default: triad), sweep from -min to -max
 *          with N working sets per doubling (default 1)
 *          (default and -tune values: see machines.h)
 * Output:  one line per working set:  <size_KB> <median_GB/s> <MAD_GB/s>
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include "machines.h"

#define BYTES_PER_TRIAL (1L << 30)    /* ~1 GB of traffic per trial */
#define TRIALS   10                   /* median over 10 trials */
#ifndef NACC
#define NACC     16                   /* partial sums of the read kernel (A64FX: 32) */
#endif

enum { COPY, SCALE, ADD, TRIAD, READ, NKERNELS };
const char *NAME[NKERNELS]  = { "copy", "scale", "add", "triad", "read" };
const int   BYTES[NKERNELS] = {  16,     16,      24,    24,      24    };   /* per element */

double now(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return t.tv_sec + t.tv_nsec * 1e-9;
}

/* ---------------- the kernels ---------------- */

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
	case COPY:  copy(c, a, n);      return 0;
	case SCALE: scale(b, c, s, n);  return 0;
	case ADD:   add(c, a, b, n);    return 0;
	case TRIAD: triad(a, b, c, s, n); return 0;
	default:    return read_kernel(a, b, c, n);
	}
}

/* ---------------- the measurement ---------------- */

int main(int argc, char **argv)
{
	/* options: -tune sets the defaults, -min / -max / -kernel override them */
	struct machine m = tune(argc, argv);
	long min_kb = option(argc, argv, "-min=") ? atol(option(argc, argv, "-min=")) : m.min_kb;
	long max_kb = option(argc, argv, "-max=") ? atol(option(argc, argv, "-max=")) : m.max_kb;
	const char *kernel = option(argc, argv, "-kernel=");
	int k = TRIAD;
	for (int j = 0; j < NKERNELS; j++)
		if (kernel && strcmp(kernel, NAME[j]) == 0)
			k = j;

	printf("# size_KB bandwidth_GBs_median bandwidth_GBs_mad  (%s)\n", NAME[k]);

	/* -steps=N: N working sets per doubling, evenly spaced on a log scale
	 * (default 1: 4, 8, 16, ... KB) */
	int steps = option(argc, argv, "-steps=") ? atoi(option(argc, argv, "-steps=")) : 1;
	if (steps < 1)
		steps = 1;
	long prev_kb = 0;
	for (int i = 0; ; i++) {
		long ws_kb = lround(min_kb * pow(2.0, (double)i / steps));
		if (ws_kb > max_kb)
			break;
		if (ws_kb == prev_kb)            /* small sizes: rounding gives the same KB */
			continue;
		prev_kb = ws_kb;

		long n     = ws_kb * 1024 / (3 * sizeof(double)) / 64 * 64;   /* elements per array, multiple of 64 */
		long bytes = BYTES[k] * n;                          /* bytes moved by ONE kernel */
		long reps  = BYTES_PER_TRIAL / bytes + 1;           /* kernel repetitions        */

		/*
		 * One buffer, each array starts at a DIFFERENT offset inside a 4 KB page
		 * (0, 1 KB, 2 KB). If a[i], b[i], c[i] had the same address modulo 4 KB,
		 * the CPU would see false load/store dependencies ("4K aliasing") and
		 * the bandwidth would drop by ~20%.
		 */
		long page  = 4096;
		long slot  = (n * sizeof(double) / page + 1) * page;   /* array size rounded up to pages */
		char *buf  = aligned_alloc(page, 3 * slot + page);
		double *a  = (double *)(buf);
		double *b  = (double *)(buf + 1 * slot + 1024);
		double *c  = (double *)(buf + 2 * slot + 2048);
		for (long i = 0; i < n; i++) {
			a[i] = 0.0;
			b[i] = 1.0;
			c[i] = 2.0;
		}

		double sum = 0;
		double gbs[TRIALS];

		for (int t = 0; t < TRIALS; t++) {
			double start = now();

			for (long r = 0; r < reps; r++) {
				sum += run_kernel(k, a, b, c, n);

				/* stop the compiler from running the kernel only once */
				__asm__ volatile("" ::: "memory");
			}

			gbs[t] = (double)bytes * reps / (now() - start) / 1e9;
		}

		/* sanity check, with a = 0, b = 1, c = 2 at the start */
		double expected[NKERNELS] = { 0.0, 6.0, 1.0, 7.0, 0.0 };   /* value written by the kernel */
		double *written[NKERNELS] = { c,   b,   c,   a,   NULL };
		if ((k == READ && sum != 3.0 * n * reps * TRIALS) ||
		    (k != READ && written[k][n / 2] != expected[k]))
			fprintf(stderr, "ERROR: wrong result\n");

		/* median and median absolute deviation of the trials */
		double med = median(gbs, TRIALS);
		printf("%ld %.1f %.1f\n", ws_kb, med, mad(gbs, TRIALS, med));
		fflush(stdout);
		free(buf);
	}
	return 0;
}
