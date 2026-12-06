from pathlib import Path
import sqlite3
import duckdb
import pandas as pd

db_path = Path("data/capstone.db")  # ubah jika pipeline.py membuat .duckdb/.sqlite atau lokasi lain
mappings = {
    "silver": Path("data/silver/silver.parquet"),
}

conn = duckdb.connect(str(db_path)) if db_path.suffix == ".duckdb" else sqlite3.connect(str(db_path))

print(f"{'Tabel SQL':<22} | {'Parquet':>10} | {'SQL':>10} | {'Cocok?':>7}")
print("-" * 58)

for table_name, pq_path in mappings.items():
    if not pq_path.exists():
        print(f"{table_name:<22} | {'NO FILE':>10} | {'-':>10} | {'TIDAK':>7}")
        continue
    pq_rows = len(pd.read_parquet(pq_path))
    sql_rows = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
    ok = "YA" if pq_rows == sql_rows else "TIDAK"
    print(f"{table_name:<22} | {pq_rows:>10} | {sql_rows:>10} | {ok:>7}")

conn.close()
