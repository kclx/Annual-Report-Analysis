# 年报文本分析项目

本项目用于完成“下载 20-30 份上市公司年度报告，并进行文本分析、词频统计、语调分析和机器学习分析”的课程任务。当前样本为 20 份半导体和集成电路相关上市公司年报。

## 1. 项目内容

项目包含三部分：

- 爬虫模块：根据股票代码从上交所搜索并下载完整年度报告 PDF。
- 文本分析模块：提取 PDF 文本、清洗分词、词频统计、语调分析、TF-IDF 聚类。
- Jupyter Notebook：调用分析模块、生成图表、保存结果和生成 Markdown 报告。

## 2. 目录结构

```text
.
├── data/
│   ├── source/          # 股票代码和爬虫分析记录
│   ├── reports/         # 原始年度报告 PDF
│   ├── intermediate/    # 清洗和分词后的中间缓存
│   ├── results/         # CSV 结果表
│   ├── figures/         # 分析图表
│   └── report/          # Markdown 分析报告
├── notebooks/
│   └── annual_report_analysis.ipynb
├── src/
│   ├── spider/          # 年报下载爬虫
│   └── report_analysis/ # 文本分析核心代码
├── pyproject.toml
└── uv.lock
```

## 3. 环境准备

本项目使用 `uv` 管理 Python 环境和依赖。

安装依赖：

```bash
uv sync
```

如果需要手动补依赖，可执行：

```bash
uv add jupyterlab ipykernel jieba scikit-learn matplotlib seaborn wordcloud pandas pypdf tqdm requests
```

## 4. 如何运行分析

推荐使用 Jupyter Notebook：

```bash
uv run jupyter lab
```

然后打开：

```text
notebooks/annual_report_analysis.ipynb
```

从上到下运行全部 cell。Notebook 会自动读取：

```text
data/reports/*.pdf
```

并生成：

```text
data/intermediate/processed_report_texts.csv
data/results/*.csv
data/figures/*.png
data/report/annual_report_analysis_report.md
```

也可以直接命令行执行 Notebook：

```bash
cd notebooks
uv run jupyter nbconvert --to notebook --execute annual_report_analysis.ipynb --output annual_report_analysis.executed.ipynb --output-dir /tmp
```

## 5. 缓存说明

PDF 文本提取较慢。项目会把清洗和分词后的中间结果保存到：

```text
data/intermediate/processed_report_texts.csv
```

缓存使用 `文件名 + SHA256 哈希` 判断是否有效。如果 PDF 内容未变化，后续运行会直接读取缓存，不会重复解析 PDF。

## 6. 输出结果说明

主要结果文件：

- `data/results/report_metadata.csv`：年报元数据和文本质量检查结果。
- `data/results/word_frequency.csv`：整体词频结果。
- `data/results/company_word_frequency.csv`：公司级词频结果。
- `data/results/sentiment_scores.csv`：语调分析结果。
- `data/results/cluster_elbow_evaluation.csv`：肘部法选择聚类数量的结果。
- `data/results/cluster_results.csv`：KMeans 聚类和 PCA 坐标结果。
- `data/results/cluster_top_terms.csv`：每个聚类的关键词解释。

主要图表：

- `data/figures/top_words.png`：Top 20 高频词。
- `data/figures/wordcloud.png`：Top 20 高频词词云。
- `data/figures/tone_score_rank.png`：年报语调得分排序。
- `data/figures/risk_ratio_rank.png`：风险词占比 Top 10。
- `data/figures/elbow_method.png`：肘部法选择最佳 k。
- `data/figures/cluster_size.png`：每个聚类包含的年报数量。
- `data/figures/cluster_pca.png`：TF-IDF 聚类结果二维投影。

最终报告：

```text
data/report/annual_report_analysis_report.md
```

报告中已经插入图表，并解释每张图的含义、算法原理和金融分析意义。

## 7. 如何重新下载年报

股票代码放在：

```text
data/source/codes.txt
```

一行一个 6 位股票代码。爬虫示例入口：

```bash
uv run python src/spider/example_run.py
```

下载结果会保存到：

```text
data/reports/
```

注意：爬虫当前针对上交所搜索接口，主要适用于上交所上市公司。下载后请确认文件名符合：

```text
股票代码_公司简称_年份年度报告.pdf
```

## 8. 分析方法概览

- 词频统计：观察年报文本中反复出现的业务主题。
- 词典法语调分析：统计积极词、消极词、风险词和不确定性词。
- TF-IDF：衡量词语对某份年报的区分度。
- KMeans：根据文本向量相似度对年报聚类。
- 肘部法：选择 KMeans 的聚类数量 k。
- PCA：将高维文本向量压缩成二维，用于可视化聚类结果。

这些方法用于辅助理解年报文本，不构成投资建议。
