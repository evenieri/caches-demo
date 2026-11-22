/*
 * stream_mini.c - minimal version of the STREAM TRIAD kernel
 *
 *     a[i] = b[i] + s * c[i]
 *
 * Usage:   ./stream_mini <working_set_in_KB>
 * Output:  <working_set_in_KB> <bandwidth_in_GB/s>
 *
 * The working set is the TOTAL memory of the three arrays a, b, c.
 * The kernel is repeated many times, so that even a tiny working set
 * (e.g. 32 KB, inside L1) runs long enough to be timed.
 */
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#define BYTES_PER_TRIAL (4L << 30)   /* ~4 GB of traffic per trial */
#define TRIALS 5                     /* keep the best trial        */

double now(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return t.tv_sec + t.tv_nsec * 1e-9;
}

int main(int argc, char **argv)
{
	if (argc != 2) {
		printf("usage: %s <working_set_in_KB>\n", argv[0]);
		return 1;
	}

	long ws_kb = atol(argv[1]);
	long n     = ws_kb * 1024 / (3 * sizeof(double));   /* elements per array       */
	long bytes = 3 * n * sizeof(double);                /* bytes moved by ONE triad */
	long reps  = BYTES_PER_TRIAL / bytes + 1;           /* kernel repetitions       */

	/*
	 * One buffer, each array starts at a DIFFERENT offset inside a 4 KB page
	 * (0, 1 KB, 2 KB). If a[i], b[i], c[i] had the same address modulo 4 KB,
	 * the CPU would see false load/store dependencies ("4K aliasing") and
	 * the bandwidth would randomly drop by ~20% from run to run.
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

	double s = 3.0;
	double best = 1e30;

	for (int t = 0; t < TRIALS; t++) {
		double start = now();

		for (long r = 0; r < reps; r++) {
			for (long i = 0; i < n; i++)
				a[i] = b[i] + s * c[i];          /* TRIAD */

			/* stop the compiler from running the kernel only once */
			__asm__ volatile("" ::: "memory");
		}

		double time = now() - start;
		if (time < best)
			best = time;
	}

	printf("%ld %.1f\n", ws_kb, (double)bytes * reps / best / 1e9);

	/* sanity check: a[i] must be 1 + 3*2 = 7 */
	if (a[n / 2] != 7.0)
		fprintf(stderr, "ERROR: wrong result\n");

	free(buf);
	return 0;
}
