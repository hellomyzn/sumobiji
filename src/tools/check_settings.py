"""`make check`から実行される設定確認スクリプト。

環境変数の設定漏れ・footprintsディレクトリの書き込み可否・各外部サービスの認証情報が
有効かどうかを確認する。生成系のAPI呼び出し(Gemini: generate_content等)は無料枠の
クォータを消費するため使わない。いずれの結果にも、トークンやパスワードなど秘匿情報は
出力しない。
"""

import os
import sys
from pathlib import Path

import requests
from google import genai

REQUIRED_ENV_VARS = [
    "DISCORD_WEBHOOK_URL",
    "GEMINI_API_KEY",
    "BLUESKY_HANDLE",
    "BLUESKY_APP_PASSWORD",
    "FOOTPRINTS_DIR",
]


def check_env_vars() -> bool:
    missing = [name for name in REQUIRED_ENV_VARS if not os.environ.get(name)]
    if missing:
        print(f"[NG] 環境変数: 未設定の項目があります: {', '.join(missing)}")
        return False
    print("[OK] 環境変数: 必須項目はすべて設定されています")
    return True


def check_footprints_dir(footprints_dir: str) -> bool:
    path = Path(footprints_dir)
    if not path.exists():
        print(f"[NG] footprints: ディレクトリが存在しません ({footprints_dir})")
        return False
    if not os.access(path, os.W_OK):
        print(f"[NG] footprints: ディレクトリへの書き込み権限がありません ({footprints_dir})")
        return False

    sub_status = ", ".join(
        f"{name}: {'あり' if (path / name).exists() else 'なし(初回実行時に自動作成)'}"
        for name in ("seen", "raw", "ideas")
    )
    print(f"[OK] footprints: 書き込み可能 ({footprints_dir} / {sub_status})")
    return True


def check_discord(webhook_url: str) -> bool:
    try:
        response = requests.get(webhook_url, timeout=10)
        response.raise_for_status()
    except requests.RequestException:
        print("[NG] Discord: Webhook URLが無効か、接続できませんでした")
        return False

    name = response.json().get("name", "unknown")
    print(f"[OK] Discord: Webhook有効(チャンネル名: {name})")
    return True


def check_bluesky(handle: str, app_password: str) -> bool:
    try:
        response = requests.post(
            "https://bsky.social/xrpc/com.atproto.server.createSession",
            json={"identifier": handle, "password": app_password},
            timeout=10,
        )
        response.raise_for_status()
    except requests.RequestException:
        print("[NG] Bluesky: 認証に失敗しました(ハンドル/アプリパスワードを確認してください)")
        return False

    print(f"[OK] Bluesky: 認証成功(handle: {handle})")
    return True


def check_gemini(api_key: str, model: str) -> bool:
    try:
        client = genai.Client(api_key=api_key)
        models = list(client.models.list())
    except Exception:
        print("[NG] Gemini: APIキーが無効か、接続できませんでした")
        return False

    available = any(model in m.name for m in models if m.name)
    status = "利用可能" if available else "モデル名が一覧に見つかりません(要確認)"
    print(f"[OK] Gemini: APIキー有効(モデル '{model}': {status})")
    return True


def main() -> None:
    if not check_env_vars():
        print("\n環境変数が揃っていないため、以降のチェックをスキップします。")
        sys.exit(1)

    results = [
        check_footprints_dir(os.environ["FOOTPRINTS_DIR"]),
        check_discord(os.environ["DISCORD_WEBHOOK_URL"]),
        check_bluesky(os.environ["BLUESKY_HANDLE"], os.environ["BLUESKY_APP_PASSWORD"]),
        check_gemini(os.environ["GEMINI_API_KEY"], os.environ.get("GEMINI_MODEL", "gemini-flash-latest")),
    ]

    if all(results):
        print("\nすべての設定確認に成功しました。")
    else:
        print("\n一部の設定確認に失敗しました。上記の[NG]を確認してください。")
        sys.exit(1)


if __name__ == "__main__":
    main()
