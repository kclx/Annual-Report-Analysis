from __future__ import annotations

from collections import Counter

import pandas as pd


def overall_word_frequency(processed_df: pd.DataFrame, top_n: int | None = None) -> pd.DataFrame:
    """统计全部年报语料的整体词频。"""
    counter: Counter[str] = Counter()
    for tokens in processed_df["tokens"]:
        counter.update(tokens)

    rows = [{"word": word, "count": count} for word, count in counter.most_common(top_n)]
    result = pd.DataFrame(rows, columns=["word", "count"])
    if not result.empty:
        result["frequency"] = result["count"] / result["count"].sum()
    return result


def company_word_frequency(processed_df: pd.DataFrame, top_n: int = 30) -> pd.DataFrame:
    """统计每家公司年报中的高频词。"""
    rows = []
    for report in processed_df.to_dict("records"):
        counter = Counter(report["tokens"])
        total = sum(counter.values())
        for word, count in counter.most_common(top_n):
            rows.append(
                {
                    "code": report["code"],
                    "company": report["company"],
                    "year": report["year"],
                    "word": word,
                    "count": count,
                    "frequency": 0 if total == 0 else count / total,
                }
            )
    return pd.DataFrame(rows, columns=["code", "company", "year", "word", "count", "frequency"])
