#!/usr/bin/env python3
"""RSSがないWebページの更新を検知するシンプルなCLI。"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


@dataclass
class CheckResult:
    url: str
    updated: bool
    previous_hash: str | None
    current_hash: str
    checked_at: str


def fetch_html(url: str, timeout: float, user_agent: str) -> str:
    req = Request(url, headers={"User-Agent": user_agent})
    with urlopen(req, timeout=timeout) as res:
        charset = res.headers.get_content_charset() or "utf-8"
        return res.read().decode(charset, errors="replace")


def normalize_content(html: str) -> str:
    text = TAG_RE.sub(" ", html)
    text = unescape(text)
    return WS_RE.sub(" ", text).strip()


def digest(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def load_state(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, dict) else {}


def save_state(path: Path, state: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def check_update(url: str, state_file: Path, timeout: float, user_agent: str) -> CheckResult:
    html = fetch_html(url, timeout=timeout, user_agent=user_agent)
    content = normalize_content(html)
    current = digest(content)

    state = load_state(state_file)
    previous = state.get(url)
    updated = previous is not None and previous != current

    state[url] = current
    save_state(state_file, state)

    return CheckResult(
        url=url,
        updated=updated,
        previous_hash=previous,
        current_hash=current,
        checked_at=datetime.now(timezone.utc).isoformat(),
    )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="RSSがないWebページの更新情報を取得")
    p.add_argument("url", help="監視対象URL")
    p.add_argument(
        "--state-file",
        default=".web-update-state.json",
        help="前回ハッシュを保存するJSONファイル",
    )
    p.add_argument("--timeout", type=float, default=15.0, help="HTTPタイムアウト秒")
    p.add_argument(
        "--user-agent",
        default="Mozilla/5.0 (compatible; WebUpdateChecker/1.0)",
        help="リクエスト時に使うUser-Agent",
    )
    return p.parse_args()


def main() -> int:
    args = parse_args()

    try:
        result = check_update(
            url=args.url,
            state_file=Path(args.state_file),
            timeout=args.timeout,
            user_agent=args.user_agent,
        )
    except HTTPError as e:
        print(f"HTTPエラー: {e.code} {e.reason}", file=sys.stderr)
        return 2
    except URLError as e:
        print(f"接続エラー: {e.reason}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001
        print(f"予期しないエラー: {e}", file=sys.stderr)
        return 3

    status = "UPDATED" if result.updated else "NO_CHANGE"
    first = " (初回チェック)" if result.previous_hash is None else ""
    print(f"[{status}] {result.url}{first}")
    print(f"checked_at: {result.checked_at}")
    print(f"current_hash: {result.current_hash}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
