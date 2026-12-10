# Run locally, from the 3_matmul_blocking folder:
#     python3 plot/plot_speedup.py               results_solution/ -> images_solution/
#     python3 plot/plot_speedup.py my_results    my_results/       -> my_images/
#
# Reads   <results>/<host>_size_naive.txt, <host>_size_interchange.txt, <host>_size_blocked.txt
#         (lines of ./matmul:  kernel n block seconds GFLOP/s check; any set of n works)
# Writes, one machine at a time:
#   <images>/<host>/matmul_time_speedup_interchange_<host>.png   naive and interchange (Exercise 2)
#   <images>/<host>/matmul_time_speedup_<host>.png               naive, interchange, blocked (Exercise 3)
# and the machines of COMPARE side by side:
#   <images>/crossarch/matmul_time_speedup_interchange_compare.png
#   <images>/crossarch/matmul_time_speedup_compare.png
#   (each image only when its files are there)
#         in each panel:
#           bars (left axis):  absolute time of naive, loop interchange, blocked, grouped per n
#           lines (right axis): speedup of interchange and blocked over naive
#                               (only at the n where naive was measured too)
import os
import sys
import matplotlib.pyplot as plt

RESULTS = sys.argv[1] if len(sys.argv) > 1 else "results_solution"
IMAGES = RESULTS.rstrip("/").replace("results", "images")
DPI = int(os.environ.get("DPI", 600))              # image resolution, same in every script (DPI=... to change it)

HOSTS = {"mc-peak-2": "XuanTie C920 (Sophgo SG2044)",
         "mc-peak-1": "XuanTie C920 (Sophgo SG2044)",
         "tau-1":     "Arm Neoverse V2 (NVIDIA Grace Superchip)"}
LEVELS = [("naive", "naive (i, j, k)", "tab:gray"),
          ("interchange", "loop interchange (i, k, j)", "tab:orange"),
          ("blocked", "blocked", "tab:blue")]
# (numerator, denominator, label, color, marker): speedup = time(denominator) / time(numerator)
SPEEDUPS = [("interchange", "naive", "interchange vs naive", "tab:orange", "o"),
            ("blocked", "naive", "blocked vs naive", "tab:blue", "o")]


def read_times(host, name):
    """{n: seconds} of a size sweep file."""
    path = f"{RESULTS}/{host}_size_{name}.txt"
    rows = [l.split() for l in open(path) if l.strip()]
    return {int(r[1]): float(r[3]) for r in rows}


def blocks(host):
    """block size used in the blocked size sweep."""
    return int(open(f"{RESULTS}/{host}_size_blocked.txt").readline().split()[2])


# sized for a full 16:9 slide under the title (about 13 x 5.6 inches): large fonts, thick marks
plt.rcParams.update({"font.size": 13, "axes.labelsize": 14, "xtick.labelsize": 13, "ytick.labelsize": 13})
SHORT = {"mc-peak-2": "Sophgo SG2044 (XuanTie C920)", "tau-1": "NVIDIA Grace (Neoverse V2)"}
SHORT["mc-peak-1"] = SHORT["mc-peak-2"]                 # mc-peak-1: same Sophgo SG2044
COMPARE = ["mc-peak-2", "tau-1"]                    # the comparison image always has all of them


def panel(ax, host, names):
    """bars: time of the three versions per n; lines (right axis, returned): speedup over naive"""
    times = {name: read_times(host, name) for name, _, _ in LEVELS
             if name in names and os.path.exists(f"{RESULTS}/{host}_size_{name}.txt")}   # the versions run so far
    all_n = sorted(set().union(*times.values()))
    pos = {n: i for i, n in enumerate(all_n)}            # one evenly spaced slot per n

    # absolute times (left axis): one group of bars per n (a kernel not measured at that n has no bar)
    width = 0.27
    drawn = [level for level in LEVELS if level[0] in times]
    for k, (name, label, color) in enumerate(drawn):
        ns = sorted(times[name])
        ax.bar([pos[n] + (k - (len(drawn) - 1) / 2) * width for n in ns], [times[name][n] for n in ns], width,
               color=color, alpha=0.5, label=f"time {label.split(' (')[0]}", edgecolor="white", linewidth=1)
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:g}"))
    ax.set_ylabel("time [s]  (bars)")
    ax.set_xlabel("matrix size n")
    ax.set_xticks(range(len(all_n)), [str(n) for n in all_n])
    ax.set_xlim(-0.6, len(all_n) - 0.4)
    block = f",  block {blocks(host)}" if "blocked" in times else ""
    ax.set_title(f"{SHORT.get(host, host)}{block}", fontsize=15, fontweight="bold", pad=16)
    ax.grid(True, which="major", axis="y", alpha=0.3)
    ax.set_axisbelow(True)

    # speedups over naive (right axis): lines on top of the bars
    ax2 = ax.twinx()
    curves = {}
    for num, den, label, color, marker in SPEEDUPS:
        if num not in times or den not in times:
            continue
        ns = sorted(set(times[num]) & set(times[den]))
        curves[num] = {n: times[den][n] / times[num][n] for n in ns}
        ax2.plot([pos[n] for n in ns], list(curves[num].values()), marker + "-", color=color,
                 label=f"speedup {num if num == 'blocked' else 'loop interchange'}",
                 linewidth=3.2, markersize=10, markeredgecolor="white", markeredgewidth=1.5, zorder=3)
    # value labels: at each n the higher curve is labelled above, the lower one below
    for key, curve in curves.items():
        for n, v in curve.items():
            above = all(v >= c.get(n, 0) for o, c in curves.items() if o != key)
            ax2.annotate(f"{v:.0f}x" if v >= 10 else f"{v:.1f}x", (pos[n], v), textcoords="offset points",
                         xytext=(0, 11 if above else -13), ha="center", va="bottom" if above else "top",
                         fontsize=12, fontweight="bold", color="0.1",
                         bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85), zorder=4)
    ax2.set_yscale("log")
    ax2.set_ylim(1, 300)
    ax2.set_yticks([1, 2, 5, 10, 20, 50, 100, 200])
    ax2.minorticks_off()
    ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:g}x"))
    ax2.set_ylabel("speedup over naive  (lines)")
    return ax2


def figure(hosts, out, names=("naive", "interchange", "blocked")):
    one = len(hosts) == 1                            # one machine: taller figure, legend on 3 rows
    fig, axes = plt.subplots(1, len(hosts), figsize=(8, 6.6) if one else (6.65 * len(hosts), 5.6),
                             squeeze=False)
    for ax, host in zip(axes[0], hosts):
        ax2 = panel(ax, host, names)
    # one legend for all the panels, below them, so it never covers the data
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    fig.legend(h1 + h2, l1 + l2, loc="lower center", ncol=2 if one else 5, fontsize=12 if one else 13,
               frameon=False, handlelength=1.8, columnspacing=1.6)
    plt.tight_layout(rect=(0, 0.2 if one else 0.08, 1, 1), w_pad=2.5)
    out = f"{IMAGES}/{out}"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=DPI)
    print("saved", out)
    plt.close(fig)


# machines with the three size sweeps: one image each, then the comparison
# two images, one per exercise: (versions drawn, image name)
IMAGES_PER_EXERCISE = [(("naive", "interchange"), "matmul_time_speedup_interchange"),            # Exercise 2
                       (("naive", "interchange", "blocked"), "matmul_time_speedup")]           # Exercise 3


def has(host, names):
    return all(os.path.exists(f"{RESULTS}/{host}_size_{name}.txt") for name in names)


for names, image in IMAGES_PER_EXERCISE:
    hosts = [h for h in HOSTS if has(h, names)]
    for host in hosts:
        figure([host], f"{host}/{image}_{host}.png", names=names)
    if all(h in hosts for h in COMPARE):
        figure(COMPARE, f"crossarch/{image}_compare.png", names=names)
