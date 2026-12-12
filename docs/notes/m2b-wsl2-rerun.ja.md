# WSL2 マシンでの W2 のやり直し、2026-12-12

[English](m2b-wsl2-rerun.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

最初の W2 の計測は、このマシンの再起動で失われました（[状況](m2b-wsl2-measure-status.ja.md)）。2026-12-12 に、メンテナーは[やり直しの提案](https://github.com/kurochan001/kirimasim-bench/blob/main/docs/notes/m2b-rerun-proposal.ja.md)を承認しました。このノートは `m2b-wsl2-measure.md` と `m2b-wsl2-window-2026-12-08.md` の計測の手順に代わるものです。それらのノートの規則は引き続き有効です。

## main にいまあるもの

- `main` は `6d5cec8` 以降です。`--measure` の `tools/run_w2.py` は、シミュレータが一つ終わるごとに `results.json` と `summary.md` を書き、最後のシミュレータが終わるまで status を `incomplete` にします。このため再起動のあとも、終わったシミュレータは残ります。
- `048abfd` で W2 のテストベンチを直しました。メモリの要求に 1 回おきにしか答えていなかったため、コアが命令を取りこぼしていました。期待する行は `crc=008ea04f` に変わったので、そのコミットより前の W2 のイメージ、検査、計測は使いません。`6d5cec8` で CoreMark のケース `ibex_coremark` を加えましたが、このやり直しには入りません。
- 承認された順序：Verilator、Lyra、kirimasim を先に動かします。Icarus は計測の後に `--record` を一度だけ動かします。Xezim はこのやり直しには入りません。

## 作業の順序

1. `/tmp` ではなくホームディレクトリの下に `main` の残るクローンを作り、ローカルの検査を動かします。残るクローンがすでにあるなら、そこで `origin/main` を取得してチェックアウトします。

```sh
git clone https://github.com/kurochan001/kirimasim-bench.git <bench>
cd <bench>
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python tools/local_ci.py
```

2. `simulators/lock.toml` で固定している kirimasim v0.6.1 を、シミュレータの CI と同じ手順で、残る場所にビルドします。最後のコマンドは `kirimasim 0.6.1` を表示しなければなりません。ビルドに失敗したら、最初のエラーを結果のノートのために残し、kirimasim なしで先へ進みます。

```sh
git clone https://github.com/kurochan001/kirimasim.git <kirimasim>
cd <kirimasim>
git checkout fe2d808db8f6f63cefe6d3110cae3403909ddc7f
cmake --preset release
cmake --build --preset release
build/release/src/driver/kirimasim --version
```

3. 直したテストベンチで、kirimasim と Lyra の W2 を一度検査します。失敗したものは出力を残し、手順 4 から外します。

```sh
cd <bench>
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe kirimasim=<kirimasim>/build/release/src/driver/kirimasim \
  --exe lyra=<lyra>/bazel-bin/lyra --check
```

4. `tmux` の中で、Verilator、Lyra、kirimasim をこの順に計測します。`<date>` は計測を始めた日で、たとえば `2026-12-13` です。Ctrl-b d で切り離し、計測が終わるまでマシンで重い作業をしないでください。

```sh
tmux new -s w2
cd <bench>
out=results/<date>-linux-x86_64
mkdir -p "$out/scratch"
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe verilator=<verilator> \
  --exe lyra=<lyra>/bazel-bin/lyra \
  --exe kirimasim=<kirimasim>/build/release/src/driver/kirimasim \
  --measure --count 1000 --cycles 100000000 --runs 5 --timeout 7200 \
  --out "$out" 2>&1 | tee "$out/scratch/run.log"
```

5. 計測が終わったら、あるいは再起動で止まったら、`scratch/` を除いた `results.json` と `summary.md`、結果のノート `docs/notes/m2b-wsl2-rerun-result.md` とその日本語版を、このブランチにコミットして push します。途中で止まった計測は status が `incomplete` のままです。そのままコミットし、もう一度動かす前にメインのセッションに尋ねてください。

```sh
git fetch origin
git switch handoff/m2a-wsl2
git pull --ff-only
git add "$out/results.json" "$out/summary.md" \
  docs/notes/m2b-wsl2-rerun-result.md docs/notes/m2b-wsl2-rerun-result.ja.md
git commit -m "Record the W2 rerun on the WSL2 machine" \
  -m "Assisted-by: <tool>:<model id>"
git push origin handoff/m2a-wsl2
```

6. 計測の後に（計測の最中ではなく）、Icarus を count=1000 と `--record` で一度動かします。時間は記録されません。結果の行、それが `ibex_sort n=1000 crc=008ea04f sum=940a1720` かどうか、`time` が表示する `real` の時間を、`docs/notes/m2b-wsl2-icarus-record.md` とその日本語版に書きます。この時間は Icarus の計測の計画に使うもので、結果ではありません。

```sh
cd <bench>
time .venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe icarus=<iverilog> --record --timeout 86400 \
  2>&1 | tee results/<date>-linux-x86_64/scratch/icarus-record.log
```

## 結果のノートに書くこと

- 動かした `main` のコミット、Ubuntu の版、CPU のモデル。ホスト名やユーザー名は書きません。
- 実行したとおりのコマンド。個人のパスは `<bench>`、`<kirimasim>`、`<lyra>`、`<verilator>`、`<iverilog>` と書きます。
- 終わったシミュレータ、計測の status、失敗したシミュレータの最初のエラー。
- 動かさなかったもの。

## 規則

- 結果とノートはこのブランチだけに置きます。このマシンから `main`、ロックファイル、ワークロードの一覧を変えないでください。
- どのコミットにも、ホスト名、ユーザー名、個人のパスを入れません。
- 最初のエラーを残し、失敗した実行や途中で止まった実行を、通ったものに書き換えません。
- 終わったものから順に push します：kirimasim の検査、計測、Icarus の記録。
