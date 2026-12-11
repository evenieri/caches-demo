#!/bin/bash -l
#SBATCH -J bw_latency
#SBATCH -p peak -N1 --exclusive --time=00:10:00
# Exercise 0 as one job: from this folder, sbatch run.sh (log in slurm-<jobid>.out)
[ -d src ] || { echo "submit from the exercise folder: cd ~/caches-demo/1_single_core_bw_latency && sbatch run.sh"; exit 1; }
module load gcc-14.2.0
H=$(hostname -s)
echo $H
mkdir -p bin my_results

gcc -O3 -march=rv64gcv src/stream_mini.c   -o bin/stream_mini   -lm
gcc -O2                src/pointer_chase.c -o bin/pointer_chase -lm

taskset -c 63 bin/stream_mini   -tune=sg2044 -steps=2 -kernel=read | tee my_results/${H}_bandwidth_read.txt
taskset -c 63 bin/pointer_chase -tune=sg2044 -steps=2              | tee my_results/${H}_latency.txt
