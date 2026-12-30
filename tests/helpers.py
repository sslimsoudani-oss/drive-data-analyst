from pathlib import Path

from drive_data_analyst.csv_tools import Dataset, load_csv

FIXTURES = Path(__file__).parent / "fixtures"


def fixture_bytes(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def fixture_dataset(name: str = "sales.csv") -> Dataset:
    return load_csv(fixture_bytes(name), file_id=name, name=name, source_uri=str(FIXTURES / name))
