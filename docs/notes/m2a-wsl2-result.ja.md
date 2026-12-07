# WSL2 マシンでの M2a 結果（2026-12-08）

[English](m2a-wsl2-result.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

## マシンとツール

- Ubuntu 24.04.4 LTS、x86-64。
- CPU: AMD Ryzen 9 7950X 16-Core Processor。
- Bazelisk 1.27.0、Bazel 8.4.0。
- Lyra: コミット `101094e077f965ac867ba15d385b53bd856c50f2`、`bazelisk build //:lyra` でビルド。
- ローカル検査: `.venv/bin/python tools/local_ci.py` が成功。

## コマンド

非公開の clone パスは `<lyra>` と書きます。

```sh
.venv/bin/python tools/run_session.py \
  --exe lyra=<lyra>/bazel-bin/lyra --check
```

## 結果

28 ケース中 25 ケースが成功し、3 ケースが失敗しました。

| ケース | 結果 |
| --- | --- |
| gate_udp | ビルド失敗: ゲートまたはユーザー定義プリミティブのインスタンスは未対応。 |
| fifo_stream | 結果行は `pending=x`、期待値は `pending=1`。 |
| uart_loopback | 結果行は `errors=x`、期待値は `errors=0`。 |

最初のエラーは次のとおりです。

```text
gate_udp.sv:25:9: error: a gate or user-defined primitive instance is not yet supported
```

最初のエラーを再現する Lyra コマンドは、非公開パスを置き換えたものです。

```sh
<lyra>/bazel-bin/lyra build --top gate_udp \
  --cache-dir <work>/cache -o <work>/program <design>/gate_udp.sv
```

## 実行しなかったこと

- 計測セッションは実行せず、コミットもしませんでした。
- Lyra 以外のシミュレータは実行しませんでした。
- W2 は実行しませんでした。
- ロックファイルと設計は変更しませんでした。
