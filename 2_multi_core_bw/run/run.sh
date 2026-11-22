#!/bin/bash
# Run on the remote machine, from the 2_multi_core_bw folder:
#     bash run/run.sh <machine> [step]   machine = grace | a64fx | sg2044 | spr
# step = distance between two core counts (default 1: every core count).
# The working set per core of each curve is in src/machines.h.

MACHINE=${1:?usage: bash run/run.sh grace|a64fx|sg2044|spr [step]}
STEP=${2:-1}
HOST=${HOST:-$(hostname -s)}
# your results go to my_results/ (our reference results are in results/)
RESULTS=${RESULTS:-my_results}
mkdir -p bin $RESULTS

# 1. Compile (-fopenmp enables the "#pragma omp" lines)
case $MACHINE in
	grace|spr) FLAGS="-march=native" ;;
	sg2044)    FLAGS="-march=rv64gcv" ;;
	# A64FX: the read kernel needs the vector length (512 bit = 8 doubles)
	# to keep its 32 partial sums in 4 vector registers
	a64fx)     FLAGS="-mcpu=a64fx -msve-vector-bits=512 -DNACC=32" ;;
esac
gcc -O3 $FLAGS -fopenmp src/stream_omp.c -o bin/stream_omp -lm
echo "compiler: $(gcc --version | head -1)"      # check: the version you expect?

# 2. Run: one thread per core
#    compact     (close):  threads fill the cores in order 0, 1, 2, ...
#    distributed (spread): threads spread evenly over all the cores
#    kernel triad -> <host>_multicore_<policy>_<level>.txt
#    kernel read  -> <host>_multicore_<policy>_<level>_read.txt
export OMP_PLACES=cores
for kernel in triad read; do
	suffix=""; [ $kernel = read ] && suffix="_read"
	for policy in compact:close distributed:spread; do
		for level in $(bin/stream_omp -tune=$MACHINE -list); do
			OUT=$RESULTS/${HOST}_multicore_${policy%%:*}_${level}${suffix}.txt
			echo "== $OUT"
			OMP_PROC_BIND=${policy##*:} bin/stream_omp -tune=$MACHINE -level=$level \
				-step=$STEP -kernel=$kernel > $OUT
		done
	done
done
