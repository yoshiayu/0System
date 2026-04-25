declare module "html2pdf.js" {
  interface Html2PdfOptions {
    margin?: number | number[];
    filename?: string;
    image?: { type?: "jpeg" | "png" | "webp"; quality?: number };
    html2canvas?: { scale?: number; useCORS?: boolean; windowWidth?: number };
    jsPDF?: { unit?: string; format?: string | number[]; orientation?: "portrait" | "landscape" };
    pagebreak?: { mode?: Array<"avoid-all" | "css" | "legacy"> };
  }

  interface Html2PdfChain {
    set(options: Html2PdfOptions): Html2PdfChain;
    from(source: HTMLElement): Html2PdfChain;
    save(): Promise<void>;
  }

  type Html2PdfFactory = () => Html2PdfChain;

  const html2pdf: Html2PdfFactory;
  export default html2pdf;
}
