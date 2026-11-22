#!/bin/bash
# Multi core bandwidth on Sophgo SG2044 (peak-2) through Slurm.
# From the 2_multi_core_bw folder:
#     sbatch run/run_sg2044.sbatch                       -> my_results/, step 8
#     STEP=1 sbatch run/run_sg2044.sbatch                -> every core count
#
# The node is shared: Slurm gives it to us alone (--exclusive),
# so nobody disturbs our measurements and we disturb nobody.

#SBATCH --job-name=multi-sg2044
#SBATCH --partition=peak
#SBATCH --nodes=1
#SBATCH --exclusive
#SBATCH --time=01:30:00
#SBATCH --output=sg2044_%j.log

# GCC 14 (newer than the system GCC 12)
# in a batch job the 'module' command may not exist yet: initialize it first
source /etc/profile.d/modules.sh
module load gcc-14.2.0

# working sets per core of Sophgo SG2044: see src/machines.h ("sg2044")
bash run/run.sh sg2044 ${STEP:-8}
