/*
 * machines.h - working set PER CORE of each curve, for each machine,
 *              selected with -tune=<name> and -level=<name>
 *
 * Rule: a level must fit the cache it is named after, counting what each
 * core gets of a shared cache (e.g. SG2044 L2: 2 MB / 4 cores = 512 KB).
 */
#include <stdio.h>
#include <string.h>

struct level {
	const char *name;
	long kb;                          /* working set per core (KB) */
};

struct machine {
	const char *name;
	struct level levels[8];
};

const struct machine MACHINES[] = {
	/* NVIDIA Grace Superchip (tau-1): L1 64 KB, L2 1 MB, L3 114 MB per 72 cores */
	{ "grace", { { "L1", 32 }, { "L2", 256 },
	             { "L3fit", 1536 },  /* > L2 (1 MB), < L3 share (114 MB / 72 = 1.6 MB) */
	             { "L3", 4096 },     /* fills the L3 at ~28 cores, then DRAM          */
	             { "DRAM", 1048576 } } },

	/* Fujitsu A64FX: L1 64 KB, L2 8 MB per 12 cores (CMG), no L3, 32 GB HBM */
	{ "a64fx", { { "L1", 32 }, { "L2", 256 },
	             { "L2full", 1024 }, /* fills the L2 of a CMG at 8 cores, then HBM    */
	             { "HBM", 262144 } } },  /* 1 GB per core would not fit in 32 GB      */

	/* Sophgo SG2044 (peak-2): L1 64 KB, L2 2 MB per 4 cores, L3 64 MB per 64 cores */
	{ "sg2044", { { "L1", 32 }, { "L2", 256 },
	              { "L3fit", 768 },  /* > L2 share (512 KB), < L3 share (1 MB)        */
	              { "L3", 4096 },    /* fills the L3 at 16 cores, then DRAM           */
	              { "DRAM", 1048576 } } },

	/* Intel Sapphire Rapids (mu-2): L1 48 KB, L2 2 MB per core, shared L3
	 * (the L3 share of a core is smaller than its L2: no "L3fit" level) */
	{ "spr", { { "L1", 32 }, { "L2", 1024 },
	           { "L3", 4096 },
	           { "DRAM", 262144 } } },

	{ NULL, { { NULL, 0 } } }
};

/* value of option "-name=value" on the command line, or NULL if missing */
const char *option(int argc, char **argv, const char *name)
{
	for (int i = 1; i < argc; i++)
		if (strncmp(argv[i], name, strlen(name)) == 0)
			return argv[i] + strlen(name);
	return NULL;
}

/* machine chosen with -tune=<name>, or NULL */
const struct machine *tune(int argc, char **argv)
{
	const char *name = option(argc, argv, "-tune=");
	if (name == NULL)
		return NULL;
	for (int i = 0; MACHINES[i].name; i++)
		if (strcmp(MACHINES[i].name, name) == 0)
			return &MACHINES[i];
	printf("# unknown machine '%s'\n", name);
	return NULL;
}
