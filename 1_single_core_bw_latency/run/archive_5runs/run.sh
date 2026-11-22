#!/bin/bash
# Run on the remote machine (peak-2, tau-1, mu-2).
# Measures bandwidth (stream_mini) and latency (pointer_chase)
# for working sets from 4 KB to 4 GB (doubling each time), 5 runs each.

RUNS=5

# -O3 + vector instructions: otherwise the core, not the cache, is the bottleneck
case $(uname -m) in
	riscv64) ARCH="-march=rv64gcv" ;;   # peak-2 (SG2044)
	*)       ARCH="-march=native"  ;;   # tau-1 (Grace), mu-2 (Intel)
esac

gcc -O3 $ARCH stream_mini.c   -o stream_mini
gcc -O2       pointer_chase.c -o pointer_chase

OUT=results_$(hostname -s).txt

# Save the data cache sizes of core 0 (used by plot.py for the colored regions)
> $OUT
for d in /sys/devices/system/cpu/cpu0/cache/index*; do
	if [ "$(cat $d/type)" != "Instruction" ]; then
		echo "# L$(cat $d/level) $(cat $d/size)" | tee -a $OUT
	fi
done
echo "# size_KB bandwidth_GBs latency_ns   (one line per run)" | tee -a $OUT

for ((kb = 4; kb <= 4194304; kb *= 2)); do    # 4 KB ... 4 GB
	for ((run = 1; run <= RUNS; run++)); do
		# pin to core 0, so the thread never moves to another core (and cache)
		bw=$(taskset -c 0 ./stream_mini $kb    | cut -d' ' -f2)
		lat=$(taskset -c 0 ./pointer_chase $kb | cut -d' ' -f2)
		echo "$kb $bw $lat" | tee -a $OUT
	done
done
