"use client";

import Link from "next/link";
import { useState, useEffect } from "react";
import { ArrowRight, Check, FileText, Landmark } from "lucide-react";
import { PublicNav } from "@/components/layout/public-nav";
import { PublicFooter } from "@/components/layout/public-footer";
import { useAuth } from "@/lib/auth-context";
import { supabase } from "@/lib/supabase";

const cta = "w-full flex justify-center items-center gap-2 text-sm rounded-xl px-4 py-3 font-semibold";
const input = "mt-2 w-full rounded-lg bg-zinc-950 border border-zinc-700 px-3 py-2.5 text-sm text-white focus:ring-2 focus:ring-blue-400";

const cohorts = ["1–30", "31–100", "101–300", "301+"];
type SetupRequest = { institution: string; cohort: string; requested_at: string };

async function readQuote(owner: string): Promise<SetupRequest | null> {
  // getUser checks the stored account with Supabase instead of relying on cached metadata.
  const { data, error } = await supabase.auth.getUser();
  if (error || data.user?.id !== owner) throw new Error("Unable to verify account");
  const request = data.user.user_metadata?.arm_setup_request;
  if (typeof request?.institution !== "string" || !cohorts.includes(request.cohort) ||
      typeof request.requested_at !== "string" || !Number.isFinite(Date.parse(request.requested_at))) return null;
  return request;
}

export default function PricingPage() {
  const { user, userEmail, isLoading } = useAuth();
  useEffect(() => { sessionStorage.removeItem("arm_return_pricing"); }, []);
  const owner = user?.id;
  const [receipt, setReceipt] = useState<{ owner: string; request: SetupRequest | null }>();
  const [readError, setReadError] = useState(false);
  const saved = receipt?.owner === owner ? receipt?.request : null;
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    setEditing(false);
    setReadError(false);
    setReceipt(undefined);
    setError("");
    if (owner) {
      readQuote(owner).then(request => {
        if (active) setReceipt({ owner, request });
      }).catch(() => { if (active) setReadError(true); });
    }
    return () => { active = false; };
  }, [owner]);

  async function requestQuote(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!user || busy) return;
    const form = new FormData(event.currentTarget);
    const institution = String(form.get("institution") || "").trim();
    const cohort = String(form.get("cohort") || "");
    if (institution.length < 2 || institution.length > 100) return setError("Enter your college or department.");
    if (!cohorts.includes(cohort)) return setError("Select the number of students.");
    setBusy(true);
    setError("");
    try {
      const request = { institution, cohort, requested_at: new Date().toISOString() };
      const { error } = await supabase.auth.updateUser({ data: { arm_setup_request: request } });
      if (error) throw error;
      const confirmed = await readQuote(user.id);
      if (confirmed?.requested_at !== request.requested_at || confirmed.institution !== institution || confirmed.cohort !== cohort) {
        throw new Error("Request not saved.");
      }
      setReceipt({ owner: user.id, request: confirmed });
      setEditing(false);
    } catch {
      setError("We couldn’t confirm your request. Reload to check its status before trying again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="dark min-h-screen bg-black text-white">
      <PublicNav />
      <main className="mx-auto max-w-5xl px-5 py-16 sm:py-24">
        <h1 className="text-center text-4xl sm:text-5xl font-semibold tracking-tight">Start with a free draft</h1>
        <p className="text-center text-zinc-400 mt-4">Need a consistent format for a whole class? Request a quote for setup.</p>
        <div className="grid md:grid-cols-2 gap-6 mt-12">
          <section className="p-7 sm:p-9 border border-zinc-800 rounded-3xl flex flex-col">
            <FileText className="text-zinc-400 mb-6"/>
            <h2 className="text-lg">Student workspace</h2>
            <p className="text-3xl font-semibold my-3">Free</p>
            <ul className="space-y-4 flex-1 py-6 mb-6 text-sm text-zinc-300">
              {["Start from a project brief or a college template", "Include your own observations and sources", "Review sections and download an editable DOCX"].map(line =>
                <li key={line} className="flex gap-3"><Check size={17} className="text-blue-400 shrink-0"/>{line}</li>)}
            </ul>
            <Link className={cta + " bg-white text-black hover:bg-zinc-200"} href={user ? "/app" : "/signup"}>Start drafting <ArrowRight size={16}/></Link>
          </section>
          <section className="p-7 sm:p-9 rounded-3xl bg-zinc-900 border border-zinc-700">
            <Landmark className="text-blue-400 mb-6"/>
            <h2 className="text-lg">College template setup</h2>
            <p className="text-3xl font-semibold my-3">One-time quote</p>
            <p className="text-zinc-300 text-sm leading-relaxed mb-6">Request a review of one Word template, a field mapping and a sample draft for your department to check. Pricing depends on the template and class size.</p>
            {isLoading ? <p>Checking sign-in…</p> : !user ?
              <Link href="/login" onClick={() => sessionStorage.setItem("arm_return_pricing", "1")} className={cta + " bg-blue-600 hover:bg-blue-500"}>Sign in to request a quote <ArrowRight size={16}/></Link> :
              readError ? <p role="alert">Couldn’t check your request. <button className="underline" onClick={() => window.location.reload()}>Retry</button></p> :
              receipt?.owner !== user.id ? <p role="status">Checking for a saved request…</p> :
              saved && !editing ? (
                <div role="status" className="text-sm space-y-3">
                  <p className="text-emerald-300 font-medium">Quote request saved</p>
                  <p className="break-words">{saved.institution} · {saved.cohort} students per year</p>
                  <p>Saved on <time dateTime={saved.requested_at}>{new Date(saved.requested_at).toLocaleString()}</time></p>
                  <p className="break-words">Contact email · {userEmail}</p>
                  <button onClick={() => setEditing(true)} className="underline underline-offset-4">Update request</button>
                </div>
              ) : (
                <form className="space-y-4 text-sm" onSubmit={requestQuote} onChange={() => setError("")}>
                  <label className="block">College or department<input name="institution" className={input} required minLength={2} maxLength={100} defaultValue={typeof saved?.institution === "string" ? saved.institution : ""}/></label>
                  <label className="block">Students per year<select name="cohort" className={input} defaultValue={saved?.cohort}>
                    {cohorts.map(size => <option key={size}>{size}</option>)}
                  </select></label>
                  <p className="text-xs text-zinc-400 break-words">By requesting a quote, you agree to be contacted at {userEmail} about this setup.</p>
                  {error && <p role="alert" className="text-red-300">{error}</p>}
                  <button className={cta + " bg-blue-600 hover:bg-blue-500 disabled:opacity-60"} disabled={busy}>{busy ? "Saving…" : saved ? "Save changes" : "Request a quote"}</button>
                  {saved && <button type="button" disabled={busy} className="underline" onClick={() => { setEditing(false); setError(""); }}>Cancel</button>}
                </form>
              )}
            <p className="text-xs text-zinc-400 mt-4">No payment or commitment today.</p>
          </section>
        </div>
      </main>
      <PublicFooter/>
    </div>
  );
}
