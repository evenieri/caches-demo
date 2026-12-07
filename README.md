```bash
# caches-demo
#   1_single_core_bw_latency/   banda e latenza su 1 core
#   2_multi_core_bw/            banda su 1 ... tutti i core
#   3_matmul_blocking/          matmul: loop interchange e blocking, speedup su 1 core
#   results_solution/ results_images/   nostri riferimenti (in ogni campagna)
#   my_results/ my_images/      vostre run (in ogni campagna)

# dipendenze del plot (in locale)
pip install numpy matplotlib

# copy the repo to the node (from local)
scp -r caches-demo peak-2:
ssh peak-2

# on the login node: ask for one allocation, then work in the shell that opens
salloc -N1 -n1 -c1                  # for the multi-core campaign ask for more cores (-c)
module load gcc-14.2.0              # GCC 14

# variabili
M=sg2044
FLAGS="-march=rv64gcv"
H=mc-peak-2                         # the name plot.py looks for in my_results/
```

## 1_single_core_bw_latency

```bash
cd ~/caches-demo/1_single_core_bw_latency
mkdir -p bin my_results

gcc -O3 $FLAGS src/stream_mini.c   -o bin/stream_mini   -lm
gcc -O2        src/pointer_chase.c -o bin/pointer_chase -lm

# cache sizes (from: lscpu | grep -i cache)
printf "L1 64K\nL2 2048K\nL3 65536K\n" > my_results/${H}_caches.txt

# banda (triad, read) e latenza, sul core 0
taskset -c 0 bin/stream_mini   -tune=$M              > my_results/${H}_bandwidth.txt
taskset -c 0 bin/stream_mini   -tune=$M -kernel=read > my_results/${H}_bandwidth_read.txt
taskset -c 0 bin/pointer_chase -tune=$M              > my_results/${H}_latency.txt
```

## 2_multi_core_bw

```bash
cd ~/caches-demo/2_multi_core_bw
mkdir -p bin my_results

gcc -O3 $FLAGS -fopenmp src/stream_omp.c -o bin/stream_omp -lm

export OMP_PLACES=cores
bin/stream_omp -tune=$M -list                  # levels of the machine

# curve: pinning (close = compact, spread = distributed) x livello x kernel
OMP_PROC_BIND=close  bin/stream_omp -tune=$M -level=L1    -step=8 > my_results/${H}_multicore_compact_L1.txt
OMP_PROC_BIND=close  bin/stream_omp -tune=$M -level=L2    -step=8 > my_results/${H}_multicore_compact_L2.txt
OMP_PROC_BIND=close  bin/stream_omp -tune=$M -level=L3fit -step=8 > my_results/${H}_multicore_compact_L3fit.txt
OMP_PROC_BIND=close  bin/stream_omp -tune=$M -level=L3    -step=8 > my_results/${H}_multicore_compact_L3.txt
OMP_PROC_BIND=close  bin/stream_omp -tune=$M -level=DRAM  -step=8 > my_results/${H}_multicore_compact_DRAM.txt

OMP_PROC_BIND=spread bin/stream_omp -tune=$M -level=L1    -step=8 > my_results/${H}_multicore_distributed_L1.txt
OMP_PROC_BIND=spread bin/stream_omp -tune=$M -level=L2    -step=8 > my_results/${H}_multicore_distributed_L2.txt
OMP_PROC_BIND=spread bin/stream_omp -tune=$M -level=L3fit -step=8 > my_results/${H}_multicore_distributed_L3fit.txt
OMP_PROC_BIND=spread bin/stream_omp -tune=$M -level=L3    -step=8 > my_results/${H}_multicore_distributed_L3.txt
OMP_PROC_BIND=spread bin/stream_omp -tune=$M -level=DRAM  -step=8 > my_results/${H}_multicore_distributed_DRAM.txt

OMP_PROC_BIND=close  bin/stream_omp -tune=$M -level=L1    -step=8 -kernel=read > my_results/${H}_multicore_compact_L1_read.txt
OMP_PROC_BIND=close  bin/stream_omp -tune=$M -level=L2    -step=8 -kernel=read > my_results/${H}_multicore_compact_L2_read.txt
OMP_PROC_BIND=close  bin/stream_omp -tune=$M -level=L3fit -step=8 -kernel=read > my_results/${H}_multicore_compact_L3fit_read.txt
OMP_PROC_BIND=close  bin/stream_omp -tune=$M -level=L3    -step=8 -kernel=read > my_results/${H}_multicore_compact_L3_read.txt
OMP_PROC_BIND=close  bin/stream_omp -tune=$M -level=DRAM  -step=8 -kernel=read > my_results/${H}_multicore_compact_DRAM_read.txt

OMP_PROC_BIND=spread bin/stream_omp -tune=$M -level=L1    -step=8 -kernel=read > my_results/${H}_multicore_distributed_L1_read.txt
OMP_PROC_BIND=spread bin/stream_omp -tune=$M -level=L2    -step=8 -kernel=read > my_results/${H}_multicore_distributed_L2_read.txt
OMP_PROC_BIND=spread bin/stream_omp -tune=$M -level=L3fit -step=8 -kernel=read > my_results/${H}_multicore_distributed_L3fit_read.txt
OMP_PROC_BIND=spread bin/stream_omp -tune=$M -level=L3    -step=8 -kernel=read > my_results/${H}_multicore_distributed_L3_read.txt
OMP_PROC_BIND=spread bin/stream_omp -tune=$M -level=DRAM  -step=8 -kernel=read > my_results/${H}_multicore_distributed_DRAM_read.txt
```

## 3_matmul_blocking

```bash
cd ~/caches-demo/3_matmul_blocking
mkdir -p bin my_results
FLAGS="-O3 -march=rv64gcv"

# baseline: matmul_naive (1-2 minutes)
gcc $FLAGS src/harness.c src/student.c -lm -o bin/matmul
bin/matmul -tune=$M -kernel=naive > my_results/${H}_naive.txt

# 1) edit matmul_opt_loop_interchange in src/student.c, then recompile
gcc $FLAGS src/harness.c src/student.c -lm -o bin/matmul
bin/matmul -tune=$M -kernel=loop_interchange -reps=3                   # check = OK ?
bin/matmul -tune=$M -kernel=loop_interchange -reps=3 > my_results/${H}_interchange.txt

# 2) edit matmul_opt_blocked in src/student.c, then recompile
gcc $FLAGS src/harness.c src/student.c -lm -o bin/matmul
bin/matmul -tune=$M -kernel=blocked -reps=3 > my_results/${H}_blocked.txt
for b in 16 32 64 128 256; do bin/matmul -tune=$M -kernel=blocked -block=$b; done | tee my_results/${H}_block_sweep.txt   # block sweep
```

The matrix size sweep is in `3_matmul_blocking/README.md`, with the hints for the two steps.

## In local

```bash
cd caches-demo
scp -r 'peak-2:caches-demo/1_single_core_bw_latency/my_results' 1_single_core_bw_latency/
scp -r 'peak-2:caches-demo/2_multi_core_bw/my_results'          2_multi_core_bw/
scp -r 'peak-2:caches-demo/3_matmul_blocking/my_results'        3_matmul_blocking/

cd 1_single_core_bw_latency
python3 plot/plot.py my_results     # -> my_images/

cd ../2_multi_core_bw
python3 plot/plot.py my_results     # -> my_images/

cd ../3_matmul_blocking
python3 plot/plot.py my_results     # -> my_images/   (matmul_levels_*.png: speedup)

# comparison plots of our reference machines
#   1_single_core_bw_latency/compare.md
#   2_multi_core_bw/compare.md
```

## Con gli script

```bash
cd ~/caches-demo/1_single_core_bw_latency && bash run/run.sh $M        # -> my_results/
cd ~/caches-demo/2_multi_core_bw          && bash run/run.sh $M 8      # step 8

exit                                # release the allocation
```
