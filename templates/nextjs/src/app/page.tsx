export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-24">
      <div className="text-center">
        <h1 className="text-4xl font-bold tracking-tight sm:text-6xl">
          Next.js + Claude Code
        </h1>
        <p className="mt-6 text-lg leading-8 text-gray-600">
          AI支援開発に最適化されたテンプレート
        </p>
        <div className="mt-10 flex items-center justify-center gap-x-6">
          <a
            href="https://nextjs.org/docs"
            className="rounded-md bg-indigo-600 px-3.5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-500"
          >
            ドキュメント
          </a>
          <a
            href="/SETUP.md"
            className="text-sm font-semibold leading-6 text-gray-900"
          >
            セットアップガイド <span aria-hidden="true">→</span>
          </a>
        </div>
      </div>
    </main>
  );
}
