"""Independent checks of printed quantities, not a rerun of the source study.

Run with Python 3.8+; only the standard library is required.
"""

from math import sqrt
from statistics import NormalDist


def printed_power_formula():
    normal = NormalDist()
    p0, p1 = 0.55, 0.58
    effect = p1 - p0
    alpha, power, arrivals = 0.10 / 6, 0.80, 87
    pbar = (p0 + p1) / 2
    per_arm_n = (
        (
            normal.inv_cdf(1 - alpha / 2) * sqrt(2 * pbar * (1 - pbar))
            + normal.inv_cdf(power) * sqrt(p0 * (1 - p0) + p1 * (1 - p1))
        )
        / effect
    ) ** 2
    print(f"Equation 5: observations per arm = {per_arm_n:.4f}")
    for share in (1.0, 0.29, 0.028):
        print(f"  share={share:g}: {per_arm_n / (arrivals * share):.4f} days")


def cancellation_example():
    w0, wt = (0.5, 0.5), (0.6, 0.4)
    k0, kt = (0.4, 0.6), (0.5, 0.5)
    mix = sum((b - a) * k for a, b, k in zip(w0, wt, k0))
    conditional = sum(w * (b - a) for w, a, b in zip(w0, k0, kt))
    interaction = sum(
        (b - a) * (d - c) for a, b, c, d in zip(w0, wt, k0, kt)
    )
    denominator = abs(mix) + abs(conditional) + abs(interaction)
    print("Constructed example, not observed BPI results:")
    print(f"  mix={mix * 100:.4f} pp")
    print(f"  conditional={conditional * 100:.4f} pp")
    print(f"  interaction={interaction * 100:.4f} pp")
    print(f"  PSR={abs(conditional) / denominator:.4f}")


def printed_table_check():
    n0 = (3693, 2640, 1856, 2233, 573, 310)
    n1 = (4984, 4450, 3355, 3810, 958, 507)
    r0 = (52.23, 58.30, 51.89, 55.08, 58.29, 50.65)
    r1 = (50.90, 59.33, 57.02, 53.44, 57.83, 57.20)
    print("Table 4, using rounded printed rates:")
    for counts, rates in ((n0, r0), (n1, r1)):
        print(
            f"  n={sum(counts)}, approximate weighted rate="
            f"{sum(n * r for n, r in zip(counts, rates)) / sum(counts):.6f}%"
        )
    print(f"  18064 / 6 = {18064 / 6:.4f}, versus Table 2's 2973")


if __name__ == "__main__":
    printed_power_formula()
    cancellation_example()
    printed_table_check()
