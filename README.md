# 0次AI仮説アプリ

案件情報を入力すると、Dify Workflow と FastAPI で以下を順番に生成するアプリです。

1. 商品理解
2. 市場理解
3. 顧客理解
4. カスタマージャーニー
5. 推奨施策5件
6. 提案書下書き

## 概要

このプロジェクトは、提案業務の初期仮説づくりを高速化するための Web アプリです。

- Frontend: Next.js (App Router, TypeScript, Tailwind CSS)
- Backend: FastAPI (async), SQLAlchemy, PostgreSQL
- AI連携: Dify Workflow API
- Python管理: uv

生成結果は PostgreSQL に保存され、履歴一覧と詳細画面で再利用できます。PDF ダウンロード機能も含みます。

## システム構成図 (Mermaid)

```mermaid
flowchart LR
  U[ユーザー]
  FE[Next.js Frontend<br/>/create /history /detail]
  BE[FastAPI Backend]
  MW[Middleware<br/>AuthContext / RequestLogging]
  SV[Service Layer<br/>Proposal / Dify / Auth]
  DF[Dify Workflow API]
  DB[(PostgreSQL)]
  PDF[PDF Export<br/>marked + html2pdf.js]

  U --> FE
  FE -->|HTTP| BE
  BE --> MW --> SV
  SV -->|workflow / chat| DF
  SV -->|async ORM| DB
  FE -->|PDFダウンロード| PDF
```

## 現在の機能

- 提案作成フォーム (`/create`)
- 提案生成 API (`POST /api/proposals/generate`)
- Dify Workflow 連携 (workflow / chat 両対応設計)
- Dify 呼び出しのリトライ (最大3回, exponential backoff)
- Dify 障害時フォールバック応答
- 生成結果の PostgreSQL 保存
- 同一入力キャッシュ (`input_hash`)
- JWT ログイン (`/api/auth/login`) とユーザー別履歴分離
- 履歴一覧 (`/history`) と詳細 (`/detail/[id]`)
- 提案書 Markdown の PDF 出力
- リクエスト/レスポンス/エラー/実行時間ログ

## ディレクトリ構成

```text
0System/
├── backend/
│   ├── app/
│   │   ├── api/                 # ルーター (health/auth/proposal)
│   │   ├── core/                # 設定・ログ・セキュリティ
│   │   ├── db/                  # Async DB セッション
│   │   ├── middleware/          # 認証コンテキスト・リクエストログ
│   │   ├── models/              # SQLAlchemy モデル
│   │   ├── schemas/             # Pydantic スキーマ
│   │   └── services/            # Dify連携・提案生成・認証
│   ├── schema.sql               # PostgreSQL DDL
│   ├── pyproject.toml
│   └── .env.example
├── frontend/
│   ├── app/                     # Next.js App Router ページ
│   ├── components/              # PDFダウンロードボタン等
│   ├── lib/                     # API クライアント・型・PDF変換
│   ├── tailwind.config.ts
│   └── .env.local.example
├── docs/
│   └── dify-prompts-v2.md       # Dify用ノードプロンプト集
└── README.md
```

## セットアップ (Mac / Dockerなし)

### 1. 前提ツール

- Node.js 20+
- npm
- PostgreSQL (ローカル)
- uv

### 2. uv のインストール

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source "$HOME/.local/bin/env"
```

### 3. PostgreSQL データベース作成

```bash
createdb -h localhost -U postgres ai_hypothesis
```

作成確認:

```bash
psql -h localhost -U postgres -d postgres -c "\l" | grep ai_hypothesis
```

### 4. 環境変数ファイル作成

```bash
cd /Users/ayumuyoshinaga/dev/0System/backend
cp .env.example .env

cd /Users/ayumuyoshinaga/dev/0System/frontend
cp .env.local.example .env.local
```

### 5. Backend 起動

```bash
cd /Users/ayumuyoshinaga/dev/0System/backend
uv python install 3.12
uv sync
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

確認:

- Health: `http://127.0.0.1:8000/health`
- OpenAPI Docs: `http://127.0.0.1:8000/docs`

### 6. Frontend 起動

```bash
cd /Users/ayumuyoshinaga/dev/0System/frontend
npm install
npm run dev
```

確認:

- Frontend: `http://localhost:3000`

## 環境変数

### Backend (`backend/.env`)

`backend/.env.example` の主要項目です。

- `APP_NAME`: アプリ名
- `APP_ENV`: `local` / `dev` / `stg` / `prod`
- `API_PREFIX`: OpenAPI パス接頭辞 (例: `/api/v1`)
- `CORS_ORIGINS`: JSON配列またはカンマ区切り
- `DATABASE_URL`: PostgreSQL 接続URL
- `DIFY_BASE_URL`: Dify API ベースURL
- `DIFY_API_KEY`: Dify API キー
- `DIFY_WORKFLOW_ID`: Dify Workflow ID
- `DIFY_APP_TYPE`: `workflow` または `chat`
- `DIFY_TIMEOUT_SECONDS`: Dify タイムアウト秒
- `LOG_LEVEL`: `DEBUG` / `INFO` / `WARNING` / `ERROR` / `CRITICAL`
- `LOG_DIFY_RESPONSE_MAX_LENGTH`: Difyレスポンスログの最大文字数
- `JWT_SECRET_KEY`: JWT署名鍵 (16文字以上必須)
- `JWT_ALGORITHM`: 現在は `HS256`
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`: アクセストークン有効期限(分)
- `AUTH_BOOTSTRAP_USERNAME`: 初回起動時に自動作成するユーザー名
- `AUTH_BOOTSTRAP_PASSWORD`: 初回起動時に自動作成するパスワード

注意:

- `CORS_ORIGINS` は `["http://localhost:3000","http://127.0.0.1:3000"]` のように設定してください。
- `.env` は Git 管理に含めないでください。

### Frontend (`frontend/.env.local`)

- `NEXT_PUBLIC_API_BASE_URL` (例: `http://127.0.0.1:8000`)

## 認証フロー (JWT)

提案系 API は認証必須です。最初にログインして Bearer トークンを取得します。

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"change-this-bootstrap-password"}'
```

レスポンスの `access_token` を利用して API を呼びます。

```bash
curl -X GET http://127.0.0.1:8000/api/proposals \
  -H "Authorization: Bearer <access_token>"
```

## API 一覧

### Health

- `GET /health`
  - 稼働確認

### Auth

- `POST /api/auth/login`
  - ユーザー名/パスワードでログインし JWT を取得
- `GET /api/auth/me`
  - Bearer トークンからログインユーザー情報を取得

### Proposals (要認証)

- `POST /api/proposals/generate`
  - Dify 実行、結果整形、DB 保存、`id` 付きで返却
- `GET /api/proposals`
  - ログインユーザーの提案履歴一覧を取得
- `GET /api/proposals/{proposal_id}`
  - ログインユーザーの提案詳細を取得

補足:

- `DELETE /api/proposals/{id}` は現時点で未実装です。

## 提案生成フロー (Mermaid)

```mermaid
sequenceDiagram
  participant User as User
  participant FE as Frontend (/create)
  participant BE as FastAPI
  participant Auth as AuthService
  participant Proposal as ProposalService
  participant Dify as Dify API
  participant DB as PostgreSQL

  User->>FE: 案件情報入力して送信
  FE->>BE: POST /api/proposals/generate + Bearer
  BE->>Auth: JWT検証
  Auth-->>BE: user_id
  BE->>Proposal: generate_and_save_proposal(...)
  Proposal->>DB: input_hash でキャッシュ照会
  alt キャッシュヒット
    DB-->>Proposal: 既存提案
  else キャッシュミス
    Proposal->>Dify: workflow run (max 3 retry)
    Dify-->>Proposal: outputs
    Proposal->>DB: 提案を保存
  end
  Proposal-->>BE: ProposalGenerateResponse
  BE-->>FE: 200 OK + 生成結果
```

## Dify 設定

Workflow 側は以下の入力キーで作成してください。

- `project_name`
- `company_name`
- `product_name`
- `product_description`
- `target_customer`
- `competitors`
- `goal`
- `notes`

End ノード側では以下キーを返してください。

- `product_summary`
- `market_hypothesis`
- `customer_problem_hypothesis`
- `persona`
- `customer_journey`
- `recommended_actions`
- `proposal_draft`

プロンプト管理ファイル:

- [docs/dify-prompts-v2.md](/Users/ayumuyoshinaga/dev/0System/docs/dify-prompts-v2.md)

## DB 初期化

アプリ起動時に `Base.metadata.create_all` でテーブル作成を試行します。  
手動で DDL を適用したい場合は以下を利用してください。

- [backend/schema.sql](/Users/ayumuyoshinaga/dev/0System/backend/schema.sql)

## フロントエンド実装メモ

- Tailwind CSS で UI 構成
- ページ:
  - `/`
  - `/create`
  - `/history`
  - `/detail/[id]`
- PDF出力:
  - `marked` + `html2pdf.js` を使用

## 既知の制約

- フロントエンドの `lib/api.ts` は Authorization ヘッダー注入をまだ持っていません。  
  そのため提案系 API は 401 になる可能性があります（現在は API 直呼びでの検証が前提）。
- Alembic マイグレーションは未導入です。

## トラブルシュート

### `uv: command not found`

```bash
source "$HOME/.local/bin/env"
```

### `database "ai_hypothesis" does not exist`

```bash
createdb -h localhost -U postgres ai_hypothesis
```

### FastAPI の `/` が 404

仕様です。`/health` または `/docs` を使ってください。
