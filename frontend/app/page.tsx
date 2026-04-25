import Link from "next/link";

export default function HomePage() {
  return (
    <section className="space-y-6">
      <div className="panel overflow-hidden border-brand-100 bg-gradient-to-r from-brand-600 to-cyan-600 p-6 text-white sm:p-8">
        <p className="mb-2 text-sm font-semibold uppercase tracking-[0.18em] text-white/80">0th Hypothesis</p>
        <h1 className="text-3xl font-extrabold leading-tight sm:text-4xl">案件情報から、実務で使える提案を最短で作る</h1>
        <p className="mt-3 max-w-2xl text-sm leading-7 text-white/90 sm:text-base">
          商品理解・市場仮説・顧客課題仮説・カスタマージャーニー・推奨施策・提案書下書きまでを一気に生成します。
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link href="/create" className="btn-primary bg-white text-brand-700 hover:bg-brand-50">
            提案を作成する
          </Link>
          <Link href="/history" className="btn-secondary border-white/40 bg-white/10 text-white hover:bg-white/20">
            履歴を確認する
          </Link>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <article className="panel p-5">
          <h2 className="text-lg font-bold text-slate-900">提案を新規作成</h2>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            案件名、商材情報、対象顧客、競合情報を入力すると提案一式を生成します。
          </p>
          <div className="mt-4">
            <Link href="/create" className="btn-primary">
              作成画面へ
            </Link>
          </div>
        </article>

        <article className="panel p-5">
          <h2 className="text-lg font-bold text-slate-900">過去の提案を確認</h2>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            生成済み提案を一覧で確認し、詳細画面で内容を再利用できます。
          </p>
          <div className="mt-4">
            <Link href="/history" className="btn-secondary">
              履歴を見る
            </Link>
          </div>
        </article>
      </div>
    </section>
  );
}
