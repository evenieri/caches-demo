```bash
# caches-demo
#   1_single_core_bw_latency/   bandwidth and latency on 1 core
#   2_multi_core_bw/            bandwidth from 1 to all the cores
#   3_matmul_blocking/          matmul: loop interchange and blocking, speedup on 1 core
#   results_solution/ results_images/   our reference results (in every campaign)
#   my_results/ my_images/      your runs (in every campaign)

# plot dependencies (in local)
pip install numpy matplotlib

# copy the repo to the node (from local)
scp -r caches-demo peak-2:
ssh peak-2

# on the login node: ask for one allocation, then work in the shell that opens
salloc -N1 -n1 -c1                  # for the multi-core campaign ask for more cores (-c)
module load gcc-14.2.0              # GCC 14

# variables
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

# bandwidth (triad, read) and latency, on core 0
taskset -c 0 bin/stream_mini   -tune=$M              > my_results/${H}_bandwidth.txt
taskset -c 0 bin/stream_mini   -tune=$M -kernel=read > my_results/${H}_bandwidth_read.txt
taskset -c 0 bin/pointer_chase -tune=$M              > my_results/${H}_latency.txt
```

```bash
# in local
cd caches-demo
scp -r 'peak-2:caches-demo/1_single_core_bw_latency/my_results' 1_single_core_bw_latency/
cd 1_single_core_bw_latency
python3 plot/plot.py my_results     # -> my_images/
# our reference machines for comparison: compare.md
```

## 2_multi_core_bw

```bash
cd ~/caches-demo/2_multi_core_bw
mkdir -p bin my_results

gcc -O3 $FLAGS -fopenmp src/stream_omp.c -o bin/stream_omp -lm

export OMP_PLACES=cores
bin/stream_omp -tune=$M -list                  # levels of the machine

# one curve per level: L1 L2 L3fit L3 DRAM (list with -list)
# options (run one combination at a time, changing the file name accordingly):
#   pinning   OMP_PROC_BIND=close  -> compact      (file: ${H}_multicore_compact_<level>.txt)
#             OMP_PROC_BIND=spread -> distributed  (file: ${H}_multicore_distributed_<level>.txt)
#   kernel    triad (default)  |  -kernel=read     (read: add _read to the file name)
# here: compact, triad
OMP_PROC_BIND=close bin/stream_omp -tune=$M -level=L1    -step=8 > my_results/${H}_multicore_compact_L1.txt
OMP_PROC_BIND=close bin/stream_omp -tune=$M -level=L2    -step=8 > my_results/${H}_multicore_compact_L2.txt
OMP_PROC_BIND=close bin/stream_omp -tune=$M -level=L3fit -step=8 > my_results/${H}_multicore_compact_L3fit.txt
OMP_PROC_BIND=close bin/stream_omp -tune=$M -level=L3    -step=8 > my_results/${H}_multicore_compact_L3.txt
OMP_PROC_BIND=close bin/stream_omp -tune=$M -level=DRAM  -step=8 > my_results/${H}_multicore_compact_DRAM.txt
```

```bash
# in local
cd caches-demo
scp -r 'peak-2:caches-demo/2_multi_core_bw/my_results' 2_multi_core_bw/
cd 2_multi_core_bw
python3 plot/plot.py my_results     # -> my_images/
# our reference machines for comparison: compare.md
```

## 3_matmul_blocking

```bash
cd ~/caches-demo/3_matmul_blocking
mkdir -p bin my_results
FLAGS="-O3 -march=rv64gcv"

# baseline: matmul_naive (1-2 minutes)
gcc $FLAGS src/harness.c src/matmul.c -lm -o bin/matmul
bin/matmul -tune=$M -kernel=naive > my_results/${H}_naive.txt

# 1) edit matmul_opt_loop_interchange in src/matmul.c, then recompile
gcc $FLAGS src/harness.c src/matmul.c -lm -o bin/matmul
bin/matmul -tune=$M -kernel=loop_interchange -reps=3                   # check = OK ?
bin/matmul -tune=$M -kernel=loop_interchange -reps=3 > my_results/${H}_interchange.txt

# 2) edit matmul_opt_blocked in src/matmul.c, then recompile
gcc $FLAGS src/harness.c src/matmul.c -lm -o bin/matmul
bin/matmul -tune=$M -kernel=blocked -reps=3 > my_results/${H}_blocked.txt
for b in 16 32 64 128 256; do bin/matmul -tune=$M -kernel=blocked -block=$b; done | tee my_results/${H}_block_sweep.txt   # block sweep
```

The matrix size sweep is in `3_matmul_blocking/README.md`, with the hints for the two steps.

```bash
# in local
cd caches-demo
scp -r 'peak-2:caches-demo/3_matmul_blocking/my_results' 3_matmul_blocking/
cd 3_matmul_blocking
python3 plot/plot.py my_results     # -> my_images/   (matmul_levels_*.png: speedup)
```

## With the scripts

```bash
cd ~/caches-demo/1_single_core_bw_latency && bash run/run.sh $M        # -> my_results/
cd ~/caches-demo/2_multi_core_bw          && bash run/run.sh $M 8      # step 8

exit                                # release the allocation
```
