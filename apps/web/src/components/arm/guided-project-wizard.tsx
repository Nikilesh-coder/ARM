"use client";

import React, { useRef, useState, useEffect } from "react";
import { ArrowRight, FileText, X } from "lucide-react";
import { resolveApiBaseUrl, workspaceFetch } from "@/lib/api-client";
import { useAuth } from "@/lib/auth-context";
import type { GeneratedDocument } from "./generated-document-card";

export interface ProjectIntakeData { title: string }

interface Props {
  isOpen: boolean;
  onClose: () => void;
  onComplete: (data: ProjectIntakeData, doc: GeneratedDocument) => void;
}

const field = "mt-1.5 block w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 px-3 py-2.5 text-sm font-normal focus:outline-none focus:ring-2 focus:ring-blue-500";

export function GuidedProjectWizard({ isOpen, onClose, onComplete }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const { userName } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (isOpen) dialog.current?.showModal();
    else dialog.current?.close();
  }, [isOpen]);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    const values = Object.fromEntries(Array.from(data.entries())
      .map(([key, value]) => [key, String(value).trim()]).filter(([, value]) => value));
    const sources = String(data.get("sources") || "").split(/\r?\n/).map(x => x.trim()).filter(Boolean);
    if (sources.length > 30 || !values.problem_statement || !values.title || values.title.length < 3) {
      setError("Use a title of at least three characters, describe your project and include up to 30 sources.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const base = resolveApiBaseUrl();
      const response = await workspaceFetch(base + "/api/v1/reports/guided", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...values, sources }),
      });
      if (!response.ok) throw new Error(response.status === 401 ? "Sign in again to create a draft." :
        "The draft could not be created. Check your inputs and try again.");
      const result = await response.json();
      if (!result.report_id || !result.preview_sections?.length) throw new Error("The draft is incomplete. Please retry.");
      onComplete({ title: result.title }, {
        id: result.report_id, title: result.title, fileName: result.file_name,
        fileSizeBytes: result.file_size_bytes, docxAvailable: true,
        docxDownloadUrl: base + "/api/v1/reports/" + result.report_id + "/download",
        creationStatus: "generated", validationStatus: result.warnings?.length ? "warnings" : "passed",
        warnings: result.warnings, modelUsed: result.model_used, createdAt: new Date().toISOString(),
        sections: result.preview_sections, sectionCount: result.preview_sections.length,
      });
      form.reset();
      onClose();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not create the draft. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <dialog ref={dialog} aria-labelledby="guided-title" onCancel={e => busy ? e.preventDefault() : onClose()}
      className="w-[94vw] max-w-2xl max-h-[90dvh] p-0 rounded-2xl bg-zinc-50 dark:bg-zinc-950 text-zinc-900 dark:text-zinc-100 backdrop:bg-black/65">
      <form onSubmit={submit} className="text-sm">
        <div className="flex items-center justify-between p-5 border-b border-zinc-200 dark:border-zinc-800">
          <h2 id="guided-title" className="text-lg font-semibold flex items-center gap-2"><FileText size={19}/> Guided report</h2>
          <button type="button" aria-label="Close" disabled={busy} onClick={onClose}><X size={20}/></button>
        </div>
        <fieldset disabled={busy} className="p-5 space-y-5 font-medium">
          <p className="font-normal text-zinc-600 dark:text-zinc-400">Start with a clean Word layout. To use an existing college template, attach it in the workspace instead.</p>
          <label className="block">Project title<input required minLength={3} maxLength={200} name="title" className={field}/></label>
          <label className="block">What problem did you investigate?<textarea required maxLength={6000} rows={3} name="problem_statement" className={field} placeholder="Describe the setting, who is affected and your objective."/></label>
          <label className="block">How did you approach it?<textarea rows={3} maxLength={6000} name="proposed_solution" className={field} placeholder="Include your design choices and what you actually built."/></label>
          <label className="block">Tools and materials<input maxLength={200} name="tech_stack" className={field}/></label>
          <label className="block">Measured results<textarea rows={3} maxLength={6000} name="observations" className={field} placeholder="Include the test conditions. Leave blank if you have no results yet."/></label>
          <label className="block">References<textarea rows={3} maxLength={6000} name="sources" className={field} placeholder="One complete citation per line, up to 30. ARM copies these as supplied."/></label>
          <details>
            <summary className="cursor-pointer">Cover details (optional)</summary>
            <div className="grid sm:grid-cols-2 gap-4 mt-4">
              {[["student_name","Student name"], ["roll_no","Roll number"], ["guide_name","Supervisor"],
                ["institution","Institution"], ["department","Department"], ["project_type","Project type"]].map(([name,label]) =>
                <label key={name}>{label}<input name={name} defaultValue={name === "student_name" ? userName : ""} maxLength={200} className={field}/></label>)}
            </div>
          </details>
          <p className="text-xs font-normal leading-5 text-zinc-600 dark:text-zinc-400">ARM may send the project brief, tools and results to Gemini for drafting. Leave out confidential data. Review all claims before submitting.</p>
        </fieldset>
        <div className="sticky bottom-0 bg-white dark:bg-zinc-900 p-4 border-t border-zinc-200 dark:border-zinc-800">
          {error && <p role="alert" className="text-red-600 dark:text-red-400 pb-2">{error}</p>}
          <button disabled={busy} className="flex items-center justify-center gap-2 w-full rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-60 py-3 text-white font-semibold">
            {busy ? "Preparing your Word draft…" : "Create Word draft"} <ArrowRight size={16}/>
          </button>
        </div>
      </form>
    </dialog>
  );
}
