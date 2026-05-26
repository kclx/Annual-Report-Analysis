from __future__ import annotations

import re

import jieba
import pandas as pd


USER_WORDS = (
    "集成电路",
    "半导体",
    "人工智能",
    "物联网",
    "供应链",
    "晶圆",
    "封装测试",
    "功率器件",
    "模拟芯片",
    "数字芯片",
    "存储芯片",
    "芯片设计",
    "研发投入",
    "技术创新",
    "市场竞争",
)

DEFAULT_STOPWORDS = {
    "公司",
    "本公司",
    "报告",
    "年度",
    "年度报告",
    "股份",
    "有限",
    "有限公司",
    "股东",
    "董事",
    "监事",
    "高级",
    "管理",
    "人员",
    "情况",
    "相关",
    "进行",
    "主要",
    "以及",
    "其中",
    "根据",
    "关于",
    "报告期",
    "期内",
    "如下",
    "详见",
    "适用",
    "不适用",
    "人民币",
    "单位",
    "万元",
    "亿元",
    "千元",
    "第",
    "节",
    "年",
    "月",
    "日",
    "一",
    "二",
    "三",
    "四",
    "五",
    "六",
    "七",
    "八",
    "九",
    "十",
    "其他",
    "说明",
    "金额",
    "项目",
    "资产",
    "负债",
    "所有者",
    "投资",
    "价值",
    "变动",
    "控制",
    "收益",
    "现金",
    "计提",
    "承诺",
    "损益",
    "损失",
    "交易",
    "权益",
    "坏账",
    "计量",
    "金融资产",
    "合并",
    "会计",
    "支付",
    "子公司",
    "应收",
    "应付",
    "租赁",
    "合同",
    "股权",
    "减值",
    "股票",
    "长期",
    "短期",
    "费用",
    "当期",
    "活动",
    "增加",
    "减少",
    "资金",
    "成本",
    "收入",
    "利润",
    "净利润",
    "总额",
    "税费",
    "摊销",
    "折旧",
    "负债表",
    "利润表",
    "现金流量",
    "财务报表",
    "科目",
    "期权",
    "摊余",
    "所得税",
    "期末余额",
    "期初余额",
    "营业",
    "准备",
    "确认",
    "本期",
    "上期",
    "期初",
    "期末",
    "合计",
    "币种",
    "公允",
    "账面",
    "计入",
    "按照",
    "披露",
    "发生",
    "通过",
    "事项",
    "本人",
    "实际",
    "重要",
    "重大",
    "信息",
    "确定",
    "余额",
    "比例",
    "取得",
    "存在",
    "是否",
    "如下",
    "可以",
    "包括",
    "由于",
    "对于",
    "有关",
    "形成",
    "导致",
    "上述",
    "分别",
    "产生",
    "持有",
    "原因",
    "履行",
    "条件",
    "处置",
    "应收款",
    "依据",
    "资本",
    "信用",
    "金融",
    "上市公司",
    "使用",
    "作为",
    "调整",
    "部分",
    "及其",
    "同时",
    "投资者",
    "合伙",
    "处理",
    "存货",
    "或者",
    "上市",
    "方法",
    "递延",
    "议案",
    "规定",
    "激励",
    "董事会",
    "发行",
    "综合",
    "组合",
    "提供",
    "薪酬",
    "审计",
    "企业",
    "微电子",
    "科技",
    "上海",
    "苏州",
    "无锡",
    "杭州",
    "广州",
    "江苏",
}

_JIEBA_INITIALIZED = False


def clean_text(text: str) -> str:
    """清洗年报文本，尽量保留中文主体内容。"""
    text = re.sub(r"\d+\s*/\s*\d+", " ", text)
    text = re.sub(r"[A-Za-z0-9_]+", " ", text)
    text = re.sub(r"[^\u4e00-\u9fff]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tokenize_text(text: str, stopwords: set[str] | None = None) -> list[str]:
    """对中文文本分词，并过滤短词和低信息词。"""
    _ensure_jieba_user_words()
    stopword_set = DEFAULT_STOPWORDS if stopwords is None else DEFAULT_STOPWORDS | stopwords
    tokens = []
    for token in jieba.lcut(text):
        token = token.strip()
        if len(token) < 2:
            continue
        if token in stopword_set:
            continue
        tokens.append(token)
    return tokens


def _ensure_jieba_user_words() -> None:
    global _JIEBA_INITIALIZED
    if _JIEBA_INITIALIZED:
        return
    for word in USER_WORDS:
        jieba.add_word(word)
    _JIEBA_INITIALIZED = True


def add_processed_text(text_df: pd.DataFrame, stopwords: set[str] | None = None) -> pd.DataFrame:
    """为年报文本表补充清洗文本、分词结果和词数。"""
    rows = []
    for row in text_df.to_dict("records"):
        cleaned_text = clean_text(row["raw_text"])
        tokens = tokenize_text(cleaned_text, stopwords=stopwords)
        rows.append(
            {
                **row,
                "clean_text": cleaned_text,
                "tokens": tokens,
                "tokenized_text": " ".join(tokens),
                "total_words": len(tokens),
            }
        )
    return pd.DataFrame(rows)
