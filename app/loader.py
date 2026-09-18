import pandas as pd
import io
import csv
import logging

logger = logging.getLogger(__name__)

SUPPORTED_ENCODINGS = ["utf-8", "latin-1", "cp1252", "utf-16"]


def detect_delimiter(content: str) -> str:

    try:
        dialect = csv.Sniffer().sniff(content[:2048])
        return dialect.delimiter
    except Exception:
        return ","


def load_csv(file_bytes: bytes, filename: str = "file.csv") -> pd.DataFrame:

    content = None
    used_encoding = "utf-8"

    for encoding in SUPPORTED_ENCODINGS:
        try:
            content = file_bytes.decode(encoding)
            used_encoding = encoding
            break
        except UnicodeDecodeError:
            continue

    if content is None:
        raise ValueError("Could not decode file with any supported encoding.")

    delimiter = detect_delimiter(content)
    logger.info(f"Loading '{filename}' | encoding={used_encoding} | delimiter='{delimiter}'")

    df = pd.read_csv(io.StringIO(content), delimiter=delimiter, low_memory=False)

    if df.empty:
        raise ValueError("CSV file is empty or has no data rows.")

    logger.info(f"Loaded {len(df)} rows x {len(df.columns)} columns")
    return df
