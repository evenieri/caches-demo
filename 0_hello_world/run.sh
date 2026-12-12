#!/bin/bash -l
#SBATCH -J hello
#SBATCH -p peak -N1 --exclusive --time=00:02:00
# First job: from this folder, sbatch run.sh (log in slurm-<jobid>.out)
[ -d src ] || { echo "submit from the exercise folder: cd ~/caches-demo/0_hello_world && sbatch run.sh"; exit 1; }
module load gcc-14.2.0
mkdir -p bin

gcc -O2 src/hello.c -o bin/hello
bin/hello

# the node: cores, caches, NUMA, memory
lscpu                                   # architecture, cores, sockets, cache sizes, NUMA nodes
lscpu -C                                # caches: size, ways, line size, shared by how many cores
numactl -H                              # NUMA nodes: cores and memory of each node, distances
free -h                                 # total and free memory
