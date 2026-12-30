MAX_CSV_BYTES = 5 * 1024 * 1024
MAX_CSV_ROWS = 100_000
CSV_MIME_TYPES = frozenset({"text/csv", "application/vnd.ms-excel", "application/csv"})
READ_ONLY_DRIVE_TOOLS = frozenset({"get_file_metadata", "download_file_content"})
