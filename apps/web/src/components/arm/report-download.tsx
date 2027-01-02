"use client";

import { useEffect, useRef, useState } from "react";
import { Download } from "lucide-react";
import { resolveApiBaseUrl, workspaceFetch, downloadWorkspaceFile } from "@/lib/api-client";
import type { GeneratedDocument } from "./generated-document-card";

export function ReportDownload({ report, compact = false }: { report: GeneratedDocument; compact?: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [file, setFile] = useState<{ url: string; matches: boolean; size: number; digest: string }>();
  const [direct, setDirect] = useState("");
  const [preparingLink, setPreparingLink] = useState(false);
  const [linkError, setLinkError] = useState(false);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => { pending.current?.abort(); }, []);
  useEffect(() => () => { if (file) URL.revokeObjectURL(file.url); }, [file]);
  useEffect(() => {
    if (!direct) return;
    const timer = window.setTimeout(() => setDirect(""), 110_000);
    return () => window.clearTimeout(timer);
  }, [direct]);

  const classes = compact
    ? "flex items-center rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-700"
    : "flex items-center justify-center gap-2 rounded-xl border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-800 hover:bg-zinc-100 dark:hover:bg-zinc-750 px-3 py-2.5 text-xs font-semibold";
  const label = <><Download className="w-4 h-4 shrink-0" />{compact ? " Download" : "Download .DOCX"}</>;
  if (!report.docxDownloadUrl) return null;
  if (report.fileName !== "Project-draft.docx" || !report.sections?.length) {
    return <a className={classes} onClick={downloadWorkspaceFile} href={report.docxDownloadUrl} download={report.fileName}>{label}</a>;
  }

  async function prepareDirectLink() {
    setLinkError(false);
    setPreparingLink(true);
    try {
      const response = await workspaceFetch(
        resolveApiBaseUrl() + "/api/v1/reports/" + encodeURIComponent(report.id) + "/direct-download",
        { method: "POST", cache: "no-store" }
      );
      if (!response.ok) throw new Error();
      const { url } = await response.json();
      if (new URL(url).protocol !== "https:") throw new Error();
      setDirect(url);
    } catch {
      setLinkError(true);
    } finally {
      setPreparingLink(false);
    }
  }

  async function prepare() {
    if (!report.docxDownloadUrl || !report.sections || pending.current) return;
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setError("");
    setDirect("");
    setLinkError(false);
    setFile(undefined);
    try {
      const response = await workspaceFetch(report.docxDownloadUrl, { signal: controller.signal, cache: "no-store" });
      if (!response.ok) {
        setError(response.status === 401 || response.status === 403
          ? "Sign in with the account that created this file."
          : "The Word file is unavailable. Try again or create a new draft.");
        return;
      }
      const blob = await response.blob();
      const { matchesGuidedPreview } = await import("@/lib/verify-guided-docx");
      const bytes = new Uint8Array(await blob.arrayBuffer());
      const expected = response.headers.get("X-Report-SHA256");
      const digest = crypto.subtle
        ? Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)), b => b.toString(16).padStart(2, "0")).join("")
        : "";
      if (expected && digest && expected !== digest) throw new Error("Incomplete download");
      const matches = matchesGuidedPreview(bytes, report.title, report.sections);
      if (controller.signal.aborted) return;
      const url = URL.createObjectURL(blob);
      setFile({ url, size: blob.size, matches, digest });
      if (matches) {
        const link = document.createElement("a");
        link.href = url;
        link.download = report.fileName;
        document.body.appendChild(link);
        link.click();
        link.remove();
      }
    } catch {
      if (!controller.signal.aborted) setError("Could not verify the Word file. Check your connection and try again.");
    } finally {
      pending.current = null;
      setBusy(false);
    }
  }

  return (
    <div className={compact ? "relative" : "space-y-2"}>
      <button type="button" disabled={busy || preparingLink} onClick={prepare} className={classes + " w-full gap-1 disabled:opacity-60"}>
        {busy ? "Checking Word file…" : label}
      </button>
      {(error || file) && (
        <div role="status" className={"text-xs leading-relaxed " + (compact
          ? "absolute right-0 top-full mt-2 z-10 w-56 p-3 rounded-lg shadow-lg bg-white dark:bg-zinc-800" : "")}>
          {error || (file?.matches
            ? `All ${report.sections.length} sections match the preview. If the download didn’t start, `
            : "The Word text differs from this preview. Review the file before using it. ")}
          {file && <a className="font-semibold underline" href={file.url} download={report.fileName}>
            {file.matches ? "save again" : "Save for review"} ({Math.round(file.size / 1024)} KB)
          </a>}
          {file?.matches && (
            <div className="mt-2 space-y-1">
              {direct ? <>
                <a className="font-semibold underline" href={direct} rel="noreferrer" referrerPolicy="no-referrer">
                  Download Word directly
                </a>
                <p>Anyone with this link can download the file for two minutes. Keep it private.</p>
              </> : (
                <button type="button" className="underline" onClick={prepareDirectLink} disabled={preparingLink}>
                  {preparingLink ? "Preparing…" : "Get a temporary download link"}
                </button>
              )}
              {linkError && <p role="alert">Direct link unavailable. Use save again above.</p>}
              {file.digest && <details>
                <summary className="cursor-pointer">Verify saved file</summary>
                <p>{file.size} bytes · SHA-256</p>
                <code className="break-all">{file.digest}</code>
              </details>}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
