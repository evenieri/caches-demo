/*
 * matmul.c - the only file you edit (the two matmul_opt_* functions, one per step;
 * matmul_naive is the reference and stays the same).
 *
 * Compute C = A * B for n x n matrices of doubles, stored by rows:
 *     A[i*n + k]    B[k*n + j]    C[i*n + j]
 * C is zero when the function is called.
 *
 * Step 1: in matmul_opt_loop_interchange, change the order of the loops so
 *         that the innermost loop walks along a row of B and C (consecutive
 *         addresses).
 * Step 2: in matmul_opt_blocked, split the three loops in blocks of bs x bs so
 *         that the blocks you work on stay in the cache. bs is given with
 *         -block=BS.
 *
 * Hint on bs: the three blocks (A, B, C) take 3 * bs * bs * 8 bytes.
 *             Compare this with the size of L1 and L2 (lscpu | grep -i cache).
 *             Try bs = 16, 32, 64, 128, 256.
 * n is always a multiple of bs (the harness refuses the other cases), so
 * every block is a full bs x bs block: no special case at the edges.
 */

/* reference: i, j, k. Do not change this function. */
void matmul_naive(int n, const double *A, const double *B, double *C)
{
	for (int i = 0; i < n; i++)
		for (int j = 0; j < n; j++)
			for (int k = 0; k < n; k++)
				C[i*n + j] += A[i*n + k] * B[k*n + j];
}

void matmul_opt_loop_interchange(int n, int bs, const double *A, const double *B, double *C)
{
	(void)bs;                                   /* not used here, nor by the naive version */

	for (int i = 0; i < n; i++)
		for (int j = 0; j < n; j++)
			for (int k = 0; k < n; k++)
				C[i*n + j] += A[i*n + k] * B[k*n + j];
}

void matmul_opt_blocked(int n, int bs, const double *A, const double *B, double *C)
{
	(void)bs;                                   /* remove this line when you use bs */

	for (int i = 0; i < n; i++)
		for (int j = 0; j < n; j++)
			for (int k = 0; k < n; k++)
				C[i*n + j] += A[i*n + k] * B[k*n + j];
}
