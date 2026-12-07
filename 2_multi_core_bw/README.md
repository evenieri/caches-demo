```bash
# stream_omp -ws=KB | -tune=M -level=L  [-step=N] [-kernel=K]
# stream_omp -tune=M -list
#   -ws       working set per core in KB
#   -tune     grace | sg2044 | spr    (parameters in src/machines.h)
#   -level    level of M (per-core working set from src/machines.h)
#   -list     print the levels of M
#   -step     gap between consecutive core counts (default: 1)
#   -kernel   copy | scale | add | triad | read   (default: triad)
# pinning:  OMP_PLACES=cores
#   OMP_PROC_BIND=close   compact       OMP_PROC_BIND=spread   distributed
# output: threads mean standard_deviation   (total bandwidth in GB/s)
```

## Examples

```bash
gcc -O3 -march=native -fopenmp src/stream_omp.c -o bin/stream_omp -lm
export OMP_PLACES=cores

bin/stream_omp -tune=grace -list                                    # levels
OMP_PROC_BIND=close  bin/stream_omp -tune=grace -level=L2 -step=8   # compact
OMP_PROC_BIND=spread bin/stream_omp -tune=grace -level=DRAM -step=8 # distributed
OMP_PROC_BIND=close  bin/stream_omp -tune=grace -level=L1 -kernel=read
OMP_PROC_BIND=close  bin/stream_omp -ws=64 -step=12                 # 64 KB per core
```

## Commands of our `results_solution/`

```bash
# NVIDIA Grace Superchip
mkdir -p bin results_solution
gcc -O3 -march=native -fopenmp src/stream_omp.c -o bin/stream_omp -lm
export OMP_PLACES=cores

OMP_PROC_BIND=close  bin/stream_omp -ws=32 -step=1 > results_solution/tau-1_multicore_compact_L1.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=256 -step=1 > results_solution/tau-1_multicore_compact_L2.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=1536 -step=1 > results_solution/tau-1_multicore_compact_L3fit.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=4096 -step=1 > results_solution/tau-1_multicore_compact_L3.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=1048576 -step=1 > results_solution/tau-1_multicore_compact_DRAM.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=32 -step=1 > results_solution/tau-1_multicore_distributed_L1.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=256 -step=1 > results_solution/tau-1_multicore_distributed_L2.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=1536 -step=1 > results_solution/tau-1_multicore_distributed_L3fit.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=4096 -step=1 > results_solution/tau-1_multicore_distributed_L3.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=1048576 -step=1 > results_solution/tau-1_multicore_distributed_DRAM.txt

OMP_PROC_BIND=close  bin/stream_omp -ws=32 -step=1 -kernel=read > results_solution/tau-1_multicore_compact_L1_read.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=256 -step=1 -kernel=read > results_solution/tau-1_multicore_compact_L2_read.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=1536 -step=1 -kernel=read > results_solution/tau-1_multicore_compact_L3fit_read.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=4096 -step=1 -kernel=read > results_solution/tau-1_multicore_compact_L3_read.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=1048576 -step=1 -kernel=read > results_solution/tau-1_multicore_compact_DRAM_read.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=32 -step=1 -kernel=read > results_solution/tau-1_multicore_distributed_L1_read.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=256 -step=1 -kernel=read > results_solution/tau-1_multicore_distributed_L2_read.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=1536 -step=1 -kernel=read > results_solution/tau-1_multicore_distributed_L3fit_read.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=4096 -step=1 -kernel=read > results_solution/tau-1_multicore_distributed_L3_read.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=1048576 -step=1 -kernel=read > results_solution/tau-1_multicore_distributed_DRAM_read.txt
```

```bash
# Sophgo SG2044 (module load gcc-14.2.0)
mkdir -p bin results_solution
gcc -O3 -march=rv64gcv -fopenmp src/stream_omp.c -o bin/stream_omp -lm
export OMP_PLACES=cores

OMP_PROC_BIND=close  bin/stream_omp -ws=32 -step=1 > results_solution/mc-peak-2_multicore_compact_L1.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=256 -step=1 > results_solution/mc-peak-2_multicore_compact_L2.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=768 -step=1 > results_solution/mc-peak-2_multicore_compact_L3fit.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=4096 -step=1 > results_solution/mc-peak-2_multicore_compact_L3.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=1048576 -step=1 > results_solution/mc-peak-2_multicore_compact_DRAM.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=32 -step=1 > results_solution/mc-peak-2_multicore_distributed_L1.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=256 -step=1 > results_solution/mc-peak-2_multicore_distributed_L2.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=768 -step=1 > results_solution/mc-peak-2_multicore_distributed_L3fit.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=4096 -step=1 > results_solution/mc-peak-2_multicore_distributed_L3.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=1048576 -step=1 > results_solution/mc-peak-2_multicore_distributed_DRAM.txt

OMP_PROC_BIND=close  bin/stream_omp -ws=32 -step=1 -kernel=read > results_solution/mc-peak-2_multicore_compact_L1_read.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=256 -step=1 -kernel=read > results_solution/mc-peak-2_multicore_compact_L2_read.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=768 -step=1 -kernel=read > results_solution/mc-peak-2_multicore_compact_L3fit_read.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=4096 -step=1 -kernel=read > results_solution/mc-peak-2_multicore_compact_L3_read.txt
OMP_PROC_BIND=close  bin/stream_omp -ws=1048576 -step=1 -kernel=read > results_solution/mc-peak-2_multicore_compact_DRAM_read.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=32 -step=1 -kernel=read > results_solution/mc-peak-2_multicore_distributed_L1_read.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=256 -step=1 -kernel=read > results_solution/mc-peak-2_multicore_distributed_L2_read.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=768 -step=1 -kernel=read > results_solution/mc-peak-2_multicore_distributed_L3fit_read.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=4096 -step=1 -kernel=read > results_solution/mc-peak-2_multicore_distributed_L3_read.txt
OMP_PROC_BIND=spread bin/stream_omp -ws=1048576 -step=1 -kernel=read > results_solution/mc-peak-2_multicore_distributed_DRAM_read.txt
```

```bash
# in local: reads results_solution/
python3 plot/plot.py        # -> results_images/
```
