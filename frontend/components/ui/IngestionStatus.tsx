const TONES: Record<string, string> = {
  indexed: "bg-emerald-100 text-emerald-800",
  done: "bg-emerald-100 text-emerald-800",
  queued: "bg-sky-100 text-sky-800",
  running: "bg-amber-100 text-amber-800",
  extracting: "bg-amber-100 text-amber-800",
  chunking: "bg-amber-100 text-amber-800",
  embedding: "bg-amber-100 text-amber-800",
  indexing: "bg-amber-100 text-amber-800",
  verifying: "bg-amber-100 text-amber-800",
  processing: "bg-amber-100 text-amber-800",
  failed: "bg-rose-100 text-rose-800",
};

/** A document or ingestion job status. Only "indexed" or "done" means the content is searchable. */
export function IngestionStatus({ status }: { status: string }) {
  return (
    <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${TONES[status] ?? "bg-slate-100 text-slate-700"}`}>
      {status.replaceAll("_", " ")}
    </span>
  );
}

/** "12.4 KB" style size. */
export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}
