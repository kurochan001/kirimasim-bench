# WSL2 マシンへの M2b ハンドオフ（2026-12-08）

[English](m2b-wsl2-handoff.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

M2 の提案は承認済みで、事前承認は `docs/notes/autonomy-2026-12-08.ja.md` にあります。このブランチで作業します。M2b は自前のプログラムを使う Ibex のワークロードで、このハンドオフは macOS のセッションでは確かめられない Linux 側の事実を集めるものです。

## 作業

1. マシンにある RISC-V のツールチェーンを確かめます。`riscv64-unknown-elf-gcc --version`、`riscv32-unknown-elf-gcc --version`、`clang --target=riscv32 --version`。
2. `docs/notes/m2-proposal.ja.md` と kirimasim の `docs/BENCHMARKS.ja.md` を読みます。OpenROAD-flow-scripts の `404977691e84` の Ibex で、CRC とサイクル数を出すテストベンチを探します。
3. テストベンチのファームウェアとの接続を報告します。イメージの形式、メモリマップ、読み込み方、結果の行の出し方、`+n` をファームウェアに渡せるか。
4. `main`、ロックファイル、設計は変えません。`docs/notes/m2b-wsl2-result.md` と `docs/notes/m2b-wsl2-result.ja.md` に書き、このブランチを push します。

## 規則

- ライセンスが読むことを許すコードだけを読みます。Ibex のスナップショットは Apache-2.0 です。GPL、LGPL、EUPL のソースは読みません。
- 非公開のパス、ホスト名、ユーザー名はコミットしません。
- 計測セッションはまだ実行もコミットもしません。このハンドオフは接続とツールチェーンのためのものです。
- ファイルやコマンドがなければ、推測せずにそれを記録して止めます。
