#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RTA in Japan JSON スケジュールから ICS を生成するスクリプト

Usage:
    python generate_ics_from_json.py <json_url> [output.ics]

Example:
    python generate_ics_from_json.py "https://rtain.jp/schedule/data/rtaijw2026.json?_=1798417277267" rtaijw2026.ics
"""

import argparse
import requests
from datetime import datetime, timedelta, timezone
import sys


def escape_ics_text(text: str) -> str:
    """ICS 形式用に特殊文字をエスケープする"""
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def format_duration(seconds: int) -> str:
    """秒数を ICS の DURATION 形式 (PT1H30M) に変換する"""
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    parts = ["P", "T"]
    if hours:
        parts.append(f"{hours}H")
    if minutes:
        parts.append(f"{minutes}M")
    if secs:
        parts.append(f"{secs}S")
    return "".join(parts)


def fetch_json(url: str) -> dict:
    """URL から JSON を取得する"""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
    }
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json()


def generate_ics(data: dict, output_path: str):
    """JSON データから ICS ファイルを生成する"""
    event = data["event"]
    runs = data["runs"]
    tz_name = event.get("timezone", "Asia/Tokyo")

    # event.startsAt は UTC (Z)
    start_dt = datetime.fromisoformat(event["startsAt"].replace("Z", "+00:00"))

    lines = []
    lines.append("BEGIN:VCALENDAR")
    lines.append("VERSION:2.0")
    lines.append(f"PRODID:-//{event['name']}//JP")
    lines.append("CALSCALE:GREGORIAN")
    lines.append("METHOD:PUBLISH")
    lines.append(f"X-WR-CALNAME:{event['name']}")
    lines.append(f"X-WR-TIMEZONE:{tz_name}")

    current_dt = start_dt

    for run in runs:
        game = run.get("game", "")
        category = run.get("category", "")
        run_type = run.get("runType", "single")
        platform = run.get("platform", "")
        estimate_sec = run.get("estimateSeconds", 0)
        setup_sec = run.get("setupSeconds", 0)

        # 開始・終了時刻
        run_start = current_dt
        run_end = run_start + timedelta(seconds=estimate_sec)

        # SUMMARY: ゲーム名 + カテゴリ
        summary = escape_ics_text(f"{game} - {category}")

        # DESCRIPTION を構築
        desc_parts = []

        # プレイヤー
        runners = run.get("runners", [])
        if runners:
            runner_names = ", ".join(r["name"] for r in runners)
            desc_parts.append(f"プレイヤー: {runner_names}")

        # 解説者
        commentators = run.get("commentators", [])
        if commentators:
            comm_names = ", ".join(c["name"] for c in commentators)
            desc_parts.append(f"解説: {comm_names}")

        # プラットフォーム
        if platform:
            desc_parts.append(f"プラットフォーム: {platform}")

        # Race 表記
        if run_type == "race":
            desc_parts.append("Race")

        # 寄付インセンティブ
        bids = run.get("bids", [])
        if bids:
            bid_titles = []
            for bid in bids:
                title = bid.get("title", "")
                if bid.get("hasGoal"):
                    title += "(目標額あり)"
                bid_titles.append(title)
            desc_parts.append(f"寄付インセンティブ: {', '.join(bid_titles)}")

        description = escape_ics_text("\n".join(desc_parts))

        # UID 生成
        uid_base = run.get("id", f"run-{run_start.strftime('%Y%m%d%H%M%S')}")
        uid = f"{event['id']}-{uid_base}@rtain.jp"

        lines.append("BEGIN:VEVENT")
        lines.append(f"UID:{uid}")
        lines.append(f"DTSTART;TZID={tz_name}:{run_start.astimezone(timezone(timedelta(hours=9))).strftime('%Y%m%dT%H%M%S')}")
        lines.append(f"DTEND;TZID={tz_name}:{run_end.astimezone(timezone(timedelta(hours=9))).strftime('%Y%m%dT%H%M%S')}")
        lines.append(f"SUMMARY:{summary}")
        lines.append(f"DESCRIPTION:{description}")
        lines.append("END:VEVENT")

        # 次の run の開始時刻 = 今回の終了時刻 + セットアップ時間
        current_dt = run_end + timedelta(seconds=setup_sec)

    lines.append("END:VCALENDAR")

    ics_content = "\r\n".join(lines)
    with open(output_path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(ics_content)

    print(f"Generated '{output_path}' with {len(runs)} events.")


def main():
    parser = argparse.ArgumentParser(
        description="RTA in Japan JSON スケジュールから ICS を生成"
    )
    parser.add_argument("url", help="JSON データの URL")
    parser.add_argument(
        "output",
        nargs="?",
        default="schedule.ics",
        help="出力ファイル名 (default: schedule.ics)",
    )
    args = parser.parse_args()

    print(f"Fetching {args.url} ...")
    data = fetch_json(args.url)
    print(f"Event: {data['event']['name']}")
    print(f"Runs: {len(data['runs'])}")

    generate_ics(data, args.output)


if __name__ == "__main__":
    main()
