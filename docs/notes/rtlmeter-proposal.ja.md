# RTLMeter の提案：RTLMeter のより大きなプロセッサ（W4）

[English](rtlmeter-proposal.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

2026-12-12 に、Verilator の RTLMeter の設計でプロセッサのワークロードを作りたいというメンテナーの依頼を受けて書きました。依頼は `main` の `9da1669` を見て書かれています。その後 `main` には W2 の CoreMark のケースと W2 のテストベンチの修正が入り（`6d5cec8`）、この提案はその両方を踏まえています。何も実装していません。

## 読んだもの、実行したもの、実行していないもの

- RTLMeter の `426a12c` で読んだもの：`README.rst`、`LICENSE`、`docs/source/descriptor.rst`、`docs/source/import.rst`、`docs/source/gettingstarted.rst`、`src/rtlmeter/schema.yaml`。Verilator を動かしてサイクル数を確かめるハーネスのコード、`rtl/`、すべての設計の `descriptor.yaml` とライセンスのファイル、XuanTie-C906、XuanTie-C910、VeeR-EL2、OpenTitan のテストベンチと `tests/post.bash` も読みました。ビルド済みのプログラムのイメージは、中の文字列だけを見ました。
- ほかで読んだもの：`0.11.7` の Xezim の `README.md` と `docs/command-line.md`、RTLMeter が示すコミットでの VeeR-EL2 自身のリポジトリの Dhrystone のヘッダ。
- 取得したが全部は読んでいないもの：下の試行のための、XuanTie-C906、VeeR-EL2、BlackParrot、Caliptra のソースのフォルダ。Apache License 2.0、BSD-3-Clause、Solderpad Hardware License 0.51 のものです。
- 取得していないもの：OpenPiton の `descriptor.yaml` とライセンスのファイル以外のすべて。部品の一つが GPL-2.0 だからです。Verilator、Icarus Verilog など、GPL、LGPL、EUPL のツールのソースは読んでいません。
- macOS arm64 のマシンで、時間を残さない試行として実行したもの：XuanTie-C906 の `hello` と VeeR-EL2 の `hello` を、Verilator 5.054、固定したコミットからビルドした kirimasim 0.6.1、Xezim 0.11.7、手元でビルドした Icarus 14.0（devel）で。kirimasim 0.6.1 のフロントエンドを BlackParrot の `1x1` と Caliptra にもかけました。
- 実行していないもの：RTLMeter 自身のハーネス、`hello` 以外のテスト、C910、OpenTitan とほかの設計、固定した版の Icarus 13.0、x86-64 Linux でしか動かない Lyra。
- 探したが見つからなかったもの：依頼が挙げた、slang と RTLMeter についてのブログの記事、Celox のプルリクエスト #3449 と #4892。依頼に書かれたその内容は、下でほかの方法で確かめるか、未確認として残します。

## RTLMeter とは

- Verilator を測るために作られた、テストベンチ、テストのプログラム、期待するサイクル数のそろったオープンソースの設計の集まりで、<https://github.com/verilator/rtlmeter> にあります。2026-12-12 の `main` の先頭は `426a12ccd3bd78dbdfe6ea2785a0f1c301eca2c0` で、2026-12-11 のコミットです。
- RTLMeter 自身のファイルは Apache License 2.0 です（`LICENSE` と、ハーネスの SPDX の行）。README には、`designs/` は RTLMeter 向けの変更を加えて取り込んだコードで、著作権は作者に残り、ライセンスは設計のフォルダにあると書かれています。各 `descriptor.yaml` は `origin` に、リポジトリ、その完全なコミット、ライセンスのファイルを書いています。
- ハーネスには、Python 3.10、Verilator 5.024 以降、GNU の `time`、Python のパッケージ PyYAML、jsonschema、tabulate、termcolor、numpy、scipy、scikit-learn が要ります。この提案はハーネスを使わず、descriptor に書かれたことを使います。
- `descriptor.yaml` には、順番どおりのソースのファイル、include のファイル、define、トップのモジュール、メインのクロック、Verilator のオプションが書かれています。テストごとには、プログラムのファイル、`+iterations=N` などの引数、タグ、`expectedCycles` があります。構成はこれに足していき、その順番は `docs/source/descriptor.rst` にあります。
- `+iterations` はハーネスにとって特別なものではありません。各テストベンチが `$value$plusargs` で読み、プログラムのメモリに書き込み、プログラムがそこから回数を読みます。
- ハーネスは `rtl/__rtlmeter_utils.sv` で、`$root` の経路を通してメインのクロックの立ち上がりを数えます。その数が `expectedCycles` とちょうど同じでなければ、テストは失敗です。テストは、`tests/post.bash` がテストベンチの合格の行を見つけたときに通ります。XuanTie のコアでは `TEST PASSED`、VeeR では `TEST_PASSED`、OpenTitan では 2 つの行です。
- テストのプログラムはすべてビルド済みのイメージで、プログラムのソースはリポジトリにありません。`docs/source/import.rst` は、実行ファイルをバイナリとして出すよう投稿者に求めています。

## 設計

| 設計 | ライセンス | C++ や DPI-C | 構成 | テスト | フォルダの大きさ |
| --- | --- | --- | --- | --- | --- |
| XuanTie-C906 | Apache-2.0 | なし | 1 つ | hello、cmark、memcpy | 6.6 MB、301 ファイル |
| XuanTie-C910 | Apache-2.0 | なし | 1 つ、`hier` タグ付き | hello、cmark、memcpy | 20.7 MB、477 ファイル |
| XuanTie-E902 | Apache-2.0 | なし | 1 つ | hello、cmark、memcpy | 3.1 MB、130 ファイル |
| XuanTie-E906 | Apache-2.0 | なし | 1 つ | hello、cmark、memcpy | 5.9 MB、256 ファイル |
| VeeR-EL2 | Apache-2.0 | なし | default、hiperf、asic | hello、cmark、cmark_iccm、dhry | 1.9 MB、73 ファイル |
| VeeR-EH1 | Apache-2.0 | なし | default、hiperf、asic | hello、cmark、cmark_iccm、dhry | 1.6 MB、59 ファイル |
| VeeR-EH2 | Apache-2.0 | なし | default、hiperf、asic | EH1 のテストと、マルチスレッドの `_mt` 版 | 2.6 MB、72 ファイル |
| OpenTitan | Apache-2.0 | テストベンチにはなし。RTL は探していない | 1 つ | hello、cmark、sha、rsa、aes | 17.2 MB、660 ファイル |
| HummingbirdV2-E203 | Apache-2.0 | なし | default、nodelay | hello、cmark、dhry | 2.1 MB、142 ファイル |
| Servant | ISC | なし | serv、qerv | hello、cmark、dhry、phil | 0.2 MB、36 ファイル |
| XiangShan | MulanPSL-2.0 | C++ と DPI-C | mini と default、それぞれ chisel3 と chisel6 | hello、cmark、dhry、microbench、linux | 331 MB、45 ファイル |
| Vortex | Apache-2.0 | C++ と DPI-C | mini、sane、huge | hello、sgemm、saxpy | 1.7 MB、148 ファイル |
| Caliptra | Apache-2.0 | descriptor にはなし | 1 つ | hello、hmac、mlkem、sha3、trng | 13.4 MB、660 ファイル |
| BlackParrot | BSD-3-Clause、Solderpad 0.51 | なし | 1x1、2x2、4x4 | hello、cmark、dhry | 4.2 MB、377 ファイル |
| HammerBlade | Solderpad 0.51、BSD-3-Clause、Apache-2.0 | なし | 16x8、2x1 | hello、amoadd | 2.4 MB、182 ファイル |
| OpenPiton | BSD-3-Clause、GPL-2.0（OpenSPARC T1）、Solderpad 0.51、Apache-2.0 | C++ | 1x1 から 32x32 | hello、token、fib、dhry | 21.7 MB、354 ファイル |
| NVDLA | NVIDIA Open NVDLA License and Agreement v1.0 | なし | 1 つ | hello、conv、pool、relu、gnet、anet | 45.4 MB、428 ファイル |

RTLMeter には自前の小さな見本 `Example` もありますが、プロセッサではありません。大きさは `426a12c` のリポジトリのファイル一覧から合計しました。

## 試行

| 試行 | Verilator 5.054 | kirimasim 0.6.1 | Xezim 0.11.7 | Icarus 14.0（devel） |
| --- | --- | --- | --- | --- |
| XuanTie-C906 の `hello` | 通る。3326 サイクルで `expectedCycles` と同じ | 通る。3325 サイクル | 通る。3325 サイクル | 自前のサイクル計数器で通る。3326 サイクル |
| VeeR-EL2 の `hello`、default | 通る。2229 サイクルで `expectedCycles` と同じ | 止まる：連想配列への `$readmemh` が未実装 | 通る。2229 サイクル | 止まる：アンパックの `localparam int` の配列と、制約を持つクラスで構文エラー |
| BlackParrot の `1x1` | 実行していない | 止まる。下に書いたとおり | 実行していない | 実行していない |
| Caliptra | 実行していない | 止まる。下に書いたとおり | 実行していない | 実行していない |

- どの試行も descriptor のファイル、include のフォルダ、define を使い、メインのクロックを `__RTLMETER_MAIN_CLOCK` として渡しました。W2 と同じく、kirimasim は `--single-unit` で、Verilator は `--binary --timing` で動かしました。
- Icarus は RTLMeter のサイクル計数器の `$root` の経路を受け付けません。同じモジュール名の自前の素直な計数器なら、4 つのシミュレータすべてで動きます。
- サイクル数は、シミュレータの間で 1 だけ違います。テストベンチは遅延のあとに `$finish` で終わり、その時刻がクロックの立ち上がりと重なります。その立ち上がりを数えるかどうかは、その時刻の中のイベントの順番で決まり、IEEE 1800 はその順番を決めていません（4.7 節）。このため、サイクル数は結果の行に入れられません（P6）。
- BlackParrot には既定のタイムスケール（`--timescale=1ns/1ps`）が要ります。Verilator のオプション `-Wno-TIMESCALEMOD` もそれを示しています。そのうえで slang は規則を 1 つ報告します。`bp_nonsynth_dram.sv` で、配列 `mem` に `always_ff` の手続きと `initial` ブロックの `$readmemh` の両方が書いており、IEEE 1800 はこれを認めていません（9.2.2.4 節）。`-Wno-multiple-always-assigns` を付けるとフロントエンドは先へ進みますが、kirimasim はそのような設計の実行を断ります。kirimasim 0.6.1 にはそのためのオプションが見当たらないので、descriptor の 8 つの `-G` のパラメータは渡していません。
- RTLMeter の Caliptra には、`VERILATOR` が定義されたときに使うアサーションのマクロ（`caliptra_prim_assert_dummy_macros.svh`）しか入っていません。`-DVERILATOR` がないと、マクロが未定義になります。付けると、slang は定数でない選択への `force` 文 208 か所（10.6.2 節）と、`caliptra_top_tb_axi_complex.sv` で継続代入と手続き代入の両方を受ける変数 46 個（6.5 節）を報告します。両方の規則を緩めるとフロントエンドは 1 秒かからずに先へ進みますが、kirimasim は 46 か所の混在した代入の実行を断ります。
- つまり依頼の調査メモは kirimasim 0.6.1 でも当てはまり、BlackParrot も Caliptra も動きません。原因は、主にテストベンチにある、規格の外の少数の構文です。slang が読めない、elaborate できないということではありません。

## 依頼の調査メモの確認

| メモ | 確かめたか | 見たこと |
| --- | --- | --- |
| リポジトリと先頭の `426a12c` | はい | 2026-12-12 の先頭で、2026-12-11 のコミット |
| RTLMeter は Apache-2.0、設計のライセンスはそのフォルダ | はい | 書かれたとおり。`Example` と HammerBlade の一部は RTLMeter 自身のライセンス |
| ハーネスには Verilator が要る | はい | ほかに Python 3.10 と 7 つの Python のパッケージ |
| descriptor の中身 | はい | 書かれたとおり。構成が足していく順番もある |
| 合否は `tests/post.bash` が決める | はい | VeeR-EL2 は `TEST_PASSED`、C906 は `TEST PASSED`。OpenTitan は 2 つの行が要る |
| テストベンチの `$value$plusargs("iterations=%d", ...)` | はい | VeeR-EL2 の `tb_top.sv` の 776〜787 行、OpenTitan の `chip_sim_tb.sv` の 174〜181 行。VeeR-EL2 は合格のときに `minstret` と `mcycle` を出す。C906、C910、OpenTitan はサイクル数を出さない |
| 設計の一覧 | はい、補足あり | Servant は ISC。NVDLA のライセンスは NVIDIA 独自の契約。BlackParrot のテストは hello、cmark、dhry。HammerBlade は hello と amoadd |
| 期待サイクル数の例 | はい | 5 つの値はすべて書かれたとおり |
| Xezim の C906 と C910 の行 | 一部 | 行はあり、1 台のマシンでの Xezim 0.11.3 の数字。README は設計の出どころを書いていない。RTLMeter の C906 の `cmark` は 9 回の反復で 2,578,397 サイクル、1 回あたりおよそ 286,000 で、Xezim の 295,294 に近い。出どころが同じ見込みは高いが未確認 |
| `XEZIM_INIT_ZERO=1` | はい | `docs/command-line.md` の 109 行：C910 と C906 の一部のワークロード、たとえば CoreMark に要る |
| BlackParrot と Caliptra は slang で通らない | 記事は見つからない | 自前の試行：上の理由で、どちらも kirimasim 0.6.1 で動かない |
| Vortex と XiangShan は DPI-C を使う。Caliptra のフロントエンドは 14 GB を超えた | プルリクエストは見つからない | `import "DPI-C"` は XiangShan の `MemRWHelper.v` と `FlashHelper.v`、Vortex の `tb.sv` にある。メモリは測っていない。kirimasim のフロントエンドは Caliptra で 1 秒かからずに検査まで進んだ |
| XuanTie で RTL が公開されているのは E902、E906、C906、C910 だけ | いいえ | RTLMeter にはこの 4 つがある。後継のコアは探していない |

## 決めること

### P1：名前とマイルストーン

- A：W4、RTLMeter のプロセッサ。M3 も M4 も待たない新しいマイルストーン M5 に入れます。おすすめ：W3 は UVM のために取っておけ、M2 は W2 で閉じられます。
- B：W4 を M2 に M2d として入れます。M2 が長く開いたままになります。
- C：これを W3 と呼び、UVM を W4 に移します。計画がすでに使っている名前を、得もなく変えることになります。

### P2：設計とその順番

- A、試行をもとにした案：
  - 第 1 段：`memcpy` を使う XuanTie-C906 と XuanTie-C910。P5 で認められれば、`dhry` を使う VeeR-EL2。C906 の `hello` は試した 4 つのシミュレータすべてで通り、VeeR-EL2 の `hello` は Verilator と Xezim だけで通りました。
  - 第 2 段：`sha`、`aes`、`rsa` を使う OpenTitan。VeeR-EH1 と VeeR-EH2。XuanTie-E902 と E906。
  - 第 3 段：C++ と DPI-C が要る XiangShan と Vortex（P8）。
  - 当面は対象外：OpenPiton（GPL-2.0 の部品、P3）、NVDLA（独自のライセンスの契約、P3）、BlackParrot と Caliptra（kirimasim 0.6.1 で止まる）、HammerBlade（合否の確認が Python のスクリプト）、Servant（1 テストがおよそ 1 億サイクル）、HummingbirdV2-E203（`cmark` と `dhry` しかない）。どれも提案があれば戻せます。
  - おすすめ：依頼の順番に、試行の裏付けと、小さな XuanTie のコア 2 つを足したものです。
- B：C906 だけから始め、ほかの設計は一つずつ小さな提案で足します。遅くなりますが、次へ進む前に一歩ずつ確かめられます。

### P3：ライセンス

- 下のどの案でも：設計を使う前に、固定したコミットでそのライセンスのファイルを読み、ライセンスの名前と、`descriptor.yaml` にある元のリポジトリとコミットをワークロードの一覧に書きます。Ibex のときと同じです。まだ読んでいないライセンスを名指す設計は使いません。
- A：GPL、LGPL、EUPL の部品を一つでも含む設計は使わず、そのソースも取得しません。NVDLA のような、契約によって効力を持つライセンスは、メンテナーが読むまで使いません。おすすめ：原則 2 のクリーンルームを設計にも広げ、コピーレフトの部品についての問いをすべて遠ざけます。失うのは今のところ OpenPiton だけです。
- B：このような設計を、原則 2 がシミュレータを扱うのと同じように扱います。取得して実行し、読むことはしません。実行が失敗したとき、ソースを読まずに理由を知るのは難しくなります。
- 原則 2 はシミュレータについての規則です。設計にも同じ規則を当てるかは、メンテナーが決めることです。

### P4：取得と固定

- 取得元：
  - A：固定したコミットの RTLMeter。使うファイルを一つずつ SHA-256 とともに一覧に書き、そのコミットから取得します。W2 が Ibex を取得するのと同じで、このリポジトリに写しは置きません。おすすめ：`+iterations` を読むテストベンチ、絞ったファイルの一覧、プログラムのイメージは RTLMeter にしかありません。
  - B：`origin` が示すコミットの、各設計自身のリポジトリ。RTLMeter の変更とプログラムのイメージが欠けます。
- 一覧：C910 だけで 477 ファイルあるので、設計ごとに専用のファイル `workloads/w4/<design>.toml` を置きます。ツールが書き、`tools/check_lists.py` が確かめます。
- descriptor：
  - A：実装のときに一度だけ TOML に書き写し、元の `descriptor.yaml` の SHA-256 を添えます。固定を動かしたときに変化が分かります。おすすめ：依存が増えず、各シミュレータに何を渡すかがファイルに表れます。
  - B：実行のたびに PyYAML で `descriptor.yaml` を読みます。メンテナーの承認が要る新しい依存です。

### P5：テスト、CoreMark、Dhrystone

- CoreMark（`cmark` と `cmark_iccm`）：イメージはほかの人がビルドしたものです。C906 と C910 のイメージは "CoreMark 1.0 : %f (iterations/sec)/MHz" と T-Head 独自の行を出すので、CoreMark の写しが変えられており、スコアも出します。2026-12-12 の CoreMark の決定（固定したコミットの本体ファイルを変えない、移植は自前、スコアを出さない）を満たせません。
  - A：W4 には `cmark` のテストを入れません。おすすめ。
  - B：W2 の移植のように、これらのコアのための CoreMark のイメージを自前でビルドします。後の提案で行います。コアごとの RISC-V のツールチェーンと、テストベンチごとの移植が要ります。
- Dhrystone（`dhry`）：VeeR-EL2 のイメージには "Dhrystone Benchmark, Version 2.1" が入っています。RTLMeter には Dhrystone のソースも表示もありません。VeeR-EL2 自身のリポジトリのソース（`testbench/tests/dhry/`）は 1988 年の 2.1 版で、ライセンスの行がありません。Dhrystone には CoreMark のような商標はありません。
  - A：`dhry` を認めます。示すのはシミュレータの秒数とメモリだけで、DMIPS などの Dhrystone の数字は示さず、ソースにライセンスの行がないことを文書に書きます。おすすめ：このリポジトリには何も写さず、イメージは Apache License 2.0 のリポジトリから来ています。
  - B：ライセンスの記載が見つかるまで `dhry` を外します。そのとき VeeR-EL2、EH1、EH2 には測るテストがなくなります。
- `hello` は仕事の量を取りません。CI の確認にだけ使い、計測はしません。
- ほかのテスト（`memcpy`、OpenTitan の `sha`、`aes`、`rsa`）は、商標と結びついていません。OpenTitan のイメージの文字列は OpenTitan 自身のソースのファイルを名指しています。XuanTie のイメージの出どころは未確認です。

### P6：仕事の量と結果の行

- 実行ツールの `+n=<N>` を `+iterations=<N>` にします。第 1 段と第 2 段のテストベンチはすべてこれを読みます。計測でのテストの量は、そのテストの RTLMeter 自身の `+iterations` にします。Verilator のサイクル数を `expectedCycles` と比べられるようにするためです。
- 行：
  - A：実行ツールが実行の出力から行を作ります。`tests/post.bash` の合格の行が見つかり、不合格の行がないとき、`<design>_<test> n=<N> pass=1` とします。RTLMeter 自身の確認と同じです。設計のファイルは変えません。おすすめ。
  - B：自前の包むテストベンチが行を出します。合否はテストベンチごとに違うやり方で決まるので、包む側からは見えません。
  - C：各テストベンチにパッチを当てます。よそから来たファイルを変えることになり、テストベンチごとに別のパッチが要ります。
- サイクルの計数器：RTLMeter のトップのモジュールはすべて `__rtlmeter_top_include.vh` を include し、それが `__rtlmeter_utils` をインスタンス化します。この名前の小さなモジュールを自前で用意します。素直な階層の経路でメインのクロックの立ち上がりを数え、終わりに数を出します。RTLMeter のものと違い、Icarus でも動きます。
- `expectedCycles`：シミュレータの間で `$finish` のところで 1 だけ違うので、サイクル数は行には入れず、実行ごとに `results.json` に入れます。計測では、Verilator の数を `expectedCycles` と、ほかのシミュレータの数を Verilator の数と、1 サイクルの違いまで認めて比べます。それより大きい違いは、その実行の問題として報告します。

### P7：シミュレータごとのオプション、X の値、表

- 各設計のワークロードのファイルに、Verilator のオプションの代わりになるものをシミュレータごとに書きます。define、include のフォルダ、タイムスケール、パラメータの上書きで、lint のオプションは入れません。kirimasim には `--timescale` があります。Icarus と Xezim にタイムスケールのオプションがあるか、kirimasim と Xezim で `-G` のようにパラメータを上書きできるかは未確認です。W2 の `model()` も同じやり方です。
- `VERILATOR`：RTLMeter の写しは Verilator 向けに作られ、この define に頼るものがあります。Caliptra はマクロのためにこれが要り、VeeR-EL2 のテストベンチはこれで制約を持つクラスと `std::randomize` を避けています。
  - A：それが要る設計では、すべてのシミュレータに `VERILATOR` を定義し、理由とともにそのファイルに書きます。どのシミュレータも同じコードを動かすためです。おすすめ。
  - B：定義せず、それが要る設計は外します。
- `hier` タグ（Verilator の階層ビルド）とスレッドは使いません。Verilator は W1 と W2 と同じように動かします。
- X の値：`XEZIM_INIT_ZERO=1` や kirimasim の `--init-values=zero` のような、初期値を変えるオプションは、どのシミュレータにも渡しません。渡すと、4 値のシミュレータが、設計とそのリセットが決める仕事をしなくなるからです。X で止まるケースは、W1 と同じく理由とともに `skip` にします。おすすめ。もう一つの案は 4 値のシミュレータすべてで初期値を 0 にするものですが、そのようなオプションのない Icarus が外れます（未確認）。
- 4 値と 2 値のシミュレータは、別の表にします（原則 4）。
- 第 1 段をどのシミュレータが動かせるかは、「試行」のとおりです。Lyra と固定した版の Icarus 13.0 は試していません。

### P8：第 3 段のための C++ と DPI-C

- XiangShan は `import "DPI-C"` で `ram_read`、`ram_write`、`flash_read` を取り込み、4 つの C++ のファイルとヘッダが付いています。Vortex は `mem_load`、`mem_check`、`mem_access` を取り込み、`dpi/memory.cpp` が付いています。
- Verilator は C++ をモデルに入れてコンパイルします。kirimasim は `-sv_lib` で DPI のライブラリを読むので、C++ を先に共有ライブラリにビルドすることになります。Xezim の CI には DPI のジョブがあります。Icarus 13.0 と Lyra が DPI-C の関数を呼べるかは未確認です。
- これらの設計の C++ が Verilator のヘッダを要るかは未確認です。
- おすすめ：第 3 段は、第 2 段のあとに、これらを確かめた専用の提案で決めます。

### P9：CI

- GitHub のランナーで、各段の設計ごとに：通るシミュレータすべてで `hello` を一度、測るテストを `+iterations=1` で一度動かし、記録した行と比べます。時間は残しません。
- Ubuntu のジョブが設計を確かめ、Xezim のジョブも確かめます。ビルドか実行が 120 分の上限に収まらない設計は、メンテナーの計測でだけ確かめます。
- 試行では、C906 は Verilator で 1 分かからずにビルドでき、`hello` はどのシミュレータでも数秒で動きました。C910 と OpenTitan は試していないので、収まるかは未確認です。

### P10：計測

- 計測は W1 と W2 と同じく、メンテナーのマシン、x86-64 Linux のマシンと macOS arm64 のマシンで行います。実行ツールはすでに、実行ごとのピークメモリ（`max_rss_mib`）を記録しています。
- 第 1 段と第 2 段の設計のソースは 1.6 MB から 21 MB です。XiangShan の Verilog は構成ごとに 40 MB から 138 MB あります。それぞれのシミュレータがどれだけのメモリを要るかは未確認で、第 3 段で最初に測ることです。
- RTLMeter の量では、テストは 200 万から 600 万サイクル動きます（C906 の `memcpy` は 2,694,375、VeeR-EL2 の `dhry` は 5,984,259）。Icarus には何時間もかかるかもしれません。W2 と同じく、計測の時間の上限は最初の `--record` の実行から決めます。

### P11：依存

- `426a12c` の RTLMeter：自身のファイルは Apache License 2.0、各設計は P3 のとおりそのライセンス。
- 新しいツールはありません。イメージはビルド済みなので RISC-V のツールチェーンは要らず、P4 の A なら PyYAML も要りません。

どれも、使う前にメンテナーが承認します。

## 計画で変わること

- ワークロードの表に、各段のケースとともに W4、RTLMeter のプロセッサが加わります。
- W4 の項目に、設計は固定したコミットの RTLMeter から来ること、P3 の規則が当てはまること、W4 は CoreMark のスコアも Dhrystone の数字も示さないことを書きます。
- マイルストーン M5：段ごとの W4。
- P3 が A なら、原則 2 に、GPL、LGPL、EUPL の部品を含む設計は使わないことも書きます。

## 最初にすること

1. RTLMeter を固定し、ファイル、その SHA-256、ライセンス、シミュレータごとのオプションを書いた `workloads/w4/xuantie_c906.toml` を作ります。
2. サイクルの計数器と、`tools/run_w2.py` の計測のコードを共有する `tools/run_w4.py` を書き、テストを足します。
3. `--record` で `memcpy` の行を記録し、C906 を CI に足し、続けて C910 と VeeR-EL2 を足します。
4. 計画、README、ユーザーマニュアルを変えます。

## 未確認

- ビルド済みの各イメージと Dhrystone 2.1 のライセンス。確かめ方：`origin` が示すコミットの設計の元のリポジトリで各プログラムのソースを探し、そのヘッダを読みます。
- 固定した版の Icarus 13.0 と Lyra が C906 と C910 を動かせるか。最初の `--check` で分かります。
- C910 と OpenTitan が kirimasim、Xezim、Icarus で通るか。上と同じ試行で分かります。
- OpenTitan の 641 の RTL のファイルと、Caliptra のほかのテストベンチのファイルが DPI-C を使うか。`import "DPI-C"` を探せば分かります。
- Xezim の C906 と C910 の数字が RTLMeter の写しから来たか。同じテストのサイクル数を比べれば分かります。上流に尋ねるのはほかのプロジェクトへの投稿になるので、メンテナーの了承が要ります。
- Icarus、kirimasim、Xezim がどのタイムスケールとパラメータのオプションを受け付けるか。それぞれの文書と最初の実行で分かります。
- 依頼が挙げたブログの記事と Celox のプルリクエストに何が書かれているか。見つかりませんでした。
- XuanTie の後継のコアのうち、どれの RTL が公開されているか。

## 2026-12-12 の決定

メンテナーは 2026-12-12 に、おすすめの案をすべて承認しました。新しいマイルストーン M5 での W4（P1 の A）。第 1 段は XuanTie-C906 と XuanTie-C910 の `memcpy` と VeeR-EL2 の `dhry` で、第 2 段と第 3 段は P2 の A の順番。GPL、LGPL、EUPL の部品を含む設計は使わず、契約によって効力を持つライセンスはメンテナーが読むまで使わないこと（P3 の A）。これで原則 2 が設計にも広がります。固定したコミットの RTLMeter から、ファイルごとの SHA-256 とともに取得し、descriptor は TOML に書き写すこと（P4 の A）。`cmark` は入れず、`dhry` はシミュレータの秒数だけを示すこと（P5 の A）。`+iterations`、実行ツールが作る行、自前のサイクルの計数器（P6 の A）。要る設計での `VERILATOR` の定義、初期値を変えるオプションを使わないこと、別の表（P7 の A）。第 3 段は専用の提案で決めること（P8）。P9 から P11 は書いたとおりです。

第 1 段は 2026-12-12 に実装しました。一覧 `workloads/w4/xuantie_c906.toml`、`xuantie_c910.toml`、`veer_el2.toml`、`workloads/w4/rtl/` のサイクルの計数器、`tools/w4_list.py`、`tools/run_w4.py`、`tools/check_lists.py` の W4 の検査、シミュレータの CI の W4 の確認です（[W4 の README](../../workloads/w4/README.ja.md)）。macOS arm64 のマシンで `+iterations=1` のとき、XuanTie-C906 と XuanTie-C910 は kirimasim 0.6.1、手元でビルドした Icarus 14.0（devel）、Verilator 5.054、Xezim 0.11.7 で通り、VeeR-EL2 は Verilator と Xezim で通りました。サイクル数は 1 サイクルの違いの中で一致しています。RTLMeter の量では、Verilator は計測する 3 つのテストで `expectedCycles` とちょうど同じ数を出しました。kirimasim は C910 に `--timescale=1ns/100ps` が要り、kirimasim と Icarus は VeeR-EL2 を skip します。Lyra には、include のフォルダと define のオプションが未確認のため、まだ W4 のモデルがありません。

第 2 段は 2026-12-12 に実装しました。一覧 `workloads/w4/opentitan.toml`、`veer_eh1.toml`、`veer_eh2.toml`、`xuantie_e902.toml`、`xuantie_e906.toml`（どれも構成 `default`）と、Ubuntu の CI の W4 専用の脚です。テストは、OpenTitan の `sha`、`aes`、`rsa`、VeeR-EH1 の `dhry`、VeeR-EH2 の `dhry` と `dhry_mt`、XuanTie-E902 と XuanTie-E906 の `memcpy` です。OpenTitan のデバッグモジュールの 10 ファイルは Solderpad Hardware License 0.51 で、これを読みました。契約によって効力を持つものではなく、利用者は代わりに Apache License 2.0 を使えます。5 つの設計のどれにも、C++ のファイルも `import "DPI-C"` もありません。OpenTitan、VeeR-EH1、VeeR-EH2 には `VERILATOR` を定義します（P7 の A）。macOS arm64 のマシンで `+iterations=1` のとき、XuanTie-E902 と XuanTie-E906 は 4 つのシミュレータすべてで、VeeR-EH1 は Verilator と Xezim で、OpenTitan と VeeR-EH2 は Verilator だけで通りました。RTLMeter の量では、Verilator は計測する 8 つのテストで `expectedCycles` とちょうど同じ数を出しました。skip にはそれぞれ一覧に理由があります（[W4 の README](../../workloads/w4/README.ja.md)）。実行ツールには Lyra のモデルも加えました。固定したコミットの Lyra は slang のドライバーの標準のオプションを登録しているので、kirimasim と同じ `-I`、`-D`、`--single-unit` を渡します。W4 の最初の確認は、W2 と同じくメンテナーの Linux マシンで行います。
