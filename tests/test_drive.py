import unittest
from unittest.mock import patch

from drive_data_analyst.drive import (
    DriveFileMetadata,
    LocalDriveBackend,
    ReadOnlyDriveConnector,
    parse_drive_file_id,
    read_source,
)
from drive_data_analyst.errors import DatasetLimitError, SourceError, UnauthorizedAccessError

from .helpers import FIXTURES, fixture_bytes


class DriveContractTests(unittest.TestCase):
    def setUp(self):
        self.connector = ReadOnlyDriveConnector(LocalDriveBackend(FIXTURES))

    def test_parse_drive_file_url(self):
        self.assertEqual(
            parse_drive_file_id("https://drive.google.com/file/d/abc_123/view?usp=sharing"),
            "abc_123",
        )

    def test_parse_drive_open_url(self):
        self.assertEqual(parse_drive_file_id("https://drive.google.com/open?id=abc-123"), "abc-123")

    def test_parse_raw_file_id(self):
        self.assertEqual(parse_drive_file_id("abc_123"), "abc_123")

    def test_non_drive_url_is_rejected(self):
        with self.assertRaises(SourceError):
            parse_drive_file_id("https://example.com/file/d/abc/view")

    def test_drive_url_without_id_is_rejected(self):
        with self.assertRaises(SourceError):
            parse_drive_file_id("https://drive.google.com/")

    def test_metadata_is_available_through_read_only_contract(self):
        metadata = self.connector.call_tool("get_file_metadata", {"file_id": "sales"})
        self.assertIsInstance(metadata, DriveFileMetadata)
        self.assertEqual(metadata.file_id, "sales")

    def test_download_is_available_through_read_only_contract(self):
        content = self.connector.call_tool("download_file_content", {"file_id": "sales"})
        self.assertEqual(content, fixture_bytes("sales.csv"))

    def test_write_tools_are_rejected(self):
        for tool in ("create_file", "update_file", "delete_file"):
            with self.subTest(tool=tool):
                with self.assertRaises(UnauthorizedAccessError):
                    self.connector.call_tool(tool, {"file_id": "sales"})

    def test_direct_write_methods_are_rejected(self):
        with self.assertRaises(UnauthorizedAccessError):
            self.connector.update_file(file_id="sales")

    def test_metadata_size_limit_is_enforced(self):
        with patch("drive_data_analyst.drive.MAX_CSV_BYTES", 10):
            with self.assertRaises(DatasetLimitError):
                self.connector.get_file_metadata("sales")

    def test_non_csv_mime_type_is_rejected(self):
        class TextBackend(LocalDriveBackend):
            def get_file_metadata(self, file_id):
                return DriveFileMetadata(file_id, "notes.txt", "text/plain", 10)

        connector = ReadOnlyDriveConnector(TextBackend(FIXTURES))
        with self.assertRaises(SourceError):
            connector.get_file_metadata("sales")

    def test_metadata_size_mismatch_is_rejected(self):
        class WrongSizeBackend(LocalDriveBackend):
            def get_file_metadata(self, file_id):
                metadata = super().get_file_metadata(file_id)
                return DriveFileMetadata(metadata.file_id, metadata.name, metadata.mime_type, 1)

        connector = ReadOnlyDriveConnector(WrongSizeBackend(FIXTURES))
        with self.assertRaises(SourceError):
            connector.download_file_content("sales")

    def test_drive_source_requires_connector(self):
        with self.assertRaises(SourceError):
            read_source("sales")

    def test_local_text_file_is_rejected(self):
        with self.assertRaises(SourceError):
            read_source(str(FIXTURES / "not_csv.txt"))

    def test_missing_local_csv_is_rejected(self):
        with self.assertRaises(SourceError):
            read_source(str(FIXTURES / "missing.csv"))

    def test_synthetic_drive_source_reads_fixture(self):
        source = read_source("sales", self.connector)
        self.assertEqual(source.file_id, "sales")
        self.assertEqual(source.content, fixture_bytes("sales.csv"))


if __name__ == "__main__":
    unittest.main()
