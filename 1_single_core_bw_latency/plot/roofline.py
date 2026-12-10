# Run locally, from the 1_single_core_bw_latency folder:
#     python3 plot/roofline.py               our results: results_solution/ -> images_solution/
#     python3 plot/roofline.py my_results    your results:       my_results/ -> my_images/
#
# Reads   <results>/<host>_caches.txt (else results_solution/), <host>_bandwidth.txt, <host>_bandwidth_read.txt
# Writes  <images>/roofline/<host>/roofline_<host>.png (triad), roofline_read_<host>.png
#         <images>/roofline/crossarch/roofline_compare.png, ...   (the 3 machines side by side)
#
# Cache-aware roofline of ONE core: attainable GFLOP/s = min(compute peak, B_level x AI)
# for every level of the memory hierarchy.
#
# Memory roofs (one per level), from the bandwidth curve of this campaign:
#   cache level   best mean bandwidth with the working set inside that level:
#                 previous cache < size <= half of this cache (away from the edge)
#   memory        bandwidth of the largest working set (well past the last cache)
# The triad counts 24 bytes per element (2 reads + 1 write, no write-allocate).
#
# Compute roofs: FP64 FMA peak of one core measured with CARM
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

# title of each panel: core name (system name)
MACHINE = {"tau-1": "Arm Neoverse V2 (NVIDIA Grace Superchip)",
           "a64fx": "Fujitsu A64FX (Deucalion)",
           "peak-2": "XuanTie C920 (Sophgo SG2044)",
           "mc-peak-1": "XuanTie C920 (Sophgo SG2044)",
           "mc-peak-2": "XuanTie C920 (Sophgo SG2044)",
           "mu-2": "Golden Cove (Intel Sapphire Rapids)"}
MEMORY = {"a64fx": "HBM"}                          # main memory, if not DRAM

# FP64 FMA peak of ONE core (GFLOP/s), CARM median:
#   (vector ISA, vector peak, scalar peak)
#   tau-1   grace/roofline_rep_20260928_merged      arm_sve / arm,  1 thread
#   a64fx   deucalion/results_rep_1956607           arm_sve / arm,  1 thread
#   peak-2  peak-2/roofline_rep_20260927_151716     riscv_rvv / riscv, 1 thread
#   mu-2    mu-2/roofline_rep_20260928_merged       x86_avx512 / x86, 1 thread
COMPUTE = {"tau-1":     ("SVE",     49.96,  24.98),
           "a64fx":     ("SVE",     63.73,   7.97),
           "peak-2":    ("RVV",     20.72,  10.38),
           "mc-peak-1": ("RVV",     20.72,  10.38),   # same SG2044 as mc-peak-2
           "mc-peak-2": ("RVV",     20.72,  10.38),
           "mu-2":      ("AVX-512", 118.12, 15.17)}

# kernel: (file suffix, label, flop per element, bytes per element)
KERNELS = [("bandwidth", "triad", 2, 24),          # a[i] = b[i] + s * c[i]
           ("bandwidth_read", "read", 3, 24)]      # sum += a[i] + b[i] + c[i]

# same colors as the multi-core images: L1 green, L2 gold, L3 red, memory black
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


def to_bytes(s):
    """'64K' -> 65536, '2048K' -> 2097152, '64M' -> 67108864"""
    units = {"K": 2**10, "M": 2**20, "G": 2**30}
    return int(s[:-1]) * units[s[-1]] if s[-1] in units else int(s)


def read_caches(host):
    """{'L1': bytes, 'L2': bytes, 'L3': bytes}, from <results>/<host>_caches.txt
    or, if missing, from the ready-made results_solution/<host>_caches.txt"""
    caches = {}
    path = f"{RESULTS}/{host}_caches.txt"
    if not os.path.exists(path):
        path = f"results_solution/{host}_caches.txt"
    for line in open(path):
        level, size = line.split()
        caches[level] = to_bytes(size)
    return caches


def roofs(host, kind):
    """[(name, GB/s)], one per level of the hierarchy, from the bandwidth curve."""
    caches = read_caches(host)
    size_kb, mean, std = np.loadtxt(f"{RESULTS}/{host}_{kind}.txt", unpack=True)
    size = size_kb * 1024
    out, prev = [], 0
    for level in sorted(caches):
        inside = (size > prev) & (size <= caches[level] / 2)
        if inside.any():
            out.append((level, mean[inside].max()))
        prev = caches[level]
    out.append((MEMORY.get(host, "DRAM"), mean[-1]))
    return out


def panel(ax, host, kind, kernel, flop, nbytes):
    """One panel: the roofline of one core of one host."""
    isa, vector, scalar = COMPUTE[host]
    levels = roofs(host, kind)

    # memory roofs: B x AI, up to the vector peak
    for name, bw in levels:
        color = COLORS.get(name, COLORS["memory"])
        ax.plot(AI, np.minimum(vector, bw * AI), color=color, linewidth=2,
                label=f"{name}: {bw:.1f} GB/s")

    # compute roofs: vector (solid) and scalar (dashed)
    ax.axhline(vector, color="dimgray", linewidth=1, zorder=1)
    ax.text(0.02, vector * 1.12, f"FP64 FMA {isa}: {vector:.1f} GFLOP/s",
            ha="left", fontsize=8, color="dimgray", transform=ax.get_yaxis_transform(), bbox=WHITE)
    ax.axhline(scalar, color="dimgray", linestyle="--", linewidth=1, zorder=1)
    ax.text(0.02, scalar * 1.12, f"FP64 FMA scalar: {scalar:.1f} GFLOP/s",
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
    ax.set_title(f"{MACHINE.get(host, host)} - 1 core - {kernel}")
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


# machines: every <host> with at least one result file (triad, read or latency)
SUFFIXES = ("_bandwidth.txt", "_bandwidth_read.txt", "_latency.txt")
hosts = sorted({os.path.basename(p)[:-len(s)]
                for s in SUFFIXES for p in glob.glob(f"{RESULTS}/*{s}")}, key=by_order)
hosts = [h for h in hosts if h in COMPUTE]         # no compute peak: no roofline

for kind, kernel, flop, nbytes in KERNELS:
    tag = "" if kernel == "triad" else f"_{kernel}"
    with_data = [h for h in hosts if os.path.exists(f"{RESULTS}/{h}_{kind}.txt")]
    for host in with_data:
        plot([host], kind, kernel, flop, nbytes, f"{host}/roofline{tag}_{host}.png")
    # comparison only when ALL the machines of COMPARE have data
    if all(h in with_data for h in COMPARE):
        plot(COMPARE, kind, kernel, flop, nbytes, f"crossarch/roofline{tag}_compare.png")
    else:
        print(f"skip compare image ({kernel}): missing", [h for h in COMPARE if h not in with_data])
