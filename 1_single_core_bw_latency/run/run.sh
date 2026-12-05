#!/bin/bash
# Run on the remote machine, from the 1_single_core_bw_latency folder:
#     bash run/run.sh <machine>          machine = grace | a64fx | sg2044 | spr
# Each step can also be typed by hand, one line at a time.

MACHINE=${1:?usage: bash run/run.sh grace|a64fx|sg2044|spr}
HOST=${HOST:-$(hostname -s)}
# your results go to my_results/ (our reference results are in results/)
RESULTS=${RESULTS:-my_results}
# working sets per doubling of the size (1: 4, 8, 16, ... KB; 4: four times more points)
STEPS=${STEPS:-1}

mkdir -p bin $RESULTS

# 1. Compile.
#    -O3 + vector instructions: otherwise the core, not the cache, is the bottleneck
case $MACHINE in
	grace|spr) FLAGS="-march=native" ;;
	sg2044)    FLAGS="-march=rv64gcv" ;;
	# A64FX: the read kernel needs the vector length (512 bit = 8 doubles)
	# to keep its 32 partial sums in 4 vector registers
	a64fx)     FLAGS="-mcpu=a64fx -msve-vector-bits=512 -DNACC=32" ;;
esac
gcc -O3 $FLAGS src/stream_mini.c   -o bin/stream_mini   -lm
gcc -O2        src/pointer_chase.c -o bin/pointer_chase -lm
echo "compiler: $(gcc --version | head -1)"      # check: the version you expect?

# 2. Save the data cache sizes of core 0 (used by the plot for the colored regions)
#    one line per data cache, e.g. "L2 1024K"
for d in /sys/devices/system/cpu/cpu0/cache/index*; do
	if [ -f $d/type ] && [ "$(cat $d/type)" != "Instruction" ]; then
		echo "L$(cat $d/level) $(cat $d/size)"
	fi
done | tee $RESULTS/${HOST}_caches.txt
# A64FX nodes do not report their caches: use the values of the datasheet
if [ ! -s $RESULTS/${HOST}_caches.txt ] && [ $MACHINE = a64fx ]; then
	printf "L1 64K\nL2 8192K\n" | tee $RESULTS/${HOST}_caches.txt
fi

# 3. Run, pinned to core 0 (the thread never moves to another core and cache)
taskset -c 0 bin/stream_mini   -tune=$MACHINE -steps=$STEPS              | tee $RESULTS/${HOST}_bandwidth.txt
taskset -c 0 bin/stream_mini   -tune=$MACHINE -steps=$STEPS -kernel=read | tee $RESULTS/${HOST}_bandwidth_read.txt
taskset -c 0 bin/pointer_chase -tune=$MACHINE -steps=$STEPS              | tee $RESULTS/${HOST}_latency.txt
