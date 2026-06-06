# averaging.py

from collections import defaultdict
import statistics

results = defaultdict(list)

# Read log file
with open("time_logs.txt", "r") as f:
    for line in f:

        auth_mode, mac_mode, signing, mac, total = line.strip().split(",")

        signing = float(signing)
        mac = float(mac)
        total = float(total)

        key = f"{auth_mode}-{mac_mode}"

        results[key].append((signing, mac, total))

print("\n===== BENCHMARK RESULTS =====\n")

for mode, values in results.items():

    signing_values = [v[0] for v in values]
    mac_values = [v[1] for v in values]
    total_values = [v[2] for v in values]

    # Averages
    avg_sign = statistics.mean(signing_values)
    avg_mac = statistics.mean(mac_values)
    avg_total = statistics.mean(total_values)

    # Variances
    var_sign = statistics.variance(signing_values) if len(signing_values) > 1 else 0
    var_mac = statistics.variance(mac_values) if len(mac_values) > 1 else 0
    var_total = statistics.variance(total_values) if len(total_values) > 1 else 0

    # Standard deviations
    std_sign = statistics.stdev(signing_values) if len(signing_values) > 1 else 0
    std_mac = statistics.stdev(mac_values) if len(mac_values) > 1 else 0
    std_total = statistics.stdev(total_values) if len(total_values) > 1 else 0

    print(f"{mode}")
    print(f"Runs: {len(values)}")

    print("\n--- Signing ---")
    print(f"Average:  {avg_sign:.6f} ms")
    print(f"Variance: {var_sign:.6f}")
    print(f"Std Dev:  {std_sign:.6f}")

    print("\n--- MAC ---")
    print(f"Average:  {avg_mac:.6f} ms")
    print(f"Variance: {var_mac:.6f}")
    print(f"Std Dev:  {std_mac:.6f}")

    print("\n--- Total ---")
    print(f"Average:  {avg_total:.6f} ms")
    print(f"Variance: {var_total:.6f}")
    print(f"Std Dev:  {std_total:.6f}")

    print("\n=============================\n")