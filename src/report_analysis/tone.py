from __future__ import annotations

from collections import Counter

import pandas as pd


POSITIVE_WORDS = {
    "增长",
    "提升",
    "改善",
    "优化",
    "突破",
    "领先",
    "稳定",
    "增强",
    "创新",
    "盈利",
    "收益",
    "发展",
    "成功",
    "优势",
    "提高",
    "扩大",
    "恢复",
    "增长率",
    "竞争力",
    "高质量",
}

NEGATIVE_WORDS = {
    "下降",
    "减少",
    "亏损",
    "下滑",
    "恶化",
    "压力",
    "损失",
    "减值",
    "违约",
    "处罚",
    "失败",
    "不利",
    "低迷",
    "困难",
    "不足",
    "拖累",
    "波动",
    "萎缩",
}

RISK_WORDS = {
    "风险",
    "不确定",
    "挑战",
    "竞争",
    "依赖",
    "诉讼",
    "担保",
    "债务",
    "波动",
    "减值",
    "监管",
    "合规",
    "安全",
    "压力",
    "影响",
}

UNCERTAINTY_WORDS = {
    "可能",
    "预计",
    "或许",
    "若",
    "如果",
    "尚未",
    "不确定",
    "预计",
    "估计",
    "预测",
    "潜在",
    "未来",
    "拟",
    "计划",
}


def analyze_tone(processed_df: pd.DataFrame) -> pd.DataFrame:
    """使用词典法计算每份年报的语调指标。"""
    rows = []
    for report in processed_df.to_dict("records"):
        counter = Counter(report["tokens"])
        total_words = report["total_words"]
        positive_count = _count_words(counter, POSITIVE_WORDS)
        negative_count = _count_words(counter, NEGATIVE_WORDS)
        risk_count = _count_words(counter, RISK_WORDS)
        uncertainty_count = _count_words(counter, UNCERTAINTY_WORDS)

        rows.append(
            {
                "code": report["code"],
                "company": report["company"],
                "year": report["year"],
                "total_words": total_words,
                "positive_count": positive_count,
                "negative_count": negative_count,
                "risk_count": risk_count,
                "uncertainty_count": uncertainty_count,
                "tone_score": _safe_ratio(positive_count - negative_count, total_words),
                "positive_ratio": _safe_ratio(positive_count, total_words),
                "negative_ratio": _safe_ratio(negative_count, total_words),
                "risk_ratio": _safe_ratio(risk_count, total_words),
                "uncertainty_ratio": _safe_ratio(uncertainty_count, total_words),
            }
        )
    return pd.DataFrame(rows)


def _count_words(counter: Counter[str], words: set[str]) -> int:
    return sum(counter[word] for word in words)


def _safe_ratio(numerator: int | float, denominator: int | float) -> float:
    if denominator == 0:
        return 0.0
    return numerator / denominator
