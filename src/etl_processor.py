import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Tuple
from pydantic import BaseModel, Field, ValidationError, field_validator
from rich.console import Console
from rich.table import Table

console = Console()


class EarthquakeRecord(BaseModel):
    tanggal: str = Field(alias="Tanggal")
    jam: str = Field(alias="Jam")
    datetime_utc: str = Field(alias="DateTime")
    magnitude: float = Field(alias="Magnitude", gt=0.0, le=10.0)
    kedalaman_km: float = Field(alias="Kedalaman")
    wilayah: str = Field(alias="Wilayah", min_length=3)
    potensi: str = Field(alias="Potensi")

    @field_validator("kedalaman_km", mode="before")
    @classmethod
    def parse_depth(cls, v):
        if isinstance(v, str):
            return float(v.lower().replace("km", "").strip())
        return float(v)


def validate_records(raw_items: list) -> Tuple[List[EarthquakeRecord], List[dict]]:
    valid_records = []
    invalid_records = []

    for idx, item in enumerate(raw_items):
        try:
            rec = EarthquakeRecord(**item)
            valid_records.append(rec)
        except (ValidationError, ValueError) as e:
            invalid_records.append({"index": idx, "error": str(e), "raw": item})

    return valid_records, invalid_records


def load_to_sqlite(records: List[EarthquakeRecord], db_path: Path) -> int:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS earthquakes (
            datetime_utc TEXT PRIMARY KEY,
            tanggal TEXT,
            jam TEXT,
            magnitude REAL,
            kedalaman_km REAL,
            wilayah TEXT,
            potensi TEXT,
            ingested_at TEXT
        )
    """)

    inserted = 0
    now_iso = datetime.now().isoformat(timespec="seconds")

    for r in records:
        cursor.execute("""
            INSERT OR IGNORE INTO earthquakes
            (datetime_utc, tanggal, jam, magnitude, kedalaman_km, wilayah, potensi, ingested_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            r.datetime_utc, r.tanggal, r.jam,
            r.magnitude, r.kedalaman_km, r.wilayah, r.potensi, now_iso
        ))
        if cursor.rowcount > 0:
            inserted += 1

    conn.commit()
    conn.close()
    return inserted


def load_to_mysql(valid_records) -> int:
    import os
    import pymysql
    from dotenv import load_dotenv

    load_dotenv()
    conn = pymysql.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "pyps_etl_dw"),
        charset="utf8mb4",
        autocommit=False,
    )
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS bmkg_earthquakes (
            datetime_utc VARCHAR(64) PRIMARY KEY,
            magnitude DOUBLE NOT NULL,
            kedalaman_km DOUBLE NOT NULL,
            wilayah VARCHAR(255) NOT NULL,
            koordinat VARCHAR(100),
            potensi VARCHAR(255)
        )
    ''')
    inserted = 0
    for rec in valid_records:
        cur.execute('''
            INSERT IGNORE INTO bmkg_earthquakes
            (datetime_utc, magnitude, kedalaman_km, wilayah, koordinat, potensi)
            VALUES (%s, %s, %s, %s, %s, %s)
        ''', (
            rec.datetime_utc,
            rec.magnitude,
            rec.kedalaman_km,
            rec.wilayah,
            getattr(rec, "koordinat", ""),
            getattr(rec, "potensi", ""),
        ))
        inserted += cur.rowcount
    conn.commit()
    conn.close()
    return inserted

def main():
    if len(sys.argv) < 3:
        console.print("[bold red]Usage:[/bold red] python etl_processor.py <raw_json_path> <sqlite_db_path>")
        sys.exit(2)

    raw_path = Path(sys.argv[1])
    db_path = Path(sys.argv[2])

    if not raw_path.exists():
        console.print(f"[bold red][ERROR][/bold red] File mentah tidak ditemukan: {raw_path}")
        sys.exit(1)

    with open(raw_path, "r", encoding="utf-8-sig") as f:
        payload = json.load(f)

    raw_quakes = payload.get("Infogempa", {}).get("gempa", [])
    if not raw_quakes:
        console.print("[bold red][ERROR][/bold red] Struktur JSON BMKG kosong atau tidak sesuai.")
        sys.exit(1)

    valid_records, invalid_records = validate_records(raw_quakes)
        import os
    from dotenv import load_dotenv
    load_dotenv()
    db_backend = os.getenv("DB_BACKEND", "sqlite").lower()
    if db_backend == "mysql":
        new_rows = load_to_mysql(valid_records)
        target_label = f"MySQL ({os.getenv('MYSQL_HOST', '127.0.0.1')}/{os.getenv('MYSQL_DATABASE', 'pyps_etl_dw')})"
    else:
        new_rows = load_to_sqlite(valid_records, db_path)
        target_label = str(db_path)

    table = Table(title="PyPS-ETL Data Quality & Ingestion Report")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Total Raw Records", str(len(raw_quakes)))
    table.add_row("Passed Schema Validation (Pydantic)", str(len(valid_records)))
    table.add_row("Failed Quality Check", str(len(invalid_records)))
    table.add_row("New Rows Inserted to SQLite", str(new_rows))
    table.add_row("Target Database", target_label)
    console.print(table)

    preview = Table(title="Top 5 Validated Records Preview")
    preview.add_column("DateTime (UTC)", style="white")
    preview.add_column("Mag", style="yellow")
    preview.add_column("Depth (km)", style="magenta")
    preview.add_column("Wilayah", style="cyan")

    for rec in valid_records[:5]:
        preview.add_row(rec.datetime_utc, str(rec.magnitude), str(rec.kedalaman_km), rec.wilayah)
    console.print(preview)

    if len(invalid_records) > (len(raw_quakes) * 0.2):
        console.print("[bold red][FAIL][/bold red] Ambang batas kualitas data terlampaui!")
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()


