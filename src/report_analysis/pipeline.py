from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .frequency import company_word_frequency, overall_word_frequency
from .loader import load_report_metadata
from .ml import cluster_reports
from .pdf_text import add_pdf_text
from .preprocess import add_processed_text
from .tone import analyze_tone


@dataclass(frozen=True)
class AnalysisResult:
    metadata_df: pd.DataFrame
    processed_df: pd.DataFrame
    word_frequency_df: pd.DataFrame
    company_word_frequency_df: pd.DataFrame
    sentiment_df: pd.DataFrame
    cluster_df: pd.DataFrame
    cluster_terms_df: pd.DataFrame
    cluster_evaluation_df: pd.DataFrame


def run_analysis(
    data_dir: str | Path,
    output_dir: str | Path,
    *,
    min_text_chars: int = 10_000,
    top_words: int = 100,
    company_top_words: int = 30,
    max_features: int = 1_000,
    n_clusters: int | None = None,
    max_k: int = 8,
    save_outputs: bool = True,
) -> AnalysisResult:
    """运行完整年报文本分析流程。

    参数里的 output_dir 作为 data 根目录使用，函数会在其中按用途写入：
    intermediate/ 中间文本文件，results/ 统计结果文件。
    """
    output_path = Path(output_dir)
    cache_path = output_path / "intermediate" / "processed_report_texts.csv"

    metadata_df = load_report_metadata(data_dir)
    processed_df = _load_processed_cache(metadata_df, cache_path)
    if processed_df is None:
        print("未命中缓存，开始提取 PDF 文本并分词。")
        text_df = add_pdf_text(metadata_df, min_text_chars=min_text_chars)
        processed_df = add_processed_text(text_df)
    else:
        print(f"已命中缓存：{cache_path}")
    word_frequency_df = overall_word_frequency(processed_df, top_n=top_words)
    company_word_frequency_df = company_word_frequency(processed_df, top_n=company_top_words)
    sentiment_df = analyze_tone(processed_df)
    cluster_df, cluster_terms_df, cluster_evaluation_df = cluster_reports(
        processed_df,
        max_features=max_features,
        n_clusters=n_clusters,
        max_k=max_k,
    )

    result = AnalysisResult(
        metadata_df=_metadata_output(processed_df),
        processed_df=processed_df,
        word_frequency_df=word_frequency_df,
        company_word_frequency_df=company_word_frequency_df,
        sentiment_df=sentiment_df,
        cluster_df=cluster_df,
        cluster_terms_df=cluster_terms_df,
        cluster_evaluation_df=cluster_evaluation_df,
    )

    if save_outputs:
        save_analysis_outputs(result, output_path)

    return result


def save_analysis_outputs(result: AnalysisResult, output_dir: str | Path) -> None:
    """保存所有中间结果和最终表格，文件名直接体现用途。"""
    data_path = Path(output_dir)
    intermediate_path = data_path / "intermediate"
    results_path = data_path / "results"
    intermediate_path.mkdir(parents=True, exist_ok=True)
    results_path.mkdir(parents=True, exist_ok=True)

    intermediate_columns = [
        "code",
        "company",
        "year",
        "file_name",
        "file_path",
        "file_size",
        "file_mtime",
        "file_hash",
        "page_count",
        "text_length",
        "low_text_quality",
        "clean_text",
        "tokenized_text",
        "total_words",
    ]
    result.processed_df[intermediate_columns].to_csv(
        intermediate_path / "processed_report_texts.csv",
        index=False,
        encoding="utf-8-sig",
    )

    result.metadata_df.to_csv(results_path / "report_metadata.csv", index=False, encoding="utf-8-sig")
    result.word_frequency_df.to_csv(results_path / "word_frequency.csv", index=False, encoding="utf-8-sig")
    result.company_word_frequency_df.to_csv(
        results_path / "company_word_frequency.csv",
        index=False,
        encoding="utf-8-sig",
    )
    result.sentiment_df.to_csv(results_path / "sentiment_scores.csv", index=False, encoding="utf-8-sig")
    result.cluster_df.to_csv(results_path / "cluster_results.csv", index=False, encoding="utf-8-sig")
    result.cluster_terms_df.to_csv(results_path / "cluster_top_terms.csv", index=False, encoding="utf-8-sig")
    result.cluster_evaluation_df.to_csv(
        results_path / "cluster_elbow_evaluation.csv",
        index=False,
        encoding="utf-8-sig",
    )


def _metadata_output(processed_df: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "code",
        "company",
        "year",
        "file_name",
        "file_path",
        "file_size",
        "file_mtime",
        "file_hash",
        "page_count",
        "text_length",
        "total_words",
        "low_text_quality",
    ]
    return processed_df[columns].copy()


def _load_processed_cache(metadata_df: pd.DataFrame, cache_path: Path) -> pd.DataFrame | None:
    """如果 PDF 文件未变化，则复用已清洗和分词的中间文件缓存。"""
    if not cache_path.exists():
        return None

    cached_df = pd.read_csv(cache_path)
    required_columns = {
        "code",
        "file_name",
        "file_hash",
        "clean_text",
        "tokenized_text",
        "total_words",
    }
    if not required_columns.issubset(cached_df.columns):
        return None

    current_keys = metadata_df[["code", "file_name", "file_hash"]].sort_values(
        ["code", "file_name"],
    ).astype(str)
    cached_keys = cached_df[["code", "file_name", "file_hash"]].sort_values(
        ["code", "file_name"],
    ).astype(str)
    if not current_keys.reset_index(drop=True).equals(cached_keys.reset_index(drop=True)):
        return None

    cached_df["tokens"] = cached_df["tokenized_text"].fillna("").apply(lambda value: str(value).split())
    return cached_df
