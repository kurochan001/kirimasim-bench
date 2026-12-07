# WSL2 マシンへのハンドオフ（2026-12-08）

[English](m2a-wsl2-handoff.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

WSL2 のマシンは保守者の x86-64 Linux です。Lyra をビルドして動かせ、そのマシンでの計測は結果としてコミットできます。`main` ではなく `handoff/m2a-wsl2` ブランチで作業します。

## マシンでの作業

1. ブランチを取得し、ローカルの検査を実行します。

```sh
git fetch origin handoff/m2a-wsl2
git switch -c m2a-wsl2 --track origin/handoff/m2a-wsl2
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python tools/local_ci.py
```

2. `simulators/lock.toml` を読みます。Lyra は `101094e077f965ac867ba15d385b53bd856c50f2` に固定されています。Lyra の README のとおり、bazelisk でそのコミットをビルドします。

```sh
git clone https://github.com/hankhsu1996/lyra.git
cd lyra
git checkout 101094e077f965ac867ba15d385b53bd856c50f2
bazel build //:lyra
```

3. このリポジトリへ戻り、すべてのケースでアダプタを確かめます。

```sh
cd /path/to/kirimasim-bench
.venv/bin/python tools/run_session.py \
  --exe lyra=/path/to/lyra/bazel-bin/lyra --check
```

4. 失敗したら、最初のエラー、失敗したケース、Lyra のコマンドを残します。ロックファイルと設計は変えません。失敗を記録してブランチを push します。

5. 成功したら、次の節の内容で `docs/notes/m2a-wsl2-result.md` と `docs/notes/m2a-wsl2-result.ja.md` を足し、ブランチを push します。計測のセッションはまだコミットしません。

## push で返す

```sh
git push origin handoff/m2a-wsl2
```

次のセッションがブランチを取得し、結果を読みます。

## 結果ノートに書くこと

- ホスト名とユーザー名を含まない、Ubuntu の版と CPU の型。
- Bazel と Lyra の版。Lyra のコミットは上の固定です。
- 実行したコマンドをそのまま。
- 成功と失敗のケースの数、あれば最初のエラー。
- 実行しなかったこと。

## 規則

- GPL、LGPL、EUPL のソースは読まず、ビルドして実行するだけにします。
- 非公開のパス、ホスト名、ユーザー名、GitHub のランナーで取った時間はコミットしません。
- x86-64 Linux でなければ、Lyra をビルドしようとせず、その旨を報告します。
