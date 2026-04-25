import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "0次AI仮説アプリ",
  description: "案件情報から提案を生成するアプリ",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ja">
      <body className="font-sans">
        <div className="relative min-h-screen">
          <div className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-72 bg-gradient-to-b from-brand-100/60 to-transparent" />

          <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/80 backdrop-blur">
            <div className="shell flex min-h-16 flex-wrap items-center justify-between gap-3 py-3">
              <Link href="/" className="text-base font-bold tracking-tight text-slate-900">
                0次AI仮説アプリ
              </Link>
              <nav className="flex flex-wrap items-center gap-2" aria-label="メインナビゲーション">
                <Link
                  href="/"
                  className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
                >
                  トップ
                </Link>
                <Link
                  href="/create"
                  className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
                >
                  提案作成
                </Link>
                <Link
                  href="/history"
                  className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
                >
                  履歴一覧
                </Link>
              </nav>
            </div>
          </header>

          <main className="shell py-8 sm:py-10">{children}</main>
          <footer className="shell pb-8 text-xs text-slate-500">© 0次AI仮説アプリ</footer>
        </div>
      </body>
    </html>
  );
}
