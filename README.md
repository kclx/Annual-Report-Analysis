# 年报文本分析项目

本项目用于完成课程任务：下载 20-30 份上市公司年度报告，并进行文本分析、词频统计、语调分析和机器学习分析。当前样本年报位于 `data/reports/`。

## 项目入口

新版分析程序只使用一个 Jupyter Notebook：

```text
notebooks/annual_report_analysis_single.ipynb
```

该 Notebook 内部包含全部分析代码，不依赖 `src/` 下的分析模块。旧代码和旧 Notebook 保留为历史版本。

## 目录结构

```text
.
├── data/
│   ├── reports/         # 年度报告 PDF
│   ├── intermediate/    # PDF 文本和分词缓存
│   ├── results/         # CSV 分析结果
│   ├── figures/         # 分析图片
│   ├── report/          # Markdown 分析报告
│   └── resources/       # 课程资料和情感词典
├── notebooks/
│   └── annual_report_analysis_single.ipynb
├── scripts/
│   └── build_deploy.py  # 一键生成提交压缩包
├── pyproject.toml
└── uv.lock
```

## 环境准备

本项目使用 `uv` 管理依赖：

```bash
uv sync
```

主要依赖包括：

```text
jupyterlab
ipykernel
pandas
pypdf
jieba
matplotlib
seaborn
wordcloud
scikit-learn
tqdm
```

## 运行分析

启动 Jupyter：

```bash
uv run jupyter lab
```

打开并从上到下运行：

```text
notebooks/annual_report_analysis_single.ipynb
```

Notebook 会读取：

```text
data/reports/*.pdf
```

并生成：

```text
data/intermediate/pdf_text_cache.csv
data/intermediate/processed_report_texts.csv
data/results/*.csv
data/figures/*.png
data/report/annual_report_analysis_report.md
```

## 分析方法

- 词频统计：观察年报中反复出现的经营主题。
- 词典法语调分析：统计积极词、消极词、风险词和不确定性词。
- TF-IDF：把年报文本转换成机器学习特征。
- 肘部法：选择 KMeans 聚类数量 `k`。
- KMeans：根据文本相似度对年报聚类。
- PCA：把高维文本特征压缩到二维，仅用于展示聚类分布。

## 生成提交压缩包

运行：

```bash
uv run python scripts/build_deploy.py
```

生成：

```text
deploy/annual_report_analysis_deploy.zip
```

压缩包结构：

```text
annual_report_analysis_deploy/
├── report/
│   └── annual_report_analysis_report.md
├── notebook/
│   └── annual_report_analysis_single.ipynb
└── results/
    ├── annual_reports/  # 爬取到的年报 PDF
    ├── tables/          # CSV 分析结果
    └── figures/         # 生成的分析图片
```

deploy 包不包含缓存、课程资源、虚拟环境和历史源码，只保留课程提交需要的报告、Notebook 和结果文件。
