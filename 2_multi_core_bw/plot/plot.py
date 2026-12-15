# Run locally, from the 2_multi_core_bw folder:
#     python3 plot/plot.py               our results: results_solution/ -> images_solution/
#     python3 plot/plot.py my_results    your results:       my_results/ -> my_images/
#
# Reads   <results>/<host>_multicore_<policy>_<level>.txt
#         policy = compact | distributed
# Writes  <images>/bandwidth/<host>/bandwidth_multicore_<host>.png
#         <images>/bandwidth/crossarch/bandwidth_multicore_compare[_sg2044_grace]_<policy>.png
#
# One image per machine, two panels (compact, distributed), one curve per
# working set level. Each point is the mean of the trials, the error bar
# is the standard deviation.
import glob
import os
import sys
import numpy as np
import matplotlib.pyplot as plt

RESULTS = sys.argv[1] if len(sys.argv) > 1 else "results_solution"
# results_solution -> images_solution, my_results -> my_images
IMAGES = RESULTS.rstrip("/").replace("results", "images")
DPI = int(os.environ.get("DPI", 600))              # image resolution, same in every script (DPI=... to change it)
POLICIES = ["compact", "distributed"]

# What we know about each machine
#   levels       curves to draw (file name level: legend label)
#   domain       group of cores with its own last level cache and memory
#   llc          last level cache, shared by the cores of a domain
#   sat_level    curve that fills the llc (dotted line where it gets full)
#   peak         theoretical memory bandwidth of the whole machine (GB/s)
#   totals       total size of each cache level on the whole machine
CONFIG = {
    "tau-1": dict(
        name="NVIDIA Grace Superchip",
        levels={"L1": "32 KB/core (L1)", "L2": "256 KB/core (L2)",
                "L3fit": "1.5 MB/core (L3, fits)", "L3": "4 MB/core (L3, then DRAM)",
                "DRAM": "1 GB/core (DRAM)"},
        domain="socket", cores_per_domain=72,
        llc="L3", llc_mb=114, sat_level="L3", sat_mb=4,
        memory="DRAM", peak=768,
        totals=["L1: 144 x 64 KB = 9 MB", "L2: 144 x 1 MB = 144 MB",
                "L3: 2 x 114 MB = 228 MB"],
        show=[32, 72, 144], tick=16,
        # L1 and L2 are very close: L1 above, L2 below; L3 curve below its point
        text_offset={"L1": 16, "L2": 5, "L3fit": 5, "L3": -12, "DRAM": 5},
        last_offset={"L1": 16, "L2": 5, "L3fit": -12, "L3": 5, "DRAM": -12},
        peak1_shift=1.10, peak1_x=0.03, peak1_ha="left"),   # 1-socket label: free space above its line
    "mc-peak-2": dict(
        name="Sophgo SG2044",
        levels={"L1": "32 KB/core (L1)", "L2": "256 KB/core (L2)",
                "L3fit": "768 KB/core (L3, fits)", "L3": "4 MB/core (L3, then DRAM)",
                "DRAM": "1 GB/core (DRAM)"},
        domain="socket", cores_per_domain=64,
        llc="L3", llc_mb=64, sat_level="L3", sat_mb=4,
        memory="DRAM", peak=None,                  # theoretical peak not known
        totals=["L1: 64 x 64 KB = 4 MB", "L2: 16 x 2 MB = 32 MB",
                "L3: 1 x 64 MB = 64 MB"],
        show=[16, 32, 64], tick=8, sat_y=0.03,       # red text at the bottom: the curves are above
        # L3fit above its point, L3 and DRAM below theirs (L3fit and L3 are close in read)
        text_offset={"L1": 5, "L2": 5, "L3fit": 8, "L3": -12, "DRAM": -26},
        last_offset={"L3fit": 5, "L3": 5, "DRAM": -12}),
    "mu-2": dict(                                   # values not verified (no access yet)
        name="Intel Sapphire Rapids",
        levels={"L1": "32 KB/core (L1)", "L2": "1 MB/core (L2)",
                "L3": "4 MB/core (L3, then DRAM)", "DRAM": "256 MB/core (DRAM)"},
        domain="socket", cores_per_domain=None,    # None: not known, no lines
        llc="L3", llc_mb=None, sat_level="L3", sat_mb=4,
        memory="DRAM", peak=None, totals=[],
        show=[], tick=8),
    "a64fx": dict(
        name="Fujitsu A64FX",
        levels={"L1": "32 KB/core (L1)", "L2": "256 KB/core (L2)",
                "L2full": "1 MB/core (L2, then HBM)", "HBM": "256 MB/core (HBM)"},
        domain="CMG", cores_per_domain=12,
        llc="L2", llc_mb=8, sat_level="L2full", sat_mb=1,
        memory="HBM", peak=1024,
        totals=["L1: 48 x 64 KB = 3 MB", "L2: 4 x 8 MB = 32 MB"],
        show=[24, 48], tick=4, sat_y=0.11,
        # L1 and L2 are far apart, the red curve is on top of the black one
        text_offset={"L1": 5, "L2": -12, "L2full": -12, "HBM": -26},
        last_offset={"L2full": 5, "HBM": -12}),
}
CONFIG["mc-peak-1"] = CONFIG["mc-peak-2"]                 # mc-peak-1: same Sophgo SG2044

# style of each curve: (line color, text color)
STYLE = {"L1": ("tab:green", "tab:green"), "L2": ("gold", "darkgoldenrod"),
         "L3fit": ("tab:purple", "tab:purple"),
         "L3": ("tab:red", "tab:red"), "L2full": ("tab:red", "tab:red"),
         "DRAM": ("black", "black"), "HBM": ("black", "black")}

# vertical position of the value labels (points): L1 and L2 have almost the same
# values, so their labels are stacked above the point; the red curve goes below
TEXT_OFFSET = {"L1": 5, "L2": 14, "L3fit": 5, "L3": -12, "L2full": -12, "DRAM": 5, "HBM": 5}
LAST_OFFSET = {"L3": 5, "L2full": 5, "DRAM": -12, "HBM": -12}   # last point: avoid the peak labels
WHITE = dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8)


# order of the machines in the images, from left to right
ORDER = ["mc-peak-1", "mc-peak-2", "peak-2", "a64fx", "tau-1", "mu-2"]


# comparison images: (machines, file tag), all the machines always
COMPARES = [(["mc-peak-2", "a64fx", "tau-1"], "compare"),           # the three machines
            (["mc-peak-2", "tau-1"], "compare_sg2044_grace")]       # the two of the slides


def by_order(host):
    return ORDER.index(host) if host in ORDER else len(ORDER)


def panel(ax, host, policy, suffix, kernel):
    """One panel: all the curves of one host, one pinning policy, one kernel."""
    cfg = CONFIG[host]
    for level, label in cfg["levels"].items():
        path = f"{RESULTS}/{host}_multicore_{policy}_{level}{suffix}.txt"
        if not os.path.exists(path) or os.path.getsize(path) == 0:   # missing or empty (job cut)
            continue
        color, text_color = STYLE[level]
        threads, mean, std = np.loadtxt(path, unpack=True)
        ax.errorbar(threads, mean, yerr=std, fmt="o-", color=color,
                    markersize=2, linewidth=1, capsize=1, label=label)

        # write the value (GB/s) on a few core counts
        for n in cfg["show"]:
            if n in threads:
                y = mean[list(threads).index(n)]
                ax.plot(n, y, "o", color=color, markersize=5)
                # last core count is at the right edge: write the value on the left
                dx, ha = (-5, "right") if n == threads[-1] else (0, "center")
                offset = cfg.get("text_offset", TEXT_OFFSET)
                last = cfg.get("last_offset", LAST_OFFSET)
                dy = last[level] if n == threads[-1] and level in last else offset[level]
                ax.annotate(f"{y:.0f}", (n, y), textcoords="offset points",
                            xytext=(dx, dy), ha=ha, fontsize=7, color=text_color,
                            bbox=WHITE, zorder=5)

    if "threads" not in locals():                         # no run of this policy: empty panel
        ax.set_title(f"{cfg['name']} - {kernel} - {policy}")
        ax.text(0.5, 0.5, "no data", ha="center", va="center", color="gray",
                transform=ax.transAxes)
        return
    max_cores = int(threads[-1])
    per_domain = cfg["cores_per_domain"] or max_cores    # not known: one domain
    domains = max_cores // per_domain
    dom = cfg["domain"]

    # red curve: core count where n x sat_mb fills the last level cache in use
    #   compact     -> one domain at a time -> one llc
    #   distributed -> all domains at once  -> all the llcs
    n_llc = 1 if policy == "compact" else domains
    n_full = n_llc * cfg["llc_mb"] / cfg["sat_mb"] if cfg["llc_mb"] else 0
    if n_full:                                            # llc size not known: no line
        ax.axvline(n_full, color="tab:red", linestyle=":", linewidth=1.5)
        ax.text(n_full + max_cores / 144, cfg.get("sat_y", 0.17),
                f"{cfg['llc']} full at n={n_full:g}\n"
                f"{n_full:g} x {cfg['sat_mb']} MB = {n_llc} x {cfg['llc_mb']:g} MB",
                color="tab:red", fontsize=8, transform=ax.get_xaxis_transform(), bbox=WHITE)

    # theoretical memory peak: compact = 1 domain and all, distributed = all
    # (value, label, vertical shift of the label): labels on the right, above the lines
    peak, mem = cfg["peak"], cfg["memory"]
    lines = []
    if peak:
        lines.append((peak, f"{mem} peak, {domains} {dom}s: {peak} GB/s", 1.10))   # above
    if peak and policy == "compact" and domains > 1:
        lines.append((peak / domains, f"{mem} peak, 1 {dom}: {peak / domains:.0f} GB/s",
                      cfg.get("peak1_shift", 1.10)))
    for k, (y, text, shift) in enumerate(lines):
        ax.axhline(y, color="gray", linestyle="--", linewidth=1, zorder=1)
        one = (k == 1)                                         # the 1-domain line
        x  = cfg.get("peak1_x", 0.98) if one else 0.98
        ha = cfg.get("peak1_ha", "right") if one else "right"
        ax.text(x, y * shift, text, color="dimgray", fontsize=8, ha=ha,
                transform=ax.get_yaxis_transform(), bbox=WHITE, zorder=5)

    # total cache sizes (top left of the first panel)
    if policy == "compact" and cfg["totals"]:
        ax.text(0.02, 0.97, "Total caches\n" + "\n".join(cfg["totals"]),
                fontsize=8, va="top", transform=ax.transAxes,
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="gray", alpha=0.9))

    # compact: the threads fill one domain, then the next one
    if policy == "compact" and domains > 1:
        for k in range(1, domains):
            ax.axvline(k * per_domain, color="tab:blue", linestyle="--", linewidth=1)
        room_left = per_domain > 0.3 * max_cores        # enough room on the left?
        dx = -max_cores / 144 if room_left else max_cores / 144
        ax.text(per_domain + dx, 0.03,
                f"n={per_domain}: {dom} 0 full,\nthen {dom} 1",
                color="tab:blue", ha="right" if room_left else "left",
                transform=ax.get_xaxis_transform())

    ax.set_xticks(range(0, max_cores + cfg["tick"], cfg["tick"]))
    ax.set_xlim(0, max_cores * 1.03)
    ax.set_xlabel("cores (1 thread per core)")
    ax.set_title(f"{cfg['name']} - {kernel} - {policy}")
    ax.grid(True, which="both", alpha=0.3)


def finish(fig, axes, kernel, filename, legend_everywhere=False):
    """Common y axis, legend, save the image."""
    axes[0].set_ylabel(f"{kernel} bandwidth (GB/s)")
    axes[0].set_yscale("log")
    axes[0].set_ylim(top=axes[0].get_ylim()[1] * 1.5) # room for the labels at the top
    axes[0].yaxis.set_major_formatter(plt.ScalarFormatter())
    with_lines = [ax for ax in axes if ax.get_legend_handles_labels()[0]]  # skip empty panels
    for ax in (with_lines if legend_everywhere else with_lines[:1]):
        ax.legend(fontsize=8)
    plt.tight_layout()
    os.makedirs(os.path.dirname(f"{IMAGES}/bandwidth/{filename}"), exist_ok=True)
    plt.savefig(f"{IMAGES}/bandwidth/{filename}", dpi=DPI)
    print("saved", f"{IMAGES}/bandwidth/{filename}")
    plt.close(fig)


hosts = sorted({os.path.basename(p).split("_multicore_")[0]
                for p in glob.glob(f"{RESULTS}/*_multicore_*.txt")}, key=by_order)

for suffix, kernel in [("", "triad"), ("_read", "read")]:
    # machines with at least one file of this kernel (triad: the files without _read)
    with_data = [h for h in hosts
                 if any(p.endswith("_read.txt") == (suffix == "_read")
                        for p in glob.glob(f"{RESULTS}/{h}_multicore_*.txt"))]

    # one image per machine: compact | distributed
    for host in with_data:
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
        for ax, policy in zip(axes, POLICIES):
            panel(ax, host, policy, suffix, kernel)
        finish(fig, axes, kernel, f"{host}/bandwidth_multicore_{host}{suffix}.png")

    # one image per pinning policy: the machines side by side,
    # only when ALL the machines of each comparison have data (never a partial comparison)
    for compare, tag in COMPARES:
        if not all(h in with_data for h in compare):
            print(f"skip {tag} images ({kernel}): missing",
                  [h for h in compare if h not in with_data])
            continue
        for policy in POLICIES:
            fig, axes = plt.subplots(1, len(compare), figsize=(6 * len(compare), 4.5),
                                     sharey=True, squeeze=False)
            for ax, host in zip(axes[0], compare):
                panel(ax, host, policy, suffix, kernel)
            finish(fig, axes[0], kernel, f"crossarch/bandwidth_multicore_{tag}_{policy}{suffix}.png",
                   legend_everywhere=True)
