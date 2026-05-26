from __future__ import annotations

import shutil
import zipfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEPLOY_DIR = PROJECT_ROOT / "deploy"
PACKAGE_DIR = DEPLOY_DIR / "annual_report_analysis"
ZIP_PATH = DEPLOY_DIR / "annual_report_analysis_deploy.zip"

INCLUDE_PATHS = [
    "README.md",
    "pyproject.toml",
    "uv.lock",
    "main.py",
    "src",
    "notebooks",
    "data/README.md",
    "data/results",
    "data/figures",
    "data/report",
    "data/source/codes.txt",
]

EXCLUDE_NAMES = {
    "__pycache__",
    ".ipynb_checkpoints",
    ".DS_Store",
}


def main() -> None:
    """构建最小可部署压缩包。"""
    if PACKAGE_DIR.exists():
        shutil.rmtree(PACKAGE_DIR)
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()

    PACKAGE_DIR.mkdir(parents=True, exist_ok=True)

    for relative_path in INCLUDE_PATHS:
        source = PROJECT_ROOT / relative_path
        target = PACKAGE_DIR / relative_path
        if not source.exists():
            continue
        if source.is_dir():
            shutil.copytree(source, target, ignore=_ignore)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)

    _write_deploy_note()
    _zip_package()

    print(f"部署包已生成：{ZIP_PATH}")


def _ignore(_directory: str, names: list[str]) -> set[str]:
    return {name for name in names if name in EXCLUDE_NAMES or name.endswith(".pyc")}


def _write_deploy_note() -> None:
    note_path = PACKAGE_DIR / "DEPLOY.md"
    note_path.write_text(
        """# 最小部署包说明

本压缩包用于查看和复现年报文本分析结果。

## 包含内容

- `src/`：分析和爬虫源码。
- `notebooks/`：Jupyter 分析 Notebook。
- `data/results/`：CSV 分析结果。
- `data/figures/`：图表结果。
- `data/report/`：Markdown 分析报告。
- `README.md`、`pyproject.toml`、`uv.lock`：项目说明和依赖配置。

## 未包含内容

为减小体积，本包不包含原始 PDF 年报和中间缓存：

- `data/reports/`
- `data/intermediate/`

如果需要重新从 PDF 生成全部结果，请把年报 PDF 放回 `data/reports/`，再运行 Notebook。
""",
        encoding="utf-8",
    )


def _zip_package() -> None:
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file_path in PACKAGE_DIR.rglob("*"):
            if file_path.is_file():
                archive.write(file_path, file_path.relative_to(DEPLOY_DIR))


if __name__ == "__main__":
    main()
