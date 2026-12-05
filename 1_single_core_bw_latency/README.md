```bash
# stream_mini   [-tune=M] [-kernel=K] [-min=KB] [-max=KB]
# pointer_chase [-tune=M] [-line=B]   [-min=KB] [-max=KB]
#   -tune     grace | sg2044 | spr    (parametri in src/machines.h)
#   -kernel   copy | scale | add | triad | read   (default: triad)
#   -line     linea di cache in byte (default: 64)
#   -min/-max working set iniziale/finale in KB (default: 4 .. 1048576)
#   -steps    working set per ogni raddoppio della dimensione (default: 1)
#   le opzioni esplicite vincono su -tune
# output: size_KB mediana MAD   (su 10 trial; GB/s, ns per pointer_chase)
```

## Esempi

```bash
gcc -O3 -march=native src/stream_mini.c   -o bin/stream_mini   -lm
gcc -O2               src/pointer_chase.c -o bin/pointer_chase -lm

taskset -c 0 bin/stream_mini -tune=grace                       # triad
taskset -c 0 bin/stream_mini -tune=grace -kernel=read          # solo letture
taskset -c 0 bin/stream_mini -kernel=copy -min=32 -max=1024    # un tratto dello sweep
taskset -c 0 bin/pointer_chase -tune=grace
taskset -c 0 bin/pointer_chase -line=128 -min=1024 -max=1024   # un solo punto
```

## Comandi dei nostri `results_solution/`

```bash
# NVIDIA Grace Superchip
mkdir -p bin results_solution
gcc -O3 -march=native src/stream_mini.c   -o bin/stream_mini   -lm
gcc -O2 src/pointer_chase.c -o bin/pointer_chase -lm

printf "L1 64K\nL2 1024K\nL3 116736K\n" > results_solution/tau-1_caches.txt
taskset -c 0 bin/stream_mini   -min=4 -max=1048576 -steps=8              > results_solution/tau-1_bandwidth.txt
taskset -c 0 bin/stream_mini   -min=4 -max=1048576 -steps=8 -kernel=read > results_solution/tau-1_bandwidth_read.txt
taskset -c 0 bin/pointer_chase -line=64 -min=4 -max=1048576 -steps=8  > results_solution/tau-1_latency.txt
```

```bash
# Sophgo SG2044 (module load gcc-14.2.0)
mkdir -p bin results_solution
gcc -O3 -march=rv64gcv src/stream_mini.c   -o bin/stream_mini   -lm
gcc -O2 src/pointer_chase.c -o bin/pointer_chase -lm

printf "L1 64K\nL2 2048K\nL3 65536K\n" > results_solution/mc-peak-2_caches.txt
taskset -c 0 bin/stream_mini   -min=4 -max=1048576              > results_solution/mc-peak-2_bandwidth.txt
taskset -c 0 bin/stream_mini   -min=4 -max=1048576 -kernel=read > results_solution/mc-peak-2_bandwidth_read.txt
taskset -c 0 bin/pointer_chase -line=64 -min=4 -max=1048576  > results_solution/mc-peak-2_latency.txt
```

```bash
# in locale: legge results_solution/
python3 plot/plot.py        # -> results_images/
```
