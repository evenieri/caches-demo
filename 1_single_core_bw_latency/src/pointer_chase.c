/*
 * pointer_chase.c - measures memory LATENCY
 *
 * The working set is split in cache lines. The first bytes of each line hold
 * a pointer to the next line, in random order:   p = *p
 * Every load depends on the previous one, so:
 *   - the CPU cannot overlap the accesses
 *   - a normal prefetcher cannot guess the next address
 * The time per step is the latency of the level holding the working set.
 *
 * Usage:   ./pointer_chase [-tune=grace|a64fx|sg2044|spr] [-line=B] [-min=KB] [-max=KB] [-steps=N]
 *          line = cache line size in bytes (64 on most CPUs, 256 on A64FX),
 *          sweep from -min to -max with N working sets per doubling (default 1)
 *          (default and -tune values: see machines.h)
 * Output:  one line per working set:  <size_KB> <median_ns> <MAD_ns>
 */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <time.h>
#include "machines.h"

#define STEPS    (2L * 1000 * 1000)   /* 2 million jumps per trial    */
#define TRIALS   10                   /* median over 10 trials */
#define MIN_PASS 4096                 /* jumps on one cycle, at least */

double now(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return t.tv_sec + t.tv_nsec * 1e-9;
}

/* small and fast random number generator (xorshift) */
unsigned long rng = 42;
unsigned long random_number(void)
{
	rng ^= rng << 13;
	rng ^= rng >> 7;
	rng ^= rng << 17;
	return rng;
}

/* address of the pointer stored at the start of line i */
void **line_at(char *buf, long i, long line)
{
	return (void **)(buf + i * line);
}

/* Sattolo's shuffle: a random permutation made of ONE single cycle,
 * so following the pointers visits every line before coming back */
void random_cycle(char *buf, long n, long line)
{
	for (long i = 0; i < n; i++)
		*line_at(buf, i, line) = line_at(buf, i, line);
	for (long i = n - 1; i > 0; i--) {
		long j = random_number() % i;                     /* j < i */
		void *tmp = *line_at(buf, i, line);
		*line_at(buf, i, line) = *line_at(buf, j, line);
		*line_at(buf, j, line) = tmp;
	}
}

int main(int argc, char **argv)
{
	/* options: -tune sets the defaults, -line / -min / -max override them */
	struct machine m = tune(argc, argv);
	long line   = option(argc, argv, "-line=") ? atol(option(argc, argv, "-line=")) : m.line;
	long min_kb = option(argc, argv, "-min=")  ? atol(option(argc, argv, "-min="))  : m.min_kb;
	long max_kb = option(argc, argv, "-max=")  ? atol(option(argc, argv, "-max="))  : m.max_kb;

	printf("# size_KB latency_ns_median latency_ns_mad  (line %ld B)\n", line);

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

		long n = ws_kb * 1024 / line;                       /* number of lines */
		char *buf = aligned_alloc(line, n * line);
		void **p = (void **)buf;
		long left = 0;                  /* jumps still to do on the current cycle */
		double ns[TRIALS];

		for (int t = 0; t < TRIALS; t++) {
			/*
			 * Some CPUs (e.g. Grace) have a "temporal" prefetcher: it LEARNS
			 * a sequence of misses that repeats, and replays it. Walking the
			 * same cycle many times would measure that, not the cache.
			 * So we walk each random cycle only ONCE, then build a new one.
			 * Building the cycle is not timed.
			 */
			long steps = 0;
			double time = 0;
			while (steps < STEPS) {
				if (left == 0) {                       /* cycle done: build a new one */
					random_cycle(buf, n, line);
					/* a small cycle (in L1/L2, where no prefetcher can help) is
					 * walked several times: a timed segment of only a few jumps
					 * would measure the cost of now(), not the memory */
					left = (n > MIN_PASS) ? n : MIN_PASS;
				}
				long len = (left < STEPS - steps) ? left : STEPS - steps;

				double start = now();
				for (long s = 0; s < len; s++)
					p = (void **)*p;                   /* one jump */
				time += now() - start;

				steps += len;
				left  -= len;
			}
			ns[t] = time / steps * 1e9;
		}

		/* use p, otherwise the compiler removes the loop */
		if (p == NULL)
			printf("never printed\n");

		/* median and median absolute deviation of the trials */
		double med = median(ns, TRIALS);
		printf("%ld %.2f %.2f\n", ws_kb, med, mad(ns, TRIALS, med));
		fflush(stdout);
		free(buf);
	}
	return 0;
}
