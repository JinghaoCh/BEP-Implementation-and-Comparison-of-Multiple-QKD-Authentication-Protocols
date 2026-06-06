import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# ----------------------------
# Style
# ----------------------------
sns.set_theme(style="whitegrid")

# ----------------------------
# Load data function
# ----------------------------
def load_data(filename):

    groups = {
        "PQC-POLY": [],
        "PQC-HMAC": [],
        "PSK-POLY": [],
        "PSK-HMAC": []
    }

    with open(filename, "r") as f:
        for line in f:

            parts = line.strip().split(",")

            if len(parts) != 5:
                continue

            mode1 = parts[0].strip()
            mode2 = parts[1].strip()

            total_time = float(parts[4])

            key = f"{mode1}-{mode2}"

            if key in groups:
                groups[key].append(total_time)

    return groups


# ----------------------------
# Load benchmark results
# ----------------------------
laptop_groups = load_data("time_logs_1.txt")
desktop_groups = load_data("time_logs_2.txt")

# ----------------------------
# Colors
# ----------------------------
poly_fill = "lightblue"
poly_line = "steelblue"

hmac_fill = "lightcoral"
hmac_line = "firebrick"

# ----------------------------
# Plot helper function
# ----------------------------
def plot_comparison(ax, poly_data, hmac_data, title, xlim):

    def plot_normalized(data, color_fill, color_line, label):
        counts, bin_edges = np.histogram(data, bins=30)
        bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2
        bin_width = bin_edges[1] - bin_edges[0]
        norm_counts = counts / counts.max()
        ax.bar(bin_centers, norm_counts, width=bin_width,
            color=color_fill, alpha=0.5, label=label)

        # Manual KDE using numpy, extended by 3 bandwidths on each side (replicates cut=3)
        bw = 1.06 * np.std(data) * len(data) ** (-1 / 5)  # Silverman's rule
        x_range = np.linspace(bin_edges[0] - 3 * bw, bin_edges[-1] + 3 * bw, 300)
        kde_vals = np.mean(np.exp(-0.5 * ((x_range[:, None] - data) / bw) ** 2), axis=1)
        kde_vals = kde_vals / kde_vals.max()
        ax.plot(x_range, kde_vals, color=color_line, linewidth=2)

    plot_normalized(poly_data, poly_fill, poly_line, "Poly1305")
    plot_normalized(hmac_data, hmac_fill, hmac_line, "HMAC-SHA256")

    poly_mean = np.mean(poly_data)
    poly_std = np.std(poly_data)

    hmac_mean = np.mean(hmac_data)
    hmac_std = np.std(hmac_data)

    ax.axvline(poly_mean, linestyle="--", linewidth=2, color=poly_line)
    ax.axvline(hmac_mean, linestyle="--", linewidth=2, color=hmac_line)

    ax.text(poly_mean + 0.04, 0.9,
            f"μ = {poly_mean:.3f} ms\nσ = {poly_std:.3f} ms",
            color=poly_line, fontsize=12)
    ax.text(hmac_mean + 0.02, 0.9,
            f"μ = {hmac_mean:.3f} ms\nσ = {hmac_std:.3f} ms",
            color=hmac_line, fontsize=12)

    ax.grid(True, linestyle="--", alpha=0.7)
    ax.set_title(title, fontsize=19)
    ax.set_xlabel("Total Time (ms)", fontsize=18)
    ax.set_ylabel("Normalized Density", fontsize=18)
    ax.tick_params(axis='both', labelsize=12)
    ax.set_xlim(xlim)
    ax.set_ylim(0, 1)
    ax.legend()


# ----------------------------
# Plot setup
# ----------------------------
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# =====================================================
# LAPTOP RESULTS
# =====================================================

plot_comparison(
    axes[0, 0],
    laptop_groups["PQC-POLY"],
    laptop_groups["PQC-HMAC"],
    "(a) Laptop - PQC Authentication",
    (1.5, 3)
)
# axes[0, 0].legend(loc="center right", bbox_to_anchor=(1.0, 0.65))

plot_comparison(
    axes[0, 1],
    laptop_groups["PSK-POLY"],
    laptop_groups["PSK-HMAC"],
    "(b) Laptop - PSK Authentication",
    (0, 2)
)

# =====================================================
# DESKTOP RESULTS
# =====================================================

plot_comparison(
    axes[1, 0],
    desktop_groups["PQC-POLY"],
    desktop_groups["PQC-HMAC"],
    "(c) Desktop - PQC Authentication",
    (1.5, 3)
)

plot_comparison(
    axes[1, 1],
    desktop_groups["PSK-POLY"],
    desktop_groups["PSK-HMAC"],
    "(d) Desktop - PSK Authentication",
    (0, 2)
)

yticks = np.arange(0, 1.1, 0.2)

axes[0, 0].set_yticks(yticks)
axes[1, 0].set_yticks(yticks)

# ----------------------------
# Layout
# ----------------------------
plt.tight_layout()

# Save high-quality PDF for paper
plt.savefig("benchmark_comparison.pdf", dpi=300)

# Show figure
plt.show()