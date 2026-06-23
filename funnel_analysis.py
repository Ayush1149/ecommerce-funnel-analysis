import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from datetime import datetime, timedelta
import random

random.seed(42)
np.random.seed(42)

# ── Generate synthetic ecommerce event data ──────────────────────────────────
def generate_events(n_users=5000, days=90):
    start = datetime(2025, 1, 1)
    records = []

    for uid in range(1, n_users + 1):
        signup_day = random.randint(0, days - 1)
        cohort = (start + timedelta(days=signup_day)).strftime("%Y-%m")
        segment = random.choice(["organic", "paid", "referral"])

        # Funnel: visit → product_view → add_to_cart → checkout → purchase
        # Each step has a drop-off probability
        steps = [
            ("visit",        1.00),
            ("product_view", 0.72),
            ("add_to_cart",  0.41),
            ("checkout",     0.28),
            ("purchase",     0.19),
        ]

        t = start + timedelta(days=signup_day, hours=random.randint(0, 23))
        for step, prob in steps:
            if random.random() > prob:
                break
            records.append({
                "user_id":   uid,
                "event":     step,
                "ts":        t + timedelta(minutes=random.randint(1, 60)),
                "segment":   segment,
                "cohort":    cohort,
            })

    return pd.DataFrame(records)


# ── Funnel conversion rates ───────────────────────────────────────────────────
def funnel_conversion(df):
    order = ["visit", "product_view", "add_to_cart", "checkout", "purchase"]
    counts = {e: df[df["event"] == e]["user_id"].nunique() for e in order}
    rows = []
    for i, step in enumerate(order):
        prev = counts[order[i - 1]] if i > 0 else counts[step]
        rows.append({
            "step":         step,
            "users":        counts[step],
            "step_rate":    counts[step] / prev,
            "overall_rate": counts[step] / counts["visit"],
        })
    return pd.DataFrame(rows)


# ── Cohort retention (monthly) ────────────────────────────────────────────────
def cohort_retention(df):
    purchases = df[df["event"] == "purchase"].copy()
    purchases["month"] = pd.to_datetime(purchases["ts"]).dt.to_period("M")
    first_purchase = purchases.groupby("user_id")["month"].min().rename("cohort_month")
    purchases = purchases.join(first_purchase, on="user_id")
    purchases["period"] = (purchases["month"] - purchases["cohort_month"]).apply(lambda x: x.n)

    cohort_size = purchases.groupby("cohort_month")["user_id"].nunique()
    retention   = purchases.groupby(["cohort_month", "period"])["user_id"].nunique().unstack()
    return retention.divide(cohort_size, axis=0).round(3)


# ── Segment breakdown ─────────────────────────────────────────────────────────
def segment_conversion(df):
    result = []
    for seg, grp in df.groupby("segment"):
        visitors  = grp[grp["event"] == "visit"]["user_id"].nunique()
        purchasers = grp[grp["event"] == "purchase"]["user_id"].nunique()
        result.append({"segment": seg, "visitors": visitors,
                       "purchasers": purchasers,
                       "conversion_rate": purchasers / visitors if visitors else 0})
    return pd.DataFrame(result).sort_values("conversion_rate", ascending=False)


# ── Plot helpers ──────────────────────────────────────────────────────────────
def plot_funnel(funnel_df, ax):
    colors = ["#2563eb", "#3b82f6", "#60a5fa", "#93c5fd", "#bfdbfe"]
    bars = ax.barh(funnel_df["step"][::-1], funnel_df["users"][::-1], color=colors)
    for bar, row in zip(bars, funnel_df[::-1].itertuples()):
        ax.text(bar.get_width() + 50, bar.get_y() + bar.get_height() / 2,
                f"{row.users:,}  ({row.overall_rate:.1%})",
                va="center", fontsize=9)
    ax.set_xlabel("Unique Users")
    ax.set_title("Funnel: Visit → Purchase", fontweight="bold")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax.spines[["top", "right"]].set_visible(False)


def plot_segment(seg_df, ax):
    ax.bar(seg_df["segment"], seg_df["conversion_rate"] * 100,
           color=["#10b981", "#f59e0b", "#ef4444"])
    ax.set_ylabel("Purchase Conversion Rate (%)")
    ax.set_title("Conversion Rate by Acquisition Segment", fontweight="bold")
    for i, row in seg_df.iterrows():
        ax.text(i - seg_df.index[0], row["conversion_rate"] * 100 + 0.2,
                f"{row['conversion_rate']:.1%}", ha="center", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)


def plot_retention(ret_df, ax):
    im = ax.imshow(ret_df.values.astype(float), aspect="auto",
                   cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(ret_df.shape[1]))
    ax.set_xticklabels([f"M+{c}" for c in ret_df.columns], fontsize=8)
    ax.set_yticks(range(len(ret_df)))
    ax.set_yticklabels([str(c) for c in ret_df.index], fontsize=8)
    ax.set_title("Monthly Cohort Retention", fontweight="bold")
    for i in range(ret_df.shape[0]):
        for j in range(ret_df.shape[1]):
            val = ret_df.values[i, j]
            if not np.isnan(val):
                ax.text(j, i, f"{val:.0%}", ha="center", va="center",
                        fontsize=7, color="white" if val > 0.5 else "black")
    plt.colorbar(im, ax=ax, fraction=0.03)


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Generating event data...")
    df = generate_events()

    funnel_df  = funnel_conversion(df)
    seg_df     = segment_conversion(df)
    ret_df     = cohort_retention(df)

    print("\n── Funnel ──")
    print(funnel_df.to_string(index=False))

    print("\n── Segment Conversion ──")
    print(seg_df.to_string(index=False))

    print("\n── Cohort Retention (first 4 periods) ──")
    print(ret_df.iloc[:, :4].to_string())

    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    fig.suptitle("Ecommerce Funnel Analysis", fontsize=14, fontweight="bold", y=1.01)

    plot_funnel(funnel_df, axes[0])
    plot_segment(seg_df, axes[1])
    plot_retention(ret_df, axes[2])

    plt.tight_layout()
    plt.savefig("funnel_analysis.png", dpi=150, bbox_inches="tight")
    print("\nChart saved → funnel_analysis.png")
