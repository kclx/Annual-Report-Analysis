from pathlib import Path
from spider import crawl_reports_from_codes_file


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def run() -> None:
    results = crawl_reports_from_codes_file(
        codes_file=PROJECT_ROOT / "data" / "source" / "codes.txt",
        output_dir=PROJECT_ROOT / "data" / "reports",
    )

    for result in results:
        print(f"{result.code} {result.status}: {result.message}")


if __name__ == "__main__":
    run()
