import React, { useState } from "react";
import { api, apiErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useNavigate } from "react-router-dom";

type Preview = {
  filename: string;
  size_bytes: number;
  table_count: number;
  copy_table_count: number;
  tables: string[];
  archive_format: string;
};

export default function DatabaseRestore() {
  const { role } = useAuth();
  const navigate = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [result, setResult] = useState<any>(null);

  const inspect = async () => {
    if (!file) return;
    setBusy(true); setError(""); setMessage(""); setPreview(null); setResult(null);
    try {
      const body = new FormData();
      body.append("backup_file", file);
      const response = await api.post("/api/admin/restore/sql/preview", body);
      setPreview(response.data);
      setMessage("SQL backup validated. No database records have been changed.");
    } catch (e: any) {
      setError(apiErrorMessage(e, "Could not inspect this SQL backup."));
    } finally {
      setBusy(false);
    }
  };

  const restore = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!file || !preview || preview.filename !== file.name || preview.size_bytes !== file.size) {
      setError("Inspect the selected SQL file before restoring.");
      return;
    }
    const approved = window.confirm(
      "Import this SQL backup into the empty Neon production database? Existing database contents will not be dropped or overwritten."
    );
    if (!approved) return;
    setBusy(true); setError(""); setMessage(""); setResult(null);
    try {
      const body = new FormData();
      body.append("backup_file", file);
      const response = await api.post("/api/admin/restore/sql", body, { timeout: 60000 });
      setResult(response.data);
      setMessage(response.data.message);
      setFile(null); setPreview(null);
    } catch (e: any) {
      setError(apiErrorMessage(e, "The SQL restore failed."));
    } finally {
      setBusy(false);
    }
  };

  if (role !== "admin") {
    return <section className="mx-auto max-w-3xl rounded-2xl border border-red-300 bg-red-50 p-6 text-red-900">Administrator access is required for database restore.</section>;
  }

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <header className="rounded-2xl border border-[var(--rs-line)] bg-[var(--rs-panel)] p-5">
        <p className="text-[10px] font-extrabold uppercase tracking-[.18em] text-[var(--rs-gold)]">Royal Skye · Migration</p>
        <h1 className="mt-1 text-2xl font-extrabold text-[var(--rs-ink)]">Import PostgreSQL SQL backup</h1>
        <p className="mt-2 text-sm text-[var(--rs-muted)]">This importer targets the dedicated Neon production database, not the current preview database.</p>
      </header>

      <section className="rounded-2xl border border-amber-300 bg-amber-50 p-5 text-sm text-amber-950">
        <p className="font-bold">Important safety checks</p>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>The import is allowed only when the Neon production database is completely empty.</li>
          <li>Existing data is never dropped or overwritten by this importer.</li>
          <li>The SQL file must be a plain PostgreSQL export created by <code>pg_dump</code>.</li>
          <li>Keep Render and the original backup until the imported data and POS workflows are verified.</li>
        </ul>
      </section>

      <form onSubmit={restore} className="space-y-4 rounded-2xl border border-[var(--rs-line)] bg-[var(--rs-panel)] p-5">
        <label className="block text-sm font-semibold text-[var(--rs-ink)]">
          Select the .sql backup file
          <input
            type="file"
            accept=".sql,text/plain,application/sql"
            className="mt-2 block w-full rounded-xl border border-[var(--rs-line)] bg-[var(--rs-panel)] p-3 text-sm"
            onChange={event => { setFile(event.target.files?.[0] || null); setPreview(null); setResult(null); setError(""); setMessage(""); }}
          />
        </label>
        <p className="text-xs text-[var(--rs-muted)]">Maximum file size: 10 MB. Your current backup is within this limit.</p>
        <button type="button" onClick={inspect} disabled={busy || !file} className="rounded-xl border border-[var(--rs-line)] px-4 py-2.5 text-sm font-bold text-[var(--rs-ink)] disabled:opacity-50">
          {busy ? "Working…" : "Inspect SQL backup"}
        </button>

        {preview && file && preview.filename === file.name && preview.size_bytes === file.size && (
          <div className="rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-sm text-emerald-950">
            <p className="font-bold">Backup inspection passed</p>
            <p className="mt-1">{preview.filename} · {(preview.size_bytes / 1024).toFixed(1)} KB</p>
            <p className="mt-1">{preview.table_count} tables · {preview.copy_table_count} data sections</p>
            <p className="mt-2 break-words text-xs">{preview.tables.join(", ")}</p>
            <p className="mt-2 font-semibold">No database records have been changed yet.</p>
          </div>
        )}

        <label className="block text-sm font-semibold text-[var(--rs-ink)]">
          Final step
          <p className="mt-2 text-xs font-normal text-[var(--rs-muted)]">After inspection passes, select Import. Your browser will ask once more before the import starts.</p>
        </label>
        <button
          type="submit"
          disabled={busy || !preview || !file || preview.filename !== file.name || preview.size_bytes !== file.size}
          className="rounded-xl bg-red-700 px-5 py-3 text-sm font-bold text-white enabled:cursor-pointer disabled:cursor-not-allowed disabled:opacity-40"
        >
          {busy ? "Importing into Neon…" : "Import into empty Neon production database"}
        </button>
        {!preview || !file || preview.filename !== file.name || preview.size_bytes !== file.size ? (
          <p className="text-xs text-[var(--rs-muted)]">Import is locked until you select a SQL file and click “Inspect SQL backup” successfully.</p>
        ) : (
          <p className="text-xs text-emerald-700">Inspection passed. Import is ready; the final browser confirmation will appear when you click it.</p>
        )}
      </form>

      {error && <div role="alert" className="rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-900">{error}</div>}
      {message && <div role="status" className="rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-sm text-emerald-950">{message}</div>}
      {result?.row_counts && <section className="rounded-2xl border border-[var(--rs-line)] bg-[var(--rs-panel)] p-5">
        <h2 className="font-bold text-[var(--rs-ink)]">Imported row counts</h2>
        <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
          {Object.entries(result.row_counts).map(([name, count]) => <div key={name} className="rounded-xl border border-[var(--rs-line)] p-3">
            <p className="text-xs capitalize text-[var(--rs-muted)]">{name.replace(/_/g, " ")}</p>
            <p className="mt-1 text-lg font-extrabold tabular-nums text-[var(--rs-ink)]">{Number(count).toLocaleString()}</p>
          </div>)}
        </div>
        <p className="mt-4 text-sm text-[var(--rs-muted)]">The restore completed. Keep Render unchanged until the new production API and frontend pass the full acceptance checks.</p>
      </section>}
      <button type="button" onClick={() => navigate("/admin-controls")} className="text-sm font-semibold text-[var(--rs-gold)] underline">Return to Admin Controls</button>
    </div>
  );
}
