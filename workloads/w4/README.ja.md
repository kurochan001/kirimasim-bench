# W4：RTLMeter のプロセッサ（M5）

[English](README.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

このディレクトリには、W4 の設計の一覧と、その実行で使うサイクルの計数器があります（[提案](../../docs/notes/rtlmeter-proposal.ja.md)、2026-12-12 に承認）。設計、そのテストベンチ、ビルド済みのプログラムは、Verilator の RTLMeter（<https://github.com/verilator/rtlmeter>）の `426a12ccd3bd78dbdfe6ea2785a0f1c301eca2c0` から来ています。そのコミットから取得して SHA-256 で確かめ、ここには一つも写しません。

## 第 1 段の設計

| 一覧 | 設計 | ライセンス | 計測するテスト | 量 | 期待するサイクル数 |
| --- | --- | --- | --- | --- | --- |
| `xuantie_c906.toml` | XuanTie-C906 | Apache-2.0 | `memcpy` | 7,000 | 2,694,375 |
| `xuantie_c910.toml` | XuanTie-C910 | Apache-2.0 | `memcpy` | 900 | 232,771 |
| `veer_el2.toml` | VeeR-EL2、構成 `default` | Apache-2.0 | `dhry` | 17,500 | 5,984,259 |

- 量と期待するサイクル数は、各 descriptor にある RTLMeter 自身のものです。
- 各一覧にはテスト `hello` もあります。量を取らず、確かめるだけで、計測はしません。
- 各 descriptor が名指すライセンスのファイルは、2026-12-12 に固定したコミットで読みました。どれも Apache License 2.0 です。3 つの設計のフォルダを探しても、GPL、LGPL、EUPL、Solderpad のライセンスの文は見つかりませんでした。各一覧には、設計の元のリポジトリとコミットがあります。

## シミュレータ

2026-12-12 に macOS arm64 のマシンで、`+iterations=1` で、kirimasim 0.6.1、手元でビルドした Icarus Verilog 14.0（devel）、Verilator 5.054、Xezim 0.11.7 を使って確かめました。2026-12-12 に Ubuntu の CI でも、固定した版の Icarus 13.0、Verilator 5.054、kirimasim 0.6.1、Xezim 0.11.7 で同じ確認を通り、サイクル数も同じでした。ジョブの上限の 120 分に収まっています。

| 設計 | kirimasim 0.6.1 | Icarus Verilog | Verilator | Xezim 0.11.7 |
| --- | --- | --- | --- | --- |
| XuanTie-C906 | 動く | 動く | 動く | 動く |
| XuanTie-C910 | `--timescale=1ns/100ps` で動く | 動く | 動く | 動く |
| VeeR-EL2 | skip | skip | 動く | 動く |

- C910：`` `timescale `` があるのは `tb.v` だけで、kirimasim は、ある設計要素にはあり、ほかにはないときに止まります。このオプションで、ほかの要素に `tb.v` のタイムスケールを与えます。
- kirimasim での VeeR-EL2：テストベンチは `$readmemh` でプログラムを連想配列に読み込み、kirimasim 0.6.1 はこれを実装していません。
- Icarus での VeeR-EL2：Icarus は、`default:` を使う代入パターンで構文エラーを報告します。`el2_pic_ctrl.sv` の `localparam int` の配列と、テストベンチの中です。
- Lyra にはまだ W4 のモデルがありません。include のフォルダと define にどのオプションを取るかが未確認です。
- `+iterations=1` のサイクル数は 1 サイクルの違いの中で一致します。C906 の `memcpy` は Verilator と Icarus で 19,222、kirimasim と Xezim で 19,221。C910 の `memcpy` は 10,197 と 10,196。VeeR-EL2 の `dhry` は両方で 16,751 です。RTLMeter の量では、Verilator は 3 つすべてで `expectedCycles` とちょうど同じ数を出します。

## 一覧

各一覧には、kirimasim-bench の設定と、RTLMeter の `descriptor.yaml` に書かれたことが入っています。YAML のパッケージが要らないよう、TOML に書き写してあります（P4 の A）。

- 自前のもの：名前、設計とその構成、固定したコミット、読んだライセンス、RTLMeter の `tests/post.bash` の合格の行、注記、シミュレータごとの define とオプションとその理由、skip とその理由、使うテスト、`+iterations=1` で記録したサイクル数（`cycles_small`）。
- descriptor から来るもの：その SHA-256、トップのモジュールとメインのクロック、順番どおりのソースと include のファイルとその SHA-256、define、ライセンスのファイル、元のリポジトリ、テストごとの量、期待するサイクル数、プログラムのファイル。

`tools/w4_list.py` は、固定したコミットの RTLMeter のチェックアウトから一覧を書き、自前の設定は残します。固定を動かすときは、新しいコミットをチェックアウトし、一覧の `commit` を変え、書き直して比べます。

```sh
git clone --filter=blob:none --sparse https://github.com/verilator/rtlmeter.git rtlmeter
git -C rtlmeter checkout <commit>
git -C rtlmeter sparse-checkout add designs/XuanTie-C906
python3 tools/w4_list.py --rtlmeter rtlmeter workloads/w4/xuantie_c906.toml
```

`tools/check_lists.py` はすべての一覧の項目を確かめます。`--no-fetch` がなければ、各設計の descriptor、ライセンスのファイル、`tests/post.bash` も取得して、SHA-256 を比べます。

## サイクルの計数器

RTLMeter のトップのモジュールはすべて `__rtlmeter_top_include.vh` を include し、それが `__rtlmeter_utils` をインスタンス化します。RTLMeter 自身のモジュールは `$root` の経路でメインのクロックに届き、Icarus Verilog はこれを受け付けません。`rtl/__rtlmeter_utils.sv` は自前のものです。マクロ `__RTLMETER_MAIN_CLOCK` に入れた `tb.clk` のような素直な階層の名前で、メインのクロックの立ち上がりを数え、シミュレーションが終わるときに `rtlmeter_cycles <count>` を出します。`rtl/__rtlmeter_top_include.vh` がそれをインスタンス化します。

この数は結果の行には入れません。各テストベンチは遅延のあとに `$finish` で終わり、その時刻がクロックの立ち上がりと重なります。その立ち上がりを数えるかどうかは、その時刻の中のイベントの順番で決まり、IEEE 1800 はその順番を決めていません（4.7 節）。そこで実行ツールは、Verilator にはちょうどの数を、ほかのシミュレータには 1 サイクルの違いまでを求めます。比べる相手は、RTLMeter の量では RTLMeter の `expectedCycles`、`+iterations=1` では `cycles_small` です。

## 結果の行

テストベンチには、すべての設計に共通して出すものがありません。そこで実行ツールが出力から行を作ります（P6 の A）。`<list>_<test> n=<count> pass=1` で、量はテストベンチが `Iterations: <count>` として出したもの、`pass=1` は一覧の合格の行がすべて出力にあることを表します。これは RTLMeter 自身の確認と同じです。`hello` は量を取らず、行は `<list>_hello pass=1` です。

## コマンド

実行ツールは、どのシミュレータにも同じファイル、include のフォルダ、define を渡します。define には `__RTLMETER_MAIN_CLOCK` と一覧のものを、include には計数器のためのフォルダ `rtl/` を加えます。

- kirimasim：W2 と同じく `--top=<top> --single-unit`。
- Icarus Verilog：`iverilog -g2012 -s <top>` のあと `vvp -n`。
- Verilator：W1 と W2 と同じく `--binary --timing --threads 1 -Wno-fatal`。descriptor にある Verilator 自身のオプション（`--autoflush` と lint のオプション）は使いません（P7）。
- Xezim：W1 と W2 と同じく `--no-cache --max-time 1000s -s <top>`。

`XEZIM_INIT_ZERO=1` のような、初期値を変えるオプションは、どのシミュレータにも渡しません（P7）。VeeR-EL2 には、すべてのシミュレータで define の `VERILATOR` を渡します。RTLMeter の写しは Verilator で動き、Verilator はこれを定義します。そのときテストベンチは、制約を持つクラスとタスク `init_iccm` を外すので、どのシミュレータも Verilator が動かすコードを動かします（P7 の A）。

## 実行

```sh
python3 tools/run_w4.py --exe verilator=/path/to/verilator --record
python3 tools/run_w4.py --exe kirimasim=/path/to/kirimasim --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator --exe xezim=/path/to/xezim --check
python3 tools/run_w4.py --exe ... --measure --runs 5 --out results/<date>-linux-x86_64-w4
```

実行ツールは、ケースが一つ終わるごとに `results.json` と `summary.md` を書きます。実行ごとのサイクル数は `results.json` にあります。サマリーでは、4 値のシミュレータ（kirimasim、Icarus、Xezim）と 2 値のもの（Verilator）を別の表にします（原則 4）。

## Dhrystone

VeeR-EL2 の `dhry` のテストは、RTLMeter が用意した Dhrystone 2.1 のプログラムのイメージを動かします。示すのはシミュレータの秒数とメモリだけで、DMIPS などの Dhrystone の数字は示さず、W4 のサマリーはその注記で始まります。VeeR-EL2 自身のリポジトリにある Dhrystone のソースには、ライセンスの行がありません（P5 の A）。

## 未確認

- RTLMeter の量で、すべてのシミュレータが期待するサイクル数を出すか、それにどれだけかかるか。試行は `+iterations=1` で動かし、全部の量を動かしたのは Verilator だけです。最初の計測で分かります。
- Lyra が設計を動かせるか、どのオプションでか。その文書と、メンテナーの Linux マシンでの実行で分かります。
- ビルド済みの各プログラムと、Dhrystone 2.1 のライセンス（提案を見てください）。
