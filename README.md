# WordPress から Firebase Hosting へ移す前の予行演習

[Artemis の移行記録](https://artemislog.net/wordpress-firebase-codex/) を小さな架空サイトで再現します。実サイトのデータ、認証情報、DNS の実値は含みません。AI は最初に [AGENTS.md](AGENTS.md) を読みます。

## まずローカルで試す

Python 3.10 以降の標準ライブラリだけで動きます。リポジトリ直下で実行します。

```sh
python -m unittest -v
python build.py https://example.org rehearsal
python -m http.server 8000 --bind 127.0.0.1 --directory rehearsal/public
```

[旧リンクの例](http://127.0.0.1:8000/?p=42) をブラウザで開き、アドレスが /first/ に変わって「最初の記事」が表示されたら成功です。JavaScript を切るとトップに残ります。終了は Ctrl+C。再生成には別の空いているディレクトリ名を指定します。

## 設計

```mermaid
flowchart LR
  W[旧サイトの公開ページ] --> R[公開可否と対応表を人が確認]
  R --> J[content/pages.json]
  J --> B[build.py]
  B --> H[public 配信用ファイル]
  B --> F[firebase.json 配信ルール]
  H --> V[プレビューで実測]
  F --> V
  V --> A[公開判断]
```

- 入力は編集済みの公開原稿。WordPress のデータベースや XML を直接変換するツールではありません。サンプルでは段落と内部リンクだけを扱います。画像、外部リンク、フォーム、検索、広告は別途移行・審査します。
- path は / で始まり / で終わるディレクトリ。title と paragraphs はプレーンテキスト。links は表示名とサイト内パスの組。id は旧記事番号。old は旧パスの配列です。スラッグを変えずに済むページには転送を追加しません。
- 旧パスは Hosting の 301、番号形式はブラウザの置換です。Python の簡易サーバーでは Hosting 設定が効きません。番号形式の HTTP 301 が必須なら、この静的構成だけでは要件を満たしません。
- テストは同梱サンプルに対するものです。実データへ差し替える前に別ブランチで期待値を用意します。出力ディレクトリは既存なら停止します。

## Hosting で確かめる

公開してよいサンプルに限定します。プレビュー URL を知る人は閲覧できます。noindex は閲覧制限にはなりません。

1. [Firebase CLI](https://firebase.google.com/docs/cli) を導入し、権限のある担当者が firebase login と firebase projects:list でテスト用のプロジェクトを確認します。既定サイト専用の例です。既存の本番プロジェクトには向けません。
2. rehearsal に移動し、PROJECT_ID をテスト用IDに置き換えます。承認後に次を実行します。

```sh
firebase hosting:channel:deploy review --expires 1d --project PROJECT_ID
```

3. 発行された URL で /old-first/ が 301 → /first/ → 200、/?p=42 がブラウザで /first/、/missing/ が 404、トップの応答が noindex であることを確認します。curl -I では JavaScript は実行されません。
4. 本番用には正しい正規ドメインで別ビルドを作り、承認後に本番用設定から X-Robots-Tag の noindex だけを外します。プレビューの設定は変更しません。[切り替えと復旧](RUNBOOK.md) に従い、実行者がプロジェクトとサイトを再確認します。

[プレビューと公開の公式手順](https://firebase.google.com/docs/hosting/test-preview-deploy) ・ [Hosting の設定](https://firebase.google.com/docs/hosting/full-config)
