import { marked } from "marked";

type ProposalPdfSection = {
  title: string;
  body: string;
};

export type ProposalPdfInput = {
  projectName: string;
  companyName: string;
  productName: string;
  generatedAt?: string;
  markdown: string;
  sections?: ProposalPdfSection[];
};

export async function downloadProposalPdf(input: ProposalPdfInput): Promise<void> {
  if (typeof window === "undefined") {
    return;
  }

  const html2pdfModule = await import("html2pdf.js");
  const html2pdf = html2pdfModule.default;

  const container = document.createElement("section");
  container.style.position = "fixed";
  container.style.left = "-100000px";
  container.style.top = "0";
  container.style.width = "210mm";
  container.style.background = "#ffffff";
  container.innerHTML = await buildPdfHtml(input);
  document.body.appendChild(container);

  try {
    await html2pdf()
      .set({
        margin: [10, 10, 12, 10],
        filename: createFileName(input.projectName),
        image: { type: "jpeg", quality: 0.98 },
        html2canvas: { scale: 2, useCORS: true, windowWidth: 1200 },
        jsPDF: { unit: "mm", format: "a4", orientation: "portrait" },
        pagebreak: { mode: ["css", "legacy"] },
      })
      .from(container)
      .save();
  } finally {
    document.body.removeChild(container);
  }
}

async function buildPdfHtml(input: ProposalPdfInput): Promise<string> {
  const sections = input.sections ?? [];
  const sectionHtml = sections
    .map(
      (section) => `
      <section class="summary-block avoid-break">
        <h3>${escapeHtml(section.title)}</h3>
        <p>${escapeHtml(section.body).replace(/\n/g, "<br />")}</p>
      </section>
    `,
    )
    .join("");

  const markdownHtml = await markdownToHtml(input.markdown);

  return `
    <article class="pdf-root">
      <header class="pdf-header avoid-break">
        <h1>${escapeHtml(input.projectName || "提案書")}</h1>
        <p class="sub-title">0次AI仮説アプリ 生成提案書</p>
        <table class="meta-table">
          <tr><th>企業名</th><td>${escapeHtml(input.companyName || "-")}</td></tr>
          <tr><th>商材名</th><td>${escapeHtml(input.productName || "-")}</td></tr>
          <tr><th>出力日時</th><td>${escapeHtml(formatDateTime(input.generatedAt))}</td></tr>
        </table>
      </header>

      ${
        sectionHtml
          ? `
        <section class="section-wrap">
          <h2>要約</h2>
          ${sectionHtml}
        </section>
      `
          : ""
      }

      <section class="section-wrap markdown-wrap">
        <h2>提案書下書き（Markdown）</h2>
        <div class="markdown-body">${markdownHtml}</div>
      </section>
    </article>

    <style>
      @page {
        size: A4;
        margin: 12mm 10mm 12mm 10mm;
      }
      .pdf-root {
        color: #0f172a;
        font-family: "Avenir Next", "Hiragino Kaku Gothic ProN", "Yu Gothic", "Meiryo", sans-serif;
        line-height: 1.7;
      }
      .pdf-header {
        border: 1px solid #dbeafe;
        background: linear-gradient(135deg, #eff6ff, #f0f9ff);
        border-radius: 10px;
        padding: 14px;
        margin-bottom: 12px;
      }
      h1 {
        font-size: 20px;
        line-height: 1.35;
        margin: 0 0 4px;
      }
      .sub-title {
        color: #334155;
        font-size: 12px;
        margin: 0 0 10px;
      }
      .meta-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 11px;
      }
      .meta-table th,
      .meta-table td {
        border: 1px solid #cbd5e1;
        padding: 6px 8px;
        text-align: left;
        vertical-align: top;
      }
      .meta-table th {
        width: 90px;
        background: #f8fafc;
      }
      .section-wrap {
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 12px;
        margin-top: 10px;
      }
      .section-wrap h2 {
        margin: 0 0 8px;
        font-size: 14px;
      }
      .summary-block {
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 8px 10px;
        background: #f8fafc;
        margin-top: 8px;
      }
      .summary-block h3 {
        margin: 0 0 4px;
        font-size: 12px;
      }
      .summary-block p {
        margin: 0;
        font-size: 11px;
      }
      .markdown-wrap {
        margin-top: 12px;
      }
      .markdown-body {
        font-size: 11px;
      }
      .markdown-body h1,
      .markdown-body h2,
      .markdown-body h3,
      .markdown-body h4 {
        line-height: 1.4;
        page-break-after: avoid;
        margin-top: 14px;
        margin-bottom: 6px;
      }
      .markdown-body h1 {
        font-size: 16px;
      }
      .markdown-body h2 {
        font-size: 14px;
      }
      .markdown-body h3 {
        font-size: 13px;
      }
      .markdown-body p,
      .markdown-body li {
        margin: 0 0 6px;
      }
      .markdown-body ul,
      .markdown-body ol {
        margin: 4px 0 8px 18px;
        padding: 0;
      }
      .markdown-body code {
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
        font-size: 10px;
        background: #f1f5f9;
        border-radius: 4px;
        padding: 1px 3px;
      }
      .markdown-body pre {
        white-space: pre-wrap;
        word-break: break-word;
        border: 1px solid #cbd5e1;
        border-radius: 6px;
        padding: 8px;
        background: #f8fafc;
      }
      .markdown-body pre code {
        background: transparent;
        padding: 0;
      }
      .markdown-body table {
        width: 100%;
        border-collapse: collapse;
        margin: 8px 0;
      }
      .markdown-body th,
      .markdown-body td {
        border: 1px solid #cbd5e1;
        padding: 5px 6px;
        vertical-align: top;
      }
      .markdown-body blockquote {
        border-left: 3px solid #93c5fd;
        padding-left: 8px;
        color: #334155;
        margin: 6px 0;
      }
      .avoid-break,
      .markdown-body pre,
      .markdown-body blockquote,
      .markdown-body table,
      .summary-block {
        page-break-inside: avoid;
      }
    </style>
  `;
}

async function markdownToHtml(markdown: string): Promise<string> {
  const source = markdown.trim() ? markdown : "提案書の本文がありません。";
  const escaped = source.replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const parsed = marked.parse(escaped, { gfm: true, breaks: true });
  return typeof parsed === "string" ? parsed : await parsed;
}

function createFileName(projectName: string): string {
  const timestamp = new Date().toISOString().replace(/[-:]/g, "").slice(0, 15);
  const safeName = (projectName || "proposal")
    .replace(/[\\/:*?"<>|]/g, "_")
    .replace(/\s+/g, "_")
    .slice(0, 50);
  return `${safeName}_${timestamp}.pdf`;
}

function formatDateTime(value?: string): string {
  if (!value) {
    return new Date().toLocaleString("ja-JP");
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString("ja-JP");
}

function escapeHtml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}
