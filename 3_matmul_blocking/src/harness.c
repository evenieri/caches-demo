/*
 * harness.c - timing and checking of the matrix multiplication. Do not edit.
 *
 * Usage:   ./matmul [-tune=M] [-n=N] [-block=BS] [-kernel=student|naive] [-reps=R]
 *   -tune    grace | sg2044: default n and block size of the machine
 *   -n       matrix size (default: from -tune, else 512)
 *   -block   block size passed to matmul_student (default: from -tune, else 32)
 *   -kernel  student: your function in student.c (default)
 *            naive:   the reference with three loops, for comparison
 *   -reps    repetitions, the best time is kept (default 1)
 * Output:  kernel n block seconds GFLOP/s check
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>

void matmul_student(int n, int bs, const double *A, const double *B, double *C);

/* default n and block size of each machine (sizes where the blocking pays off) */
struct machine { const char *name; int n; int block; };
const struct machine MACHINES[] = {
	{ "grace",  3072, 128 },     /* NVIDIA Grace Superchip: B (75 MB) and C are beyond the L3 */
	{ "sg2044", 1024, 256 },     /* Sophgo SG2044                                              */
	{ NULL, 0, 0 }
};

/* reference: i, j, k */
void matmul_naive(int n, const double *A, const double *B, double *C)
{
	for (int i = 0; i < n; i++)
		for (int j = 0; j < n; j++)
			for (int k = 0; k < n; k++)
				C[i*n + j] += A[i*n + k] * B[k*n + j];
}

double now(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return t.tv_sec + t.tv_nsec * 1e-9;
}

unsigned long rng = 42;
double random_value(void)                       /* in [0, 1) */
{
	rng ^= rng << 13;
	rng ^= rng >> 7;
	rng ^= rng << 17;
	return (rng >> 11) * (1.0 / 9007199254740992.0);
}

/*
 * Check C == A * B without computing A * B (which is slow):
 * for a random vector x, C*x must be equal to A*(B*x). Cost O(n^2).
 */
int check(int n, const double *A, const double *B, const double *C)
{
	double *x = malloc(n * sizeof(double));
	double *y = calloc(n, sizeof(double));      /* B * x     */
	double *u = calloc(n, sizeof(double));      /* A * y     */
	double *v = calloc(n, sizeof(double));      /* C * x     */
	for (int i = 0; i < n; i++)
		x[i] = random_value();
	for (int i = 0; i < n; i++)
		for (int j = 0; j < n; j++)
			y[i] += B[i*n + j] * x[j];
	for (int i = 0; i < n; i++)
		for (int j = 0; j < n; j++) {
			u[i] += A[i*n + j] * y[j];
			v[i] += C[i*n + j] * x[j];
		}
	double err = 0, norm = 0;
	for (int i = 0; i < n; i++) {
		err  += fabs(u[i] - v[i]);
		norm += fabs(u[i]);
	}
	free(x); free(y); free(u); free(v);
	return err <= 1e-9 * norm;
}

int main(int argc, char **argv)
{
	int n = 512, bs = 32, reps = 1, naive = 0;
	for (int i = 1; i < argc; i++) {                  /* -tune first: -n and -block override it */
		if (strncmp(argv[i], "-tune=", 6) == 0) {
			for (int m = 0; MACHINES[m].name; m++)
				if (strcmp(MACHINES[m].name, argv[i] + 6) == 0) {
					n = MACHINES[m].n;
					bs = MACHINES[m].block;
				}
		}
	}
	for (int i = 1; i < argc; i++) {
		if (strncmp(argv[i], "-n=", 3) == 0)         n = atoi(argv[i] + 3);
		if (strncmp(argv[i], "-block=", 7) == 0)     bs = atoi(argv[i] + 7);
		if (strncmp(argv[i], "-reps=", 6) == 0)      reps = atoi(argv[i] + 6);
		if (strcmp(argv[i], "-kernel=naive") == 0)   naive = 1;
	}

	size_t bytes = (size_t)n * n * sizeof(double);
	double *A = aligned_alloc(4096, bytes);
	double *B = aligned_alloc(4096, bytes);
	double *C = aligned_alloc(4096, bytes);
	for (size_t i = 0; i < (size_t)n * n; i++) {
		A[i] = random_value();
		B[i] = random_value();
	}

	double best = 1e30;
	for (int r = 0; r < reps; r++) {
		memset(C, 0, bytes);
		double start = now();
		if (naive)
			matmul_naive(n, A, B, C);
		else
			matmul_student(n, bs, A, B, C);
		double time = now() - start;
		if (time < best)
			best = time;
	}

	printf("%s %d %d %.3f %.2f %s\n", naive ? "naive" : "student", n, naive ? 0 : bs, best,
	       2.0 * n * n * n / best / 1e9, check(n, A, B, C) ? "OK" : "WRONG");
	return 0;
}
