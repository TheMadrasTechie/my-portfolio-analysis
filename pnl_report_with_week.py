"""
Summarize total profit/loss and generate charts from the matched trades
file produced by match_trades.py.

Usage:
    python pnl_report.py trade_pnl.csv

Generates:
    - Console summary: total profit, total loss, net P/L, win rate.
    - pnl_by_symbol.png   -> bar chart of net P/L per symbol
    - cumulative_pnl.png  -> cumulative P/L over time (equity curve)
"""

import sys
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # no display needed, just save files
import matplotlib.pyplot as plt


def load_pnl(input_file: str) -> pd.DataFrame:
    df = pd.read_csv(input_file)
    required = {"symbol", "profit_loss", "sell_time"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df["sell_time"] = pd.to_datetime(df["sell_time"])
    df = df.sort_values("sell_time").reset_index(drop=True)
    return df


def print_summary(df: pd.DataFrame) -> None:
    total_profit = df.loc[df["profit_loss"] > 0, "profit_loss"].sum()
    total_loss = df.loc[df["profit_loss"] < 0, "profit_loss"].sum()  # negative number
    net_pnl = df["profit_loss"].sum()

    wins = (df["profit_loss"] > 0).sum()
    losses = (df["profit_loss"] < 0).sum()
    breakeven = (df["profit_loss"] == 0).sum()
    total_trades = len(df)
    win_rate = (wins / total_trades * 100) if total_trades else 0

    print("=" * 40)
    print("P&L SUMMARY")
    print("=" * 40)
    print(f"Total trades matched : {total_trades}")
    print(f"Winning trades       : {wins}")
    print(f"Losing trades        : {losses}")
    print(f"Breakeven trades     : {breakeven}")
    print(f"Win rate             : {win_rate:.2f}%")
    print(f"Total profit         : {round(total_profit, 2)}")
    print(f"Total loss           : {round(total_loss, 2)}")
    print(f"Net P/L              : {round(net_pnl, 2)}")
    print("=" * 40)


def print_daily_summary(df: pd.DataFrame) -> pd.Series:
    daily_pnl = df.groupby(df["sell_time"].dt.date)["profit_loss"].sum()

    profitable_days = (daily_pnl > 0).sum()
    loss_days = (daily_pnl < 0).sum()
    breakeven_days = (daily_pnl == 0).sum()
    total_days = len(daily_pnl)

    print("\n" + "=" * 40)
    print("DAILY P&L SUMMARY")
    print("=" * 40)
    print(f"Total days traded     : {total_days}")
    print(f"Profitable days       : {profitable_days}")
    print(f"Loss-making days      : {loss_days}")
    print(f"Breakeven days        : {breakeven_days}")
    print("=" * 40)

    return daily_pnl


def print_weekly_summary(df: pd.DataFrame) -> pd.Series:
    # Week runs Sunday -> Saturday. For any date, subtracting
    # (weekday + 1) % 7 days lands on that week's Sunday
    # (pandas: Monday=0 ... Sunday=6).
    dates = df["sell_time"].dt.normalize()
    week_start = dates - pd.to_timedelta((dates.dt.weekday + 1) % 7, unit="D")

    weekly_pnl = df.groupby(week_start)["profit_loss"].sum().sort_index()

    profitable_weeks = (weekly_pnl > 0).sum()
    loss_weeks = (weekly_pnl < 0).sum()
    breakeven_weeks = (weekly_pnl == 0).sum()
    total_weeks = len(weekly_pnl)

    print("\n" + "=" * 40)
    print("WEEKLY P&L SUMMARY (week = Sunday to Saturday)")
    print("=" * 40)
    print(f"Total weeks traded     : {total_weeks}")
    print(f"Profitable weeks       : {profitable_weeks}")
    print(f"Loss-making weeks      : {loss_weeks}")
    print(f"Breakeven weeks        : {breakeven_weeks}")
    print("=" * 40)

    return weekly_pnl


def plot_pnl_by_symbol(df: pd.DataFrame, output_dir: str) -> str:
    by_symbol = df.groupby("symbol")["profit_loss"].sum().sort_values()

    colors = ["#d62728" if v < 0 else "#2ca02c" for v in by_symbol.values]

    plt.figure(figsize=(10, max(4, len(by_symbol) * 0.35)))
    plt.barh(by_symbol.index, by_symbol.values, color=colors)
    plt.axvline(0, color="black", linewidth=0.8)
    plt.xlabel("Net Profit / Loss")
    plt.title("Net P/L by Symbol")
    plt.tight_layout()

    out_path = os.path.join(output_dir, "pnl_by_symbol.png")
    plt.savefig(out_path, dpi=150)
    plt.close()
    return out_path


def plot_cumulative_pnl(df: pd.DataFrame, output_dir: str) -> str:
    df = df.sort_values("sell_time").copy()
    df["cumulative_pnl"] = df["profit_loss"].cumsum()

    plt.figure(figsize=(10, 5))
    plt.plot(df["sell_time"], df["cumulative_pnl"], marker="o", markersize=3, color="#1f77b4")
    plt.axhline(0, color="black", linewidth=0.8)
    plt.xlabel("Time")
    plt.ylabel("Cumulative P/L")
    plt.title("Cumulative Profit / Loss Over Time")
    plt.xticks(rotation=45)
    plt.tight_layout()

    out_path = os.path.join(output_dir, "cumulative_pnl.png")
    plt.savefig(out_path, dpi=150)
    plt.close()
    return out_path


def main():
    input_file = sys.argv[1] if len(sys.argv) > 1 else "trade_pnl.csv"
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "."

    df = load_pnl(input_file)
    print_summary(df)
    print_daily_summary(df)
    print_weekly_summary(df)

    symbol_chart = plot_pnl_by_symbol(df, output_dir)
    cumulative_chart = plot_cumulative_pnl(df, output_dir)

    print(f"\nSaved chart: {symbol_chart}")
    print(f"Saved chart: {cumulative_chart}")


if __name__ == "__main__":
    main()