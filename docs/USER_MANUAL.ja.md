# ユーザーマニュアル

[English](USER_MANUAL.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

kirimasim-bench の計測を行い、その結果をコミットする手順です。目的、原則、方法は[計画](PLAN.ja.md)に、リポジトリの規則は[CONTRIBUTING](../CONTRIBUTING.ja.md)にあります。

## 必要なもの

- Python 3.11 以降と git。
- `simulators/lock.toml` のコミットでビルドした kirimasim、Icarus Verilog、Verilator。実行ツールがビルドするのは各設計であり、シミュレータそのものではありません。
- Icarus Verilog では、`iverilog` と同じディレクトリに `vvp`。
- Xezim では、`simulators/lock.toml` が示す版の Rust と、`PATH` 上の Clang と LLVM のツール。「Xezim のビルド」を参照。
- ほかには何も要りません。実行ツールとその検査は標準ライブラリだけを使います。

## Xezim のビルド

Xezim は、`simulators/lock.toml` のタグから、そこに示した Rust の版と `Cargo.lock` でビルドします。こうすると、どのビルドも同じクレートを使います。macOS では Homebrew の `llvm` を `PATH` の先頭に置きます。最後のコマンドは `xezim version 0.11.7` を表示します。

```sh
rustup toolchain install 1.100.1 --profile minimal
git clone https://github.com/aionhw/xezim.git
cd xezim
git checkout 76251c0944e711b69c714ae98bee1e0fe636d98d
cp /path/to/kirimasim-bench/simulators/xezim.Cargo.lock Cargo.lock
cargo +1.100.1 build --release --locked
target/release/xezim -V
```

## 計測の前に

1. `python3 tools/check_lists.py` は 28 の設計を `.cache/workloads` へ取得し、SHA-256 を `workloads/w1.toml` と突き合わせて、ツールとケースの数を出力します。違うファイルがあれば、そこで止まります。
2. `python3 tools/local_ci.py` は、著作権とライセンスの行、`requirements-dev.txt` で固定した版の ruff、テスト、ロックファイルとワークロードの一覧の項目、文書を確かめます。

## 計測を行う

1. 計測のフォルダを決めます。`results/<YYYY-MM-DD>-<os>-<arch>` で、たとえば `results/2026-12-08-linux-x86_64` です。
2. 各シミュレータの実行ファイルを与えます。

```sh
python3 tools/run_session.py \
  --exe kirimasim=/path/to/kirimasim \
  --exe icarus=/path/to/bin/iverilog \
  --exe verilator=/path/to/bin/verilator \
  --out results/2026-12-08-linux-x86_64
```

3. 実行ツールは各設計を一度 `.cache/workloads` へ取得し、シミュレータごとにビルドし、各仕事の量で `--runs` 回ずつ実行して、フォルダに `results.json` と `summary.md` を書きます。両方をコミットします。

`--exe` を与えないシミュレータは実行せず、要約には実行したシミュレータだけが出ます。GitHub のランナーで取った時間は結果にしません。数字は保守者の機械で取ります。

![方法。+n=1 のウォームアップでプログラムを一度動かす。そのあと --runs 回、+n=1 の実行と +n=N の実行を交互に行う。それぞれの中央値を取り、その差をシミュレーションの時間とする。ツールの順は設計ごとに入れ替わる。](diagrams/method.ja.svg)

## プロセッサのワークロード（W2）

W2 は Ibex のプロセッサのワークロードです。ファームウェア、テストベンチ、実行ツールは `workloads/w2/` にあり、メモリマップとビルドの詳細は [W2 の README](../workloads/w2/README.ja.md) にあります。

```sh
python3 tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe icarus=/path/to/iverilog --exe verilator=/path/to/verilator \
  --measure --count 1000 --cycles 100000000 --runs 5 --timeout 7200 \
  --out results/<date>-linux-x86_64
```

- `--record` は結果の行を、比較せずに出力します。
- `--check` は `+n=1` で一度実行し、`expected_small` と比べます。CI はこれを使います。
- `--measure` はウォームアップと計測の組を実行し、`results.json` と `summary.md` を書きます。
- Lyra は x86-64 Linux だけで動きます。WSL2 のハンドオフブランチが、その確認と最初の計測を運びます。
- `--config workloads/w2-coremark.toml` はケース `ibex_coremark` を、既定の 10 回の反復で動かします。CoreMark は EEMBC の商標です。このケースの数字はシミュレータの秒数で、CoreMark のスコアではありません（[W2 の README](../workloads/w2/README.ja.md) を見てください）。このセッションには、`results/<date>-linux-x86_64-coremark` のような専用のフォルダを使います。

## RTLMeter のプロセッサ（W4）

W4 は Verilator の RTLMeter の設計、テストベンチ、ビルド済みのプログラムを、固定したコミットで取得し、SHA-256 で確かめて動かします。設計の一覧は `workloads/w4/` にあり、設計、シミュレータごとのオプション、skip は [W4 の README](../workloads/w4/README.ja.md) にあります。RISC-V のツールチェーンは要りません。

```sh
python3 tools/run_w4.py \
  --exe kirimasim=/path/to/kirimasim --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator --exe xezim=/path/to/xezim \
  --measure --runs 5 --out results/<date>-linux-x86_64-w4
```

- `--record` はすべてのテストを一度動かし、量のあるテストは `+iterations=1` で動かして、その行とサイクル数を出力します。`--record --full` は RTLMeter の量を使います。
- `--check` は同じように動かし、行とサイクル数を比べます。CI はこれを使います。
- `--measure` は量のあるテストを RTLMeter の量で計測し、`results.json` と `summary.md` を書きます。4 値と 2 値のシミュレータは別の表になります。
- `--list workloads/w4/<design>.toml` で設計を、`--only <case>` で `xuantie_c906_memcpy` のようなケースを選べます。
- VeeR のコアの `dhry` と VeeR-EH2 の `dhry_mt` のテストは Dhrystone 2.1 を、XiangShan の `dhry` は Dhrystone 2.2 を動かします。示すのはシミュレータの秒数とメモリだけで、DMIPS などの Dhrystone の数字は示しません。
- XiangShan と Vortex は DPI-C で C++ のファイルを呼びます。kirimasim のために、実行ツールは `$CXX`、なければ `c++` でそれを共有ライブラリにします。`svdpi.h` を include する C++ のファイルには、kirimasim 自身の写しのフォルダを `--dpi-include kirimasim=<folder>` で渡します。詳しくは W4 の README にあります。
- RTLMeter の量は、4 値のシミュレータには長すぎます。[2026-12-13 の試行](notes/w4-full-count-trial-2026-12-13.ja.md)では、ほかの作業をしていた機械で、kirimasim の XuanTie-E902 が 1 回に 6:21:16 かかりました。計測ではこれを 5 回動かします。`--only` でケースを選び、`--timeout` には一番長い実行より長い値、たとえば 36000 秒を渡してください。[レビュー](notes/plan-review-2026-12-24.ja.md)の R3 は、これらのシミュレータの量を減らすことを提案しています。

## 実行ツールが記録するもの

| 部分 | 内容 |
| --- | --- |
| `results.json` | schema、ロックファイルの SHA-256、status、機械、版、すべての実行 |
| `summary.md` | `results.json` から作る、計測の表 |
| `info.machine` | CPU の型、コア数、メモリ、OS、負荷平均。ホスト名とユーザー名はなし |

診断の出力では、機械のディレクトリの代わりに `${WORK}`、`${PROJECT_ROOT}`、`${HOME}` が入ります。`status` は `ok` で、最後のシミュレータの前に止まった W2 の計測では `incomplete` です。誤りとわかった計測は書き換えずに印を付け、`withdrawn` に変えて `reason` を足します。

## 時間を取らずに確かめる

```sh
python3 tools/run_session.py --exe kirimasim=/path/to/kirimasim \
  --exe icarus=/path/to/bin/iverilog --exe verilator=/path/to/bin/verilator --check
```

各ケースを `+n=1` で一度ずつ実行し、`expected_small` の行を出すことを確かめます。時間は残しません。CI はこれを Ubuntu 24.04 と macOS 26 で実行します。

## オプション

| オプション | 意味 | 既定 |
| --- | --- | --- |
| `--exe NAME=PATH` | シミュレータとその実行ファイル。繰り返す | なし |
| `--runs N` | 各仕事の量での実行回数 | 5 |
| `--check` | 各ケースを `+n=1` で一度だけ動かし、時間を残さない | 切 |
| `--only NAME ...` | その名前のケースだけ | すべて |
| `--timeout S` | 1 回の実行の秒数の上限 | 600 |
| `--cache DIR` | 設計を取得する場所 | `.cache/workloads` |

## 未確認

- 静かな機械で、1 回の計測の全体にどれだけかかるか。最初の計測でわかります。
- 固定した版のどのシミュレータでも、どのケースも全部の量で `expected` の行を出すか。CI が確かめるのは仕事の量 1 だけです。最初の計測でわかります。
