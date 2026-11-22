/*
 * pointer_chase.c - measures memory LATENCY
 *
 * We build a circular list in random order and walk it:  p = next[p]
 * Every load depends on the previous one, so:
 *   - the CPU cannot overlap the accesses
 *   - the prefetcher cannot guess the next address
 * The time per step is the latency of the level holding the working set.
 *
 * Usage:   ./pointer_chase <working_set_in_KB>
 * Output:  <working_set_in_KB> <latency_in_ns>
 */
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#define STEPS (20L * 1000 * 1000)   /* 20 million jumps */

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
	long n     = ws_kb * 1024 / sizeof(long);
	long *next = malloc(n * sizeof(long));

	/* Sattolo's shuffle: a random permutation made of ONE single cycle,
	 * so walking next[] visits every element before coming back */
	for (long i = 0; i < n; i++)
		next[i] = i;
	srand(42);
	for (long i = n - 1; i > 0; i--) {
		long j = ((long)rand() * RAND_MAX + rand()) % i;   /* j < i */
		long tmp = next[i]; next[i] = next[j]; next[j] = tmp;
	}

	long p = 0;
	double start = now();
	for (long s = 0; s < STEPS; s++)
		p = next[p];
	double time = now() - start;

	printf("%ld %.2f\n", ws_kb, time / STEPS * 1e9);

	/* use p, otherwise the compiler removes the loop */
	if (p == -1)
		printf("%ld\n", p);

	free(next);
	return 0;
}
