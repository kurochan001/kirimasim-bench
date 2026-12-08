# WSL2 マシンでの最初の W2 計測（2026-12-08）

[English](m2b-wsl2-measure.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

W2 の実行ツールに `--measure` が入り、Ubuntu の CI は機能確認を通っています。Lyra の確認のあとで、この保守者のマシンで最初の W2 の計測を行い、結果をこのハンドオフブランチへコミットしてください。

## 手順

1. `main` を取得して checkout します。
2. RISC-V GCC 13.2.0 と、マシンでビルド済みのシミュレータを使います。最初のセッションは Icarus と Verilator だけでかまいません。kirimasim と Lyra があれば加えてください。Lyra は Bazel の出力パスを使ってください。
3. 次を実行します。

```sh
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator \
  --measure --count 1000 --cycles 100000000 --runs 5 --timeout 7200 \
  --out results/2026-12-08-linux-x86_64
```

4. `results/2026-12-08-linux-x86_64/` フォルダ全体を、短い結果ノート `docs/notes/m2b-wsl2-measure-result.md` とその日本語版とともに、このブランチへコミットします。ノートには、実行したシミュレータ、実行しなかったシミュレータ、すべての結果行が一致したかを書きます。
5. このブランチを push します。WSL2 から `main` へマージしないでください。

## 規則

- ここは保守者のマシンなので、その計測は結果としてコミットできます。ほかの機械で取った時間は加えないでください。
- `main`、ロックファイル、ワークロードの一覧は変えません。
- 実行が失敗したら最初のエラーを残し、失敗した実行を成功したように書き換えないでください。
- 実行ツールはホスト名、ユーザー名、非公開のパスを記録しません。結果ノートにも加えないでください。
