from __future__ import annotations

import re
import warnings
import hashlib
from pathlib import Path

import pandas as pd


REPORT_FILE_PATTERN = re.compile(r"^(?P<code>\d{6})_(?P<company>.+)_(?P<year>\d{4})年度报告\.pdf$")


def load_report_metadata(data_dir: str | Path) -> pd.DataFrame:
    """扫描年度报告 PDF，并从文件名解析股票代码、公司简称和年份。"""
    data_path = Path(data_dir)
    rows: list[dict[str, object]] = []

    for pdf_path in sorted(data_path.glob("*.pdf")):
        match = REPORT_FILE_PATTERN.match(pdf_path.name)
        if match is None:
            warnings.warn(f"skip invalid annual report filename: {pdf_path.name}", stacklevel=2)
            continue

        rows.append(
            {
                "code": match.group("code"),
                "company": match.group("company"),
                "year": int(match.group("year")),
                "file_name": pdf_path.name,
                "file_path": str(pdf_path),
                "file_size": pdf_path.stat().st_size,
                "file_mtime": pdf_path.stat().st_mtime,
                "file_hash": calculate_file_hash(pdf_path),
            }
        )

    return pd.DataFrame(
        rows,
        columns=[
            "code",
            "company",
            "year",
            "file_name",
            "file_path",
            "file_size",
            "file_mtime",
            "file_hash",
        ],
    )


def calculate_file_hash(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """计算文件 SHA256 哈希，用于判断缓存是否仍然有效。"""
    digest = hashlib.sha256()
    with file_path.open("rb") as file:
        while chunk := file.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()
