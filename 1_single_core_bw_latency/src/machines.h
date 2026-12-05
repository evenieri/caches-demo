/*
 * machines.h - settings for each machine, selected with -tune=<name>
 *
 *   line    cache line size in bytes (used by pointer_chase)
 *   min_kb  smallest working set of the sweep
 *   max_kb  biggest working set of the sweep
 */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>

struct machine {
	const char *name;
	long line;
	long min_kb;
	long max_kb;
};

const struct machine MACHINES[] = {
	{ "grace",  64,  4, 1024L * 1024 },   /* NVIDIA Grace Superchip (tau-1) */
	{ "a64fx",  256, 4, 1024L * 1024 },   /* Fujitsu A64FX                  */
	{ "sg2044", 64,  4, 1024L * 1024 },   /* Sophgo SG2044 (peak-2)         */
	{ "spr",    64,  4, 1024L * 1024 },   /* Intel Sapphire Rapids (mu-2)   */
	{ NULL, 0, 0, 0 }
};

/* used when -tune is not given */
const struct machine DEFAULT = { "default", 64, 4, 1024L * 1024 };

/* value of option "-name=value" on the command line, or NULL if missing */
const char *option(int argc, char **argv, const char *name)
{
	for (int i = 1; i < argc; i++)
		if (strncmp(argv[i], name, strlen(name)) == 0)
			return argv[i] + strlen(name);
	return NULL;
}

/* machine chosen with -tune=<name> */
struct machine tune(int argc, char **argv)
{
	const char *name = option(argc, argv, "-tune=");
	if (name == NULL)
		return DEFAULT;
	for (int i = 0; MACHINES[i].name; i++)
		if (strcmp(MACHINES[i].name, name) == 0)
			return MACHINES[i];
	printf("# unknown machine '%s', using the default settings\n", name);
	return DEFAULT;
}

/*
 * Median of the trials, and median absolute deviation (MAD) as the spread.
 * The OS sometimes stops the thread for a few ms (on Grace: a kernel worker
 * every ~110 ms); the median ignores such a trial, the mean does not.
 */
int compare_double(const void *x, const void *y)
{
	double a = *(const double *)x, b = *(const double *)y;
	return (a > b) - (a < b);
}

/* median of v[0..n-1]; sorts v */
double median(double *v, int n)
{
	qsort(v, n, sizeof(double), compare_double);
	return (n % 2) ? v[n / 2] : (v[n / 2 - 1] + v[n / 2]) / 2;
}

/* median absolute deviation from m (the median); overwrites v */
double mad(double *v, int n, double m)
{
	for (int i = 0; i < n; i++)
		v[i] = fabs(v[i] - m);
	return median(v, n);
}
