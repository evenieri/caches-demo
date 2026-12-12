/*
 * hello.c - first program on a compute node of Monte Cimone.
 *
 * Prints the name of the node that Slurm assigned to the job
 * (mc-peak-1 or mc-peak-2) and its number of cores.
 */
#include <stdio.h>
#include <unistd.h>

int main(void)
{
	char host[64];
	gethostname(host, sizeof(host));
	printf("Hello world from %s (%ld cores)\n", host, sysconf(_SC_NPROCESSORS_ONLN));
	return 0;
}
