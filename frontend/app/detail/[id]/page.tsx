"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import ProposalPdfDownloadButton from "@/components/proposal-pdf-download-button";
import { fetchProposalDetail } from "@/lib/api";
import { ProposalDetail } from "@/lib/types";

function DetailSkeleton() {
  return (
    <section className="space-y-4">
      <div className="skeleton h-8 w-56" />
      <div className="panel space-y-3 p-5">
        <div className="skeleton h-4 w-2/3" />
        <div className="skeleton h-4 w-1/2" />
        <div className="skeleton h-32 w-full" />
      </div>
      <div className="panel space-y-3 p-5">
        <div className="skeleton h-4 w-2/3" />
        <div className="skeleton h-4 w-1/2" />
        <div className="skeleton h-32 w-full" />
      </div>
    </section>
  );
}

export default function DetailPage() {
  const params = useParams<{ id: string }>();
  const [item, setItem] = useState<ProposalDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;

    const load = async () => {
      const id = Number(params.id);
      if (!Number.isFinite(id)) {
        setError("ID が不正です。");
        setLoading(false);
        return;
      }

      try {
        const data = await fetchProposalDetail(id);
        if (!mounted) {
          return;
        }
        if (!data) {
          setError("対象の提案が見つかりません。");
          return;
        }
        setItem(data);
      } catch (err) {
        if (mounted) {
          setError(err instanceof Error ? err.message : "詳細取得に失敗しました。");
        }
      } finally {
        if (mounted) {
          setLoading(false);
        }
      }
    };

    void load();
    return () => {
      mounted = false;
    };
  }, [params.id]);

  if (loading) {
    return <DetailSkeleton />;
  }

  if (error) {
    return (
      <section className="space-y-4">
        <p className="status-error">{error}</p>
        <Link href="/history" className="btn-secondary">
          履歴一覧へ戻る
        </Link>
      </section>
    );
  }

  if (!item) {
    return null;
  }

  return (
    <section className="space-y-5">
      <div className="space-y-2">
        <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">提案詳細 #{item.id}</h1>
        <p className="text-xs text-slate-500">作成日時: {new Date(item.created_at).toLocaleString("ja-JP")}</p>
        <p className="text-xs text-slate-500">更新日時: {new Date(item.updated_at).toLocaleString("ja-JP")}</p>
      </div>

      <div className="flex flex-wrap gap-3">
        <Link href="/history" className="btn-secondary">
          履歴一覧へ戻る
        </Link>
        <Link href="/create" className="btn-primary">
          新しく作成
        </Link>
        <ProposalPdfDownloadButton
          projectName={item.project_name}
          companyName={item.company_name}
          productName={item.product_name}
          generatedAt={item.updated_at}
          proposalDraft={item.proposal_draft}
          sections={[
            { title: "商品理解", body: item.product_summary },
            { title: "市場理解", body: item.market_hypothesis },
            { title: "顧客課題仮説", body: item.customer_problem_hypothesis },
            { title: "ペルソナ", body: item.persona },
          ]}
        />
      </div>

      <article className="panel space-y-3 p-5">
        <h2 className="text-lg font-bold text-slate-900">入力情報</h2>
        <p className="text-sm text-slate-700">
          <span className="font-semibold">案件名:</span> {item.project_name}
        </p>
        <p className="text-sm text-slate-700">
          <span className="font-semibold">企業名:</span> {item.company_name}
        </p>
        <p className="text-sm text-slate-700">
          <span className="font-semibold">商品名:</span> {item.product_name}
        </p>
        <p className="text-sm text-slate-700">
          <span className="font-semibold">商品説明:</span> {item.product_description}
        </p>
        <p className="text-sm text-slate-700">
          <span className="font-semibold">対象顧客:</span> {item.target_customer}
        </p>
        <p className="text-sm text-slate-700">
          <span className="font-semibold">競合:</span> {item.competitors.join(" / ")}
        </p>
        <p className="text-sm text-slate-700">
          <span className="font-semibold">ゴール:</span> {item.goal}
        </p>
        <p className="text-sm text-slate-700">
          <span className="font-semibold">補足:</span> {item.notes}
        </p>
      </article>

      <article className="panel space-y-4 p-5">
        <h2 className="text-lg font-bold text-slate-900">生成結果</h2>

        <section className="panel-soft p-4">
          <h3 className="mb-1 font-semibold text-slate-900">商品理解</h3>
          <p className="text-sm leading-7 text-slate-700">{item.product_summary}</p>
        </section>

        <section className="panel-soft p-4">
          <h3 className="mb-1 font-semibold text-slate-900">市場理解</h3>
          <p className="text-sm leading-7 text-slate-700">{item.market_hypothesis}</p>
        </section>

        <section className="panel-soft p-4">
          <h3 className="mb-1 font-semibold text-slate-900">顧客課題仮説</h3>
          <p className="text-sm leading-7 text-slate-700">{item.customer_problem_hypothesis}</p>
        </section>

        <section className="panel-soft p-4">
          <h3 className="mb-1 font-semibold text-slate-900">ペルソナ</h3>
          <p className="text-sm leading-7 text-slate-700">{item.persona}</p>
        </section>

        <section className="panel-soft p-4">
          <h3 className="mb-2 font-semibold text-slate-900">カスタマージャーニー</h3>
          <ul className="space-y-3">
            {item.customer_journey.map((step, index) => (
              <li key={`${step.stage}-${index}`} className="rounded-xl border border-slate-200 bg-white p-3 text-sm text-slate-700">
                <p className="font-semibold text-slate-900">{step.stage}</p>
                <p>行動: {step.customer_action}</p>
                <p>接点: {step.touchpoint}</p>
                <p>課題: {step.pain_point}</p>
                <p>機会: {step.opportunity}</p>
              </li>
            ))}
          </ul>
        </section>

        <section className="panel-soft p-4">
          <h3 className="mb-2 font-semibold text-slate-900">推奨施策</h3>
          <ul className="space-y-3">
            {item.recommended_actions.map((action, index) => (
              <li key={`${action.title}-${index}`} className="rounded-xl border border-slate-200 bg-white p-3 text-sm text-slate-700">
                <p className="font-semibold text-slate-900">
                  {action.title} ({action.priority})
                </p>
                <p className="mt-1">{action.reason}</p>
              </li>
            ))}
          </ul>
        </section>

        <section className="panel-soft p-4">
          <h3 className="mb-1 font-semibold text-slate-900">提案書下書き</h3>
          <p className="whitespace-pre-wrap text-sm leading-7 text-slate-700">{item.proposal_draft}</p>
        </section>
      </article>
    </section>
  );
}
