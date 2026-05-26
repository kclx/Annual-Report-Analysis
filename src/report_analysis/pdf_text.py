from __future__ import annotations

from pathlib import Path

import pandas as pd
from pypdf import PdfReader
from tqdm import tqdm


def extract_pdf_text(pdf_path: str | Path) -> tuple[str, int]:
    """提取单个 PDF 的全文，并返回文本内容和页数。"""
    reader = PdfReader(str(pdf_path))
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return "\n".join(pages), len(reader.pages)


def add_pdf_text(metadata_df: pd.DataFrame, min_text_chars: int = 10_000) -> pd.DataFrame:
    """为元数据表补充原始文本、页数和文本质量标记。"""
    rows = []
    for row in tqdm(metadata_df.to_dict("records"), desc="Extracting PDF text"):
        text, page_count = extract_pdf_text(row["file_path"])
        text_length = len(text)
        rows.append(
            {
                **row,
                "page_count": page_count,
                "raw_text": text,
                "text_length": text_length,
                "low_text_quality": text_length < min_text_chars,
            }
        )
    return pd.DataFrame(rows)
