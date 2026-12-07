```bash
# 3_matmul_blocking: C = A * B, n x n, one core, on peak-2
#   src/student.c    the only file to edit (matmul_naive stays as it is; the two
#                    matmul_opt_* functions both start as the naive 3-loop version)
#   src/harness.c    measures time and checks the result (do not edit)
#   goal: 1) first optimization   2) second optimization
```

## Opzioni

```bash
# bin/matmul [-tune=M] [-n=N] [-block=BS] [-kernel=K] [-reps=R]
#   -tune     sg2044   n and starting block of the machine (n is fixed by us)
#   -n        matrix size
#   -block    BS passed to matmul_opt_blocked
#   -kernel   blocked (default) | loop_interchange: your functions in src/student.c
#             naive: matmul_naive, the 3-loop reference
#   -reps     repetitions, best time is kept (default 1)
# output: kernel n block seconds GFLOP/s check      (check must be OK)
```

## Sul nodo

All the runs are done on peak-2, inside a `salloc` allocation.

```bash
# from local
scp -r caches-demo peak-2:
ssh peak-2

# on the login node: ask for one core, then work in the shell that opens
salloc -N1 -n1 -c1
module load gcc-14.2.0              # GCC 14

cd ~/caches-demo/3_matmul_blocking

# variables
M=sg2044
FLAGS="-O3 -march=rv64gcv"
H=mc-peak-2                         # the name plot.py looks for in my_results/
mkdir -p bin my_results
```

## Baseline naive

```bash
gcc $FLAGS src/harness.c src/student.c -lm -o bin/matmul
bin/matmul -tune=$M -kernel=naive > my_results/${H}_naive.txt          # 1-2 minutes
```

## Prima ottimizzazione

```bash
# hint: the loops can be swapped; the innermost loop must run along a row of B and C
# edit matmul_opt_loop_interchange in src/student.c, then:
gcc $FLAGS src/harness.c src/student.c -lm -o bin/matmul
bin/matmul -tune=$M -kernel=loop_interchange -reps=3                   # check = OK ?
bin/matmul -tune=$M -kernel=loop_interchange -reps=3 > my_results/${H}_interchange.txt
```

## Seconda ottimizzazione

```bash
# hint: three bs x bs blocks of doubles take 3 * bs * bs * 8 bytes: compare with L1 and L2
lscpu | grep -i cache
# hint: try bs = 16 32 64 128 256 ; n is not always a multiple of bs
# edit matmul_opt_blocked in src/student.c, then:
gcc $FLAGS src/harness.c src/student.c -lm -o bin/matmul
bin/matmul -tune=$M -kernel=blocked -block=64                          # check = OK ?
bin/matmul -tune=$M -kernel=blocked -block=128
bin/matmul -tune=$M -kernel=blocked -block=256
```

## Misure per i grafici

```bash
# chosen version (block from -tune, or -block=BS) and block sweep
bin/matmul -tune=$M -kernel=blocked -reps=3 > my_results/${H}_blocked.txt
for b in 16 32 64 128 256; do bin/matmul -tune=$M -kernel=blocked -block=$b; done | tee my_results/${H}_block_sweep.txt
```

```bash
# matrix size sweep
bin/matmul -tune=$M -kernel=naive -n=256 > my_results/${H}_size_naive.txt
bin/matmul -tune=$M -kernel=naive -n=512 >> my_results/${H}_size_naive.txt
bin/matmul -tune=$M -kernel=naive -n=1024 >> my_results/${H}_size_naive.txt
bin/matmul -tune=$M -kernel=loop_interchange -n=256 -reps=3 > my_results/${H}_size_interchange.txt
bin/matmul -tune=$M -kernel=loop_interchange -n=512 -reps=3 >> my_results/${H}_size_interchange.txt
bin/matmul -tune=$M -kernel=loop_interchange -n=1024 -reps=3 >> my_results/${H}_size_interchange.txt
bin/matmul -tune=$M -kernel=loop_interchange -n=1536 -reps=1 >> my_results/${H}_size_interchange.txt
bin/matmul -tune=$M -kernel=loop_interchange -n=2048 -reps=1 >> my_results/${H}_size_interchange.txt
bin/matmul -tune=$M -kernel=loop_interchange -n=3072 -reps=1 >> my_results/${H}_size_interchange.txt
bin/matmul -tune=$M -kernel=blocked -n=256 -reps=3 > my_results/${H}_size_blocked.txt
bin/matmul -tune=$M -kernel=blocked -n=512 -reps=3 >> my_results/${H}_size_blocked.txt
bin/matmul -tune=$M -kernel=blocked -n=1024 -reps=3 >> my_results/${H}_size_blocked.txt
bin/matmul -tune=$M -kernel=blocked -n=1536 -reps=1 >> my_results/${H}_size_blocked.txt
bin/matmul -tune=$M -kernel=blocked -n=2048 -reps=1 >> my_results/${H}_size_blocked.txt
bin/matmul -tune=$M -kernel=blocked -n=3072 -reps=1 >> my_results/${H}_size_blocked.txt

exit                                # release the allocation
```

## In locale

```bash
cd caches-demo/3_matmul_blocking
scp -r 'peak-2:caches-demo/3_matmul_blocking/my_results' .
python3 plot/plot.py my_results     # -> my_images/
# my_images/mc-peak-2/matmul_levels_mc-peak-2.png: GFLOP/s and speedup of naive, loop interchange, blocked
# my_images/mc-peak-2/matmul_block_mc-peak-2.png:  GFLOP/s against the block size
# my_images/mc-peak-2/matmul_size_mc-peak-2.png:   GFLOP/s against the matrix size
```
