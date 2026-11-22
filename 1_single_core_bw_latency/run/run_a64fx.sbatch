#!/bin/bash
# Single core tests on ONE Fujitsu A64FX node (Deucalion, partition normal-arm).
# Reference results (only we run this: students have no access to A64FX).
# From the 1_single_core_bw_latency folder:
#     sbatch -A <account> run/run_a64fx.sbatch
#
# Fujitsu A64FX: 48 cores in 4 CMGs (Core Memory Groups) of 12 cores.
#   L1d 64 KB per core, L2 8 MB shared by the 12 cores of a CMG, no L3,
#   cache line 256 bytes, 32 GB of HBM2.

#SBATCH --job-name=single-a64fx
#SBATCH --partition=normal-arm
#SBATCH --nodes=1
#SBATCH --exclusive
#SBATCH --time=00:15:00
#SBATCH --output=a64fx_%j.log

module load GCC/14.2.0

HOST=a64fx RESULTS=results_solution bash run/run.sh a64fx
