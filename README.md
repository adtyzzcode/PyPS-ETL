# PyPS-ETL: Automated Local-to-Cloud Data Engineering Pipeline

Pipeline ETL lintas-bahasa menggunakan PowerShell sebagai orkestrator dan Python (Pydantic + SQLite) untuk validasi kualitas data.

## Arsitektur
- Extract (PowerShell): Mengambil payload JSON dari BMKG Open Data API (gempaterkini.json) dan menyimpan arsip mentah di data/raw/.
- Data Quality Gate (Python + Pydantic): Validasi tipe data, pembersihan satuan kedalaman, dan pengecekan exit code (0).
- Load & Deduplication (SQLite): Penyimpanan idempoten berbasis DateTime UTC sebagai Primary Key.
- Testing & Scheduling: Unit test dengan pytest dan otomatisasi jadwal harian via Windows Task Scheduler.

## Terminal Preview
![PyPS-ETL Demo](assets/demo.png)

