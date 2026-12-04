"""Safe parsing of uploaded CSV / Excel files into a DataFrame of strings.

Validation is done on file contents, not just the extension:
  * .xlsx must be a ZIP container holding an Excel workbook, and its
    uncompressed size is bounded before openpyxl touches it (zip bombs).
  * .csv must decode as text (UTF-8 or Windows-1256, common for Arabic
    exports) and contain no NUL bytes.
Everything is read as text first; type inference happens in profiling.py.
"""

import csv
import io
import zipfile
from dataclasses import dataclass

import pandas as pd

from app.core.errors import AppError

MAX_XLSX_UNCOMPRESSED = 150 * 1024 * 1024


class UploadRejected(AppError):
    status_code = 422
    code = "upload_rejected"


@dataclass
class ParsedFile:
    frame: pd.DataFrame
    file_format: str
    encoding: str | None
    sheet_name: str | None
    notes: list[str]


def detect_format(filename: str, data: bytes) -> str:
    name = filename.lower().strip()
    if not data:
        raise UploadRejected("The file is empty.", code="file_empty")
    if name.endswith(".xlsx"):
        if not data.startswith(b"PK\x03\x04"):
            raise UploadRejected("This file is not a valid Excel (.xlsx) workbook.", code="file_content_mismatch")
        return "xlsx"
    if name.endswith(".csv"):
        if data.startswith(b"PK\x03\x04") or b"\x00" in data[:65536]:
            raise UploadRejected("This file does not look like a CSV text file.", code="file_content_mismatch")
        return "csv"
    if name.endswith(".xls"):
        raise UploadRejected("Old .xls files are not supported. Save the file as .xlsx or .csv.", code="file_type_unsupported")
    raise UploadRejected("Only .csv and .xlsx files are supported.", code="file_type_unsupported")


def _decode(data: bytes) -> tuple[str, str]:
    for encoding in ("utf-8-sig", "cp1256"):
        try:
            return data.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    raise UploadRejected("The CSV file's text encoding could not be read. Save it as UTF-8.", code="file_encoding_unsupported")


def _read_csv(data: bytes) -> ParsedFile:
    text, encoding = _decode(data)
    sample = text[:20000]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        sep = dialect.delimiter
    except csv.Error:
        sep = ","
    try:
        frame = pd.read_csv(
            io.StringIO(text),
            sep=sep,
            dtype=str,
            keep_default_na=False,
            na_values=[""],
            skip_blank_lines=True,
            on_bad_lines="error",
        )
    except (pd.errors.ParserError, ValueError) as exc:
        raise UploadRejected(
            "The CSV file could not be parsed: rows have inconsistent columns.", code="file_parse_failed"
        ) from exc
    notes = [] if encoding == "utf-8-sig" else ["File was decoded as Windows-1256 (Arabic)."]
    return ParsedFile(frame=frame, file_format="csv", encoding=encoding, sheet_name=None, notes=notes)


def _read_xlsx(data: bytes) -> ParsedFile:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = zf.namelist()
            if "xl/workbook.xml" not in names:
                raise UploadRejected("This file is not a valid Excel (.xlsx) workbook.", code="file_content_mismatch")
            if any(n.lower().endswith("vbaproject.bin") for n in names):
                raise UploadRejected("Workbooks containing macros are not accepted.", code="file_has_macros")
            if sum(info.file_size for info in zf.infolist()) > MAX_XLSX_UNCOMPRESSED:
                raise UploadRejected("The workbook is too large when uncompressed.", code="file_too_large")
    except zipfile.BadZipFile as exc:
        raise UploadRejected("This file is not a valid Excel (.xlsx) workbook.", code="file_content_mismatch") from exc

    try:
        workbook = pd.ExcelFile(io.BytesIO(data), engine="openpyxl")
        sheet = workbook.sheet_names[0]
        frame = pd.read_excel(workbook, sheet_name=sheet, dtype=str, keep_default_na=False, na_values=[""])
    except Exception as exc:  # noqa: BLE001 - openpyxl raises many types for corrupt files
        raise UploadRejected("The Excel file could not be read.", code="file_parse_failed") from exc
    notes = []
    if len(workbook.sheet_names) > 1:
        notes.append(f"Only the first sheet ('{sheet}') was read; the workbook has {len(workbook.sheet_names)} sheets.")
    return ParsedFile(frame=frame, file_format="xlsx", encoding=None, sheet_name=sheet, notes=notes)


def parse_upload(filename: str, data: bytes, *, max_rows: int, max_columns: int) -> ParsedFile:
    fmt = detect_format(filename, data)
    parsed = _read_csv(data) if fmt == "csv" else _read_xlsx(data)
    frame = parsed.frame

    # Drop fully empty rows/columns that spreadsheets often carry.
    frame = frame.dropna(how="all")
    frame = frame.loc[:, ~(frame.columns.astype(str).str.startswith("Unnamed:") & frame.isna().all())]
    frame.columns = [clean_header(c, i) for i, c in enumerate(frame.columns)]
    if len(set(frame.columns)) != len(frame.columns):
        frame.columns = _dedupe(list(frame.columns))
        parsed.notes.append("Some column names were repeated; numbers were added to make them unique.")

    if frame.shape[1] == 0 or frame.shape[0] == 0:
        raise UploadRejected("The file has no data rows.", code="file_no_rows")
    if frame.shape[1] > max_columns:
        raise UploadRejected(
            f"The file has {frame.shape[1]} columns; the limit is {max_columns}.",
            code="too_many_columns",
            details={"limit": max_columns},
        )
    if frame.shape[0] > max_rows:
        raise UploadRejected(
            f"The file has {frame.shape[0]:,} rows; the limit is {max_rows:,}.", code="too_many_rows", details={"limit": max_rows}
        )
    parsed.frame = frame.reset_index(drop=True)
    return parsed


def clean_header(value: object, index: int) -> str:
    text = " ".join(str(value).replace("﻿", "").split())[:120]
    if not text or text.startswith("Unnamed:"):
        return f"column_{index + 1}"
    return text


def _dedupe(names: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out = []
    for name in names:
        if name in seen:
            seen[name] += 1
            out.append(f"{name} ({seen[name]})")
        else:
            seen[name] = 1
            out.append(name)
    return out
