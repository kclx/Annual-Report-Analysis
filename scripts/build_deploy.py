from __future__ import annotations

import shutil
import zipfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
DEPLOY_DIR = PROJECT_ROOT / "deploy"
PACKAGE_NAME = "annual_report_analysis_deploy"
PACKAGE_DIR = DEPLOY_DIR / PACKAGE_NAME
ZIP_PATH = DEPLOY_DIR / f"{PACKAGE_NAME}.zip"

NOTEBOOK_SOURCE = PROJECT_ROOT / "notebooks" / "annual_report_analysis_single.ipynb"
REPORT_SOURCE = DATA_DIR / "report" / "annual_report_analysis_report.md"
REPORTS_SOURCE_DIR = DATA_DIR / "reports"
TABLES_SOURCE_DIR = DATA_DIR / "results"
FIGURES_SOURCE_DIR = DATA_DIR / "figures"

TABLE_FILES = [
    "report_metadata.csv",
    "word_frequency.csv",
    "company_word_frequency.csv",
    "sentiment_scores.csv",
    "cluster_elbow_evaluation.csv",
    "cluster_results.csv",
    "cluster_top_terms.csv",
]

FIGURE_FILES = [
    "top_words.png",
    "wordcloud.png",
    "tone_score_rank.png",
    "risk_ratio_rank.png",
    "elbow_method.png",
    "cluster_size.png",
    "cluster_pca.png",
]


def main() -> None:
    """构建课程提交用的最小 deploy 压缩包。"""
    if PACKAGE_DIR.exists():
        shutil.rmtree(PACKAGE_DIR)
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()

    _create_package_layout()
    _copy_report()
    _copy_notebook()
    _copy_annual_reports()
    _copy_tables()
    _copy_figures()
    _zip_package()

    print(f"deploy 压缩包已生成：{ZIP_PATH}")


def _create_package_layout() -> None:
    for relative_dir in [
        "report",
        "notebook",
        "results/annual_reports",
        "results/tables",
        "results/figures",
    ]:
        (PACKAGE_DIR / relative_dir).mkdir(parents=True, exist_ok=True)


def _copy_report() -> None:
    _require_file(REPORT_SOURCE)
    content = REPORT_SOURCE.read_text(encoding="utf-8")
    # 本地报告位于 data/report/，图片相对路径为 ../figures/；
    # deploy 包中报告位于 report/，图片位于 results/figures/。
    content = content.replace("../figures/", "../results/figures/")
    target = PACKAGE_DIR / "report" / REPORT_SOURCE.name
    target.write_text(content, encoding="utf-8")


def _copy_notebook() -> None:
    _copy_required_file(NOTEBOOK_SOURCE, PACKAGE_DIR / "notebook" / NOTEBOOK_SOURCE.name)


def _copy_annual_reports() -> None:
    pdf_files = sorted(REPORTS_SOURCE_DIR.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"未找到年报 PDF：{REPORTS_SOURCE_DIR}")
    for pdf_path in pdf_files:
        shutil.copy2(pdf_path, PACKAGE_DIR / "results" / "annual_reports" / pdf_path.name)


def _copy_tables() -> None:
    for file_name in TABLE_FILES:
        source = TABLES_SOURCE_DIR / file_name
        target = PACKAGE_DIR / "results" / "tables" / file_name
        _copy_required_file(source, target)


def _copy_figures() -> None:
    for file_name in FIGURE_FILES:
        source = FIGURES_SOURCE_DIR / file_name
        target = PACKAGE_DIR / "results" / "figures" / file_name
        _copy_required_file(source, target)


def _copy_required_file(source: Path, target: Path) -> None:
    _require_file(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def _require_file(path: Path) -> None:
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"缺少必需文件：{path}")


def _zip_package() -> None:
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file_path in sorted(PACKAGE_DIR.rglob("*")):
            if file_path.is_file():
                archive.write(file_path, file_path.relative_to(DEPLOY_DIR))


if __name__ == "__main__":
    main()
