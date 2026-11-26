export function LoadingCard({ lines = 3 }: { lines?: number }) {
  return (
    <div className="card-surface animate-pulse p-6" aria-busy="true" aria-label="Loading content">
      <div className="h-4 w-1/3 rounded bg-slate-200" />
      <div className="mt-4 space-y-2.5">
        {Array.from({ length: lines }).map((_, idx) => (
          <div
            key={idx}
            className={`h-3 rounded bg-slate-100 ${idx === lines - 1 ? "w-2/3" : "w-full"}`}
          />
        ))}
      </div>
    </div>
  );
}

