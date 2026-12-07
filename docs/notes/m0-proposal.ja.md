# M0 の提案

[English](m0-proposal.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

2026-12-07 に Claude Opus 5.5 のセッションが、[2026-12-07 のハンドオフ](claude-code-handoff-2026-12-07.ja.md)の作業 1 として書きました。kirimasim は `b5d60035`（`tools/bench.py`、`tools/bench_report.py`、`bench/`、`docs/spec/PERFORMANCE.md` の 5）を、kirimasim-tests は同じ日の `main`（`bench/daily.json`）を読みました。何も実装していません。各点に選択肢とおすすめの案を示し、保守者が決めます。

## ほかにすでにあるもの

| 場所 | 内容 | ここでの使い方 |
| --- | --- | --- |
| kirimasim の `tools/bench.py`（404 行、標準ライブラリだけ） | 計画の方法：仕事の量 `+n`、`+n=1` との差、ウォームアップ、交互の実行の中央値、最大メモリ、ホスト名を含まない機械の記録、`results.json` と `summary.md` | 実行ツールの出発点 |
| kirimasim の `bench/` | 12 の設計。それぞれ見出しに `// bench-n:` と `// bench-expect:` を持つ。それに `acceptance/` | W1 のワークロード |
| kirimasim-tests の `bench/daily.json` | 28 のケース（kirimasim から 12、kirimasim-tests 自身の `bench/` から 16）の一覧。各ケースにパス、SHA-256、仕事の量、その量と 1 のときの期待する行、分類、理由を添えた対象外のシミュレータがある。固定したツール（基準の kirimasim `v0.1.0`、Icarus Verilog `v13_0`、Verilator `v5.054`。タグとコミットで指定）もある | ワークロードの一覧とロックファイルの形式 |

kirimasim-tests の夜間ベンチマークは、GitHub のランナーで kirimasim の速度の後退を見つけるという、自分の目的を持ち続けます。このリポジトリは、決まった機械で測った比較を公開します。両者が共有するのは形式で、結果ではありません。

## 決めること

### P1：構成

[計画](../PLAN.ja.md)の構成を保ち、方法のために `docs/METHOD.md`（とその日本語版）を加えて、計画と方法を別々に変えられるようにします。おすすめです。

### P2：ロックファイルとワークロードの一覧

- A：人が書く TOML のファイル `simulators/lock.toml` と `workloads/w1.toml` に、`daily.json` の項目（リポジトリ、タグ、コミット、版の型。パス、SHA-256、仕事の量、期待する行、分類、理由を添えた対象外）を持たせる。TOML はコメントを書けるので、固定の理由を残せます。
- B：`daily.json` の形式そのままの JSON。

おすすめ：人が書くものは A、ツールが書くもの（結果）は JSON。TOML は CI でツールが確かめます。

### P3：1 回の計測の結果

`results/<YYYY-MM-DD>-<os>-<arch>/` に、`tools/bench.py` の形式に 3 つの項目（`schema`、使ったロックファイルの SHA-256 の `lock`、`ok` か理由付きの `withdrawn` の `status`）を足した `results.json` と、`summary.md` を置きます。おすすめです。取り下げた計測も、計画のとおり残します。

### P4：実行ツールとアダプタ

- A：`tools/bench.py` をここへ写し、実行ツールとシミュレータごとのアダプタ（`version`、`build`、`command`、結果の行の読み方）に分ける。両方のリポジトリは同じライセンスで、写したファイルは kirimasim の著作権の行を残し、出どころを書く。
- B：固定したコミットで kirimasim の `tools/bench.py` を呼ぶ。
- C：新しい実行ツールを書く。

おすすめ：A。kirimasim は M4 まで自分のフェーズの計測のために `tools/bench.py` を持ち続けます。そのときに引退させるかは kirimasim が決めます。PERFORMANCE.md の 5 がそれを名指ししているためです。

### P5：W1 の設計の置き場所

- A：`daily.json` と同じように、kirimasim と kirimasim-tests の固定したコミットから取得し、SHA-256 で確かめる。
- B：ここに写す。

おすすめ：A。どの設計も写しが一つになります。比較のためだけに書く設計は、ここの `workloads/` に置きます。

### P6：CI

Ubuntu 24.04 と macOS 26 のランナーで、ロックファイルから Icarus Verilog `v13_0` と Verilator `v5.054` をキャッシュを使ってビルドし、kirimasim がバイナリを公開するまではそのリリースをソースからビルドし、各ケースを小さな仕事の量で一度ずつ動かして、結果の行を `expected_small` の行と比べます。時間は残しません。ランナーでのビルドの時間は未確認で、M1 で測ります。

### P7：文書の検査

kirimasim-regress の `tools/check_docs.py`（同じライセンス）を合わせて使います。リンク、アンカー、英語と日本語の各対で節・箇条・表が同じことを確かめます。おすすめです。

### P8：W2

Ibex のライセンスと CoreMark の利用規約は、W2 を始める前に固定したコミットで読みます。どちらも、この使い方についてはここでは未確認です。

- A：kirimasim の BENCHMARKS.md が使うプログラムを続け、シミュレータの実時間だけを示し、CoreMark のスコアではないとはっきりわかる名前にする。保守者が規約をそれで許されると読んだ場合に限ります。
- B：Ibex 向けにビルドした自前のプログラム（たとえば並べ替えと CRC）。商標を使いません。

おすすめ：公開する結果には B。規約を読み解く必要がありません。A は M4 まで kirimasim 自身の数字として残してかまいません。

### P9：依存

M1 に要るのは、`tools/bench.py` と同じく Python 3.11 以降とその標準ライブラリ、それにロックファイルのシミュレータとそのビルドの道具だけです。開発の道具（kirimasim-regress と同じ ruff）は `requirements-dev.txt` に並べます。どれも保守者が承認します。

## 2026-12-07 の決定

保守者は 2026-12-07 に、おすすめの案をすべて承認しました。決定は次のとおりです。

| 点 | 決定 |
| --- | --- |
| P1 | 計画の構成を保ち、`docs/METHOD.md` を並べる。 |
| P2 | 人が書く `simulators/lock.toml` と `workloads/w1.toml` は TOML、ツールが書くものは JSON。TOML は CI で確かめる。 |
| P3 | `results/<YYYY-MM-DD>-<os>-<arch>/` に `results.json` と `summary.md` を置き、3 つの項目を足す。取り下げた計測も残す。 |
| P4 | `tools/bench.py` を写し、実行ツールとシミュレータごとのアダプタに分ける。kirimasim の著作権の行と出どころを残す。 |
| P5 | W1 の設計は、kirimasim と kirimasim-tests の固定したコミットから取得し、SHA-256 で確かめる。 |
| P6 | 書いたとおりに Ubuntu 24.04 と macOS 26 の CI で確かめ、時間は残さない。 |
| P7 | kirimasim-regress の `tools/check_docs.py` を合わせて使う。 |
| P8 | 公開する結果は Ibex 向けの自前のプログラムで取る。kirimasim の CoreMark の数字は M4 まで kirimasim に残してかまわない。 |
| P9 | Python 3.11 以降とその標準ライブラリ、`requirements-dev.txt` の ruff を承認する。 |

P5 と P8 は[計画](../PLAN.ja.md)の検討事項 2 つに答え、計画は同じコミットで変えます。ほかの決定で計画の記述は変わりません。

## 承認の後に M1 がすること

1. `tools/check_docs.py` と `tools/local_ci.py`、それらを動かす CI。
2. `simulators/lock.toml`、28 のケースを持つ `workloads/w1.toml`、それらを確かめるツール。
3. 実行ツールと、kirimasim、Icarus Verilog、Verilator のアダプタ。偽のシミュレータを使う `unittest` のテスト付き。
4. シミュレータをビルドし、各ケースを小さな仕事の量で一度ずつ動かす CI。
5. `docs/USER_MANUAL.md`：保守者が計測を行い、その結果をコミットする手順。
