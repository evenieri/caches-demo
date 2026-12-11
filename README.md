# caches-demo

Commands of Lab 1 (Computer Architectures M), as in the slides.

## Access to Monte Cimone

```bash
# on your computer: copy the repo to your home (shared by login and nodes)
cd && git clone https://github.com/evenieri/caches-demo
python3 -m venv ~/.venv-caches-demo          # python environment for the plots (outside the repo)
source ~/.venv-caches-demo/bin/activate      # again in every new terminal
pip install numpy matplotlib
scp -P 2223 -r caches-demo <user>@beta.dei.unibo.it:
ssh -p 2223 <user>@beta.dei.unibo.it # ssh into login node

salloc -p peak -N1 --exclusive --time=02:00:00 # request a node of Sophgo SG2044
srun --pty bash -l

# on the node (keep this shell for all the exercises)
module load gcc-14.2.0 # load gcc compiler
H=$(hostname -s) # mc-peak-1 | mc-peak-2
echo $H
```

## Exercise 0: compile and run STREAM and pointer chase on Sophgo SG2044

```bash
cd ~/caches-demo/1_single_core_bw_latency
mkdir -p bin my_results

# compilation of STREAM and pointer chase
gcc -O3 -march=rv64gcv src/stream_mini.c   -o bin/stream_mini   -lm   # -O3 + rv64gcv: vectorized (RVV) kernels
gcc -O2                src/pointer_chase.c -o bin/pointer_chase -lm   # -O2: plain scalar code, a chain of dependent loads

# benchmark, pinned on core 63 (-c 63), 2 working sets per size doubling (-steps=2)
taskset -c 63 bin/stream_mini   -tune=sg2044 -steps=2 -kernel=read | tee my_results/${H}_bandwidth_read.txt   # ~50 s
taskset -c 63 bin/pointer_chase -tune=sg2044 -steps=2              | tee my_results/${H}_latency.txt          # ~1.5 min

# or the same as one job (instead of salloc and the commands above), from the login node:
cd ~/caches-demo/1_single_core_bw_latency && sbatch run.sh        # log in slurm-<jobid>.out, wait with squeue -u $USER
tail -f slurm-<jobid>.out                                         # while it runs: output and errors (gcc, run), Ctrl-C to stop
cat slurm-<jobid>.out                                             # when it is done

# on your computer
cd caches-demo/1_single_core_bw_latency
scp -P 2223 -r '<user>@beta.dei.unibo.it:caches-demo/1_single_core_bw_latency/my_results' .
python3 plot/plot.py my_results            # -> my_images/
```

## Exercise 1: compile and run multicore STREAM on Sophgo SG2044

```bash
cd ~/caches-demo/2_multi_core_bw
mkdir -p bin my_results

# compilation with OpenMP
gcc -O3 -march=rv64gcv -fopenmp src/stream_omp.c -o bin/stream_omp -lm
export OMP_PLACES=cores                     # 1 thread per core
export OMP_PROC_BIND=spread                 # distributed: threads spread over the chip

# read kernel, working set PER CORE: L1 32 KB, L2 256 KB, L3 4 MB (then DRAM), DRAM 1 GB
# cores 1, 2, 4, 6, ... 64 (-step=2); DRAM: 1, 8, 16, ... 64 (-step=8, the slowest curve)
bin/stream_omp -kernel=read -step=2 -ws=32      | tee my_results/${H}_multicore_distributed_L1_read.txt    # ~10 s
bin/stream_omp -kernel=read -step=2 -ws=256     | tee my_results/${H}_multicore_distributed_L2_read.txt    # ~15 s
bin/stream_omp -kernel=read -step=2 -ws=4096    | tee my_results/${H}_multicore_distributed_L3_read.txt    # ~1 min
bin/stream_omp -kernel=read -step=8 -ws=1048576 | tee my_results/${H}_multicore_distributed_DRAM_read.txt  # ~2 min

# or the same as one job (instead of salloc and the commands above), from the login node:
cd ~/caches-demo/2_multi_core_bw && sbatch run.sh                 # log in slurm-<jobid>.out, wait with squeue -u $USER
tail -f slurm-<jobid>.out                                         # while it runs: output and errors (gcc, run), Ctrl-C to stop
cat slurm-<jobid>.out                                             # when it is done

# on your computer
cd caches-demo/2_multi_core_bw
scp -P 2223 -r '<user>@beta.dei.unibo.it:caches-demo/2_multi_core_bw/my_results' .
python3 plot/plot.py my_results             # -> my_images/
```

## Exercise 2: restructure the loops for better cache locality on B

```bash
cd ~/caches-demo/3_matmul_blocking
mkdir -p bin my_results

# baseline: matmul_naive for n = 256, 512, 1024, pinned on core 63   (~1-2 min)
gcc -O3 -march=rv64gcv src/harness.c src/matmul.c -lm -o bin/matmul
for n in 256 512 1024; do
    taskset -c 63 bin/matmul -tune=sg2044 -kernel=naive -n=$n
done | tee my_results/${H}_size_naive.txt

# edit matmul_opt_loop_interchange in src/matmul.c, recompile and run (last column: OK)   (~2 s)
gcc -O3 -march=rv64gcv src/harness.c src/matmul.c -lm -o bin/matmul
for n in 256 512 1024; do
    taskset -c 63 bin/matmul -tune=sg2044 -kernel=loop_interchange -n=$n
done | tee my_results/${H}_size_interchange.txt

# or the same as one job (instead of salloc and the commands above), from the login node:
cd ~/caches-demo/3_matmul_blocking && sbatch run.sh naive         # baseline, once; log in slurm-<jobid>.out
cd ~/caches-demo/3_matmul_blocking && sbatch run.sh interchange   # after editing matmul_opt_loop_interchange
tail -f slurm-<jobid>.out                                         # while it runs: output and errors (gcc, run), Ctrl-C to stop
cat slurm-<jobid>.out                                             # when it is done

# on your computer
cd caches-demo/3_matmul_blocking
scp -P 2223 -r '<user>@beta.dei.unibo.it:caches-demo/3_matmul_blocking/my_results' .
python3 plot/plot_speedup.py my_results    # -> my_images/<host>/: naive vs interchange
```

## Exercise 3: blocked matmul

```bash
# edit matmul_opt_blocked in src/matmul.c: 3 blocks of bs x bs doubles must fit in the cache
# (3 * bs * bs * 8 bytes), recompile and run with bs = 256 (last column: OK)   (~2 s)
gcc -O3 -march=rv64gcv src/harness.c src/matmul.c -lm -o bin/matmul
for n in 256 512 1024; do
    taskset -c 63 bin/matmul -tune=sg2044 -kernel=blocked -n=$n
done | tee my_results/${H}_size_blocked.txt

# block size sweep at n = 1024 (n multiple of bs): compare the GFLOP/s column   (~10 s)
for b in 16 32 64 128 256; do
    taskset -c 63 bin/matmul -tune=sg2044 -kernel=blocked -block=$b
done | tee my_results/${H}_block_sweep.txt

# or the same as one job (instead of salloc and the commands above), from the login node:
cd ~/caches-demo/3_matmul_blocking && sbatch run.sh blocked       # after editing matmul_opt_blocked (with the block size sweep)
tail -f slurm-<jobid>.out                                         # while it runs: output and errors (gcc, run), Ctrl-C to stop
cat slurm-<jobid>.out                                             # when it is done

# on your computer
cd caches-demo/3_matmul_blocking
scp -P 2223 -r '<user>@beta.dei.unibo.it:caches-demo/3_matmul_blocking/my_results' .
python3 plot/plot_speedup.py my_results    # -> my_images/<host>/: naive, interchange, blocked
```
