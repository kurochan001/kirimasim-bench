# W4：RTLMeter のプロセッサ（M5）

[English](README.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

このディレクトリには、W4 の設計の一覧と、その実行で使うサイクルの計数器があります（[提案](../../docs/notes/rtlmeter-proposal.ja.md)、2026-12-12 に承認）。設計、そのテストベンチ、ビルド済みのプログラムは、Verilator の RTLMeter（<https://github.com/verilator/rtlmeter>）の `426a12ccd3bd78dbdfe6ea2785a0f1c301eca2c0` から来ています。そのコミットから取得して SHA-256 で確かめ、ここには一つも写しません。

## 設計

| 一覧 | 設計 | 段 | ライセンス | 計測するテスト | 量 | 期待するサイクル数 |
| --- | --- | --- | --- | --- | --- | --- |
| `xuantie_c906.toml` | XuanTie-C906 | 1 | Apache-2.0 | `memcpy` | 7,000 | 2,694,375 |
| `xuantie_c910.toml` | XuanTie-C910 | 1 | Apache-2.0 | `memcpy` | 900 | 232,771 |
| `veer_el2.toml` | VeeR-EL2、構成 `default` | 1 | Apache-2.0 | `dhry` | 17,500 | 5,984,259 |
| `opentitan.toml` | OpenTitan | 2 | Apache-2.0 と SHL-0.51 | `sha`、`aes`、`rsa` | それぞれ 3 | 679,627、665,044、700,037 |
| `veer_eh1.toml` | VeeR-EH1、構成 `default` | 2 | Apache-2.0 | `dhry` | 38,000 | 11,338,857 |
| `veer_eh2.toml` | VeeR-EH2、構成 `default` | 2 | Apache-2.0 | `dhry`、`dhry_mt` | 7,700、6,300 | 1,945,683、1,872,247 |
| `xuantie_e902.toml` | XuanTie-E902 | 2 | Apache-2.0 | `memcpy` | 60,000 | 54,683,189 |
| `xuantie_e906.toml` | XuanTie-E906 | 2 | Apache-2.0 | `memcpy` | 21,000 | 15,445,464 |

- 量と期待するサイクル数は、各 descriptor にある RTLMeter 自身のものです。
- 各一覧にはテスト `hello` もあります。量を取らず、確かめるだけで、計測はしません。
- 各 descriptor が名指すライセンスのファイルは、2026-12-12 に固定したコミットで読みました。どれも Apache License 2.0 です。8 つの設計のフォルダを探しても、GPL、LGPL、EUPL の文は見つかりませんでした。各一覧には、設計の元のリポジトリとコミットがあります。
- OpenTitan のデバッグモジュールの 10 ファイル（`dm_*.sv`、`dmi_*.sv`、`debug_rom*.sv`）は、ヘッダーに Solderpad Hardware License 0.51 を掲げています。このライセンスは 2026-12-12 に読みました。Apache License 2.0 を元にしていて、契約によって効力を持つものではなく、利用者はその作品を Apache License 2.0 のもとにあるものとして扱えます。ほかの設計のフォルダには、このライセンスはありません。
- 第 2 段の descriptor には C++ のファイルがなく、そのフォルダを探しても `import "DPI-C"` は見つかりませんでした。

## シミュレータ

2026-12-12 に macOS arm64 のマシンで、`+iterations=1` で、kirimasim 0.6.1、手元でビルドした Icarus Verilog 14.0（devel）、Verilator 5.054、Xezim 0.11.7 を使って確かめました。2026-12-12 に Ubuntu の CI でも、固定した版の Icarus 13.0、Verilator 5.054、kirimasim 0.6.1、Xezim 0.11.7 で第 1 段の同じ確認を通り、サイクル数も同じでした。ジョブの上限の 120 分に収まっています。その後 W4 は Ubuntu の CI に専用の脚を持ち、その上限を W4 だけで使うようになりました。2026-12-12 にその脚は第 1 段と第 2 段を約 40 分で通り、サイクル数も同じで、固定した版の Icarus 13.0 も XuanTie-E902 と XuanTie-E906 を通りました。

| 設計 | kirimasim 0.6.1 | Icarus Verilog | Verilator | Xezim 0.11.7 |
| --- | --- | --- | --- | --- |
| XuanTie-C906 | 動く | 動く | 動く | 動く |
| XuanTie-C910 | `--timescale=1ns/100ps` で動く | 動く | 動く | 動く |
| VeeR-EL2 | skip | skip | 動く | 動く |
| OpenTitan | skip | skip | 動く | skip |
| VeeR-EH1 | skip | skip | 動く | 動く |
| VeeR-EH2 | skip | skip | 動く | skip |
| XuanTie-E902 | 動く | 動く | 動く | 動く |
| XuanTie-E906 | 動く | 動く | 動く | 動く |

- C910：`` `timescale `` があるのは `tb.v` だけで、kirimasim は、ある設計要素にはあり、ほかにはないときに止まります。このオプションで、ほかの要素に `tb.v` のタイムスケールを与えます。
- kirimasim での VeeR-EL2、VeeR-EH1、VeeR-EH2：テストベンチは `$readmemh` でプログラムを連想配列に読み込み、kirimasim 0.6.1 はこれを実装していません。
- Icarus での VeeR-EL2 と VeeR-EH1：Icarus は、`default:` を使う代入パターンで構文エラーを報告します。`el2_pic_ctrl.sv` と `pic_ctrl.sv` の `localparam int` の配列と、VeeR-EL2 のテストベンチの中です。
- Icarus での VeeR-EH2：Icarus は、構造体の型を持つパラメータ `pt` で構文エラーを報告します。メンバーの名前を使う代入パターンで値を決めているところです（`eh2_param.vh`）。
- kirimasim での OpenTitan：1 ビットの暗黙のネット `scanmode` が、enum 型 `mubi4_t` のポート `scanmode_i` にキャストなしでつながるところで止まります。W4 では使わない `--compat=vcs` を付けると、代わりに、下限で関数 `prim_util_pkg::vbits` を呼ぶ部分選択で止まり、未実装と報告します。
- Icarus での OpenTitan：Icarus は、構造体の型の `localparam` にあるメンバーの名前を使う代入パターン（`ibex_pkg.sv`）で構文エラーを、文字列を既定値に持つマクロの引数（`dv_macros.svh`）で不正な `` `define `` を報告します。
- Xezim での OpenTitan：Xezim は最初のサイクルの前に止まり、幅 0 のインデックス付き部分選択から、大きさ 0 の配列の次元ができたと報告します。
- Xezim での VeeR-EH2：`hello` で、Xezim は版の表示のあと 10 分を超えて何も出しません。プロセスのサンプルでは、イベントループの中にいます。
- Lyra：2026-12-12 から、実行ツールに Lyra のモデルがあります。固定したコミットの Lyra の `src/lyra/cli/main.cpp` は、kirimasim と同じく slang のドライバーの標準のオプションを登録しています。そこで Lyra にも同じ `-I`、`-D`、`--single-unit` を渡し、C910 には `--timescale=1ns/100ps` も渡します。Lyra は x86-64 の Linux でしか動かないので、まだ W4 を動かしていません。最初の確認は、W2 と同じくメンテナーの Linux マシンで行います。
- `+iterations=1` のサイクル数は 1 サイクルの違いの中で一致します。C906 の `memcpy` は Verilator と Icarus で 19,222、kirimasim と Xezim で 19,221。C910 の `memcpy` は 10,197 と 10,196。VeeR-EL2 の `dhry` は両方で 16,751 です。第 2 段では、XuanTie-E902 の `memcpy` は Verilator と Icarus で 24,100、kirimasim と Xezim で 24,099。XuanTie-E906 の `memcpy` は 32,170 と 32,169。VeeR-EH1 の `dhry` は Verilator と Xezim で 13,990 です。OpenTitan（`sha` 433,515、`aes` 428,316、`rsa` 440,313）と VeeR-EH2（`dhry` 12,820、`dhry_mt` 13,662）は Verilator だけで動きました。RTLMeter の量では、Verilator は計測する 11 のテストすべてで `expectedCycles` とちょうど同じ数を出します。
- OpenTitan と VeeR-EH2 は Verilator だけで動くので、計測ではこの 2 つには 2 値の表しかありません。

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
- Lyra：W2 と同じく `build --top <top> --single-unit` のあと、それが書いたプログラム。

`XEZIM_INIT_ZERO=1` のような、初期値を変えるオプションは、どのシミュレータにも渡しません（P7）。VeeR-EL2、VeeR-EH1、VeeR-EH2、OpenTitan には、すべてのシミュレータで define の `VERILATOR` を渡します。RTLMeter の写しは Verilator で動き、Verilator はこれを定義します。そのときコードは、制約を持つクラス、`std::randomize`、一部のアサーションなど、Verilator が動かさない部分を外します。こうして、どのシミュレータも Verilator が動かすコードを動かします（P7 の A）。各一覧に、その設計での理由を書いてあります。

## 実行

```sh
python3 tools/run_w4.py --exe verilator=/path/to/verilator --record
python3 tools/run_w4.py --exe lyra=/path/to/lyra --check
python3 tools/run_w4.py --exe kirimasim=/path/to/kirimasim --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator --exe xezim=/path/to/xezim --check
python3 tools/run_w4.py --exe ... --measure --runs 5 --out results/<date>-linux-x86_64-w4
```

実行ツールは、ケースが一つ終わるごとに `results.json` と `summary.md` を書きます。実行ごとのサイクル数は `results.json` にあります。サマリーでは、4 値のシミュレータ（kirimasim、Icarus、Xezim）と 2 値のもの（Verilator）を別の表にします（原則 4）。

## Dhrystone

VeeR-EL2、VeeR-EH1、VeeR-EH2 の `dhry` と、VeeR-EH2 の `dhry_mt` のテストは、RTLMeter が用意した Dhrystone 2.1 のプログラムのイメージを動かします。示すのはシミュレータの秒数とメモリだけで、DMIPS などの Dhrystone の数字は示さず、W4 のサマリーはその注記で始まります。3 つのコアのリポジトリにある Dhrystone のソースには、ライセンスの行がありません（P5 の A）。VeeR-EH1 と VeeR-EH2 については、2026-12-12 に `origin` が名指すコミットで確かめました。

## 未確認

- RTLMeter の量で、すべてのシミュレータが期待するサイクル数を出すか、それにどれだけかかるか。試行は `+iterations=1` で動かし、全部の量を動かしたのは Verilator だけです。最初の計測で分かります。
- Lyra がこのオプションで設計を動かせるか、C910 に `--timescale` が要るか。メンテナーの Linux マシンでの `--check` で分かります。
- ビルド済みの各プログラムと、Dhrystone 2.1 のライセンス（提案を見てください）。
- Xezim 0.11.7 が VeeR-EH2 でどこで止まるか、OpenTitan でのエラーがどの配列のものか。Xezim の診断をもっと出して動かせば分かります。
