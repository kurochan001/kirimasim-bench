# W4：RTLMeter のプロセッサ（M5）

[English](README.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

このディレクトリには、W4 の設計の一覧と、その実行で使うサイクルの計数器があります（[提案](../../docs/notes/rtlmeter-proposal.ja.md)、2026-12-12 に承認。[第 3 段の提案](../../docs/notes/rtlmeter-stage3-proposal.ja.md)、2026-12-12 に承認）。設計、そのテストベンチ、ビルド済みのプログラムは、Verilator の RTLMeter（<https://github.com/verilator/rtlmeter>）の `426a12ccd3bd78dbdfe6ea2785a0f1c301eca2c0` から来ています。そのコミットから取得して SHA-256 で確かめ、ここには一つも写しません。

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
| `xiangshan_mini_chisel6.toml` | XiangShan、構成 `mini-chisel6` | 3 | MulanPSL-2.0 | `dhry` | 975 | 341,981 |
| `vortex_mini.toml` | Vortex、構成 `mini` | 3 | Apache-2.0 と SHL-0.51 | `sgemm`、`saxpy` | それぞれ 3 | 4,186,488、3,846,786 |

- 量と期待するサイクル数は、各 descriptor にある RTLMeter 自身のものです。
- 各一覧にはテスト `hello` もあります。量を取らず、確かめるだけで、計測はしません。
- 各 descriptor が名指すライセンスのファイルは、2026-12-12 に固定したコミットで読みました。XiangShan のもの以外は、どれも Apache License 2.0 です。第 1 段と第 2 段の設計と Vortex のフォルダ、XiangShan のうち W4 が使うファイルを探しても、GPL、LGPL、EUPL の文は見つかりませんでした。各一覧には、設計の元のリポジトリとコミットがあります。
- XiangShan の `LICENSE-XiangShan` は Mulan Permissive Software License, Version 2 で、中国語と英語で書かれています。英語の文を 2026-12-12 に読みました。著作権と特許の許諾を与え、配る人にライセンスを渡して表示を残すことを求め、コピーレフトの条項はなく、契約によって効力を持つものではありません。2 つが食い違うときは中国語の文に従う、と書かれていて、その文は読んでいません。
- OpenTitan のデバッグモジュールの 10 ファイル（`dm_*.sv`、`dmi_*.sv`、`debug_rom*.sv`）は、ヘッダーに Solderpad Hardware License 0.51 を掲げています。このライセンスは 2026-12-12 に読みました。Apache License 2.0 を元にしていて、契約によって効力を持つものではなく、利用者はその作品を Apache License 2.0 のもとにあるものとして扱えます。Vortex の浮動小数点の演算器の 21 ファイル（`src/fpnew/` の下）も、これを掲げています。ほかの設計のフォルダには、このライセンスはありません。
- 第 1 段と第 2 段の descriptor には C++ のファイルがなく、第 2 段のフォルダを探しても `import "DPI-C"` は見つかりませんでした。第 3 段の descriptor には C++ のファイルがあります。「C++ と DPI-C」を見てください。

## シミュレータ

2026-12-12 に macOS arm64 のマシンで、`+iterations=1` で、kirimasim 0.6.1、手元でビルドした Icarus Verilog 14.0（devel）、Verilator 5.054、Xezim 0.11.7 を使って確かめました。2026-12-12 に Ubuntu の CI でも、固定した版の Icarus 13.0、Verilator 5.054、kirimasim 0.6.1、Xezim 0.11.7 で第 1 段の同じ確認を通り、サイクル数も同じでした。ジョブの上限の 120 分に収まっています。その後 W4 は Ubuntu の CI に専用の脚を持ち、その上限を W4 だけで使うようになりました。2026-12-12 にその脚は第 1 段と第 2 段を約 40 分で通り、サイクル数も同じで、固定した版の Icarus 13.0 も XuanTie-E902 と XuanTie-E906 を通りました。第 3 段は、2026-12-12 に同じ macOS のマシンで、そこでビルドした固定した版の Icarus 13.0 も使って確かめ、Ubuntu の CI に専用の脚を持ちます。2026-12-12 にその脚は、Verilator による XiangShan のビルドを含めて約 30 分で通り、サイクル数も同じでした。Xezim のジョブも Ubuntu で XiangShan を通りました。

固定する版は 2026-12-24 に kirimasim 0.7.1 と Xezim 0.11.8 に進めました。その日の確認は、CI の外の x86-64 の Linux で、`+iterations=1` で行いました。

- kirimasim 0.7.1 は、XuanTie の四つのコアと XiangShan を、0.6.1 と同じサイクル数で通りました。ネイティブモードは C906、E902、E906 を通りました。C910 では、そこから起動する C++ コンパイラが、その機械の 8 GB のメモリを使い切りました。XiangShan は、このモードでは動かしていません。
- Xezim 0.11.8 は、0.11.7 が通った設計をすべて同じサイクル数で通り、VeeR-EH2 も通りました。
- kirimasim の skip と、OpenTitan と Vortex での Xezim の skip は、今も当てはまります。

XiangShan の C++ のコードは、8 GB のアドレス空間を一度に求めます。その機械はこれを拒んだので、メモリを予約せずに求める小さなライブラリを挟んで動かしました。

表は固定した版のものです。同じ日に、Icarus Verilog も含めて、Ubuntu の CI がこの版で通りました。Lyra では、W4 をまだ動かしていません。

| 設計 | kirimasim | Icarus Verilog | Verilator | Xezim |
| --- | --- | --- | --- | --- |
| XuanTie-C906 | 動く | 動く | 動く | 動く |
| XuanTie-C910 | `--timescale=1ns/100ps` で動く | 動く | 動く | 動く |
| VeeR-EL2 | skip | skip | 動く | 動く |
| OpenTitan | skip | skip | 動く | skip |
| VeeR-EH1 | skip | skip | 動く | 動く |
| VeeR-EH2 | skip | skip | 動く | 動く |
| XuanTie-E902 | 動く | 動く | 動く | 動く |
| XuanTie-E906 | 動く | 動く | 動く | 動く |
| XiangShan `mini-chisel6` | 動く | skip | 動く | 動く |
| Vortex `mini` | skip | skip | 動く | skip |

- C910：`` `timescale `` があるのは `tb.v` だけで、kirimasim は、ある設計要素にはあり、ほかにはないときに止まります。このオプションで、ほかの要素に `tb.v` のタイムスケールを与えます。
- kirimasim での C906、C910、E902、E906：`tb.v` の initial ブロックが、キーワード `static` なしで、初期値の付いた変数を宣言しています。kirimasim は 0.6.2 からこれをエラーにします（IEEE 1800-2023 の 6.21）。一覧で `-Wno-error=explicit-static` を渡し、警告に戻します。どちらでも変数は静的です。
- kirimasim での VeeR-EL2、VeeR-EH1、VeeR-EH2：テストベンチは `$readmemh` でプログラムを連想配列に読み込み、kirimasim は 0.7.1 でもこれを実装していません。
- Icarus での VeeR-EL2 と VeeR-EH1：Icarus は、`default:` を使う代入パターンで構文エラーを報告します。`el2_pic_ctrl.sv` と `pic_ctrl.sv` の `localparam int` の配列と、VeeR-EL2 のテストベンチの中です。
- Icarus での VeeR-EH2：Icarus は、構造体の型を持つパラメータ `pt` で構文エラーを報告します。メンバーの名前を使う代入パターンで値を決めているところです（`eh2_param.vh`）。
- kirimasim での OpenTitan：0.7.1 でも、1 ビットの暗黙のネット `scanmode` が、enum 型 `mubi4_t` のポート `scanmode_i` にキャストなしでつながるところで止まります。W4 では使わない `--compat=vcs` を付けると、0.6.1 は代わりに、下限で関数 `prim_util_pkg::vbits` を呼ぶ部分選択で止まり、未実装と報告しました。
- Icarus での OpenTitan：Icarus は、構造体の型の `localparam` にあるメンバーの名前を使う代入パターン（`ibex_pkg.sv`）で構文エラーを、文字列を既定値に持つマクロの引数（`dv_macros.svh`）で不正な `` `define `` を報告します。
- Xezim での OpenTitan：Xezim は止まり、0.11.8 は、幅 0 のインデックス付き部分選択があると報告します。
- Xezim での VeeR-EH2：0.11.7 は版の表示のあと 10 分を超えて何も出しませんでしたが、0.11.8 では動きます。
- Icarus での XiangShan と Vortex：テストベンチは `import "DPI-C"` で C++ のファイルを呼び、固定した版の Icarus 13.0 はそこで構文エラーを報告します。自前の小さな例で確かめました。
- kirimasim での Vortex：kirimasim は 0.7.1 でも、`VX_cache_wrap.sv` などのファイルで止まります。マクロ `UNUSED_VAR` がインタフェースの配列の要素を通る名前に `$bits` を使うところで、`$bits` の呼び出しに階層参照は使えないと報告します。
- Xezim での Vortex：時刻 5 から、Xezim は設計自身のメッセージ「missed mshr replay」と「invalid write enable mask」を出します。`hello` は、Verilator が 40,897 サイクルで終えるところ、103,516 サイクル、10 分を超えても終わりませんでした。0.11.8 でも、15 分の中では終わりませんでした。
- Lyra：2026-12-12 から、実行ツールに Lyra のモデルがあります。固定したコミットの Lyra の `src/lyra/cli/main.cpp` は、kirimasim と同じく slang のドライバーの標準のオプションを登録しています。そこで Lyra にも同じ `-I`、`-D`、`--single-unit` を渡し、C910 には `--timescale=1ns/100ps` も渡します。Lyra は x86-64 の Linux でしか動かないので、まだ W4 を動かしていません。最初の確認は、W2 と同じくメンテナーの Linux マシンで行います。
- `+iterations=1` のサイクル数は 1 サイクルの違いの中で一致します。C906 の `memcpy` は Verilator と Icarus で 19,222、kirimasim と Xezim で 19,221。C910 の `memcpy` は 10,197 と 10,196。VeeR-EL2 の `dhry` は両方で 16,751 です。第 2 段では、XuanTie-E902 の `memcpy` は Verilator と Icarus で 24,100、kirimasim と Xezim で 24,099。XuanTie-E906 の `memcpy` は 32,170 と 32,169。VeeR-EH1 の `dhry` は Verilator と Xezim で 13,990 です。OpenTitan（`sha` 433,515、`aes` 428,316、`rsa` 440,313）と VeeR-EH2（`dhry` 12,820、`dhry_mt` 13,662）は Verilator だけで動きました。RTLMeter の量では、Verilator は計測する 11 のテストすべてで `expectedCycles` とちょうど同じ数を出します。第 3 段では、XiangShan の `dhry` は Verilator と kirimasim で 39,337、Xezim で 39,336、`hello` は 4,804 と 4,803 です。Vortex（`sgemm` 1,395,496、`saxpy` 1,282,262）は Verilator だけで動きました。RTLMeter の量では、Verilator は第 3 段の計測する 3 つのテストでも `expectedCycles` とちょうど同じ数を出します。2026-12-13 には macOS での試行ですべてのシミュレータを RTLMeter の量で動かし、終わったケースはどれも `expectedCycles` との違いが 1 サイクルの中に入りました。Icarus はちょうど同じ数を出し、kirimasim は XuanTie の 4 つのケースで 1 サイクル少なく、XiangShan でちょうど同じ数を出し、Xezim は終えたケースのうち VeeR-EH1 の `dhry` ではちょうど同じ数を、ほかではどれでも 1 サイクル少ない数を出しました。Xezim は VeeR-EL2 の `dhry` を 10 時間の中で終えませんでした。サイクル数と、参考値としての秒数は[ノート](../../docs/notes/w4-full-count-trial-2026-12-13.ja.md)にあります。
- OpenTitan と Vortex は Verilator だけで動くので、計測ではこの 2 つには 2 値の表しかありません。

## 一覧

各一覧には、kirimasim-bench の設定と、RTLMeter の `descriptor.yaml` に書かれたことが入っています。YAML のパッケージが要らないよう、TOML に書き写してあります（P4 の A）。

- 自前のもの：名前、設計とその構成、固定したコミット、読んだライセンス、RTLMeter の `tests/post.bash` の合格の行、注記、シミュレータごとの define とオプションとその理由、skip とその理由、使うテスト、`+iterations=1` で記録したサイクル数（`cycles_small`）。
- descriptor から来るもの：その SHA-256、トップのモジュールとメインのクロック、順番どおりのソースと include のファイルとその SHA-256、define、ライセンスのファイル、元のリポジトリ、テストごとの量、期待するサイクル数、プログラムのファイル。第 3 段の設計には、C++ のファイル（`cpp_sources` と `cpp_includes`）とその SHA-256、その define（`cpp_defines`）もあります。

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

試行の結果はこれに合っています。Verilator と違うシミュレータは、1 サイクル少なく数え、多く数えることはなく、その違いはどの量でも 1 サイクルのままです。XuanTie-C906 の `memcpy` は、`+iterations=1` で 19,222 に対して 19,221、RTLMeter の量で 2,694,375 に対して 2,694,374 です。XuanTie-E902 の `memcpy` は、54,683,189 サイクルのあとでも 1 サイクル少ないだけです。設計の動きが違うなら、量が増えるほど違いは広がるはずです。終わった実行はどれも、合格になる行を出しました。その判定にサイクル数は使っていません。最後の立ち上がりを数えるかどうかはテストベンチにもよります。Xezim は VeeR-EH1 で、kirimasim は XiangShan で、どちらの量でもちょうど同じ数を出します。2026-12-13 に、コミットしない計数器の試しで、違いがその最後の立ち上がりであることを `+iterations=1` で確かめました。XuanTie-C906 と XuanTie-E902 の `memcpy` では、`$finish` の時刻が立ち上がりと重なります。Verilator と Icarus はその立ち上がりを数えます。kirimasim と Xezim はクロックが上がる前に `$finish` を実行するので、終わったときクロックは低いままです。それより前の立ち上がりは、4 つとも同じに数えます。XiangShan の `hello` でも `$finish` は立ち上がりと重なります。Verilator と kirimasim はそれを数え、Xezim はクロックが上がったあと、計数器がそれを見る前に終わります。VeeR-EH1 の `dhry` では `$finish` が 2 つの立ち上がりの間にあるので、Verilator と Xezim は一致します。ほかのケースと RTLMeter の量は試していません。その違いも同じ 1 サイクルです。

## 結果の行

テストベンチには、すべての設計に共通して出すものがありません。そこで実行ツールが出力から行を作ります（P6 の A）。`<list>_<test> n=<count> pass=1` で、量はテストベンチが `Iterations: <count>` として出したもの、`pass=1` は一覧の合格の行がすべて出力にあることを表します。これは RTLMeter 自身の確認と同じです。`hello` は量を取らず、行は `<list>_hello pass=1` です。

## コマンド

実行ツールは、どのシミュレータにも同じファイル、include のフォルダ、define を渡します。define には `__RTLMETER_MAIN_CLOCK` と一覧のものを、include には計数器のためのフォルダ `rtl/` を加えます。

- kirimasim：W2 と同じく `--top=<top> --single-unit`。
- Icarus Verilog：`iverilog -g2012 -s <top>` のあと `vvp -n`。
- Verilator：W1 と W2 と同じく `--binary --timing --threads 1 -Wno-fatal`。descriptor にある Verilator 自身のオプション（`--autoflush` と lint のオプション）は使いません（P7）。
- Xezim：W1 と W2 と同じく `--no-cache --max-time 1000s -s <top>`。
- Lyra：W2 と同じく `build --top <top> --single-unit` のあと、それが書いたプログラム。

`XEZIM_INIT_ZERO=1` のような、初期値を変えるオプションは、どのシミュレータにも渡しません（P7）。VeeR-EL2、VeeR-EH1、VeeR-EH2、OpenTitan、Vortex には、すべてのシミュレータで define の `VERILATOR` を渡します。RTLMeter の写しは Verilator で動き、Verilator はこれを定義します。そのときコードは、制約を持つクラス、`std::randomize`、一部のアサーションなど、Verilator が動かさない部分を外します。Vortex は、`UNUSED_VAR` などのマクロを、これが定義されたときにだけ定義します。こうして、どのシミュレータも Verilator が動かすコードを動かします（P7 の A）。各一覧に、その設計での理由を書いてあります。

## C++ と DPI-C

XiangShan と Vortex のテストベンチは、DPI-C で C++ のファイルを呼びます。XiangShan のものはメモリ、フラッシュ、SD カードを、Vortex のものはメモリをまねます。どのシミュレータにも、一覧の同じ C++ のファイル、include のフォルダ、define を、その文書が書くやり方で渡します（[第 3 段の提案](../../docs/notes/rtlmeter-stage3-proposal.ja.md)、S3 の A）。

- Verilator：C++ のファイルをコマンドラインに置き、フラグはそれぞれ `-CFLAGS` で渡します。RTLMeter と同じく、モデルの中にコンパイルします。
- kirimasim：実行ツールが、ビルドの段として、`c++ -shared -fPIC -std=c++17 -O2`（`$CXX` があれば `c++` の代わりにそれ）で C++ のファイルから共有ライブラリを一つ作り、`-sv_lib` で渡します。
- Xezim：C++ のファイルをファイルの一覧に置き、フラグは一つの `-CFLAGS` で渡します。Xezim が自分の `svdpi.h` でコンパイルします（その `docs/dpi-guide.md`）。
- Lyra：C++ のファイルごとに `--dpi-link`。Lyra にはそのフラグのオプションがありません。
- Icarus Verilog：上のとおり skip します。

Vortex の `memory.cpp` は `svdpi.h` を include します。このヘッダーは IEEE 1800（附属書 I）から来ているので、このリポジトリには写しを置きません。Verilator と Xezim は自分のものを使います。実行ツールが kirimasim のために作るライブラリには、`--dpi-include kirimasim=<folder>` で kirimasim 自身の写しのフォルダを渡します。kirimasim のリリースでは `include`、ソースでは `src/kernel/include/` です。kirimasim では Vortex を skip し、XiangShan の C++ のファイルは `svdpi.h` を include しないので、CI はこのオプションを使いません。

## 実行

```sh
python3 tools/run_w4.py --exe verilator=/path/to/verilator --record
python3 tools/run_w4.py --exe lyra=/path/to/lyra --check
python3 tools/run_w4.py --exe kirimasim=/path/to/kirimasim --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator --exe xezim=/path/to/xezim --check
python3 tools/run_w4.py --exe kirimasim=/path/to/kirimasim --dpi-include kirimasim=/path/to/kirimasim-0.7.1/include \
  --list workloads/w4/vortex_mini.toml --check
python3 tools/run_w4.py --exe verilator=/path/to/verilator --record --slow
python3 tools/run_w4.py --exe ... --mode all --measure --out results/<date>-linux-x86_64-w4
```

実行ツールは、ケースが一つ終わるごとに `results.json` と `summary.md` を書きます。実行ごとのサイクル数は `results.json` にあります。表は 1,000 クロックサイクルあたりの秒数で、読み方は[計測の方法](../../docs/METHOD.ja.md)にあります。

## 二つの量

RTLMeter の量は Verilator に合わせて選ばれています。その量では、ほかのシミュレータの 1 回が何時間にもなることがあります（[2026-12-13 の試行](../../docs/notes/w4-full-count-trial-2026-12-13.ja.md)）。そこで九つのテストに、設計をコンパイルしないシミュレータのための小さい量 `count_slow` を置きます（[レビュー](../../docs/notes/plan-review-2026-12-24.ja.md) の R3）。

| テスト | RTLMeter の量 | 小さい量 | そのサイクル数 |
| --- | --- | --- | --- |
| XuanTie-C906 `memcpy` | 7,000 | 500 | 211,422 |
| XuanTie-C910 `memcpy` | 900 | 30 | 17,881 |
| XuanTie-E902 `memcpy` | 60,000 | 1,000 | 934,189 |
| XuanTie-E906 `memcpy` | 21,000 | 700 | 545,264 |
| VeeR-EL2 `dhry` | 17,500 | 60 | 36,991 |
| VeeR-EH1 `dhry` | 38,000 | 1,000 | 312,493 |
| VeeR-EH2 `dhry` | 7,700 | 100 | 37,916 |
| VeeR-EH2 `dhry_mt` | 6,300 | 100 | 43,135 |
| XiangShan `dhry` | 975 | 20 | 45,487 |

- サイクル数は 2026-12-24 に Verilator 5.054 で記録しました。Verilator の数は正確に一致する必要があります。ほかのシミュレータは、ほかの量のときと同じく 1 サイクル違ってもかまいません。
- 量は、試行での速さをもとに、1 回が 10 分を超えないことを目安に決めました。XiangShan は例外です。試行と同じ条件なら、kirimasim では `+iterations=1` の 1 回だけでおよそ 12 分かかります。
- OpenTitan と Vortex は Verilator だけで動くため、小さい量はありません。

## Dhrystone

VeeR-EL2、VeeR-EH1、VeeR-EH2 の `dhry` と、VeeR-EH2 の `dhry_mt` のテストは、RTLMeter が用意した Dhrystone 2.1 のプログラムのイメージを動かします。示すのはシミュレータの秒数とメモリだけで、DMIPS などの Dhrystone の数字は示さず、W4 のサマリーはその注記で始まります。3 つのコアのリポジトリにある Dhrystone のソースには、ライセンスの行がありません（P5 の A）。VeeR-EH1 と VeeR-EH2 については、2026-12-12 に `origin` が名指すコミットで確かめました。XiangShan の `dhry` は Dhrystone 2.2 のプログラムのイメージを動かし、同じ注記を持ちます。そのソースのライセンスは未確認です。

## 未確認

- Xezim が VeeR-EL2 の `dhry` を、毎秒約 77 サイクル、VeeR-EH1 の 10 分の 1 以下の速さでしか動かさず、RTLMeter の量を 10 時間の中で終えなかった理由。Xezim の診断をもっと出すか、後の版で分かります。
- 静かな機械で、RTLMeter の量に各シミュレータがかかる時間。2026-12-13 の参考値は、ほかの作業をしていた機械のものです。最初の計測で分かります。
- Lyra がこのオプションで設計を動かせるか、C910 に `--timescale` が要るか。メンテナーの Linux マシンでの `--check` で分かります。
- ビルド済みの各プログラムと、Dhrystone 2.1 のライセンス（提案を見てください）。
- OpenTitan での Xezim のエラーが、どの部分選択のものか。Xezim の診断をもっと出して動かせば分かります。
- kirimasim のネイティブモードが、メモリの多い機械で C910 と XiangShan をビルドできるか。保守者の機械で動かせば分かります。
- Lyra が `--dpi-link` で XiangShan と Vortex を動かせるか。メンテナーの Linux マシンでの `--check` で分かります。
- Xezim の計測の実行が、XiangShan の C++ のファイルのコンパイルを含むか、キャッシュから読み込むか。最初の計測で分かります。
- Xezim が Vortex でエラーを報告する理由。後の版か、その診断をもっと出せば分かります。
- XiangShan の Dhrystone 2.2 と Vortex のプログラムのライセンス。`origin` が名指すコミットでのそのソースで分かります。
