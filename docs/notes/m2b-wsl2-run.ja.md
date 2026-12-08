# WSL2 マシンへの M2b 実行依頼（2026-12-08）

[English](m2b-wsl2-run.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

M2b のテストベンチ、ファームウェアのビルダー、実行ツールが `main` に入り、期待する行も埋めました。Linux のマシンで `--check` を実行してください。時間を取るセッションではなく、動作の確認です。

## 手順

1. `main` を取得して checkout します。結果ノートはこのハンドオフブランチに置きます。
2. マシンの RISC-V GCC 13.2.0 と、Icarus または Verilator を使います。
3. 実際の実行ファイルのパスで、check コマンドを実行します。

```sh
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe icarus=/path/to/iverilog --check
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe verilator=/path/to/verilator --check
```

シミュレータが一つしかなければ、その一つで実行します。必要なら、`--record --count 1000 --cycles 100000000 --timeout 3600` で count=1000 の行も確認できます。Icarus では時間がかかります。

4. 正確な結果の行とエラーを `docs/notes/m2b-wsl2-run-result.md` と `docs/notes/m2b-wsl2-run-result.ja.md` に書き、このブランチを push します。

## 規則

- 時間、ホスト名、ユーザー名、非公開のパスはコミットしません。
- `main`、ロックファイル、ワークロードの一覧は変えません。
- ファームウェアのビルドが失敗したら、最初のコンパイラまたはリンカのエラーを残し、ソースを黙って変えずに止めます。
