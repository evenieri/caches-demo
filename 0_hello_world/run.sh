#!/bin/bash -l
#SBATCH -J hello
#SBATCH -p peak -N1 --exclusive --time=00:02:00
# First job: from this folder, sbatch run.sh (log in slurm-<jobid>.out)
[ -d src ] || { echo "submit from the exercise folder: cd ~/caches-demo/0_hello_world && sbatch run.sh"; exit 1; }
module load gcc-14.2.0
mkdir -p bin

gcc -O2 src/hello.c -o bin/hello
bin/hello

# the node: ISA, cores, caches, NUMA, memory
grep -m1 '^isa' /proc/cpuinfo                                  # ISA of the cores (v: RVV 1.0, zvfh: fp16 vectors)
lscpu | grep -E '^(Architecture|CPU\(s\)|NUMA)'                # cores and NUMA nodes
for c in /sys/devices/system/cpu/cpu0/cache/index*; do         # caches seen by core 0
    echo "L$(cat $c/level) $(cat $c/type): $(cat $c/size), line $(cat $c/coherency_line_size) B, shared by cores $(cat $c/shared_cpu_list)"
done
lstopo-no-graphics --no-io                                     # topology: NUMA node, L3, L2 per 4 cores, L1, cores
free -h                                                        # total and free memory
