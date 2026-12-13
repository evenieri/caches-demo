#!/bin/bash -l
#SBATCH -J multicore_bw
#SBATCH -p peak -N1 --exclusive --time=00:10:00
# Exercise 1 as one job: from this folder,
#   sbatch run.sh             # distributed pinning (threads spread over the chip)
#   sbatch run.sh compact     # compact pinning (threads on neighbouring cores), optional
# (log in slurm-<jobid>.out)
[ -d src ] || { echo "submit from the exercise folder: cd ~/caches-demo/2_multi_core_bw && sbatch run.sh"; exit 1; }
case "$1" in
    "")      POLICY=distributed; export OMP_PROC_BIND=spread ;;
    compact) POLICY=compact;     export OMP_PROC_BIND=close ;;
    *) echo "usage: sbatch run.sh [compact]"; exit 1 ;;
esac
module load gcc-14.2.0
H=$(hostname -s)
echo $H $POLICY
mkdir -p bin my_results

gcc -O3 -march=rv64gcv -fopenmp src/stream_omp.c -o bin/stream_omp -lm
export OMP_PLACES=cores

bin/stream_omp -kernel=read -step=2 -ws=32      | tee my_results/${H}_multicore_${POLICY}_L1_read.txt
bin/stream_omp -kernel=read -step=2 -ws=256     | tee my_results/${H}_multicore_${POLICY}_L2_read.txt
bin/stream_omp -kernel=read -step=2 -ws=768     | tee my_results/${H}_multicore_${POLICY}_L3fit_read.txt
bin/stream_omp -kernel=read -step=2 -ws=4096    | tee my_results/${H}_multicore_${POLICY}_L3_read.txt
bin/stream_omp -kernel=read -step=8 -ws=1048576 | tee my_results/${H}_multicore_${POLICY}_DRAM_read.txt
