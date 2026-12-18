import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from etl_processor import validate_records, load_to_sqlite


def test_validate_records_mixed_quality():
    sample_data = [
        {
            "Tanggal": "18 Des 2026",
            "Jam": "14:06:49 WIB",
            "DateTime": "2026-12-18T07:06:49+00:00",
            "Magnitude": "6.8",
            "Kedalaman": "98 km",
            "Wilayah": "102 km BaratLaut SABURAIJUA-NTT",
            "Potensi": "Tidak berpotensi tsunami",
        },
        {
            "Tanggal": "18 Des 2026",
            "Jam": "15:00:00 WIB",
            "DateTime": "2026-12-18T08:00:00+00:00",
            "Magnitude": "-2.5",  # Invalid: magnitudo negatif
            "Kedalaman": "10 km",
            "Wilayah": "Lokasi Uji Coba",
            "Potensi": "Tidak berpotensi tsunami",
        },
    ]

    valid, invalid = validate_records(sample_data)
    assert len(valid) == 1
    assert len(invalid) == 1
    assert valid[0].kedalaman_km == 98.0


def test_sqlite_deduplication(tmp_path):
    sample_data = [
        {
            "Tanggal": "18 Des 2026",
            "Jam": "14:06:49 WIB",
            "DateTime": "2026-12-18T07:06:49+00:00",
            "Magnitude": "6.8",
            "Kedalaman": "98 km",
            "Wilayah": "102 km BaratLaut SABURAIJUA-NTT",
            "Potensi": "Tidak berpotensi tsunami",
        }
    ]
    valid, _ = validate_records(sample_data)
    db_file = tmp_path / "test_quakes.db"

    first_insert = load_to_sqlite(valid, db_file)
    second_insert = load_to_sqlite(valid, db_file)

    assert first_insert == 1
    assert second_insert == 0  # Deduplikasi PRIMARY KEY mencegah duplikat
