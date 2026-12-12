# kirimasim-bench

[English](README.md)

kirimasim-bench は、オープンソースの SystemVerilog シミュレータの速度とメモリの使用量を、同じ設計で、文書にした一つの方法で比べ、日付ごとの結果を残します。kirimasim、Icarus Verilog、Verilator、Lyra、Xezim から始めます。

## 状態

2026-12-12 の時点で M1 の仕組みと M2a の Lyra が入っています。M2b の Ibex は Ubuntu の CI で GCC 13.2.0、Icarus、Verilator、kirimasim の一致確認を通りました。Lyra もメンテナの Linux マシンで同じ確認を通っています（[記録](docs/notes/m2b-wsl2-lyra-result.md)）。2026-12-12 に W2 のテストベンチの不具合を見つけて直しました。期待する行が変わりました。Ubuntu の CI は新しい行で通り、Lyra の確認はメンテナーのマシンでやり直します（[W2 の README](workloads/w2/README.ja.md)）。W2 にはケース `ibex_coremark` も加わりました（[提案](docs/notes/coremark-proposal.ja.md)）。CoreMark は EEMBC の商標です。このケースは本体ファイルを変えずに自前の移植で動かし、シミュレータの秒数だけを示し、CoreMark のスコアは示しません。最初の W2 の計測はそのマシンの再起動で失われ、[やり直しの提案](docs/notes/m2b-rerun-proposal.ja.md)に従って動かし直します。M2c で Xezim 0.11.7 を加えました（[提案](docs/notes/xezim-proposal.ja.md)）。macOS arm64 のマシンで W1 の 28 ケースのうち 27 を通り（`gate_udp` は skip として記録）、W2 の検査も通りました。M5 で、Verilator の RTLMeter のプロセッサによる W4 を加えます（[提案](docs/notes/rtlmeter-proposal.ja.md)、2026-12-12 に承認）。第 1 段では XuanTie-C906、XuanTie-C910、VeeR-EL2 を時間を取らずに確かめ、第 2 段で OpenTitan、VeeR-EH1、VeeR-EH2、XuanTie-E902、XuanTie-E906 を加えました。どちらも 2026-12-12 に Ubuntu の CI を通りました（[W4 の README](workloads/w4/README.ja.md)）。第 3 段で、テストベンチが DPI-C で C++ のファイルを呼ぶ XiangShan と Vortex を加えます（[第 3 段の提案](docs/notes/rtlmeter-stage3-proposal.ja.md)、2026-12-12 に承認）。コミット済みの結果はまだありません。最初の結果が出るまで、比較は kirimasim の [BENCHMARKS.md](https://github.com/kurochan001/kirimasim/blob/main/docs/BENCHMARKS.md) にあります。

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
| 計測、保守者の機械 | ウォームアップのあと、その量と 1 で数回ずつ動かし、`results.json` と `summary.md` を書く | はい |

## 文書

- [計画](docs/PLAN.ja.md)：目的、原則、シミュレータ、ワークロード、マイルストーン、検討事項。
- [ユーザーマニュアル](docs/USER_MANUAL.ja.md)：計測を行い、その結果をコミットする手順。
- [W2 のワークロード](workloads/w2/README.ja.md)：Ibex のファームウェア、CoreMark の移植、テストベンチ、実行ツール。
- [W4 のワークロード](workloads/w4/README.ja.md)：RTLMeter の設計、その一覧、サイクルの計数器、実行ツール。
- [結果](results/README.ja.md)：計測したセッションの保存と、誤った計測の印の付け方。
- [M0 の提案](docs/notes/m0-proposal.ja.md)：形式、実行ツール、ワークロード、CI の選択肢。2026-12-07 に承認。
- [opencode へのハンドオフ](docs/notes/opencode-handoff-2026-12-07.ja.md)：次にすること。経緯は[最初のハンドオフ](docs/notes/claude-code-handoff-2026-12-07.ja.md)にあります。
- [参加の規則](CONTRIBUTING.ja.md)、[行動規範](CODE_OF_CONDUCT.ja.md)、[セキュリティポリシー](SECURITY.ja.md)。

## kirimasim シリーズ

このリポジトリは kirimasim シリーズの一つです。リポジトリどうしの関係は [kirimasim の README](https://github.com/kurochan001/kirimasim/blob/main/README.ja.md#関連リポジトリ)に、互いにどの版で動かしたかは[一緒に動かした版](https://github.com/kurochan001/kirimasim/blob/main/docs/COMPATIBILITY.ja.md)にあります。

| リポジトリ | 内容 |
| --- | --- |
| [kirimasim](https://github.com/kurochan001/kirimasim) | SystemVerilog シミュレータ本体 |
| [kirimasim-tests](https://github.com/kurochan001/kirimasim-tests) | シミュレータ向けの IEEE 1800-2023 の適合テスト |
| [kirimasim-uvm-tests](https://github.com/kurochan001/kirimasim-uvm-tests) | シミュレータ向けの IEEE 1800.2-2020（UVM）の適合テスト |
| [kirimasim-regress](https://github.com/kurochan001/kirimasim-regress) | 検証計画からの回帰テストと Excel の報告書 |
| [kirimasim-bench](https://github.com/kurochan001/kirimasim-bench) | 文書にした方法での SystemVerilog シミュレータの速度比較（このリポジトリ） |
| [kirimaspice](https://github.com/kurochan001/kirimaspice) | 姉妹プロジェクトの SPICE 回路シミュレータ |
| [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams) | kirimaspice とのミックスドシグナル・シミュレーションの VPI ブリッジ |
| [kirimasim-fmi](https://github.com/kurochan001/kirimasim-fmi) | FMI 3 の連成シミュレーションのマスター |
| [lsi-verification-handbook](https://github.com/kurochan001/lsi-verification-handbook) | 実行できる例で kirimasim も確かめる LSI 検証のハンドブック |
| [kurochan001/slang](https://github.com/kurochan001/slang) | kirimasim がフロントエンドに使う slang のフォーク |

## ライセンス

kirimasim シリーズのほかと同じ、Apache License 2.0 with LLVM Exceptions（[LICENSE](LICENSE)）です。
