#!/bin/bash
# Single core tests on Sophgo SG2044 (peak-2) through Slurm.
# From the 1_single_core_bw_latency folder:
#     sbatch run/run_sg2044.sbatch                       -> my_results/
#
# The node is shared: Slurm gives it to us alone (--exclusive),
# so nobody disturbs our measurements and we disturb nobody.

#SBATCH --job-name=single-sg2044
#SBATCH --partition=peak
#SBATCH --nodes=1
#SBATCH --exclusive
#SBATCH --time=00:15:00
#SBATCH --output=sg2044_%j.log

# GCC 14 (newer than the system GCC 12)
# in a batch job the 'module' command may not exist yet: initialize it first
source /etc/profile.d/modules.sh
module load gcc-14.2.0

bash run/run.sh sg2044
