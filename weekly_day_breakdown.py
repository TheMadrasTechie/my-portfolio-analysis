"""
For each week (Sunday to Saturday), count how many of the days you traded
were profitable days vs loss-making days - i.e. day COUNTS within each
week, not the total P/L amount.

Usage:
    python weekly_day_breakdown.py trade_pnl.csv .

Generates:
    - Console table: week -> profitable days / loss days / breakeven days
    - weekly_day_breakdown.png -> stacked bar chart (days per week)
    - weekly_day_breakdown.csv -> the same table saved as CSV
"""

import sys
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def load_pnl(input_file: str) -> pd.DataFrame:
    df = pd.read_csv(input_file)
    required = {"profit_loss", "sell_time"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df["sell_time"] = pd.to_datetime(df["sell_time"])
    return df


def week_start(dates: pd.Series) -> pd.Series:
    # Week runs Sunday -> Saturday. Subtracting (weekday + 1) % 7 days
    # from any date lands on that week's Sunday
    # (pandas weekday: Monday=0 ... Sunday=6).
    normalized = dates.dt.normalize()
    return normalized - pd.to_timedelta((normalized.dt.weekday + 1) % 7, unit="D")


def build_daily_and_weekly(df: pd.DataFrame):
    # Step 1: net P/L per calendar day.
    daily_pnl = df.groupby(df["sell_time"].dt.date)["profit_loss"].sum()
    daily_pnl.index = pd.to_datetime(daily_pnl.index)

    daily_result = pd.Series(
        ["Profit" if v > 0 else ("Loss" if v < 0 else "Breakeven") for v in daily_pnl.values],
        index=daily_pnl.index,
    )

    # Step 2: assign each traded day to its Sunday-start week.
    weeks = week_start(pd.Series(daily_pnl.index))
    weeks.index = daily_pnl.index

    table = pd.DataFrame({
        "date": daily_pnl.index,
        "week_start": weeks.values,
        "day_pnl": daily_pnl.values,
        "day_result": daily_result.values,
    })

    # Step 3: for each week, count profitable/loss/breakeven DAYS (counts,
    # not amounts).
    weekly_counts = (
        table.groupby("week_start")["day_result"]
        .value_counts()
        .unstack(fill_value=0)
    )
    for col in ["Profit", "Loss", "Breakeven"]:
        if col not in weekly_counts.columns:
            weekly_counts[col] = 0
    weekly_counts = weekly_counts[["Profit", "Loss", "Breakeven"]]
    weekly_counts = weekly_counts.rename(columns={
        "Profit": "profitable_days",
        "Loss": "loss_days",
        "Breakeven": "breakeven_days",
    })
    weekly_counts["total_days_traded"] = weekly_counts.sum(axis=1)
    weekly_counts["week_end"] = weekly_counts.index + pd.Timedelta(days=6)
    weekly_counts = weekly_counts.sort_index()

    return table, weekly_counts


def print_weekly_table(weekly_counts: pd.DataFrame) -> None:
    print("=" * 70)
    print("WEEKLY BREAKDOWN - DAYS PROFITABLE vs DAYS LOSS-MAKING")
    print("(week = Sunday to Saturday; counts of DAYS, not P/L amount)")
    print("=" * 70)
    for week_start_date, row in weekly_counts.iterrows():
        print(
            f"Week {week_start_date.date()} - {row['week_end'].date()} : "
            f"{int(row['total_days_traded'])} day(s) traded -> "
            f"Profitable: {int(row['profitable_days'])}, "
            f"Loss: {int(row['loss_days'])}, "
            f"Breakeven: {int(row['breakeven_days'])}"
        )
    print("=" * 70)

    weeks_more_profit = (weekly_counts["profitable_days"] > weekly_counts["loss_days"]).sum()
    weeks_more_loss = (weekly_counts["loss_days"] > weekly_counts["profitable_days"]).sum()
    weeks_tied = (weekly_counts["profitable_days"] == weekly_counts["loss_days"]).sum()

    print(f"\nWeeks where profitable days > loss days : {weeks_more_profit}")
    print(f"Weeks where loss days > profitable days : {weeks_more_loss}")
    print(f"Weeks tied                              : {weeks_tied}")


def plot_weekly_day_breakdown(weekly_counts: pd.DataFrame, output_dir: str) -> str:
    labels = [f"{d.date()}" for d in weekly_counts.index]

    plt.figure(figsize=(max(8, len(weekly_counts) * 1.2), 6))
    x = range(len(weekly_counts))

    plt.bar(x, weekly_counts["profitable_days"], label="Profitable days", color="#2ca02c")
    plt.bar(
        x, weekly_counts["loss_days"],
        bottom=weekly_counts["profitable_days"],
        label="Loss days", color="#d62728",
    )
    plt.bar(
        x, weekly_counts["breakeven_days"],
        bottom=weekly_counts["profitable_days"] + weekly_counts["loss_days"],
        label="Breakeven days", color="#7f7f7f",
    )

    plt.xticks(list(x), labels, rotation=45, ha="right")
    plt.ylabel("Number of days traded")
    plt.title("Days Traded per Week: Profitable vs Loss vs Breakeven")
    plt.legend()
    plt.tight_layout()

    out_path = os.path.join(output_dir, "weekly_day_breakdown.png")
    plt.savefig(out_path, dpi=150)
    plt.close()
    return out_path


def main():
    input_file = sys.argv[1] if len(sys.argv) > 1 else "trade_pnl.csv"
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "."

    df = load_pnl(input_file)
    daily_table, weekly_counts = build_daily_and_weekly(df)

    print_weekly_table(weekly_counts)

    chart_path = plot_weekly_day_breakdown(weekly_counts, output_dir)
    print(f"\nSaved chart: {chart_path}")

    csv_path = os.path.join(output_dir, "weekly_day_breakdown.csv")
    weekly_counts.reset_index().rename(columns={"index": "week_start"}).to_csv(csv_path, index=False)
    print(f"Saved table: {csv_path}")


if __name__ == "__main__":
    main()