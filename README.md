# RSSがないWebページの更新情報を取得する

このリポジトリには、RSSを提供していないページの更新を検知するための最小スクリプト `web_update_checker.py` を用意しています。

## 仕組み

1. 対象ページをHTTPで取得
2. HTMLタグを取り除いてテキスト化
3. テキストのSHA-256ハッシュを計算
4. 前回値（JSON保存）と比較

ハッシュが変わっていれば、更新されたと判定します。

## 使い方

```bash
python3 web_update_checker.py "https://example.com/news"
```

初回実行では比較対象がないため、`NO_CHANGE (初回チェック)` と表示されます。
2回目以降、差分があれば `UPDATED` になります。

### オプション

- `--state-file`: 前回ハッシュ保存先（デフォルト: `.web-update-state.json`）
- `--timeout`: タイムアウト秒（デフォルト: `15`）
- `--user-agent`: User-Agent文字列

例:

```bash
python3 web_update_checker.py "https://example.com/news" --state-file data/state.json
```

## 定期実行（cron）

毎時0分にチェックしてログを保存する例:

```cron
0 * * * * /usr/bin/python3 /path/to/web_update_checker.py "https://example.com/news" >> /path/to/check.log 2>&1
```

`UPDATED` が出たときだけ通知したい場合は、この出力を `grep` してメールやWebhookに連携してください。
