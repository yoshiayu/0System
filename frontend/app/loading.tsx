export default function Loading() {
  return (
    <section className="panel mx-auto flex max-w-xl flex-col items-center gap-3 p-8">
      <span className="h-8 w-8 animate-spin rounded-full border-4 border-brand-200 border-t-brand-600" />
      <p className="text-sm font-medium text-slate-600">画面を読み込み中です...</p>
    </section>
  );
}
