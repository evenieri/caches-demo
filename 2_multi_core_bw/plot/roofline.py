# Run locally, from the 2_multi_core_bw folder:
#     python3 plot/roofline.py               our results: results_solution/ -> images_solution/
#     python3 plot/roofline.py my_results    your results:       my_results/ -> my_images/
#
# Reads   <results>/<host>_multicore_distributed_<level>.txt, ..._<level>_read.txt
# Writes  <images>/roofline/<host>/roofline_multicore_<host>.png (triad), roofline_multicore_read_<host>.png
#         <images>/roofline/crossarch/roofline_multicore_compare.png, ...   (the 3 machines side by side)
#
# Cache-aware roofline of the WHOLE node: attainable GFLOP/s = min(compute peak, B_level x AI)
# for every level of the memory hierarchy.
#
# Memory roofs (one per level): best mean bandwidth over the core counts of the
# distributed curve (spread pinning) of that level. Only the curves that stay
# inside their level at every core count (LEVELS below): not "L3" / "L2full",
# which fill the last level cache and end in memory.
# The triad counts 24 bytes per element (2 reads + 1 write, no write-allocate).
#
# Compute roofs: FP64 FMA peak of all the cores measured with CARM
# (carm benchmark, median of 5-10 runs; see COMPUTE below).
import glob
import os
import sys
import numpy as np
import matplotlib.pyplot as plt

RESULTS = sys.argv[1] if len(sys.argv) > 1 else "results_solution"
# results_solution -> images_solution, my_results -> my_images
IMAGES = RESULTS.rstrip("/").replace("results", "images")
DPI = int(os.environ.get("DPI", 600))              # image resolution, same in every script (DPI=... to change it)

# title of each panel
MACHINE = {"tau-1": "NVIDIA Grace Superchip, 144 cores",
           "a64fx": "Fujitsu A64FX, 48 cores",
           "mc-peak-2": "Sophgo SG2044, 64 cores",
           "mu-2": "Intel Sapphire Rapids, 112 cores"}
MACHINE["mc-peak-1"] = MACHINE["mc-peak-2"]                 # mc-peak-1: same Sophgo SG2044

# curves used as memory roofs: file name level -> legend name
LEVELS = {"tau-1":     {"L1": "L1", "L2": "L2", "L3fit": "L3", "DRAM": "DRAM"},
          "mc-peak-2": {"L1": "L1", "L2": "L2", "L3fit": "L3", "DRAM": "DRAM"},
          "a64fx":     {"L1": "L1", "L2": "L2", "HBM": "HBM"},
          "mu-2":      {"L1": "L1", "L2": "L2", "DRAM": "DRAM"}}  # no L3fit on mu-2

# FP64 FMA peak of ALL the cores (GFLOP/s), CARM median:
#   (vector ISA, vector peak, scalar peak)
#   tau-1   grace/roofline_rep_20260928_merged      arm_sve / arm,       144 threads
#   a64fx   deucalion/results_rep_1956607           arm_sve / arm,        48 threads
#   peak-2  peak-2/roofline_rep_20260928_110619     riscv_rvv / riscv,    64 threads
#   mu-2    mu-2/roofline_rep_20260928_merged       x86_avx512 / x86,    112 threads
COMPUTE = {"tau-1":     ("SVE",     7163.9, 3581.5),
           "a64fx":     ("SVE",     3027.5,  378.6),
           "mc-peak-2": ("RVV",     1321.1,  661.3),
           "mu-2":      ("AVX-512", 8821.7, 1332.7)}
COMPUTE["mc-peak-1"] = COMPUTE["mc-peak-2"]                 # mc-peak-1: same Sophgo SG2044
LEVELS["mc-peak-1"] = LEVELS["mc-peak-2"]                 # mc-peak-1: same Sophgo SG2044

# kernel: (file suffix, label, flop per element, bytes per element)
KERNELS = [("", "triad", 2, 24),                   # a[i] = b[i] + s * c[i]
           ("_read", "read", 3, 24)]               # sum += a[i] + b[i] + c[i]

# same colors as the bandwidth images: L1 green, L2 gold, L3 red, memory black
COLORS = {"L1": "tab:green", "L2": "gold", "L3": "tab:red", "memory": "black"}
WHITE = dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8)
AI = np.logspace(-5, 6, 200, base=2)               # arithmetic intensity (flop/byte)


def ai_text(x, _=None):
    """0.0625 -> '1/16', 4 -> '4'"""
    return f"{x:g}" if x >= 1 else f"1/{1 / x:g}"

# order of the machines in the images, from left to right
ORDER = ["mc-peak-1", "mc-peak-2", "peak-2", "a64fx", "tau-1", "mu-2"]
# machines in the comparison images (all of them, always)
COMPARE = ["mc-peak-2", "a64fx", "tau-1"]


def by_order(host):
    return ORDER.index(host) if host in ORDER else len(ORDER)


def path(host, level, kind):
    return f"{RESULTS}/{host}_multicore_distributed_{level}{kind}.txt"


def roofs(host, kind):
    """[(name, GB/s)], one per level of the hierarchy: best mean over the core counts."""
    out = []
    for level, name in LEVELS[host].items():
        if os.path.exists(path(host, level, kind)):
            threads, mean, std = np.loadtxt(path(host, level, kind), unpack=True)
            out.append((name, mean.max()))
    return out


def panel(ax, host, kind, kernel, flop, nbytes):
    """One panel: the roofline of the whole node of one host."""
    isa, vector, scalar = COMPUTE[host]
    levels = roofs(host, kind)

    # memory roofs: B x AI, up to the vector peak
    for name, bw in levels:
        color = COLORS.get(name, COLORS["memory"])
        ax.plot(AI, np.minimum(vector, bw * AI), color=color, linewidth=2,
                label=f"{name}: {bw:.0f} GB/s")

    # compute roofs: vector (solid) and scalar (dashed)
    ax.axhline(vector, color="dimgray", linewidth=1, zorder=1)
    ax.text(0.02, vector * 1.12, f"FP64 FMA {isa}: {vector:.0f} GFLOP/s",
            ha="left", fontsize=8, color="dimgray", transform=ax.get_yaxis_transform(), bbox=WHITE)
    ax.axhline(scalar, color="dimgray", linestyle="--", linewidth=1, zorder=1)
    ax.text(0.02, scalar * 1.12, f"FP64 FMA scalar: {scalar:.0f} GFLOP/s",
            ha="left", fontsize=8, color="dimgray", transform=ax.get_yaxis_transform(), bbox=WHITE)

    # ridge point of the memory roof: from here on the core is compute bound
    mem_name, mem_bw = levels[-1]
    ridge = vector / mem_bw
    ax.plot(ridge, vector, "o", color="black", markersize=5, zorder=5)
    ax.axvline(ridge, color="black", linestyle=":", linewidth=1)
    ax.annotate(f"ridge {mem_name}: {ridge:.1f} flop/B", (ridge, vector), textcoords="offset points",
                xytext=(4, 5), fontsize=8, bbox=WHITE)

    # arithmetic intensity of the kernel we measured the bandwidth with
    ai = flop / nbytes
    ax.axvline(ai, color="tab:blue", linestyle=":", linewidth=1.5)
    ax.text(ai * 1.1, 0.03, f"{kernel}: {flop} flop / {nbytes} B\n= {ai:.3f} flop/B",
            color="tab:blue", fontsize=8, transform=ax.get_xaxis_transform(), bbox=WHITE)

    ax.set_xscale("log", base=2)
    ax.set_xlim(AI[0], AI[-1])
    ax.set_xticks([2.0**k for k in range(-4, 7, 2)])
    ax.xaxis.set_major_formatter(plt.FuncFormatter(ai_text))
    ax.set_xlabel("arithmetic intensity (flop/byte)")
    ax.set_title(f"{MACHINE.get(host, host)} - {kernel}")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8, loc="lower right", title="memory roofs", title_fontsize=8)


def plot(hosts, kind, kernel, flop, nbytes, filename):
    """One image, one panel per host in hosts."""
    fig, axes = plt.subplots(1, len(hosts), figsize=(6 * len(hosts), 4.5),
                             sharey=True, squeeze=False)
    for ax, host in zip(axes[0], hosts):
        panel(ax, host, kind, kernel, flop, nbytes)
    axes[0][0].set_ylabel("attainable performance (GFLOP/s)")
    axes[0][0].set_yscale("log")
    axes[0][0].yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:g}"))
    top = max(COMPUTE[h][1] for h in hosts)
    bottom = min(COMPUTE[h][2] for h in hosts)
    axes[0][0].set_ylim(bottom / 2**6, top * 3)

    plt.tight_layout()
    os.makedirs(os.path.dirname(f"{IMAGES}/roofline/{filename}"), exist_ok=True)
    plt.savefig(f"{IMAGES}/roofline/{filename}", dpi=DPI)
    print("saved", f"{IMAGES}/roofline/{filename}")
    plt.close(fig)


hosts = sorted({os.path.basename(p).split("_multicore_")[0]
                for p in glob.glob(f"{RESULTS}/*_multicore_*.txt")}, key=by_order)
hosts = [h for h in hosts if h in COMPUTE]         # no compute peak: no roofline

for kind, kernel, flop, nbytes in KERNELS:
    with_data = [h for h in hosts if roofs(h, kind)]
    for host in with_data:
        plot([host], kind, kernel, flop, nbytes, f"{host}/roofline_multicore{kind}_{host}.png")
    # comparison only when ALL the machines of COMPARE have data
    if all(h in with_data for h in COMPARE):
        plot(COMPARE, kind, kernel, flop, nbytes, f"crossarch/roofline_multicore{kind}_compare.png")
    else:
        print(f"skip compare image ({kernel}): missing", [h for h in COMPARE if h not in with_data])
