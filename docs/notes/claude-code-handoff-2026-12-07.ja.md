# Claude Code へのハンドオフ（2026-12-07）：kirimasim-bench を始める

[English](claude-code-handoff-2026-12-07.md)

2026-12-07 にリポジトリを作ったときに、保守者の依頼で、クラウドの作業環境の Claude Opus 5.5 のセッションが書きました。保守者は、kirimasim とは別にシミュレータを比べるリポジトリを作ることに同意し、その計画とこのハンドオフを依頼しました。[AGENTS.md](../../AGENTS.ja.md) と [CONTRIBUTING.md](../../CONTRIBUTING.ja.md) がこのノートより優先します。

## 今あるもの

- [計画](../PLAN.ja.md)（提案）：目的、原則、シミュレータ、ワークロード、構成、M0 から M4 のマイルストーン、承認と検討事項。
- README、規則（CONTRIBUTING、AGENTS、CLAUDE）、ライセンス（Apache-2.0 WITH LLVM-exception。kirimasim の `LICENSE` と同じ本文）、行動規範（kirimasim-ams と同じもの）、セキュリティポリシー、`.gitignore`。
- コード、ワークロード、結果はありません。ここでは何もビルドも実行もしていません。
- リポジトリは作ったとき非公開で、保守者が公開に切り替えます。セキュリティポリシーは非公開の脆弱性報告を案内しており、保守者が設定の Code security で有効にします。

## 始める前に読むもの

- kirimasim の最新のコミット：`docs/BENCHMARKS.md`（移す比較と、各計測の記録の仕方）、`docs/spec/PERFORMANCE.md` の 5 節（方法）、`tools/bench.py`、`tools/bench_report.py`、`bench/` の設計、`docs/COMPATIBILITY.md`。読んだコミットを書きます。
- kirimasim-tests：28 のケースの `bench/daily.json`。
- Icarus Verilog や Verilator など、GPL、LGPL、EUPL のプログラムのソースは読みません。実行し、ドキュメントを読みます。

## 作業 1：M0 の提案

2026-12-07 に済みました：[m0-proposal.md](m0-proposal.ja.md)。作業は [opencode へのハンドオフ](opencode-handoff-2026-12-07.ja.md)に続きます。


`docs/notes/m0-proposal.md` と `docs/notes/m0-proposal.ja.md` を書き、止まって保守者を待ちます。各点について、選択肢、おすすめの案、未確認のことを書きます。

1. 計画の構成、またはもっとよい構成。
2. シミュレータのロックファイル（形式と、版の取得とビルドの仕方）と、1 回の計測の結果の形式。kirimasim-regress が比べたように、TOML か JSON か。
3. アダプタのインターフェース：ビルド、仕事の量を渡した実行、結果の行の読み取り、版の報告。
4. `tools/bench.py` をここへ移すか、ここで書き直すか、kirimasim に残してここから呼ぶか。W1 の設計を写すか、固定したコミットで取得するか。
5. 規則：このリポジトリに合わせた CONTRIBUTING と AGENTS（今のものは kirimasim-regress から写した出発点）、文書の検査（kirimasim-regress の `tools/check_docs.py` は同じライセンスなので、合わせて使えます）。
6. CI：GitHub のランナーでどのシミュレータが妥当な時間でビルドできるか、CI で何を確かめるか。
7. W2：CoreMark の利用規約の下での Ibex のワークロードの呼び方と、Ibex のライセンス。どちらも固定したコミットのファイルで読みます。
8. インストールする依存。一つずつ承認を受けます。

## 作業 2、承認の後：M1

- M0 で承認されたことを、テスト（`unittest`）と文書の検査、それらを動かす `tools/local_ci.py` とともに実装します。
- W1 と、kirimasim、Icarus Verilog、Verilator のアダプタを加えます。CI は各ワークロードを各シミュレータで一度ずつ動かし、結果の行を比べます。
- GitHub のランナーで取った時間を結果としてコミットしません。最初の計測は保守者が行います。そのコマンドと、ユーザーマニュアルの短い手引きを用意します。

## 守ること

- コミット：英語、目的ごとに一つ、`Assisted-by: Claude Code:<model id>`。`Co-Authored-By` と `Signed-off-by` は付けず、作者のアドレスは GitHub の noreply のアドレス。保守者が指示したときだけ push します。
- 商用シミュレータを使わず、その出力も載せず、結果にホスト名や非公開のパスを入れません。
- 確かめていないことは「未確認」と書き、確かめ方を添えます。
