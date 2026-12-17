# 批評空間セールナビ（公開Webサイト版）

拡張機能なし・URLを開くだけで誰でもすぐに使える公開サイト構成です。

## 公開手順（無料・クレカ不要）

### 1. GitHub にアップロード（セール情報を毎日自動更新＆公開）
1. GitHub で新しいリポジトリ（Public）を作成します。
2. このフォルダの中身一式（`public/`, `scripts/`, `.github/`, `worker/`）をアップロードします。
3. リポジトリの **Settings → Pages → Source** を **「GitHub Actions」** に変更します。
4. **Actions** タブで **「Update Sales & Deploy Pages」** を開き、**「Run workflow」** を押します。
5. 完了すると `https://<あなたのID>.github.io/<リポジトリ名>/` で誰でも開けるWebサイトが公開されます（以降は毎日 06:00 JST に自動更新されます）。

### 2. （任意）アカウント名入力だけでプレイ済み自動除外を有効にする
1. [Cloudflare Workers](https://dash.cloudflare.com/)（無料枠）で新しい Worker を作成します。
2. `worker/worker.js` の中身をそのまま貼り付けて **Deploy** します。
3. 発行された `https://〜.workers.dev` の URL を、`public/index.html` の `PLAYED_WORKER_URL` に記入して再コミットします。
   - これで、サイトを開いた誰でも自分の批評空間アカウント名（`uid`）を入れるだけでプレイ済み作品が自動で除外されます。
