"""
Match buy/sell trades (FIFO) from a combined tradebook CSV and produce a
profit/loss log per matched trade, including holding duration.

Assumes the combined CSV has (at least) these columns:
    symbol, trade_type, quantity, price, order_execution_time

Logic:
    - For each symbol, buys are queued up (FIFO) as "open lots".
    - Each sell is matched against the oldest open buy lot(s) for that
      symbol. If a sell's quantity is larger than the oldest lot, it
      consumes multiple lots (partial matches allowed).
    - If a sell has no matching buy quantity left (e.g. you sold something
      bought outside this data, or shorted), it's recorded as
      "UNMATCHED_SELL".
    - Any buy quantity never sold by the end of the data is recorded as
      "OPEN_POSITION" (still held).

Usage:
    python match_trades.py combined.csv trade_pnl.csv
"""

import sys
import pandas as pd
from collections import defaultdict, deque


def load_trades(input_file: str) -> pd.DataFrame:
    df = pd.read_csv(input_file)

    required = {"symbol", "trade_type", "quantity", "price", "order_execution_time"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df = df[["symbol", "trade_type", "quantity", "price", "order_execution_time"]].copy()
    df["trade_type"] = df["trade_type"].str.lower().str.strip()
    df["order_execution_time"] = pd.to_datetime(df["order_execution_time"])
    df["quantity"] = df["quantity"].astype(float)
    df["price"] = df["price"].astype(float)

    # Sort chronologically so FIFO matching processes trades in the order
    # they actually happened.
    df = df.sort_values("order_execution_time").reset_index(drop=True)
    return df


def match_trades(df: pd.DataFrame):
    # open_lots[symbol] = deque of [quantity_remaining, buy_price, buy_time]
    open_lots = defaultdict(deque)

    matched_rows = []
    unmatched_sells = []

    for _, row in df.iterrows():
        symbol = row["symbol"]
        qty = row["quantity"]
        price = row["price"]
        ttime = row["order_execution_time"]
        ttype = row["trade_type"]

        if ttype == "buy":
            open_lots[symbol].append([qty, price, ttime])

        elif ttype == "sell":
            remaining_to_sell = qty
            lots = open_lots[symbol]

            while remaining_to_sell > 0 and lots:
                lot_qty, buy_price, buy_time = lots[0]
                matched_qty = min(remaining_to_sell, lot_qty)

                profit_loss = (price - buy_price) * matched_qty
                total_amount_buy = buy_price * matched_qty
                total_amount_sell = price * matched_qty
                holding_duration = ttime - buy_time

                if profit_loss > 0:
                    result = "Profit"
                elif profit_loss < 0:
                    result = "Loss"
                else:
                    result = "Breakeven"

                matched_rows.append({
                    "symbol": symbol,
                    "matched_quantity": matched_qty,
                    "buy_price": buy_price,
                    "sell_price": price,
                    "profit_loss": round(profit_loss, 2),
                    "result": result,
                    "total_amount_buy": round(total_amount_buy, 2),
                    "total_amount_sell": round(total_amount_sell, 2),
                    "buy_time": buy_time,
                    "sell_time": ttime,
                    "holding_duration": str(holding_duration),
                })

                remaining_to_sell -= matched_qty
                lot_qty -= matched_qty

                if lot_qty <= 1e-9:
                    lots.popleft()
                else:
                    lots[0][0] = lot_qty

            if remaining_to_sell > 1e-9:
                # Sold more than we have a recorded buy for (short sale,
                # or the buy happened outside this dataset).
                unmatched_sells.append({
                    "symbol": symbol,
                    "unmatched_quantity": remaining_to_sell,
                    "sell_price": price,
                    "sell_time": ttime,
                })

    # Anything left in open_lots was bought but never sold (still held).
    open_positions = []
    for symbol, lots in open_lots.items():
        for lot_qty, buy_price, buy_time in lots:
            if lot_qty > 1e-9:
                open_positions.append({
                    "symbol": symbol,
                    "open_quantity": lot_qty,
                    "buy_price": buy_price,
                    "buy_time": buy_time,
                })

    return (
        pd.DataFrame(matched_rows),
        pd.DataFrame(unmatched_sells),
        pd.DataFrame(open_positions),
    )


def main():
    input_file = sys.argv[1] if len(sys.argv) > 1 else "combined.csv"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "trade_pnl.csv"

    df = load_trades(input_file)
    matched, unmatched_sells, open_positions = match_trades(df)

    matched.to_csv(output_file, index=False)
    print(f"Matched trades: {len(matched)} -> {output_file}")

    if not matched.empty:
        total_pnl = matched["profit_loss"].sum()
        wins = (matched["profit_loss"] > 0).sum()
        losses = (matched["profit_loss"] < 0).sum()
        print(f"\nTotal P/L: {round(total_pnl, 2)}")
        print(f"Winning trades: {wins} | Losing trades: {losses}")

    if not unmatched_sells.empty:
        unmatched_file = output_file.replace(".csv", "_unmatched_sells.csv")
        unmatched_sells.to_csv(unmatched_file, index=False)
        print(f"\nUnmatched sells (no buy found): {len(unmatched_sells)} -> {unmatched_file}")

    if not open_positions.empty:
        open_file = output_file.replace(".csv", "_open_positions.csv")
        open_positions.to_csv(open_file, index=False)
        print(f"Still-open positions (bought, not yet sold): {len(open_positions)} -> {open_file}")


if __name__ == "__main__":
    main()