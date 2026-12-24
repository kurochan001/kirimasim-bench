# W1 の最初の計測

[English](w1-first-session.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

2026-12-24 に書きました。このリポジトリの最初の結果は、macOS arm64 と x86-64 の Linux の 2 つのプラットフォームでの W1 の計測です（[計画](../PLAN.ja.md)の M1）。このノートはその手順で、保守者か、保守者がその機械で動かすアシスタントのためのものです。計測はまだありません。

`handoff/m2a-wsl2` ブランチにある W2 の手順（`m2b-wsl2-rerun.md`）に代わるものです。あちらは kirimasim v0.6.1 と、最適化していない Lyra のビルドを指定していて、オプションも変わりました。W2 は W1 のあとに行います。

## 1. 残る場所にクローンする

`/tmp` の下ではなく、再起動しても残るフォルダにクローンします。計測は設計が一つ終わるごとにファイルを書くので、再起動しても失うのは多くて設計一つ分です。

```sh
git clone https://github.com/kurochan001/kirimasim-bench.git
cd kirimasim-bench
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python tools/local_ci.py
.venv/bin/python tools/check_lists.py
```

## 2. シミュレータ

[ユーザーマニュアル](../USER_MANUAL.ja.md)のとおりに、kirimasim、Icarus Verilog、Verilator、Xezim を用意します。Linux では Lyra も用意します。版の違うプログラムがあると計測は止まります。ビルドに失敗したら、最初のエラーを報告のために残し、そのシミュレータなしで先へ進みます。

## 3. 時間を取らずに確かめる

```sh
.venv/bin/python tools/run_session.py \
  --exe kirimasim=<kirimasim> --exe icarus=<iverilog> \
  --exe verilator=<verilator> --exe xezim=<xezim> \
  --mode all --check
```

Linux では `--exe lyra=<lyra>` を足します。どの行も `ok` で終わるか、理由付きの skip でなければなりません。失敗したケースがあれば、ここで止まり、そのメッセージを報告します。

## 4. 計測する

1. ほかのプログラム、ビルド、テストを終わらせます。ノート PC では電源をつなぎ、スリープを切ります。
2. 端末を閉じても止まらないように、`tmux` の中で始めます。macOS では、コマンドの前に `caffeinate -i` を付けます。

```sh
out=results/<date>-linux-x86_64
mkdir -p "$out/scratch"
.venv/bin/python tools/run_session.py \
  --exe kirimasim=<kirimasim> --exe icarus=<iverilog> \
  --exe verilator=<verilator> --exe xezim=<xezim> \
  --mode all --out "$out" 2>&1 | tee "$out/scratch/run.log"
```

macOS ではフォルダを `results/<date>-macos-arm64` にします。`scratch/` はコミットしません。

Lyra を除いて 2 時間ほどかかる見込みです。これは、Apple M5 Max で行った kirimasim の 2026-12-12 の計測から、28 の設計のうち 25 について見積もったものです。Lyra にかかる時間は分かりません。

## 5. 見るところ

- `summary.md` の最初の行。「Exploratory session」とあれば、機械でほかの作業が動いていました。フォルダは残し、機械が静かなときにもう一度動かします。
- `too short` の欄。`nba_burst` は想定どおりです。ほかにあれば、`workloads/w1.toml` のその量が小さすぎます。
- `*` の付いた欄。実行ごとの差が 10% を超えています。使う前に `results.json` の各実行を見ます。
- `fails` の欄。理由は `results.json` にあります。

## 6. コミットする

2 つのファイルをそのまま、専用のブランチにコミットします。そこで確認してから `main` へ移します。

```sh
git switch -c session/<date>-linux-x86_64
git add "$out/results.json" "$out/summary.md"
git commit -m "Record the first W1 session on x86-64 Linux"
git push -u origin session/<date>-linux-x86_64
```

アシスタントは自分の `Assisted-by` の行を足します。コミットの前に、2 つのファイルに非公開のパスや機械の名前がないかを見ます。実行ツールが取り除きますが、もう一度見る手間はわずかです。

## 未確認

- WSL2 では Windows が仮想 CPU を配置するので、`taskset` でプログラムが一つの物理コアにとどまるか。実行ごとの幅で、どれだけ安定しているかが分かります。
- 量が両方の機械に合うか。
- 固定した版のどのシミュレータも、全部の量の行を出すか。Linux で、Verilator と kirimasim を試し、Xezim は 4 値のケースだけを試しました。
