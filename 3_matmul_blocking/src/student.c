/*
 * student.c - the only file you edit.
 *
 * Compute C = A * B for n x n matrices of doubles, stored by rows:
 *     A[i*n + k]    B[k*n + j]    C[i*n + j]
 * C is zero when the function is called.
 *
 * Step 1: change the order of the loops so that the innermost loop walks
 *         along a row of B and C (consecutive addresses).
 * Step 2: split the three loops in blocks of bs x bs so that the blocks you
 *         work on stay in the cache. bs is given with -block=BS.
 *
 * Hint on bs: the three blocks (A, B, C) take 3 * bs * bs * 8 bytes.
 *             Compare this with the size of L1 and L2 (lscpu | grep -i cache).
 *             Try bs = 16, 32, 64, 128, 256.
 * Hint on the edges: n is not always a multiple of bs.
 */

void matmul_student(int n, int bs, const double *A, const double *B, double *C)
{
	(void)bs;                                   /* not used by the naive version */

	for (int i = 0; i < n; i++)
		for (int j = 0; j < n; j++)
			for (int k = 0; k < n; k++)
				C[i*n + j] += A[i*n + k] * B[k*n + j];
}
