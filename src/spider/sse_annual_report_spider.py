from __future__ import annotations

import csv
import html
import json
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests
from tqdm import tqdm


SSE_SEARCH_URL = "https://query.sse.com.cn/search/getESSearchDoc.do"
SSE_STATIC_HOST = "https://static.sse.com.cn"
ACW_SC_V2_MASK = "3000176000856006061501533003690027800375"
ACW_SC_V2_POS_LIST = (
    0xF,
    0x23,
    0x1D,
    0x18,
    0x21,
    0x10,
    0x1,
    0x26,
    0xA,
    0x9,
    0x13,
    0x1F,
    0x28,
    0x1B,
    0x16,
    0x17,
    0x19,
    0xD,
    0x6,
    0xB,
    0x27,
    0x12,
    0x14,
    0x8,
    0xE,
    0x15,
    0x20,
    0x1A,
    0x2,
    0x1E,
    0x7,
    0x4,
    0x11,
    0x5,
    0x3,
    0x1C,
    0x22,
    0x25,
    0xC,
    0x24,
)

EXCLUDED_TITLE_KEYWORDS = (
    "摘要",
    "半年度",
    "季度",
    "第一季度",
    "第三季度",
    "英文版",
    "取消",
    "更正",
)


@dataclass(frozen=True)
class AnnualReportCandidate:
    code: str
    short_name: str
    year: int
    title: str
    pdf_url: str
    publish_time: str


@dataclass(frozen=True)
class DownloadResult:
    code: str
    status: str
    message: str
    file_path: Path | None = None
    pdf_url: str | None = None


def crawl_reports_from_codes_file(
    codes_file: str | Path,
    output_dir: str | Path,
    *,
    target_year: int | None = None,
    manifest_path: str | Path | None = None,
    request_interval_seconds: float = 0.5,
) -> list[DownloadResult]:
    """Read stock codes from a file and download full annual reports from SSE.

    The first version intentionally targets only the SSE search API recorded in
    temp/spider_anaysis.md. Each line in codes_file should contain one 6-digit
    stock code.
    """
    codes_path = Path(codes_file)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    codes = _read_stock_codes(codes_path)
    if manifest_path is None:
        manifest_path = output_path / "download_manifest.csv"

    session = _build_session()
    results: list[DownloadResult] = []

    for code in tqdm(codes, desc="Downloading annual reports"):
        try:
            candidates = search_annual_report_candidates(session, code, target_year)
            if not candidates:
                results.append(DownloadResult(code=code, status="not_found", message="未找到完整年度报告"))
                continue

            candidate = candidates[0]
            file_path = output_path / _build_file_name(candidate)
            if file_path.exists():
                results.append(
                    DownloadResult(
                        code=code,
                        status="skipped",
                        message=f"文件已存在：{file_path.name}",
                        file_path=file_path,
                        pdf_url=candidate.pdf_url,
                    )
                )
                continue

            _download_pdf(session, candidate.pdf_url, file_path)
            results.append(
                DownloadResult(
                    code=code,
                    status="downloaded",
                    message=f"已下载：{file_path.name}",
                    file_path=file_path,
                    pdf_url=candidate.pdf_url,
                )
            )
        except Exception as exc:
            results.append(DownloadResult(code=code, status="failed", message=str(exc)))
        finally:
            time.sleep(request_interval_seconds)

    _write_manifest(Path(manifest_path), results)
    return results


def search_annual_report_candidates(
    session: requests.Session,
    code: str,
    target_year: int | None = None,
) -> list[AnnualReportCandidate]:
    params = {
        "jsonCallBack": f"jsonpCallback{int(time.time() * 1000)}",
        "searchword": "",
        "page": 0,
        "limit": 20,
        "spaceId": 3,
        "orderByDirection": "DESC",
        "orderByKey": "score",
        "searchMode": "fuzzy",
        "keyword": f"{code} 年度报告",
        "siteName": "sse",
        "keywordPosition": "title,paper_content",
        "publishTimeStart": "",
        "publishTimeEnd": "",
        "channelId": 10001,
        "trackId": str(int(time.time() * 1000000)),
        "_": int(time.time() * 1000),
    }
    response = session.get(SSE_SEARCH_URL, params=params, timeout=20)
    response.raise_for_status()

    payload = _parse_jsonp(response.text)
    records = _extract_records(payload)
    candidates = [_record_to_candidate(record, code) for record in records]
    filtered = [candidate for candidate in candidates if candidate is not None]

    if target_year is not None:
        filtered = [candidate for candidate in filtered if candidate.year == target_year]

    return sorted(filtered, key=lambda item: (item.year, item.publish_time), reverse=True)


def _build_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "Accept": "*/*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Connection": "keep-alive",
            "Referer": "https://www.sse.com.cn/",
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/148.0.0.0 Safari/537.36"
            ),
        }
    )
    return session


def _read_stock_codes(codes_file: Path) -> list[str]:
    if not codes_file.exists():
        raise FileNotFoundError(f"codes file not found: {codes_file}")

    codes: list[str] = []
    for line in codes_file.read_text(encoding="utf-8").splitlines():
        value = line.strip()
        if not value or value.startswith("#"):
            continue
        if not re.fullmatch(r"\d{6}", value):
            raise ValueError(f"invalid stock code in {codes_file}: {value}")
        codes.append(value)

    return codes


def _parse_jsonp(text: str) -> dict[str, Any]:
    match = re.match(r"^[^(]+\((.*)\)\s*;?$", text, flags=re.S)
    if not match:
        raise ValueError("SSE search response is not valid JSONP")
    return json.loads(match.group(1))


def _extract_records(payload: dict[str, Any]) -> list[dict[str, Any]]:
    for key in ("data", "result", "pageHelp"):
        value = payload.get(key)
        if isinstance(value, dict):
            content = value.get("knowledgeList") or value.get("content") or value.get("data") or value.get("list")
            if isinstance(content, list):
                return content
        if isinstance(value, list):
            return value
    if isinstance(payload.get("content"), list):
        return payload["content"]
    return []


def _record_to_candidate(record: dict[str, Any], requested_code: str) -> AnnualReportCandidate | None:
    ext = _extract_extend(record)
    code = ext.get("ZQDM", "").strip()
    file_type = ext.get("FILETYPE", "").strip().lower()
    curl = ext.get("CURL", "").strip()
    short_name = ext.get("GSJC", "").strip()
    title = _clean_title(str(record.get("title", "")))

    if code != requested_code:
        return None
    if file_type != "pdf" or not curl:
        return None
    if not _is_full_annual_report_title(title):
        return None

    year = _extract_report_year(title)
    if year is None:
        return None

    if not short_name:
        short_name = code

    return AnnualReportCandidate(
        code=code,
        short_name=_sanitize_file_part(short_name),
        year=year,
        title=title,
        pdf_url=f"{SSE_STATIC_HOST}{curl}",
        publish_time=str(record.get("createTime", "")),
    )


def _extract_extend(record: dict[str, Any]) -> dict[str, str]:
    result: dict[str, str] = {}
    for item in record.get("extend", []):
        if isinstance(item, dict):
            name = str(item.get("name", "")).strip()
            value = item.get("value")
            result[name] = "" if value is None else str(value)
    return result


def _clean_title(title: str) -> str:
    no_tags = re.sub(r"<[^>]+>", "", title)
    return html.unescape(no_tags).replace(" ", "").strip()


def _is_full_annual_report_title(title: str) -> bool:
    if "年度报告" not in title:
        return False
    return not any(keyword in title for keyword in EXCLUDED_TITLE_KEYWORDS)


def _extract_report_year(title: str) -> int | None:
    match = re.search(r"((?:19|20)\d{2})年年度报告", title)
    if not match:
        return None
    return int(match.group(1))


def _build_file_name(candidate: AnnualReportCandidate) -> str:
    return f"{candidate.code}_{candidate.short_name}_{candidate.year}年度报告.pdf"


def _sanitize_file_part(value: str) -> str:
    return re.sub(r'[\\/:*?"<>|\s]+', "", value)


def _download_pdf(session: requests.Session, url: str, file_path: Path) -> None:
    temp_path = file_path.with_suffix(file_path.suffix + ".part")
    response = session.get(url, stream=True, timeout=60)
    if _is_acw_sc_v2_challenge(response):
        challenge_html = response.text
        response.close()
        session.cookies.set("acw_sc__v2", _solve_acw_sc_v2(challenge_html))
        response = session.get(url, stream=True, timeout=60)

    with response:
        response.raise_for_status()
        with temp_path.open("wb") as file:
            for chunk in response.iter_content(chunk_size=1024 * 128):
                if chunk:
                    file.write(chunk)

    if temp_path.stat().st_size < 100 * 1024:
        temp_path.unlink(missing_ok=True)
        raise ValueError(f"downloaded file is too small: {url}")

    with temp_path.open("rb") as file:
        if file.read(4) != b"%PDF":
            temp_path.unlink(missing_ok=True)
            raise ValueError(f"downloaded file is not a PDF: {url}")

    temp_path.replace(file_path)


def _is_acw_sc_v2_challenge(response: requests.Response) -> bool:
    content_type = response.headers.get("content-type", "")
    if "text/html" not in content_type.lower():
        return False

    response_text = response.text
    return "acw_sc__v2" in response_text and "var arg1=" in response_text


def _solve_acw_sc_v2(challenge_html: str) -> str:
    match = re.search(r"var\s+arg1='([0-9A-Fa-f]+)'", challenge_html)
    if not match:
        raise ValueError("acw_sc__v2 challenge arg1 not found")

    arg1 = match.group(1)
    if len(arg1) != len(ACW_SC_V2_POS_LIST):
        raise ValueError("unexpected acw_sc__v2 challenge length")

    arg2 = "".join(arg1[position - 1] for position in ACW_SC_V2_POS_LIST)
    output = []
    for index in range(0, min(len(arg2), len(ACW_SC_V2_MASK)), 2):
        value = int(arg2[index : index + 2], 16) ^ int(ACW_SC_V2_MASK[index : index + 2], 16)
        output.append(f"{value:02x}")
    return "".join(output)


def _write_manifest(manifest_path: Path, results: list[DownloadResult]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=("code", "status", "message", "file_path", "pdf_url"),
        )
        writer.writeheader()
        for result in results:
            writer.writerow(
                {
                    "code": result.code,
                    "status": result.status,
                    "message": result.message,
                    "file_path": "" if result.file_path is None else str(result.file_path),
                    "pdf_url": "" if result.pdf_url is None else result.pdf_url,
                }
            )
