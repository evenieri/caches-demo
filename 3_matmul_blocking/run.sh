#!/bin/bash -l
#SBATCH -J matmul
#SBATCH -p peak -N1 --exclusive --time=00:05:00
# Exercises 2 and 3 as one job per step: from this folder,
#   sbatch run.sh naive         # Exercise 2, baseline (once)
#   sbatch run.sh interchange   # Exercise 2, after editing matmul_opt_loop_interchange
#   sbatch run.sh blocked       # Exercise 3, after editing matmul_opt_blocked (with the block size sweep)
# (log in slurm-<jobid>.out)
[ -d src ] || { echo "submit from the exercise folder: cd ~/caches-demo/3_matmul_blocking && sbatch run.sh <step>"; exit 1; }
case "$1" in
    naive|interchange|blocked) ;;
    *) echo "usage: sbatch run.sh naive | interchange | blocked"; exit 1 ;;
esac
module load gcc-14.2.0
H=$(hostname -s)
echo $H
mkdir -p bin my_results

gcc -O3 -march=rv64gcv src/harness.c src/matmul.c -lm -o bin/matmul

if [ "$1" = naive ]; then
    for n in 256 512 1024; do
        taskset -c 63 bin/matmul -tune=sg2044 -kernel=naive -n=$n
    done | tee my_results/${H}_size_naive.txt
fi

if [ "$1" = interchange ]; then
    for n in 256 512 1024; do
        taskset -c 63 bin/matmul -tune=sg2044 -kernel=loop_interchange -n=$n
    done | tee my_results/${H}_size_interchange.txt
fi

if [ "$1" = blocked ]; then
    for n in 256 512 1024; do
        taskset -c 63 bin/matmul -tune=sg2044 -kernel=blocked -n=$n
    done | tee my_results/${H}_size_blocked.txt

    for b in 16 32 64 128 256; do
        taskset -c 63 bin/matmul -tune=sg2044 -kernel=blocked -block=$b
    done | tee my_results/${H}_block_sweep.txt
fi
