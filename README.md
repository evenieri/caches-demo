```bash
# caches-demo
#   1_single_core_bw_latency/   banda e latenza su 1 core
#   2_multi_core_bw/            banda su 1 ... tutti i core
#   results_solution/ results_images/   nostri riferimenti (in ogni campagna)
#   my_results/ my_images/      vostre run (in ogni campagna)

# dipendenze del plot (in locale)
pip install numpy matplotlib

# copiare la repo sul nodo (da locale)
scp -r caches-demo <host>:          # <host> = peak-2 | tau-1 | mu-2
ssh <host>

# solo peak-2: GCC 14
module load gcc-14.2.0

# variabili
M=sg2044                            # sg2044 (peak-2) | grace (tau-1) | spr (mu-2)
FLAGS="-march=rv64gcv"              # sg2044; grace, spr: -march=native
H=$(hostname -s)
```

## 1_single_core_bw_latency

```bash
cd ~/caches-demo/1_single_core_bw_latency
mkdir -p bin my_results

gcc -O3 $FLAGS src/stream_mini.c   -o bin/stream_mini   -lm
gcc -O2        src/pointer_chase.c -o bin/pointer_chase -lm

# dimensioni delle cache (da: lscpu | grep -i cache)
printf "L1 64K\nL2 2048K\nL3 65536K\n"  > my_results/${H}_caches.txt   # peak-2
# printf "L1 64K\nL2 1024K\nL3 116736K\n" > my_results/${H}_caches.txt   # tau-1
# printf "L1 48K\nL2 2048K\nL3 <KB>K\n"   > my_results/${H}_caches.txt   # mu-2: L3 da lscpu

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
bin/stream_omp -tune=$M -list                  # livelli della macchina

# curve: pinning (close = compact, spread = distributed) x livello x kernel
# L3fit solo su peak-2 e tau-1; mu-2: L1 L2 L3 DRAM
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

## In locale

```bash
cd caches-demo
scp -r '<host>:caches-demo/1_single_core_bw_latency/my_results' 1_single_core_bw_latency/
scp -r '<host>:caches-demo/2_multi_core_bw/my_results'          2_multi_core_bw/

cd 1_single_core_bw_latency
python3 plot/plot.py my_results     # -> my_images/

cd ../2_multi_core_bw
python3 plot/plot.py my_results     # -> my_images/

# grafici di confronto dei nostri riferimenti
#   1_single_core_bw_latency/compare.md
#   2_multi_core_bw/compare.md
```

## Con gli script

```bash
cd ~/caches-demo/1_single_core_bw_latency && bash run/run.sh $M        # -> my_results/
cd ~/caches-demo/2_multi_core_bw          && bash run/run.sh $M 8      # step 8
```
