# Run locally, from the 1_single_core_bw_latency folder:
#     python3 plot/plot.py               our results: results_solution/ -> images_solution/
#     python3 plot/plot.py my_results    your results:       my_results/ -> my_images/
#
# Reads   <results>/<host>_caches.txt (else results_solution/), <host>_bandwidth.txt, <host>_latency.txt
# Writes  <images>/bandwidth/<host>/bandwidth_<host>.png (triad), bandwidth_read_<host>.png
#         <images>/latency/<host>/latency_<host>.png
#         <images>/bandwidth/crossarch/bandwidth_compare.png, ...   (the 3 machines side by side)
#         <images>/bandwidth/crossarch/bandwidth_compare_sg2044_grace.png, ...   (SG2044 and Grace)
#
# One panel per machine. Each point is the median of the trials,
# the error bar is the median absolute deviation (MAD).
# Background: green = fits in L1, yellow = L2, red = L3, white = DRAM.
import glob
import os
import sys
import numpy as np
import matplotlib.pyplot as plt

# title of each panel: core name (system name)
MACHINE = {"tau-1": "Arm Neoverse V2 (NVIDIA Grace Superchip)",
           "a64fx": "Fujitsu A64FX (Deucalion)",
           "peak-2": "XuanTie C920 (Sophgo SG2044)",
           "mc-peak-1": "XuanTie C920 (Sophgo SG2044)",
           "mc-peak-2": "XuanTie C920 (Sophgo SG2044)",
           "mu-2": "Golden Cove (Intel Sapphire Rapids)"}
MEMORY = {"a64fx": "HBM"}                          # main memory, if not DRAM

RESULTS = sys.argv[1] if len(sys.argv) > 1 else "results_solution"
# results_solution -> images_solution, my_results -> my_images
IMAGES = RESULTS.rstrip("/").replace("results", "images")
DPI = int(os.environ.get("DPI", 600))              # image resolution, same in every script (DPI=... to change it)
REGION_COLORS = ["tab:green", "gold", "tab:red"]   # L1, L2, L3


def to_bytes(s):
    """'64K' -> 65536, '2048K' -> 2097152, '64M' -> 67108864"""
    units = {"K": 2**10, "M": 2**20, "G": 2**30}
    return int(s[:-1]) * units[s[-1]] if s[-1] in units else int(s)


# order of the machines in the images, from left to right
ORDER = ["mc-peak-1", "mc-peak-2", "peak-2", "a64fx", "tau-1", "mu-2"]


def by_order(host):
    return ORDER.index(host) if host in ORDER else len(ORDER)


def size_text(nbytes):
    """65536 -> '64 KB', 1048576 -> '1 MB'"""
    if nbytes >= 2**20:
        return f"{nbytes / 2**20:g} MB"
    return f"{nbytes / 2**10:g} KB"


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


def plot(kind, what, ylabel, filename, hosts, log_y=False):
    """filename is relative to IMAGES, with its subfolder (bandwidth/, latency/)"""
    """One image, one panel per host in hosts."""
    fig, axes = plt.subplots(1, len(hosts), figsize=(6 * len(hosts), 4.5),
                             sharey=True, squeeze=False)

    for ax, host in zip(axes[0], hosts):
        caches = read_caches(host)
        # one curve per panel (triad and read are never in the same image)
        size_kb, mean, std = np.loadtxt(f"{RESULTS}/{host}_{kind}.txt", unpack=True)
        ax.errorbar(size_kb * 1024, mean, yerr=std, fmt="o-", color="black",
                    markersize=4, capsize=3)

        # colored background: [left edge, L1], [L1, L2], [L2, L3], then DRAM (white)
        xmin, xmax = 2 * 2**10, 2 * 2**30
        levels = sorted(caches)
        edges = [xmin] + [caches[l] for l in levels]
        for left, right, color, name in zip(edges, edges[1:], REGION_COLORS, levels):
            ax.axvspan(left, right, color=color, alpha=0.2, linewidth=0)
            # label of the region: cache name and size (= right edge of the region)
            ax.text(np.sqrt(left * right), 1.01, f"{name}: {size_text(right)}", ha="center",
                    transform=ax.get_xaxis_transform())
        ax.text(np.sqrt(edges[-1] * xmax), 1.01, MEMORY.get(host, "DRAM"), ha="center",
                transform=ax.get_xaxis_transform())

        ticks = [4 * 2**10, 64 * 2**10, 2**20, 16 * 2**20, 256 * 2**20, 2**30]
        ax.set_xscale("log", base=2)
        ax.set_xlim(xmin, xmax)
        ax.set_xticks(ticks, ["4K", "64K", "1M", "16M", "256M", "1G"])
        ax.set_xlabel("working set size (bytes)")
        ax.set_title(f"{MACHINE.get(host, host)} - 1 core - {what}", pad=20)
        ax.grid(True, which="both", alpha=0.3)

    axes[0][0].set_ylabel(ylabel)
    if log_y:
        axes[0][0].set_yscale("log")             # log scale, plain numbers
        axes[0][0].yaxis.set_major_formatter(plt.ScalarFormatter())
    else:
        axes[0][0].set_ylim(bottom=0)            # linear scale from 0

    plt.tight_layout()
    os.makedirs(os.path.dirname(f"{IMAGES}/{filename}"), exist_ok=True)
    plt.savefig(f"{IMAGES}/{filename}", dpi=DPI)
    print("saved", f"{IMAGES}/{filename}")
    plt.close(fig)


# machines: every <host> with at least one result file (triad, read or latency)
SUFFIXES = ("_bandwidth.txt", "_bandwidth_read.txt", "_latency.txt")
hosts = sorted({os.path.basename(p)[:-len(s)]
                for s in SUFFIXES for p in glob.glob(f"{RESULTS}/*{s}")}, key=by_order)

# comparison images: (machines, file tag), all the machines always
COMPARES = [(["mc-peak-2", "a64fx", "tau-1"], "_compare"),           # the three machines
            (["mc-peak-2", "tau-1"], "_compare_sg2044_grace")]       # the two of the slides

# one image per machine (bandwidth_<host>.png, ...), then the comparisons
# (bandwidth_compare.png, ...), only if all of their machines have data
# (never a partial comparison)
groups = [([h], f"_{h}", h) for h in hosts]       # (machines, file tag, subfolder)
for compare, tag in COMPARES:
    if all(h in hosts for h in compare):
        groups.append((compare, tag, "crossarch"))
    else:
        print(f"skip {tag} images: missing", [h for h in compare if h not in hosts])

# kind (file suffix), title, y label, image name, log y
KINDS = [("bandwidth",      "triad",         "triad bandwidth (GB/s)", "bandwidth/{d}/bandwidth{tag}.png",      False),
         ("bandwidth_read", "read",          "read bandwidth (GB/s)",  "bandwidth/{d}/bandwidth_read{tag}.png", False),
         ("latency",        "pointer chase", "access latency (ns)",    "latency/{d}/latency{tag}.png",          True)]

for group, tag, d in groups:
    for kind, what, ylabel, name, log_y in KINDS:
        # only the kinds that every machine of the group has run
        if all(os.path.exists(f"{RESULTS}/{h}_{kind}.txt") for h in group):
            plot(kind, what, ylabel, name.format(d=d, tag=tag), group, log_y=log_y)
