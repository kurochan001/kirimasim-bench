# ユーザーマニュアル

[English](USER_MANUAL.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

kirimasim-bench の計測を行い、その結果をコミットする手順です。目的と原則は[計画](PLAN.ja.md)に、測り方は[方法](METHOD.ja.md)に、リポジトリの規則は[CONTRIBUTING](../CONTRIBUTING.ja.md)にあります。

## 必要なもの

- Python 3.12 以降と git。実行ツールとその検査は標準ライブラリだけを使います。
- `simulators/lock.toml` の版のシミュレータ。実行ツールがビルドするのは各設計であり、シミュレータそのものではありません。
- Verilator、Lyra、kirimasim のネイティブモードのための C++ コンパイラ。Lyra は `clang++` を使います。
- W2 には `riscv64-unknown-elf-gcc`。W3 を Verilator で動かすには z3 のプログラム。

## シミュレータを用意する

`simulators/lock.toml` には、各ツールのコミットと、最適化したビルドのコマンド（`build`）があります。計測にはこのビルドを使ってください。別のビルドは、ずっと遅いことがあります。測らないものは省いてかまいません。

### kirimasim

固定したリリースのページから、機械に合うアーカイブ（`kirimasim-0.7.1-linux-x86_64.tar.gz` か `kirimasim-0.7.1-macos-arm64.tar.gz`）を取得し、SHA-256 をロックファイルと比べてから展開します。プログラムは `bin/kirimasim` です。

### Icarus Verilog と Verilator

```sh
git clone https://github.com/steveicarus/iverilog.git
cd iverilog
git checkout dfeee909ed9f20b4870dd93423156c0170c0e1ff
sh autoconf.sh
./configure --prefix="$HOME/tools/iverilog"
make CFLAGS="-g -O2 -std=gnu17"
make install
```

```sh
git clone https://github.com/verilator/verilator.git
cd verilator
git checkout bbb60a403932a9f695cb6ff001ceb73de6ad9234
autoconf
./configure --prefix="$HOME/tools/verilator"
make -j8
make install
```

実行ツールは、`iverilog` と `verilator` のあるディレクトリから `vvp` と `verilator_bin` を使います。

### Xezim

Xezim は、ロックファイルが示す Rust の版と `Cargo.lock` でビルドします。こうすると、どのビルドも同じクレートを使います。`PATH` に Clang と LLVM のツールが要ります。macOS では Homebrew の `llvm` を先頭に置きます。最後のコマンドは `xezim version 0.11.8` を表示します。

```sh
rustup toolchain install 1.100.1 --profile minimal
git clone https://github.com/aionhw/xezim.git
cd xezim
git checkout 535e2ee81fd1dc5cd2fd7abe6e623cc8d768b46e
cp /path/to/kirimasim-bench/simulators/xezim.Cargo.lock Cargo.lock
cargo +1.100.1 build --release --locked
target/release/xezim -V
```

### Lyra

Lyra は x86-64 の Linux だけで動きます。`-c opt` は必ず付けてください。ないと、Bazel は最適化していないビルドを作ります。プログラムは横のファイルも使うので、Bazel が置いた場所のまま動かします。

```sh
git clone https://github.com/hankhsu1996/lyra.git
cd lyra
git checkout b36e07b9f1e09be7b7e32c52105b9262fa35cb72
bazel build -c opt //:lyra
```

プログラムは `bazel-bin/lyra` です。

## 計測の前に

1. `python3 tools/check_lists.py` は W1 の設計を `.cache/workloads` へ取得し、SHA-256 をすべて確かめます。違うファイルがあれば、そこで止まります。
2. `python3 tools/local_ci.py` は、著作権とライセンスの行、`requirements-dev.txt` で固定した版の ruff、テスト、ロックファイルと一覧の項目、文書を確かめます。
3. 測るワークロードを `--check` と `--mode all` で一度動かします。時間は残しません。長い計測の前に、足りないコンパイラやパスの間違いが分かります。
4. 計測が終わるまで、機械でほかのことをしないでください。ほかのビルド、テスト、重いプログラムは動かしません。ノート PC では電源をつなぎます。

## W1 を計測する

計測のフォルダは `results/<YYYY-MM-DD>-<os>-<arch>` です。

```sh
python3 tools/run_session.py \
  --exe kirimasim=/path/to/kirimasim \
  --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator \
  --exe xezim=/path/to/xezim \
  --mode all --out results/<date>-linux-x86_64
```

実行ツールは設計が一つ終わるごとに `results.json` と `summary.md` を書くので、途中で止まっても終わった分は残ります。2 つのファイルをそのままコミットします。`--exe` を与えないシミュレータは動かしません。

手順の全体は、[W1 の最初の計測のノート](notes/w1-first-session.ja.md)で一通りたどれます。

## プロセッサ（W2）

W2 はプログラムを動かす Ibex です。ファームウェア、メモリマップ、テストベンチは [W2 の README](../workloads/w2/README.ja.md) にあります。

```sh
python3 tools/run_w2.py \
  --exe kirimasim=/path/to/kirimasim --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator \
  --mode all --measure --out results/<date>-linux-x86_64-w2
```

- `--check` は量 1 で一度動かして行を比べます。CI はこれを使います。`--record` は比べずに行を出力します。
- `--config workloads/w2-coremark.toml` はケース `ibex_coremark` を動かします。CoreMark は EEMBC の商標です。このケースの数字はシミュレータの秒数で、CoreMark のスコアではありません。計測には `-w2-coremark` で終わる専用のフォルダを使います。
- 実行ツールはモードが一つ終わるごとにファイルを書きます。

## UVM（W3）

W3 は、一つのライブラリ（Accellera UVM 2020.3.2）を使う 7 つの UVM のケースです。説明は [W3 の README](../workloads/w3/README.ja.md) にあります。

```sh
python3 tools/run_w3.py \
  --exe kirimasim=/path/to/kirimasim --exe verilator=/path/to/verilator \
  --exe xezim=/path/to/xezim \
  --mode all --measure --out results/<date>-linux-x86_64-w3
```

- 実行ツールは accellera.org からライブラリを取得して確かめます。手で取得したものは `--uvm <フォルダ>` で渡します。
- どのモードも、最初のケースの前に一度だけビルドします。
- `--check` と `--record` は W2 と同じです。

## RTLMeter のプロセッサ（W4）

W4 は Verilator の RTLMeter の設計、テストベンチ、ビルド済みのプログラムを、固定したコミットで取得し、SHA-256 で確かめて動かします。設計、シミュレータごとのオプション、skip は [W4 の README](../workloads/w4/README.ja.md) にあります。RISC-V のツールチェーンは要りません。

```sh
python3 tools/run_w4.py \
  --exe kirimasim=/path/to/kirimasim --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator --exe xezim=/path/to/xezim \
  --mode all --measure --out results/<date>-linux-x86_64-w4
```

- `--list workloads/w4/<design>.toml` で設計を、`--only <case>` で `xuantie_c906_memcpy` のようなケースを選べます。まずは設計を一つずつ測るのがよいです。
- Verilator は RTLMeter の量を使い、ほかのシミュレータは、一覧にあれば小さな量を使います。理由は [2026-12-13 の試行](notes/w4-full-count-trial-2026-12-13.ja.md)にあります。ほかの作業をしていた機械で、RTLMeter の量の XuanTie-E902 は kirimasim で 1 回に 6:21:16 かかりました。
- `--check` は各テストを一度ずつ動かします。量のあるテストは `+iterations=1` です。そして行とサイクル数を比べます。CI はこれを使います。`--record` はそれらを出力します。`--record` に `--full` を付けるとモードごとの量を、`--slow` を付けるとどのモードでも小さいほうの量を使います。
- VeeR のコアの `dhry` と VeeR-EH2 の `dhry_mt` のテストは Dhrystone 2.1 を、XiangShan の `dhry` は Dhrystone 2.2 を動かします。示すのはシミュレータの秒数とメモリだけで、DMIPS などの Dhrystone の数字は示しません。
- XiangShan と Vortex は DPI-C で C++ のファイルを呼びます。kirimasim のために、実行ツールは `$CXX`、なければ `c++` でそれを共有ライブラリにします。`svdpi.h` を include する C++ のファイルには `--dpi-include kirimasim=<folder>` が要ります。kirimasim のリリースの `include` です。

## オプション

どの実行ツールにも次のオプションがあります。

| オプション | 意味 | 既定 |
| --- | --- | --- |
| `--exe NAME=PATH` | シミュレータとその実行ファイル。繰り返す | なし |
| `--mode NAME ...` | 動かす `simulators/lock.toml` のモード。`all` ですべて | ツールと同じ名前のモード |
| `--runs N` | 各仕事の量での実行回数 | 5 |
| `--core N` | Linux で 1 スレッドの実行に使うコア。`none` で固定しない | コア 0 以外で一番速いコア |
| `--any-version` | 固定した版ではないプログラムを測り、結果にそう書く | 切 |
| `--check` | 各ケースを量 1 で一度だけ動かし、時間を残さない | 切 |
| `--record` | 比べずに行を出力する | 切 |
| `--only NAME ...` | その名前のケースだけ。W2 のケースは一つ | すべて |
| `--timeout S` | 1 回のビルドか実行の秒数の上限 | 600。W2 と W4 の計測、W3 では 3600 |
| `--cache DIR` | ファイルを取得する場所 | `.cache` の下のフォルダ |

## 計測が記録するもの

| 部分 | 内容 |
| --- | --- |
| `results.json` | schema、ロックファイルと一覧の SHA-256、status、機械、ツール、モードと、すべての実行の秒数、メモリ、負荷、行 |
| `summary.md` | `results.json` から作る、計測の表 |

- 機械については、CPU の型、コア数、メモリ、OS、コンパイラを残します。ホスト名とユーザー名は残しません。
- コマンドと診断の出力では、機械のディレクトリの代わりに `${WORK}`、`${CACHE}`、`${HOME}` などの名前が入ります。
- `status` の値は[方法](METHOD.ja.md)にあります。誤りとわかった計測は書き換えずに印を付け、`withdrawn` に変えて `reason` を足します。

## 未確認

- 静かな機械で、1 回の計測の全体にどれだけかかるか。最初の計測でわかります。
- どのシミュレータも全部の量で `expected` の行を出すか。CI が確かめるのは量 1 だけです。最初の計測でわかります。
