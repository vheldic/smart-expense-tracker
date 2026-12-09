"""Parsing-Adapter: liest Importdateien (CSV/XLSX) nach Format-Mapping in `formats/*.json`."""
from expense_tracker.adapters.outbound.parsing.mapped_file_parser import MAX_DATA_ROWS, MappedFileParser

__all__ = ["MAX_DATA_ROWS", "MappedFileParser"]
