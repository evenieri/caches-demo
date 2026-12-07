# Run locally, from the 3_matmul_blocking folder:
#     python3 plot/plot.py               our reference results: results_solution/ -> results_images/
#     python3 plot/plot.py my_results    your results:          my_results/       -> my_images/
#
# Reads   <results>/<host>_naive.txt, <host>_interchange.txt, <host>_blocked.txt, <host>_block_sweep.txt
#         (lines of ./matmul:  kernel n block seconds GFLOP/s check)
# Reads   <results>/<host>_size_naive.txt, <host>_size_interchange.txt, <host>_size_blocked.txt
# Writes  <images>/<host>/matmul_levels_<host>.png naive, loop interchange, blocked: GFLOP/s and speedup
#         <images>/<host>/matmul_block_<host>.png   GFLOP/s against the block size
#         <images>/<host>/matmul_size_<host>.png    GFLOP/s against the matrix size n
#         <images>/crossarch/matmul_*_compare.png the machines side by side
import os
import sys
import numpy as np
import matplotlib.pyplot as plt

RESULTS = sys.argv[1] if len(sys.argv) > 1 else "results_solution"
# results_solution -> results_images, my_results -> my_images
IMAGES = "results_images" if RESULTS == "results_solution" else RESULTS.replace("results", "images")
DPI = 300

# title of each panel: core (system); L1 and L2 sizes in bytes (L2 as seen by one core)
CONFIG = {
    "mc-peak-2": dict(title="XuanTie C920 (Sophgo SG2044)",             l1=64 * 1024, l2=2 * 2**20),
    "tau-1":     dict(title="Arm Neoverse V2 (NVIDIA Grace Superchip)", l1=64 * 1024, l2=1 * 2**20),
    "mu-2":      dict(title="Golden Cove (Intel Sapphire Rapids)",      l1=48 * 1024, l2=2 * 2**20),
}
COMPARE = ["mc-peak-2", "tau-1"]                    # the comparison images always have all of them
LEVELS = [("naive", "naive (i, j, k)", "tab:gray"),
          ("interchange", "loop interchange (i, k, j)", "tab:orange"),
          ("blocked", "blocked", "tab:blue")]


def read_line(host, name):
    """(n, seconds, GFLOP/s) of a one-line results file, or None."""
    path = f"{RESULTS}/{host}_{name}.txt"
    if not os.path.exists(path):
        return None
    f = open(path).read().split()
    return int(f[1]), float(f[3]), float(f[4])


def read_sweep(host):
    """(block sizes, GFLOP/s) of the block sweep, or None."""
    path = f"{RESULTS}/{host}_block_sweep.txt"
    if not os.path.exists(path):
        return None
    rows = [l.split() for l in open(path) if l.strip()]
    return np.array([float(r[2]) for r in rows]), np.array([float(r[4]) for r in rows])


def levels_panel(ax, host):
    cfg = CONFIG[host]
    data = [(label, color, read_line(host, name)) for name, label, color in LEVELS]
    base = data[0][2][1]                                         # naive seconds (same n for the three levels)
    for i, (label, color, d) in enumerate(data):
        n, seconds, gflops = d
        ax.bar(i, gflops, color=color)
        speedup = "baseline" if i == 0 else f"{base / seconds:.1f}x"      # from the times, not from the rounded GFLOP/s
        ax.text(i, gflops, f"{gflops:.2f} GFLOP/s\n{seconds:.1f} s\n{speedup}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(range(3), [d[0].split(" (")[0] for d in data], fontsize=8)
    ax.set_ylim(0, max(d[2][2] for d in data) * 1.3)
    ax.set_ylabel("GFLOP/s")
    ax.set_title(f"{cfg['title']}\nn = {data[0][2][0]}", fontsize=10)
    ax.grid(True, axis="y", alpha=0.3)


def block_panel(ax, host):
    cfg = CONFIG[host]
    sweep = read_sweep(host)
    ax.plot(*sweep, "o-", color="tab:blue", label="blocked")
    for name, label, color in LEVELS[:2]:                        # naive and interchange as horizontal lines
        d = read_line(host, name)
        ax.axhline(d[2], color=color, linestyle="--", label=label)
    for size, name in [(cfg["l1"], "L1"), (cfg["l2"], "L2")]:
        b = np.sqrt(size / 24)                                   # 3 blocks of b x b doubles fill the cache
        ax.axvline(b, color="tab:green", linestyle=":", linewidth=1.5)
        ax.text(b, 0.98, f" 3 blocks = {name}", color="tab:green", rotation=90, va="top",
                transform=ax.get_xaxis_transform(), fontsize=8)
    ax.set_xscale("log", base=2)
    ax.set_xticks(sweep[0], [str(int(b)) for b in sweep[0]])
    ax.minorticks_off()
    ax.set_xlabel("block size")
    ax.set_ylabel("GFLOP/s")
    ax.set_title(f"{cfg['title']}\nn = {read_line(host, 'naive')[0]}", fontsize=10)
    ax.set_ylim(0, sweep[1].max() * 1.5)                         # room for the labels on top
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right", fontsize=8)


def size_panel(ax, host):
    cfg = CONFIG[host]
    for name, label, color in LEVELS:
        path = f"{RESULTS}/{host}_size_{name}.txt"
        if not os.path.exists(path):
            continue
        rows = [l.split() for l in open(path) if l.strip()]
        ax.plot([float(r[1]) for r in rows], [float(r[4]) for r in rows], "o-", color=color, label=label)
    # n where the three matrices (3 * n * n * 8 bytes) fill the L2
    n_l2 = np.sqrt(cfg["l2"] / 24)
    ax.axvline(n_l2, color="tab:green", linestyle=":", linewidth=1.5)
    ax.text(n_l2, 0.97, " 3 matrices = L2", color="tab:green", rotation=90, va="top",
            transform=ax.get_xaxis_transform(), fontsize=8)
    sizes = [float(l.split()[1]) for l in open(f"{RESULTS}/{host}_size_blocked.txt") if l.strip()]
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(plt.ScalarFormatter())
    ax.set_xticks(sizes, [str(int(n)) for n in sizes], fontsize=8)
    ax.minorticks_off()
    ax.set_xlabel("matrix size n")
    ax.set_ylabel("GFLOP/s")
    block = int(open(f"{RESULTS}/{host}_blocked.txt").read().split()[2])
    ax.set_title(f"{cfg['title']}\nblocked with block size {block}", fontsize=10)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8)


def save(fig, name):
    plt.tight_layout()
    os.makedirs(os.path.dirname(f"{IMAGES}/{name}"), exist_ok=True)
    plt.savefig(f"{IMAGES}/{name}", dpi=DPI)
    print("saved", f"{IMAGES}/{name}")
    plt.close(fig)


hosts = [h for h in CONFIG if os.path.exists(f"{RESULTS}/{h}_blocked.txt")]

# files each kind of image needs
NEEDS = {"levels": ["naive", "interchange", "blocked"],
         "block":  ["naive", "interchange", "blocked", "block_sweep"],
         "size":   ["size_naive", "size_interchange", "size_blocked", "blocked"]}


def has_files(kind, host):
    return all(os.path.exists(f"{RESULTS}/{host}_{f}.txt") for f in NEEDS[kind])


for kind, panel in [("levels", levels_panel), ("block", block_panel), ("size", size_panel)]:
    ready = [h for h in hosts if has_files(kind, h)]
    for host in hosts:
        if host not in ready:
            print(f"skip {kind} image of {host}: missing", [f for f in NEEDS[kind] if not os.path.exists(f"{RESULTS}/{host}_{f}.txt")])
    for host in ready:                                           # one image per machine
        fig, ax = plt.subplots(figsize=(6, 4.8))
        panel(ax, host)
        save(fig, f"{host}/matmul_{kind}_{host}.png")
    if all(h in ready for h in COMPARE):                         # the machines side by side, only if all have data
        fig, axes = plt.subplots(1, len(COMPARE), figsize=(6 * len(COMPARE), 4.8))
        for ax, host in zip(axes, COMPARE):
            panel(ax, host)
        save(fig, f"crossarch/matmul_{kind}_compare.png")
    else:
        print(f"skip compare image ({kind}): missing", [h for h in COMPARE if h not in ready])
