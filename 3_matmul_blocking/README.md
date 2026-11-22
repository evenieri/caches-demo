```bash
# 3_matmul_blocking: C = A * B, n x n, un core
#   src/student.c    l'unico file da modificare (parte dalla versione naive con 3 for)
#   src/harness.c    misura il tempo e verifica il risultato (non si modifica)
#   obiettivo: 1) prima ottimizzazione   2) seconda ottimizzazione
```

## Opzioni

```bash
# bin/matmul [-tune=M] [-n=N] [-block=BS] [-kernel=student|naive] [-reps=R]
#   -tune     grace | sg2044   n e blocco di partenza della macchina (n lo fissiamo noi)
#   -n        dimensione della matrice
#   -block    BS passato a matmul_student
#   -kernel   student: il vostro src/student.c (default)   naive: il riferimento con 3 for
#   -reps     ripetizioni, si tiene il tempo migliore (default 1)
# output: kernel n block secondi GFLOP/s check      (check deve essere OK)
```

## Sul nodo

```bash
# da locale
scp -r caches-demo <host>:          # <host> = peak-2 | tau-1
ssh <host>
cd ~/caches-demo/3_matmul_blocking

# solo peak-2: GCC 14
module load gcc-14.2.0

# variabili
M=sg2044                            # sg2044 (peak-2) | grace (tau-1)
FLAGS="-O3 -march=rv64gcv"          # grace: -O3 -march=native
H=$(hostname -s)
mkdir -p bin my_results
```

## Baseline naive

```bash
gcc $FLAGS src/harness.c src/student.c -lm -o bin/matmul
bin/matmul -tune=$M -kernel=naive > my_results/${H}_naive.txt          # 1-2 minuti
```

## Prima ottimizzazione

```bash
# hint: i loop si possono scambiare; il loop più interno deve scorrere lungo una riga di B e C
# editare src/student.c, poi:
gcc $FLAGS src/harness.c src/student.c -lm -o bin/matmul
bin/matmul -tune=$M -reps=3                                            # check = OK ?
bin/matmul -tune=$M -reps=3 > my_results/${H}_interchange.txt
cp src/student.c src/student_interchange.c                             # copia da tenere
```

## Seconda ottimizzazione

```bash
# hint: tre blocchi bs x bs di double occupano 3 * bs * bs * 8 byte: confrontare con L1 e L2
lscpu | grep -i cache
# hint: provare bs = 16 32 64 128 256 ; n non è sempre multiplo di bs
# editare src/student.c, poi:
gcc $FLAGS src/harness.c src/student.c -lm -o bin/matmul
bin/matmul -tune=$M -block=64                                          # check = OK ?
bin/matmul -tune=$M -block=128
bin/matmul -tune=$M -block=256
```

## Misure per i grafici

```bash
# versione scelta (blocco di -tune, o -block=BS) e sweep sul blocco
bin/matmul -tune=$M -reps=3 > my_results/${H}_blocked.txt
bin/matmul -tune=$M -block=16 > my_results/${H}_block_sweep.txt
bin/matmul -tune=$M -block=32 >> my_results/${H}_block_sweep.txt
bin/matmul -tune=$M -block=64 >> my_results/${H}_block_sweep.txt
bin/matmul -tune=$M -block=128 >> my_results/${H}_block_sweep.txt
bin/matmul -tune=$M -block=256 >> my_results/${H}_block_sweep.txt
```

```bash
# sweep sulla dimensione della matrice, peak-2 (M=sg2044)
gcc $FLAGS src/harness.c src/student_interchange.c -lm -o bin/interchange
gcc $FLAGS src/harness.c src/student.c             -lm -o bin/blocked
bin/blocked -tune=sg2044 -kernel=naive -n=256 > my_results/${H}_size_naive.txt
bin/blocked -tune=sg2044 -kernel=naive -n=512 >> my_results/${H}_size_naive.txt
bin/blocked -tune=sg2044 -kernel=naive -n=1024 >> my_results/${H}_size_naive.txt
bin/interchange -tune=sg2044 -n=256 -reps=3 > my_results/${H}_size_interchange.txt
bin/interchange -tune=sg2044 -n=512 -reps=3 >> my_results/${H}_size_interchange.txt
bin/interchange -tune=sg2044 -n=1024 -reps=3 >> my_results/${H}_size_interchange.txt
bin/interchange -tune=sg2044 -n=1536 -reps=1 >> my_results/${H}_size_interchange.txt
bin/interchange -tune=sg2044 -n=2048 -reps=1 >> my_results/${H}_size_interchange.txt
bin/interchange -tune=sg2044 -n=3072 -reps=1 >> my_results/${H}_size_interchange.txt
bin/blocked -tune=sg2044 -n=256 -reps=3 > my_results/${H}_size_blocked.txt
bin/blocked -tune=sg2044 -n=512 -reps=3 >> my_results/${H}_size_blocked.txt
bin/blocked -tune=sg2044 -n=1024 -reps=3 >> my_results/${H}_size_blocked.txt
bin/blocked -tune=sg2044 -n=1536 -reps=1 >> my_results/${H}_size_blocked.txt
bin/blocked -tune=sg2044 -n=2048 -reps=1 >> my_results/${H}_size_blocked.txt
bin/blocked -tune=sg2044 -n=3072 -reps=1 >> my_results/${H}_size_blocked.txt
```

```bash
# sweep sulla dimensione della matrice, tau-1 (M=grace)
gcc $FLAGS src/harness.c src/student_interchange.c -lm -o bin/interchange
gcc $FLAGS src/harness.c src/student.c             -lm -o bin/blocked
bin/blocked -tune=grace -kernel=naive -n=256 > my_results/${H}_size_naive.txt
bin/blocked -tune=grace -kernel=naive -n=512 >> my_results/${H}_size_naive.txt
bin/blocked -tune=grace -kernel=naive -n=1024 >> my_results/${H}_size_naive.txt
bin/blocked -tune=grace -kernel=naive -n=2048 >> my_results/${H}_size_naive.txt
bin/blocked -tune=grace -kernel=naive -n=3072 >> my_results/${H}_size_naive.txt
bin/interchange -tune=grace -n=256 -reps=3 > my_results/${H}_size_interchange.txt
bin/interchange -tune=grace -n=512 -reps=3 >> my_results/${H}_size_interchange.txt
bin/interchange -tune=grace -n=1024 -reps=3 >> my_results/${H}_size_interchange.txt
bin/interchange -tune=grace -n=1536 -reps=1 >> my_results/${H}_size_interchange.txt
bin/interchange -tune=grace -n=2048 -reps=1 >> my_results/${H}_size_interchange.txt
bin/interchange -tune=grace -n=3072 -reps=1 >> my_results/${H}_size_interchange.txt
bin/interchange -tune=grace -n=4096 -reps=1 >> my_results/${H}_size_interchange.txt
bin/blocked -tune=grace -n=256 -reps=3 > my_results/${H}_size_blocked.txt
bin/blocked -tune=grace -n=512 -reps=3 >> my_results/${H}_size_blocked.txt
bin/blocked -tune=grace -n=1024 -reps=3 >> my_results/${H}_size_blocked.txt
bin/blocked -tune=grace -n=1536 -reps=1 >> my_results/${H}_size_blocked.txt
bin/blocked -tune=grace -n=2048 -reps=1 >> my_results/${H}_size_blocked.txt
bin/blocked -tune=grace -n=3072 -reps=1 >> my_results/${H}_size_blocked.txt
bin/blocked -tune=grace -n=4096 -reps=1 >> my_results/${H}_size_blocked.txt
```

## In locale

```bash
cd caches-demo/3_matmul_blocking
scp -r '<host>:caches-demo/3_matmul_blocking/my_results' .
python3 plot/plot.py my_results     # -> my_images/

```
