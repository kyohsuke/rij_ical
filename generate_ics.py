#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RTA in Japan Winter 2026 スケジュール ICS 生成スクリプト
URL: https://tracker.rtain.jp/runs/rtaijw2026
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import sys


def escape_ics_text(text: str) -> str:
    """ICS 形式用に特殊文字をエスケープする"""
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def parse_duration(dur_str: str) -> timedelta:
    """予定時間文字列 (例: 2:05:00, 0:40:00) を timedelta に変換する"""
    parts = dur_str.strip().split(":")
    if len(parts) == 3:
        h, m, s = map(int, parts)
        return timedelta(hours=h, minutes=m, seconds=s)
    elif len(parts) == 2:
        m, s = map(int, parts)
        return timedelta(minutes=m, seconds=s)
    else:
        raise ValueError(f"Unknown duration format: {dur_str}")


def fetch_schedule_table(url: str):
    """URL から HTML を取得し、RTA スケジュールテーブルの行を抽出する"""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
    }
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")

    # ページ内の最初の <table> を対象とする
    table = soup.find("table")
    if not table:
        print("Error: No table found in HTML", file=sys.stderr)
        sys.exit(1)

    rows = []
    for tr in table.find_all("tr"):
        cells = [td.get_text(strip=True) for td in tr.find_all(["td", "th"])]
        # ヘッダー行をスキップし、8 列あるデータ行のみ採用
        if len(cells) >= 8 and cells[0] != "名前":
            rows.append(cells[:8])

    return rows


def generate_ics(rows, output_path: str):
    """抽出したテーブル行から ICS ファイルを生成する"""
    lines = []
    lines.append("BEGIN:VCALENDAR")
    lines.append("VERSION:2.0")
    lines.append("PRODID:-//RTA in Japan Winter 2026//JP")
    lines.append("CALSCALE:GREGORIAN")
    lines.append("METHOD:PUBLISH")
    lines.append("X-WR-CALNAME:RTA in Japan Winter 2026")
    lines.append("X-WR-TIMEZONE:Asia/Tokyo")

    for row in rows:
        name, player, host, commentator, description, start_str, duration_str, donation = row

        # 空行や不完全な行をスキップ
        if not name or not start_str or not duration_str:
            continue

        start_dt = datetime.fromisoformat(start_str)
        duration = parse_duration(duration_str)
        end_dt = start_dt + duration

        summary = escape_ics_text(name)
        desc = escape_ics_text(f"プレイヤー: {player}")

        lines.append("BEGIN:VEVENT")
        lines.append(f"UID:rta-iw2026-{start_dt.strftime('%Y%m%d%H%M%S')}@tracker.rtain.jp")
        lines.append(f"DTSTART;TZID=Asia/Tokyo:{start_dt.strftime('%Y%m%dT%H%M%S')}")
        lines.append(f"DTEND;TZID=Asia/Tokyo:{end_dt.strftime('%Y%m%dT%H%M%S')}")
        lines.append(f"SUMMARY:{summary}")
        lines.append(f"DESCRIPTION:{desc}")
        lines.append("END:VEVENT")

    lines.append("END:VCALENDAR")

    ics_content = "\r\n".join(lines)
    with open(output_path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(ics_content)

    print(f"Generated '{output_path}' with {len(rows)} events.")


def main():
    url = "https://tracker.rtain.jp/runs/rtaijw2026"
    output = "rtaijw2026.ics"

    print(f"Fetching {url} ...")
    rows = fetch_schedule_table(url)
    print(f"Found {len(rows)} schedule entries.")

    generate_ics(rows, output)


if __name__ == "__main__":
    main()
