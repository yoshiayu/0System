"use client";

import { FormEvent, useMemo, useState } from "react";

import ProposalPdfDownloadButton from "@/components/proposal-pdf-download-button";
import { cacheProposal, generateProposal } from "@/lib/api";
import {
  ProposalGenerateRequest,
  ProposalGenerateResponse,
  RecommendedAction,
} from "@/lib/types";

type FormState = {
  project_name: string;
  company_name: string;
  product_name: string;
  product_description: string;
  target_customer: string;
  competitors: string;
  goal: string;
  notes: string;
};

const INITIAL_STATE: FormState = {
  project_name: "",
  company_name: "",
  product_name: "",
  product_description: "",
  target_customer: "",
  competitors: "",
  goal: "",
  notes: "",
};

const REQUIRED_FIELDS: Array<keyof FormState> = [
  "project_name",
  "company_name",
  "product_name",
  "product_description",
  "target_customer",
  "competitors",
  "goal",
  "notes",
];

function toRequestPayload(form: FormState): ProposalGenerateRequest {
  const competitors = form.competitors
    .split(/\n|,|、/)
    .map((item) => item.trim())
    .filter(Boolean);

  return {
    project_name: form.project_name.trim(),
    company_name: form.company_name.trim(),
    product_name: form.product_name.trim(),
    product_description: form.product_description.trim(),
    target_customer: form.target_customer.trim(),
    competitors,
    goal: form.goal.trim(),
    notes: form.notes.trim(),
  };
}

function getMissingFieldLabel(form: FormState): string | null {
  const labels: Record<keyof FormState, string> = {
    project_name: "案件名",
    company_name: "企業名",
    product_name: "商材名",
    product_description: "商材説明",
    target_customer: "対象顧客",
    competitors: "競合情報",
    goal: "目的",
    notes: "補足情報",
  };

  const missing = REQUIRED_FIELDS.find((field) => !form[field].trim());
  return missing ? labels[missing] : null;
}

function toFiveActions(actions: RecommendedAction[]): Array<RecommendedAction | null> {
  const top = actions.slice(0, 5);
  while (top.length < 5) {
    top.push(null);
  }
  return top;
}

type ResultBlockProps = {
  title: string;
  children: React.ReactNode;
};

function ResultBlock({ title, children }: ResultBlockProps) {
  return (
    <section className="panel-soft space-y-2 p-4">
      <h3 className="text-sm font-bold text-slate-900 sm:text-base">{title}</h3>
      <div className="text-sm leading-7 text-slate-700">{children}</div>
    </section>
  );
}

function LoadingResultPlaceholder() {
  return (
    <div className="panel space-y-4 p-5">
      <div className="skeleton h-6 w-40" />
      <div className="space-y-3">
        <div className="skeleton h-20 w-full" />
        <div className="skeleton h-24 w-full" />
        <div className="skeleton h-20 w-4/5" />
      </div>
    </div>
  );
}

export default function CreatePage() {
  const [form, setForm] = useState<FormState>(INITIAL_STATE);
  const [result, setResult] = useState<ProposalGenerateResponse | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const isDisabled = useMemo(() => {
    return isSubmitting || REQUIRED_FIELDS.some((field) => !form[field].trim());
  }, [form, isSubmitting]);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setNotice(null);

    const missingLabel = getMissingFieldLabel(form);
    if (missingLabel) {
      setError(`${missingLabel}は必須です。`);
      return;
    }

    const payload = toRequestPayload(form);
    if (payload.competitors.length === 0) {
      setError("競合情報は1件以上入力してください。");
      return;
    }

    try {
      setIsSubmitting(true);
      const generated = await generateProposal(payload);
      cacheProposal(payload, generated);
      setResult(generated);
      setNotice("提案を生成しました。内容を確認して必要に応じて追記してください。");
    } catch (err) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("提案生成中にエラーが発生しました。");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const topFiveActions = result ? toFiveActions(result.recommended_actions) : [];

  return (
    <section className="space-y-6">
      <div className="space-y-2">
        <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">提案作成</h1>
        <p className="text-sm text-slate-600 sm:text-base">
          案件情報を入力すると、提案に必要な仮説と施策をまとめて生成します。
        </p>
      </div>

      <form className="panel grid gap-5 p-5 sm:p-6" onSubmit={handleSubmit}>
        <div className="grid gap-4 md:grid-cols-2">
          <label>
            <span className="field-label">案件名 *</span>
            <input
              type="text"
              className="input-base"
              value={form.project_name}
              onChange={(e) => setForm((prev) => ({ ...prev, project_name: e.target.value }))}
              placeholder="例: 新規営業提案PoC"
              required
            />
          </label>

          <label>
            <span className="field-label">企業名 *</span>
            <input
              type="text"
              className="input-base"
              value={form.company_name}
              onChange={(e) => setForm((prev) => ({ ...prev, company_name: e.target.value }))}
              placeholder="例: 株式会社サンプル"
              required
            />
          </label>

          <label>
            <span className="field-label">商材名 *</span>
            <input
              type="text"
              className="input-base"
              value={form.product_name}
              onChange={(e) => setForm((prev) => ({ ...prev, product_name: e.target.value }))}
              placeholder="例: 営業支援AI"
              required
            />
          </label>

          <label>
            <span className="field-label">対象顧客 *</span>
            <input
              type="text"
              className="input-base"
              value={form.target_customer}
              onChange={(e) => setForm((prev) => ({ ...prev, target_customer: e.target.value }))}
              placeholder="例: 中堅企業の営業責任者"
              required
            />
          </label>
        </div>

        <label>
          <span className="field-label">商材説明 *</span>
          <textarea
            className="textarea-base"
            value={form.product_description}
            onChange={(e) => setForm((prev) => ({ ...prev, product_description: e.target.value }))}
            placeholder="商材の強み・提供価値・導入状況を入力してください"
            rows={4}
            required
          />
        </label>

        <label>
          <span className="field-label">競合情報（改行 / カンマ区切り）*</span>
          <textarea
            className="textarea-base"
            value={form.competitors}
            onChange={(e) => setForm((prev) => ({ ...prev, competitors: e.target.value }))}
            placeholder={"例:\n競合A\n競合B"}
            rows={3}
            required
          />
        </label>

        <div className="grid gap-4 md:grid-cols-2">
          <label>
            <span className="field-label">目的 *</span>
            <input
              type="text"
              className="input-base"
              value={form.goal}
              onChange={(e) => setForm((prev) => ({ ...prev, goal: e.target.value }))}
              placeholder="例: 3か月で受注率を20%改善"
              required
            />
          </label>

          <label className="md:col-span-2">
            <span className="field-label">補足情報 *</span>
            <textarea
              className="textarea-base"
              value={form.notes}
              onChange={(e) => setForm((prev) => ({ ...prev, notes: e.target.value }))}
              placeholder="例: 予算上限、体制、期限"
              rows={3}
              required
            />
          </label>
        </div>

        {error ? <p className="status-error">{error}</p> : null}
        {notice ? <p className="status-success">{notice}</p> : null}
        {isSubmitting ? (
          <p className="status-info inline-flex items-center gap-2">
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-brand-300 border-t-brand-700" />
            生成処理を実行しています。しばらくお待ちください。
          </p>
        ) : null}

        <div className="flex flex-wrap gap-3">
          <button type="submit" className="btn-primary" disabled={isDisabled}>
            {isSubmitting ? "生成中..." : "提案を生成する"}
          </button>
          <button
            type="button"
            className="btn-secondary"
            onClick={() => {
              setForm(INITIAL_STATE);
              setError(null);
              setNotice(null);
            }}
            disabled={isSubmitting}
          >
            入力をクリア
          </button>
        </div>
      </form>

      {isSubmitting && !result ? <LoadingResultPlaceholder /> : null}

      {result ? (
        <section className="panel space-y-4 p-5 sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-xl font-bold text-slate-900">生成結果</h2>
            <ProposalPdfDownloadButton
              projectName={form.project_name || "提案書"}
              companyName={form.company_name}
              productName={form.product_name}
              proposalDraft={result.proposal_draft}
              sections={[
                { title: "商品理解まとめ", body: result.product_summary },
                { title: "市場仮説", body: result.market_hypothesis },
                { title: "顧客課題仮説", body: result.customer_problem_hypothesis },
                { title: "ペルソナ", body: result.persona },
              ]}
            />
          </div>

          <ResultBlock title="商品理解まとめ">
            <p>{result.product_summary}</p>
          </ResultBlock>

          <ResultBlock title="市場仮説">
            <p>{result.market_hypothesis}</p>
          </ResultBlock>

          <ResultBlock title="顧客課題仮説">
            <p>{result.customer_problem_hypothesis}</p>
          </ResultBlock>

          <ResultBlock title="ペルソナ">
            <p>{result.persona}</p>
          </ResultBlock>

          <ResultBlock title="カスタマージャーニー">
            <ul className="space-y-3">
              {result.customer_journey.map((step, index) => (
                <li key={`${step.stage}-${index}`} className="rounded-xl border border-slate-200 bg-white p-3">
                  <p className="font-semibold text-slate-900">{step.stage}</p>
                  <p>顧客行動: {step.customer_action}</p>
                  <p>接点: {step.touchpoint}</p>
                  <p>課題: {step.pain_point}</p>
                  <p>機会: {step.opportunity}</p>
                </li>
              ))}
            </ul>
          </ResultBlock>

          <ResultBlock title="推奨施策5件">
            <ol className="space-y-3">
              {topFiveActions.map((action, index) => (
                <li key={`action-${index}`} className="rounded-xl border border-slate-200 bg-white p-3">
                  {action ? (
                    <>
                      <p className="font-semibold text-slate-900">
                        {index + 1}. {action.title}（優先度: {action.priority}）
                      </p>
                      <p className="mt-1">{action.reason}</p>
                    </>
                  ) : (
                    <p className="text-slate-500">{index + 1}. 未提案</p>
                  )}
                </li>
              ))}
            </ol>
          </ResultBlock>

          <ResultBlock title="提案書下書き">
            <p className="whitespace-pre-wrap">{result.proposal_draft}</p>
          </ResultBlock>
        </section>
      ) : null}
    </section>
  );
}
