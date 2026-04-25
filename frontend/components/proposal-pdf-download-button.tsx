"use client";

import { useState } from "react";

import { downloadProposalPdf } from "@/lib/pdf";

type ProposalPdfDownloadButtonProps = {
  projectName: string;
  companyName: string;
  productName: string;
  generatedAt?: string;
  proposalDraft: string;
  sections?: Array<{ title: string; body: string }>;
};

export default function ProposalPdfDownloadButton({
  projectName,
  companyName,
  productName,
  generatedAt,
  proposalDraft,
  sections,
}: ProposalPdfDownloadButtonProps) {
  const [isExporting, setIsExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleClick = async () => {
    setError(null);
    setIsExporting(true);

    try {
      await downloadProposalPdf({
        projectName,
        companyName,
        productName,
        generatedAt,
        markdown: proposalDraft,
        sections,
      });
    } catch {
      setError("PDFの作成に失敗しました。時間をおいて再実行してください。");
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div className="space-y-2">
      <button type="button" className="btn-secondary" onClick={handleClick} disabled={isExporting}>
        {isExporting ? "PDF作成中..." : "提案書をPDFでダウンロード"}
      </button>
      {error ? <p className="status-error">{error}</p> : null}
    </div>
  );
}
