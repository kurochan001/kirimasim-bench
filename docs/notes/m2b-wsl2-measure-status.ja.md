# ウィンドウタスクの状況（WSL2 マシン）、2026-12-08

[英語](m2b-wsl2-measure-status.md) · この日本語は英語の複製です。異なる場合は英語が本体です。

[m2b-wsl2-window-2026-12-08.md](m2b-wsl2-window-2026-12-08.md) のウィンドウ内に、このマシンで 13:13 UTC にセッションを始めました。

- ステップ 1、Lyra の W2 チェック: 成功。[m2b-wsl2-lyra-result.md](m2b-wsl2-lyra-result.md) に記録して push 済み。
- ステップ 2、最初の W2 実測セッション: 13:13 UTC から実行中。Icarus、Verilator、Lyra で `--measure --count 1000 --cycles 100000000 --runs 5 --timeout 7200`、出力先は `results/2026-12-08-linux-x86_64`。kirimasim はこのマシンでビルドしていないため、セッションに入れていません。
- 実測セッションはウィンドウの終了を過ぎまで続く見込みです。完了した分は結果ノート `m2b-wsl2-measure-result.md` とともに push します。まだそのフォルダには何もコミットしていません。
- ステップ 3、count=1000 の行の `--record` は、セッションの結果を見てから行います。
