# WSL2 への W2 確認の追記（2026-12-08）

[English](m2b-wsl2-followup.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

`m2b-wsl2-lyra.md` と `m2b-wsl2-measure.md` の追記です。

## main の変更

- count=1000 の行は Verilator で確認済みです：`ibex_sort n=1000 crc=23b144e7 sum=ec2f8c18`。別の長い record 実行を使う必要はありません。
- W2 の measure モードは、すでにある `results.json` や `summary.md` を上書きしません。新しい `--out` フォルダを使ってください。
- 負荷平均は実行前に記録し、要約のラベルどおりにしました。

## 順序と失敗

1. まず Lyra の `--check` を実行し、正確な出力を残します。
2. Lyra が成功しても失敗しても、ほかの使えるシミュレータで最初の計測を続けてください。Lyra の失敗は残しますが、Icarus、Verilator、kirimasim を止める理由にはしません。
3. count=1000 では `--timeout 7200` のままにします。600 秒では一部のシミュレータには短すぎます。

## 結果をこのブランチに残す方法

`main` の一時的な checkout で実行し、コミットする前に `handoff/m2a-wsl2` へ切り替えます。結果フォルダは未追跡なので、切り替えたあとにこのブランチへコミットできます。`main` へコミットしないでください。

```sh
git fetch origin
git switch -c wsl2-m2b-run origin/main
# Run the checks and the measurement here.
git switch handoff/m2a-wsl2
git add results/2026-12-08-linux-x86_64/results.json \
  results/2026-12-08-linux-x86_64/summary.md \
  docs/notes/m2b-wsl2-lyra-result.md \
  docs/notes/m2b-wsl2-lyra-result.ja.md \
  docs/notes/m2b-wsl2-measure-result.md \
  docs/notes/m2b-wsl2-measure-result.ja.md
# Commit only the files that exist, then push this branch.
```

その手順が失敗してファイルが存在しない場合は、空の成功ノートを作らないでください。エラーのノートを残してください。
