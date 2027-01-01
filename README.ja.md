# kirimasim-bench

本プロジェクトの開発に AI を利用しています。人が仕様と変更の採否を判断します。[AI 開発方針](AI_POLICY.ja.md)

[English](README.md)

[ユーザーマニュアル](docs/USER_MANUAL.ja.md) · [測定方法](docs/METHOD.ja.md) · [開発計画](docs/PLAN.ja.md)

### 商用シミュレータおよびその他の商用EDAツールの取り扱い

商用製品のライセンス契約では、リバースエンジニアリング、競合製品の開発を目的とした利用、比較・評価結果の公開などが制限されている場合があります。

本プロジェクトでは、ライセンス契約への抵触を防ぎ、開発の独立性と検証の再現性を確保するため、個々の製品のライセンス条件にかかわらず、以下の行為を禁止します。

- 本プロジェクトの開発・調査・比較・検証を目的として、商用シミュレータやその他の商用EDAツールを実行すること
- これらの製品との動作・性能・実行結果の比較
- リバースエンジニアリングや内部動作の調査
- 上記の行為を第三者に依頼すること
- これらの製品の出力や診断情報を利用・投稿すること

第三者が取得した結果や、匿名化した抜粋・要約も禁止の対象です。ファイルの添付や外部リンクによる共有も禁止します。

実装や検証の根拠には、公開された規格・仕様、自作の最小再現例、解析解、独立した参照モデル、[プロジェクトが認めたオープンソースツール](docs/OPEN_SOURCE_TOOLS.ja.md)を使用してください。

## プロジェクトの概要

kirimasim-bench は、オープンソースの SystemVerilog シミュレータの速度とメモリの使用量を、同じ設計で、文書にした一つの方法で比べ、日付ごとの結果を残します。kirimasim、Icarus Verilog、Verilator、Lyra、Xezim から始めます。

## 状態

測定と検査には Python 3.12 以降と Git が必要です。

2026-12-24 の時点で、W1、W2、W4 の実行ツールと検査がそろっています。コミット済みの結果はまだありません。最初の結果が出るまで、比較は kirimasim の [BENCHMARKS.md](https://github.com/kurochan001/kirimasim/blob/main/docs/BENCHMARKS.md) にあります。[2026-12-24 に計画全体をレビュー](docs/notes/plan-review-2026-12-24.ja.md)し、実行ツールをその決定に合わせました。次は [W1 の最初の計測](docs/notes/w1-first-session.ja.md)です。

| ワークロード | 設計 | 仕事の量 1 での確認 | 計測 |
| --- | --- | --- | --- |
| W1 | 小さな設計 28 | CI で、kirimasim と Icarus は 28 すべて、Verilator と Lyra は 25、Xezim は 27 を動かす。残りは理由付きの skip。Lyra は Ubuntu だけ、ほかは macOS でも動かす | まだ |
| W2 | Ibex。ケースは `ibex_sort` と `ibex_coremark`（[README](workloads/w2/README.ja.md)） | Ubuntu の CI で kirimasim、Icarus、Verilator、Xezim。Lyra は 2026-12-12 にテストベンチを直す前に通っており（[記録](docs/notes/m2b-wsl2-lyra-result.ja.md)）、保守者の機械で確認をやり直す | まだ。最初の計測は再起動で失われ、[やり直しの提案](docs/notes/m2b-rerun-proposal.ja.md)に従って動かし直す |
| W3 | Accellera UVM 2020.3.2 を使う UVM のケース 7（[README](workloads/w3/README.ja.md)） | Ubuntu の CI で、kirimasim、Verilator、Xezim、Lyra は 7 つすべてを動かす。Icarus は理由付きの skip | まだ |
| W4 | Verilator の RTLMeter のプロセッサ 10 設計（[README](workloads/w4/README.ja.md)） | Ubuntu の CI で kirimasim、Icarus、Verilator、Xezim。理由付きの skip がある。Lyra ではまだ動かしていない | まだ。[2026-12-13 の試行](docs/notes/w4-full-count-trial-2026-12-13.ja.md)は参考値で、結果ではない |

CoreMark は EEMBC の商標です。ケース `ibex_coremark`（[提案](docs/notes/coremark-proposal.ja.md)）は本体ファイルを変えずに自前の移植で動かし、シミュレータの秒数だけを示し、CoreMark のスコアは示しません。

## 原則の要点

- オープンソースのシミュレータだけを扱います。商用シミュレータは実行せず、その出力も公開しません。
- GPL、LGPL、EUPL のツールはビルドして実行するだけで、読んだり写したりしません。
- どのシミュレータにも同じ仕事をさせ、各自が結果を確かめ、同じ結果の行を出すことを求めます。
- 4 値と 2 値のエンジン、ビルドと実行の時間、1 スレッドと複数スレッドは分けて示します。
- 各結果には、版、オプション、機械の CPU・メモリ・OS を記録し、機械の名前がわかるものは記録しません。
- 数字は保守者の機械で取ります。CI は、各シミュレータが各ワークロードを動かし、結果が一致することだけを確かめます。

![計測と CI。ロックファイルとワークロードの一覧から実行ツールへ進む。保守者の機械での計測は、各設計を各シミュレータでビルドし、その量と 1 で実行して results.json と summary.md を日付のフォルダに書く。CI は各ケースを +n=1 で一度だけ動かし、どのシミュレータも期待する行を出したことを確かめ、時間は残さない。](docs/diagrams/bench-flow.ja.svg)

CI と計測は別の仕事をします。

| どこで | 何をするか | 時間を残すか |
| --- | --- | --- |
| CI、GitHub のランナー | 固定したシミュレータをビルドし、各ケースを `+n=1` で一度ずつ動かし、`expected_small` の行を確かめる | いいえ |
| 計測、保守者の機械 | ウォームアップのあと、量 1 と全部の量で数回ずつ動かし、`results.json` と `summary.md` を書く | はい |

## 文書

[オープンソースツールと認められた用途](docs/OPEN_SOURCE_TOOLS.ja.md)

- [計画](docs/PLAN.ja.md)：目的、原則、シミュレータ、ワークロード、マイルストーン、検討事項。
- [方法](docs/METHOD.ja.md)：計測がどう測り、表が何を示すか。
- [ユーザーマニュアル](docs/USER_MANUAL.ja.md)：計測を行い、その結果をコミットする手順。
- [W2 のワークロード](workloads/w2/README.ja.md)：Ibex のファームウェア、CoreMark の移植、テストベンチ、実行ツール。
- [W3 のワークロード](workloads/w3/README.ja.md)：UVM のケース、ライブラリ、実行ツール。
- [W4 のワークロード](workloads/w4/README.ja.md)：RTLMeter の設計、その一覧、サイクルの計数器、実行ツール。
- [結果](results/README.ja.md)：計測したセッションの保存と、誤った計測の印の付け方。
- [計画のレビュー](docs/notes/plan-review-2026-12-24.ja.md)と [UVM の提案](docs/notes/uvm-proposal.ja.md)：2026-12-24 に書き、同じ日に承認されました。
- [M0 の提案](docs/notes/m0-proposal.ja.md)：形式、実行ツール、ワークロード、CI の選択肢。2026-12-07 に承認。
- [opencode へのハンドオフ](docs/notes/opencode-handoff-2026-12-07.ja.md)：次にすること。経緯は[最初のハンドオフ](docs/notes/claude-code-handoff-2026-12-07.ja.md)にあります。
- [参加の規則](CONTRIBUTING.ja.md)、[行動規範](CODE_OF_CONDUCT.ja.md)、[セキュリティポリシー](SECURITY.ja.md)。

## kirimasim シリーズ

このリポジトリは kirimasim シリーズの一つです。リポジトリどうしの関係は [kirimasim の README](https://github.com/kurochan001/kirimasim/blob/main/README.ja.md#関連リポジトリ)に、互いにどの版で動かしたかは[一緒に動かした版](https://github.com/kurochan001/kirimasim/blob/main/docs/COMPATIBILITY.ja.md)にあります。表に載せたのはこのリポジトリに近いもので、全体の一覧は kirimasim の README にあります。

| リポジトリ | 内容 |
| --- | --- |
| [kirimasim](https://github.com/kurochan001/kirimasim) | SystemVerilog シミュレータ本体 |
| [kirimasim-tests](https://github.com/kurochan001/kirimasim-tests) | シミュレータ向けの IEEE 1800-2023 の適合テスト |
| [kirimasim-uvm-tests](https://github.com/kurochan001/kirimasim-uvm-tests) | シミュレータ向けの IEEE 1800.2-2020（UVM）の適合テスト |
| [kirima-uvm](https://github.com/kurochan001/kirima-uvm) | Accellera UVM 2020.3.2 をもとに、規格への準拠と高速化を目指す UVM ライブラリ |
| [kirimasim-uvm-template](https://github.com/kurochan001/kirimasim-uvm-template) | 計画からサインオフまでの UVM 検証環境のテンプレート |
| [kirimasim-regress](https://github.com/kurochan001/kirimasim-regress) | 検証計画からの回帰テストと Excel の報告書 |
| [kirimasim-bench](https://github.com/kurochan001/kirimasim-bench) | 文書にした方法での SystemVerilog シミュレータの速度比較（このリポジトリ） |
| [kirimaspice](https://github.com/kurochan001/kirimaspice) | 姉妹プロジェクトの SPICE 回路シミュレータ |
| [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams) | kirimaspice とのミックスドシグナル・シミュレーションの VPI ブリッジ |
| [kirimasim-fmi](https://github.com/kurochan001/kirimasim-fmi) | FMI 3 の連成シミュレーションのマスター |
| [lsi-verification-handbook](https://github.com/kurochan001/lsi-verification-handbook) | 実行できる例で kirimasim も確かめる LSI 検証のハンドブック |
| [kurochan001/slang](https://github.com/kurochan001/slang) | kirimasim がフロントエンドに使う slang のフォーク |

## ライセンス

kirimasim シリーズのほかと同じ、Apache License 2.0 with LLVM Exceptions（[LICENSE](LICENSE)）です。
