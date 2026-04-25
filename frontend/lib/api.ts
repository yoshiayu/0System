import {
  ProposalDetail,
  ProposalGenerateRequest,
  ProposalGenerateResponse,
  ProposalHistoryItem,
  ProposalRecord,
} from "@/lib/types";

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000").replace(
  /\/$/,
  "",
);
const STORAGE_KEY = "proposal-history-cache-v1";

export class ApiError extends Error {
  status: number;
  errorCode?: string;

  constructor(message: string, status: number, errorCode?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errorCode = errorCode;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    let message = `API request failed: ${response.status}`;
    let errorCode: string | undefined;
    try {
      const body = (await response.json()) as { detail?: string; error_code?: string };
      if (body?.detail) {
        message = body.detail;
      }
      if (body?.error_code) {
        errorCode = body.error_code;
      }
    } catch {
      // ignore
    }

    if (response.status === 401) {
      message =
        "認証エラーです。ログインAPIで取得した Bearer トークンをヘッダーに設定してください。";
    } else if (response.status === 502) {
      message = "AI連携で一時エラーが発生しました。時間をおいて再実行してください。";
    } else if (response.status >= 500) {
      message = "サーバー側でエラーが発生しました。設定値とログを確認してください。";
    }

    throw new ApiError(message, response.status, errorCode);
  }

  return (await response.json()) as T;
}

export async function generateProposal(
  payload: ProposalGenerateRequest,
): Promise<ProposalGenerateResponse> {
  return requestJson<ProposalGenerateResponse>("/api/proposals/generate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchProposalHistory(): Promise<ProposalHistoryItem[]> {
  try {
    return await requestJson<ProposalHistoryItem[]>("/api/proposals");
  } catch {
    return getCachedProposals().map((item) => ({
      id: item.id,
      project_name: item.project_name,
      company_name: item.company_name,
      product_name: item.product_name,
      created_at: item.created_at,
    }));
  }
}

export async function fetchProposalDetail(id: number): Promise<ProposalDetail | null> {
  try {
    return await requestJson<ProposalDetail>(`/api/proposals/${id}`);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      const cached = getCachedProposals();
      return cached.find((item) => item.id === id) ?? null;
    }
    const cached = getCachedProposals();
    return cached.find((item) => item.id === id) ?? null;
  }
}

export function cacheProposal(
  input: ProposalGenerateRequest,
  output: ProposalGenerateResponse,
): ProposalRecord {
  if (typeof window === "undefined") {
    return {
      ...input,
      ...output,
      id: output.id ?? Date.now(),
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
  }

  const now = new Date().toISOString();
  const resolvedId = output.id ?? Date.now();
  const next: ProposalRecord = {
    ...input,
    ...output,
    id: resolvedId,
    created_at: now,
    updated_at: now,
  };

  const current = getCachedProposals();
  const index = current.findIndex((item) => item.id === resolvedId);
  if (index >= 0) {
    current[index] = {
      ...next,
      created_at: current[index].created_at,
      updated_at: now,
    };
  } else {
    current.unshift(next);
  }
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(current));
  return next;
}

function getCachedProposals(): ProposalRecord[] {
  if (typeof window === "undefined") {
    return [];
  }

  const raw = window.localStorage.getItem(STORAGE_KEY);
  if (!raw) {
    return [];
  }

  try {
    const parsed = JSON.parse(raw) as ProposalRecord[];
    if (!Array.isArray(parsed)) {
      return [];
    }
    return parsed;
  } catch {
    return [];
  }
}
