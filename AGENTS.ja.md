# AGENTS.md：kirimasim-bench で作業する AI アシスタントのための規則

[English](AGENTS.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

このファイルは、AI アシスタントがすることを [CONTRIBUTING.md](CONTRIBUTING.ja.md) に加えるものです。2026-12-07 に kirimasim-regress の規則をもとに出発点として書き、[計画](docs/PLAN.ja.md)の M0 で最終的な形を提案します。

## 最初に読むもの

- [CONTRIBUTING.md](CONTRIBUTING.ja.md)：規則。
- [docs/PLAN.md](docs/PLAN.ja.md)：「原則」「マイルストーン」「この計画に必要な承認」「検討事項」。
- 最新のハンドオフ [docs/notes/opencode-handoff-2026-12-07.md](docs/notes/opencode-handoff-2026-12-07.ja.md)、[M0 の提案](docs/notes/m0-proposal.ja.md)、今の状態を示す [README.md](README.ja.md)。

## 保守者

- 保守者には日本語で返答します。
- 保守者が「おすすめで」と答えたら、自分が示したおすすめの案で進め、その後に報告します。それが承認するのは、答えた提案だけです。
- 計画が保守者に委ねている選択は、選択肢とおすすめの案を添えて尋ねます。自分で決めません。
- 提案を書いたら止まります。同じ段階で実装しません。

## Git

- ファイルは名前を指定してステージします。
- `git add -A`、`git stash`、`git reset`、`git clean` は使わず、push 済みの履歴は書き換えません。
- 保守者が指示したときだけ、CONTRIBUTING.md の検査が通ってから push し、その要約を報告します。
- 保守者の了解なしに、シリーズのほかのリポジトリへ push したり、ほかのプロジェクトの Issue やプルリクエストに投稿したりしません。

## コミットの印

- 自分のツールの名前で `Assisted-by: <tool>:<model id>` を付けます。例：`Assisted-by: Claude Code:claude-opus-5-5`。
- ツールの既定で付く場合でも、`Co-Authored-By` は付けません。
- `Approved-by` は、保守者がその内容をはっきり承認したときだけ付けます。推測で付けません。

## 計測と報告

- GitHub のランナーで取った時間を結果としてコミットしません。結果は、保守者が行う計測から得ます。
- 保守者の機械で取った時間は、保守者が言ったときだけ、[CONTRIBUTING.md](CONTRIBUTING.ja.md) のとおり参考値としてノートにコミットします。
- 実行したことと出力、実行しなかったことを書きます。
- 未確認のことと、その確かめ方を書きます。
