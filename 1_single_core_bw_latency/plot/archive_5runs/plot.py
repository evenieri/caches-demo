# Run locally, after copying the results_<host>.txt files here.
# Usage:  python3 plot.py   ->  bandwidth.png, latency.png, latency_linear.png
#
# One panel per machine. Each point is the mean of the runs,
# the error bar is the standard deviation.
# Background: green = fits in L1, yellow = L2, red = L3, white = DRAM.
import glob
import numpy as np
import matplotlib.pyplot as plt

REGION_COLORS = ["tab:green", "gold", "tab:red"]   # L1, L2, L3


def to_bytes(s):
    """'64K' -> 65536, '2048K' -> 2097152, '64M' -> 67108864"""
    units = {"K": 2**10, "M": 2**20, "G": 2**30}
    return int(s[:-1]) * units[s[-1]] if s[-1] in units else int(s)


def read_results(path):
    """Returns cache sizes {'L1': bytes, ...} and the raw runs as a numpy array."""
    caches, rows = {}, []
    for line in open(path):
        f = line.split()
        if f[0] == "#":
            if f[1].startswith("L"):              # "# L2 1024K"
                caches[f[1]] = to_bytes(f[2])
            continue
        rows.append([float(x) for x in f])        # size_KB, bandwidth, latency
    return caches, np.array(rows)


def plot(column, ylabel, filename, log_y=False):
    paths = sorted(glob.glob("results_*.txt"))
    fig, axes = plt.subplots(1, len(paths), figsize=(6 * len(paths), 4.5),
                             sharey=True, squeeze=False)

    for ax, path in zip(axes[0], paths):
        host = path[len("results_"):-len(".txt")]
        caches, runs = read_results(path)

        # mean and standard deviation over the runs of each size
        sizes = np.unique(runs[:, 0])
        mean = [runs[runs[:, 0] == s, column].mean() for s in sizes]
        std  = [runs[runs[:, 0] == s, column].std()  for s in sizes]
        ax.errorbar(sizes * 1024, mean, yerr=std, fmt="o-", color="black",
                    markersize=4, capsize=3)

        # colored background: [left edge, L1], [L1, L2], [L2, L3], then DRAM (white)
        xmin, xmax = 2 * 2**10, 8 * 2**30
        edges = [xmin] + [caches[l] for l in sorted(caches)]
        for left, right, color, name in zip(edges, edges[1:], REGION_COLORS, sorted(caches)):
            ax.axvspan(left, right, color=color, alpha=0.2, linewidth=0)
            ax.text(np.sqrt(left * right), 1.01, name, ha="center",
                    transform=ax.get_xaxis_transform())
        ax.text(np.sqrt(edges[-1] * xmax), 1.01, "DRAM", ha="center",
                transform=ax.get_xaxis_transform())

        ticks = [4 * 2**10, 64 * 2**10, 2**20, 16 * 2**20, 256 * 2**20, 4 * 2**30]
        ax.set_xscale("log", base=2)
        ax.set_xlim(xmin, xmax)
        ax.set_xticks(ticks, ["4K", "64K", "1M", "16M", "256M", "4G"])
        ax.set_xlabel("working set size (bytes)")
        ax.set_title(host, pad=20)
        ax.grid(True, which="both", alpha=0.3)

    axes[0][0].set_ylabel(ylabel)
    if log_y:
        axes[0][0].set_yscale("log")             # log scale, plain numbers
        axes[0][0].yaxis.set_major_formatter(plt.ScalarFormatter())
    else:
        axes[0][0].set_ylim(bottom=0)            # linear scale from 0

    plt.tight_layout()
    plt.savefig(filename, dpi=150)
    print("saved", filename)


plot(1, "bandwidth (GB/s)",    "bandwidth.png")
plot(2, "access latency (ns)", "latency.png", log_y=True)
plot(2, "access latency (ns)", "latency_linear.png")
