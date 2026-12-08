# WSL2 マシンへの Lyra の W2 確認依頼（2026-12-08）

[English](m2b-wsl2-lyra.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

W2 の確認は Ubuntu で GCC 13.2.0、Icarus、Verilator、kirimasim を使って成功しています。残っている Lyra で、同じ確認を実行してください。

## 手順

1. `main` を取得して checkout します。結果ノートはこのハンドオフブランチに置きます。
2. M2a の `101094e077f9` でビルドした Lyra を使います。コピーしたバイナリではなく、Bazel の出力ツリーから実行してください。
3. 次を実行します。

```sh
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe lyra=/path/to/lyra/bazel-bin/lyra --check
```

4. 正確な出力とエラーを `docs/notes/m2b-wsl2-lyra-result.md` と `docs/notes/m2b-wsl2-lyra-result.ja.md` に書き、このブランチを push します。

## 規則

- 時間、ホスト名、ユーザー名、非公開のパスはコミットしません。
- `main`、ロックファイル、ワークロードの一覧は変えません。
- Lyra が失敗したら、最初のエラーを残し、RTL やテストベンチを黙って変えずに止めます。
