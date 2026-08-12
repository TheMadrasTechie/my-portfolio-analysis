# Trade CSV Combiner & P&L Matcher

Two small scripts for working with exported trade CSVs (e.g. Zerodha-style
tradebook exports) that all share the header:

```
symbol,isin,trade_date,exchange,segment,series,trade_type,auction,quantity,price,trade_id,order_id,order_execution_time,expiry_date
```

## 1. `combine_csvs.py` — merge all CSVs in a folder

Reads every `.csv` file inside a folder (e.g. `logs/`) and merges them into
one file.

**Usage:**
```bash
python combine_csvs.py logs combined.csv
```
- First argument: folder containing the CSVs (default: `logs`)
- Second argument: output file path (default: `combined.csv`)

**What it does:**
- Reads and concatenates every CSV in the folder.
- Adds a `source_file` column so you can trace which row came from which
  original file.
- Drops exact duplicate rows by default (useful if exports overlap in date
  range). Comment out that block in the script if you don't want this.

---

## 2. `match_trades.py` — match buys/sells and compute P&L

Reads the combined CSV and matches each `sell` to the earliest still-open
`buy` for the same symbol (FIFO — First In, First Out), the same way real
holdings are usually squared off.

**Usage:**
```bash
python match_trades.py combined.csv trade_pnl.csv
```
- First argument: input CSV (the combined file) (default: `combined.csv`)
- Second argument: output file for matched trades (default: `trade_pnl.csv`)

**Columns used from input:** `symbol, trade_type, quantity, price, order_execution_time`
(everything else in the row is ignored).

### How matching works
- All trades are sorted chronologically by `order_execution_time`.
- For each symbol, buys are queued up (oldest first).
- When a sell happens, it's matched against the oldest open buy(s) for that
  symbol. If the sell quantity is bigger than one buy lot, it's split
  across multiple buy lots (and produces multiple output rows).
- If a sell can't be fully matched to any recorded buy (e.g. you sold
  something bought outside this dataset, or shorted), the leftover
  quantity is logged separately as an **unmatched sell**.
- Any buy quantity that's never sold by the end of the data is logged
  separately as an **open position** (still held).

### Output columns (`trade_pnl.csv`)

| Column | Meaning |
|---|---|
| `symbol` | Instrument traded |
| `matched_quantity` | Quantity matched in this buy/sell pair |
| `buy_price` | Price at which this quantity was bought |
| `sell_price` | Price at which this quantity was sold |
| `profit_loss` | `(sell_price - buy_price) × matched_quantity` |
| `result` | `Profit`, `Loss`, or `Breakeven` — text version of `profit_loss` |
| `total_amount_buy` | Money spent on this matched quantity = `buy_price × matched_quantity` |
| `total_amount_sell` | Money received for this matched quantity = `sell_price × matched_quantity` |
| `buy_time` | When the matched buy happened |
| `sell_time` | When the matched sell happened |
| `holding_duration` | Time held = `sell_time - buy_time` |

Note: `total_amount_sell - total_amount_buy = profit_loss`.

### Extra output files (only created if relevant)
- `trade_pnl_unmatched_sells.csv` — sells with no matching buy found.
- `trade_pnl_open_positions.csv` — buys not yet sold (still open positions).

The console also prints a quick summary: total matched trades, total P&L,
and win/loss trade counts.

---

## Typical workflow
```bash
python combine_csvs.py logs combined.csv
python match_trades.py combined.csv trade_pnl.csv
```