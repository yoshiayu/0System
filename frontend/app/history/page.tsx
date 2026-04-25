"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { fetchProposalHistory } from "@/lib/api";
import { ProposalHistoryItem } from "@/lib/types";

function HistorySkeleton() {
  return (
    <div className="space-y-3">
      {Array.from({ length: 3 }).map((_, i) => (
        <div key={`sk-${i}`} className="panel space-y-3 p-5">
          <div className="skeleton h-5 w-1/3" />
          <div className="skeleton h-4 w-2/3" />
          <div className="skeleton h-4 w-1/2" />
        </div>
      ))}
    </div>
  );
}

export default function HistoryPage() {
  const [items, setItems] = useState<ProposalHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;

    const load = async () => {
      try {
        const data = await fetchProposalHistory();
        if (mounted) {
          setItems(data);
        }
      } catch (err) {
        if (mounted) {
          setError(err instanceof Error ? err.message : "履歴取得に失敗しました。");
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
  }, []);

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">履歴一覧</h1>
          <p className="mt-1 text-sm text-slate-600">生成済み提案を確認できます。</p>
        </div>
        <Link className="btn-primary" href="/create">
          新しく提案を作成
        </Link>
      </div>

      {error ? <p className="status-error">{error}</p> : null}
      {loading ? <HistorySkeleton /> : null}

      {!loading && items.length === 0 ? (
        <div className="panel space-y-3 p-5">
          <p className="text-sm text-slate-600">まだ履歴がありません。</p>
          <div>
            <Link className="btn-primary" href="/create">
              提案を作成する
            </Link>
          </div>
        </div>
      ) : null}

      <div className="space-y-3">
        {items.map((item) => (
          <article key={item.id} className="panel p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="space-y-2">
                <h2 className="text-lg font-bold text-slate-900">
                  #{item.id} {item.project_name}
                </h2>
                <p className="text-sm text-slate-600">企業: {item.company_name}</p>
                <p className="text-sm text-slate-600">商材: {item.product_name}</p>
                <p className="text-xs text-slate-500">作成日時: {new Date(item.created_at).toLocaleString("ja-JP")}</p>
              </div>
              <Link className="btn-secondary" href={`/detail/${item.id}`}>
                詳細を見る
              </Link>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
