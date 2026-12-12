# RTLMeter 第 3 段の提案：C++ と DPI-C を使う XiangShan と Vortex（W4）

[English](rtlmeter-stage3-proposal.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

2026-12-12 に、W4 の第 1 段と第 2 段を実装したあとで書き、2026-12-12 に承認されました（最後を見てください）。2026-12-12 に承認された [RTLMeter の提案](rtlmeter-proposal.ja.md)は、第 3 段を専用の提案に任せています（P8）。XiangShan と Vortex には、テストベンチが DPI-C で呼ぶ C++ のファイルがあるためです。書いた時点では何も実装していません。

## 読んだもの、実行したもの、実行していないもの

- RTLMeter の `426a12c` で読んだもの：XiangShan と Vortex の `descriptor.yaml`、ライセンスのファイル、C++ のファイル、`tests/post.bash`、Vortex のテストベンチと `VX_platform.vh`、XiangShan のテストベンチと、`src/common/` と `src/mini-chisel6/` の小さな Verilog のファイル。プログラムのイメージの中の文字列も見ました。
- ほかで読んだもの：RTLMeter の `LICENSE-XiangShan` にある Mulan Permissive Software License, Version 2 の英語の文、kirimasim 0.6.1 の `docs/REFERENCE_MANUAL.md` の DPI-C の部分、Xezim 0.11.7 の `docs/dpi-guide.md`、固定したコミットの Lyra の `README.md`、`docs/architecture/project_model.md`、`src/lyra/cli/command_line.cpp`、`src/lyra/cli/main.cpp`。Lyra のものは Apache License 2.0 with LLVM Exceptions です。
- 取得したが全部は読んでいないもの：試行とライセンスの検索のための、Vortex の 135 のソースファイルと XiangShan の `mini-chisel6` のソース（40 MB）。
- 取得していないもの：XiangShan のほかの 3 つの構成（288 MB）と、その `linux` のイメージ。
- 時間を残さない試行として macOS arm64 のマシンで動かしたもの：XiangShan `mini-chisel6` と Vortex `mini` の `hello`、`+iterations=1` での XiangShan の `dhry` を、Verilator 5.054、kirimasim 0.6.1、Xezim 0.11.7 で。`+iterations=1` での Vortex の `sgemm` と `saxpy` を Verilator で。自前の DPI-C の import を、手元でビルドした Icarus 14.0（devel）で。
- 動かしていないもの：x86-64 の Linux でしか動かない Lyra、固定した版の Icarus 13.0、ほかの構成、RTLMeter の量でのテスト。

## 設計

| | XiangShan | Vortex |
| --- | --- | --- |
| 元 | OpenXiangShan/XiangShan の `8fae59b` | vortexgpgpu/vortex の `e80ee2c` と、pulp-platform/fpnew の `79e4531` |
| ライセンス | Mulan PSL v2 | Apache-2.0。`src/fpnew/` の 21 ファイルはヘッダーに SHL-0.51 を掲げる |
| C++ のファイル | `assert.cpp`、`flash.cpp`、`ram.cpp`、`sdcard.cpp`、`common.h` と、構成ごとの `constantin.cpp` | `src/dpi/memory.cpp` |
| DPI-C の import | `ram_read`、`ram_write`、`flash_read`、`sd_setaddr`、`sd_read`、`xs_assert` と、`mini-chisel6` では 26 の関数 `*_constantin_read`。引数はどれも `int` と `longint` | `mem_load`、`mem_check`、`mem_access`。`mem_access` はメモリの行の幅の packed な `bit` のベクトルを渡す |
| C++ が要るヘッダー | シミュレータのものはない | `svdpi.h` |
| 構成 | `mini-chisel6`（Verilog が 40 MB）、`mini-chisel3`（66 MB）、`default-chisel6`（84 MB）、`default-chisel3`（138 MB） | `mini`、`sane`、`huge` |
| テスト | `hello`、`cmark`、`dhry`、`microbench`、`linux` | `hello`、`sgemm`、`saxpy` |
| 合格の行 | `Hit Good Trap` | `TEST PASSED` |

- XiangShan のテストベンチは `+iterations` の数を `ram_write` で模擬のメモリに書き、C++ が `program.bin` を読み込みます。Vortex のテストベンチは `init.bin` を読み込み、`dcrs.bin` のレジスタを書き、`mem_check` でメモリを `post.bin` と比べます。
- Vortex は `dpi_trace` も import します。これを呼ぶのは `SV_DPI` が定義されたときのマクロ `TRACE` だけで、descriptor はそれを定義せず、`memory.cpp` もその関数を定義していません。
- RTLMeter の量では、XiangShan `mini-chisel6` の `dhry`（975 回）は 341,981 サイクル、Vortex `mini` の `sgemm` と `saxpy`（それぞれ 3 回）は 4,186,488 と 3,846,786 サイクルです。

## ライセンス

- XiangShan：`LICENSE-XiangShan` は Mulan Permissive Software License, Version 2 で、中国語と英語で書かれています。英語の文を 2026-12-12 に読みました。著作権と特許の許諾を与え、配る人にライセンスを渡して表示を残すことを求め、コピーレフトの条項はなく、契約によって効力を持つものではありません。2 つが食い違うときは中国語の文に従う、と書かれています。`src/common/` の C++ のファイルは Mulan PSL v2 のもとにあると書いています。`constantin.cpp` のファイルにはライセンスの行がありません。
- Vortex：`LICENSE-Vortex` と `LICENSE-fpnew` は、どちらも Apache License 2.0 の文です。`src/fpnew/` の 21 ファイルは、ヘッダーに Solderpad Hardware License 0.51 を掲げ、うち 11 は SPDX の行です。このライセンスは第 2 段で OpenTitan のために読みました。
- Vortex のソースと、取得した XiangShan のファイルを探しても、GPL、LGPL、EUPL の文は見つかりませんでした。
- プログラム。XiangShan の `cmark` は CoreMark です（P5）。その `dhry` のイメージは「C, Version 2.2」とともに「Dhrystone Benchmark, Version %s」を出します。その `microbench` のイメージには QuickLZ のソースファイルの名前があり、QuickLZ は作者が GPL か商用のライセンスで配っています。このコピーがどちらのライセンスかは未確認です。その `linux` のテストは Linux を起動し、そのカーネルは GPL-2.0 です。このイメージは取得していません。Vortex の `hello` のイメージには「Hello World!」があり、`sgemm` と `saxpy` のイメージには文字列がありません。ソースがどこにあるかは未確認です。

## 試行

| 実行 | Verilator 5.054 | kirimasim 0.6.1 | Xezim 0.11.7 |
| --- | --- | --- | --- |
| XiangShan `mini-chisel6` の `hello` | 通る。4,804 サイクルで `expectedCycles` と同じ。ビルドは 357 秒 | 通る。4,804 サイクル。全体で 129 秒。最大のメモリは 2.1 GB | 通る。4,803 サイクル。全体で 82 秒。最大のメモリは 2.4 GB |
| XiangShan `mini-chisel6` の `dhry`、`+iterations=1` | 通る。39,337 サイクル | 通る。39,337 サイクル。全体で 790 秒 | 通る。39,336 サイクル。全体で 228 秒 |
| Vortex `mini` の `hello` | 通る。40,897 サイクルで `expectedCycles` と同じ。ビルドは 19 秒 | インタフェースの配列の要素を通る名前への `$bits` で止まる | 最初から設計のエラーメッセージを出し、10 分たっても終わらない |
| Vortex `mini` の `sgemm`、`+iterations=1` | 通る。1,395,496 サイクル | 動かしていない | 動かしていない |
| Vortex `mini` の `saxpy`、`+iterations=1` | 通る。1,282,262 サイクル | 動かしていない | 動かしていない |

- どの実行も、第 1 段と第 2 段と同じく、descriptor のファイルと define と自前のサイクルの計数器を使いました。C++ のファイルは、Verilator と Xezim にはソースとして、kirimasim にはシステムの `clang++` でビルドした共有ライブラリとして `-sv_lib` で渡しました。時間は、負荷のあるマシンでの 1 回の実行のもので、大きさを示すだけです。結果ではありません。
- 動き出してから毎秒およそ 50 サイクルなので、kirimasim は、RTLMeter の量の XiangShan の `dhry` の 1 回の実行に、およそ 2 時間かかる見込みです。試行からの見積もりで、未確認です。
- Vortex：`VX_platform.vh` は、`UNUSED_VAR` や `IGNORE_UNUSED_BEGIN` などのマクロを、`SYNTHESIS` か `VERILATOR` が定義されたときにだけ定義します。そのため、`VERILATOR` がないと、kirimasim と Xezim は最初に使うところで止まります。定義すると（P7 の A）、kirimasim は、`UNUSED_VAR` がインタフェースの配列の要素を通る名前に `$bits` を使うところで止まります。Xezim は、時刻 5 から、設計自身の検査による「missed mshr replay」と「invalid write enable mask」を出します。テストの 40,897 サイクルを越えた 103,516 サイクルでも終わらず、止めました。
- Icarus 14.0（devel）は、自前の小さな例の `import "DPI-C"` の行で構文エラーを報告します。そのため、どちらの設計も動かせません。
- Lyra には、C や C++ のソースをコンパイルしてリンクする `--dpi-link` と、`--sv_lib` があります（その `command_line.cpp`）。動かしてはいません。
- XiangShan の `ram.cpp` は、模擬のメモリのために 8 GB のアドレス空間を割り当てます。実際に使う最大のメモリは 2 GB ほどです。

## 決めること

### S1：設計とその構成

- A：XiangShan `mini-chisel6` と Vortex `mini`、それぞれでいちばん小さい構成。おすすめです。XiangShan は 3 つのシミュレータで動きます。Vortex は今は Verilator だけで動きますが、メモリが、幅の広い packed な引数で呼ぶ C++ のコードでできている、W4 で最初の設計です。
- B：XiangShan `mini-chisel6` だけにし、Vortex は 4 値のシミュレータが動かせるようになってから。
- C：XiangShan `default-chisel6` や Vortex `sane` などの、より大きな構成も。試していません。メモリと時間がもっと要ります。

### S2：ライセンスとテスト

- A：XiangShan を Mulan PSL v2 のもとで使い、Vortex を SHL-0.51 のファイルとともに使う。XiangShan の `dhry` と Vortex の `sgemm` と `saxpy` を計測し、両方の `hello` を確かめる。XiangShan の `cmark`（P5 の A）、`microbench`（このコピーの QuickLZ のライセンスが未確認）、`linux`（GPL-2.0 のカーネルで、630 万サイクル）は外す。`dhry` では、第 1 段と第 2 段と同じく、シミュレータの秒数とメモリだけを示す。おすすめです。P3 の A の決まりをプログラムにも保ち、ライセンスが許すものは何も外しません。
- B：`microbench` と `linux` も、シミュレータの秒数だけで使う。GPL のプログラムを動かすことは許されていますが、P3 の A の理由が当てはまり、`linux` は長いです。
- C：ライセンスでは中国語の文に従い、それをここでは読んでいないので、XiangShan を外す。

### S3：C++ を各シミュレータにどう渡すか

- A：どのシミュレータにも同じ C++ のファイルを、その文書が書くやり方で渡す。おすすめです。各ツールが、想定どおりにコンパイルし、読み込みます。
  - Verilator：C++ のファイルをコマンドラインに置き、ヘッダーには `-CFLAGS -I<folder>` を渡す。RTLMeter と同じく、モデルの中にコンパイルします。
  - kirimasim：実行ツールが、Verilator がもともと必要とする C++ のコンパイラで C++ のファイルから共有ライブラリを一つ作り、`-sv_lib` で渡す。
  - Xezim：C++ のファイルをファイルの一覧に置く。Xezim が `$CXX` か `clang++` と自分の `svdpi.h` でコンパイルします。
  - Lyra：C++ のファイルごとに `--dpi-link`。実行では確かめていません。
  - Icarus：`import "DPI-C"` を受け付けないので skip。
- B：どのシミュレータにも一つの共有ライブラリを、`-sv_lib` かそれに当たるもので読み込ませる。シミュレータの扱いはそろいますが、Verilator は RTLMeter のやり方で動かなくなります。
- Vortex の `memory.cpp` が include する `svdpi.h` は IEEE 1800（附属書 I）から来ているので、このリポジトリには写しを置きません。kirimasim には、実行ツールが、`--dpi-include kirimasim=<folder>` のようなオプションで、kirimasim 自身の写しのフォルダを受け取ります。

### S4：一覧

- 一覧には、descriptor の `cppSourceFiles`、`cppIncludeFiles`、`cppDefines` から、キー `cpp_sources`、`cpp_includes`、`cpp_defines` が加わり、ファイルごとに SHA-256 を持ちます。`tools/w4_list.py` がこれを書き、`tools/check_lists.py` が確かめ、実行ツールは `cppSourceFiles` を断らなくなります。
- Vortex には、P7 の A のとおり、上の理由で、すべてのシミュレータで define の `VERILATOR` を渡します。
- ここにはほかの選択肢はありません。形は第 1 段と第 2 段のものです。

### S5：CI

- A：Ubuntu のジョブに第 3 段の専用の脚を置き、Xezim のジョブにも第 3 段を加える。第 1 段と第 2 段と同じく、`hello` を一度と、計測する各テストを `+iterations=1` で一度、通るシミュレータのすべてで動かす。120 分に収まらない設計やシミュレータは、メンテナーの計測でだけ確かめる（P9）。おすすめです。
- B：第 3 段はメンテナーの計測でだけ確かめる。
- ここでは Verilator は XiangShan を 18 コアで 357 秒でビルドしました。GitHub の Ubuntu のランナーは 4 コアで 16 GB です。そこでのビルドの時間とメモリは未確認です。kirimasim の `+iterations=1` の `dhry` は、ここで 790 秒かかりました。

### S6：依存

- 新しいツールはありません。C++ のコンパイラは Verilator がもともと必要とするもので、プログラムはビルドしません。イメージは RTLMeter のものです。
- RTLMeter は `426a12c` のままです。

どれも、使う前にメンテナーが承認します。

## 計画に加わる変更

- W4 の行と項目に第 3 段が加わります。`dhry` を使う XiangShan `mini-chisel6` と、`sgemm` と `saxpy` を使う Vortex `mini` で、シミュレータはその C++ のファイルを DPI-C で呼びます。
- RTLMeter の提案の P8 に答えが出ます。

## 最初にすること

1. `tools/w4_list.py`、`tools/check_lists.py`、`tools/run_w4.py` を C++ のファイルに対応させ、自前の小さな C のファイルを使うテストを加える。
2. `workloads/w4/xiangshan_mini_chisel6.toml` と `workloads/w4/vortex_mini.toml` を書き、`--record` で行を記録する。
3. 第 3 段を CI に加え、計画、README、ユーザーマニュアルを変える。

## 未確認

- Lyra が `--dpi-link` で 2 つの設計を動かせるか。メンテナーの Linux マシンでの実行で分かります。
- 固定した版の Icarus 13.0 も `import "DPI-C"` を断るか。その版で同じ小さな例を動かせば分かります。
- GitHub のランナーで Verilator が XiangShan をビルドするのにかかる時間とメモリ、そこで第 3 段が 120 分に収まるか。最初の CI の実行で分かります。
- RTLMeter の量の XiangShan の `dhry` に kirimasim と Xezim がかかる時間と、その数が `expectedCycles` と合うか。最初の計測で分かります。
- Xezim が Vortex でエラーを出す理由と、後の kirimasim が Vortex を動かせるか。後の版で分かります。
- XiangShan の `microbench` のイメージの QuickLZ、XiangShan の Dhrystone 2.2、Vortex のプログラムのライセンス。`origin` が名指すコミットでのそれらのプログラムのソースで分かります。
- インストールした kirimasim がどこに `svdpi.h` を置くか。kirimasim の文書かビルドで分かります。

## 2026-12-12 の決定

メンテナーは 2026-12-12 に、おすすめの案をすべて承認しました。XiangShan `mini-chisel6` と Vortex `mini`（S1 の A）。Mulan PSL v2 のもとでの XiangShan と、SHL-0.51 のファイルを含む Vortex。XiangShan の `dhry` と Vortex の `sgemm` と `saxpy` を計測し、両方の `hello` を確かめ、`cmark`、`microbench`、`linux` は使わず、`dhry` ではシミュレータの秒数とメモリだけを示すこと（S2 の A）。各シミュレータに、その文書が書くやり方で C++ のファイルを渡し、Icarus は skip し、`svdpi.h` の写しを置かないこと（S3 の A）。一覧のキーと、Vortex での `VERILATOR`（S4）。Ubuntu のジョブの第 3 段の専用の脚と、Xezim のジョブでの第 3 段（S5 の A）。S6 は書いたとおりです。

第 3 段は 2026-12-12 に実装しました。一覧 `xiangshan_mini_chisel6.toml` と `vortex_mini.toml`、キー `cpp_sources`、`cpp_includes`、`cpp_defines`、オプション `--dpi-include` を持つ実行ツールの C++ のファイルの扱い、Ubuntu の CI の専用の脚です。macOS のマシンでビルドした固定した版の Icarus 13.0 も、`import "DPI-C"` で同じ構文エラーを報告します。確認の結果は [W4 の README](../../workloads/w4/README.ja.md) にあります。
