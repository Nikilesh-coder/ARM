import React from "react";
import Link from "next/link";
import { PublicNav } from "@/components/layout/public-nav";
import { PublicFooter } from "@/components/layout/public-footer";
import { ArrowRight } from "lucide-react";

export default function HomePage() {
  return (
    <div className="dark min-h-screen bg-black text-white">
      <PublicNav/>
      <main>
        <section className="mx-auto max-w-6xl px-6 grid lg:grid-cols-[1.12fr_1fr] items-center gap-14 py-16 lg:py-28">
          <div>
            <p className="text-blue-400 text-xs font-mono tracking-widest uppercase">Academic Report Assistant</p>
            <h1 className="mt-6 text-5xl sm:text-6xl font-semibold leading-[1.08] tracking-tight">Turn project notes into a Word draft.</h1>
            <p className="text-lg text-zinc-400 leading-relaxed mt-6 max-w-lg">Describe what you built, add your results and list your sources. Start with a clean layout or use your college’s Word template.</p>
            <div className="flex flex-wrap gap-4 mt-9">
              <Link href="/signup" className="inline-flex items-center gap-3 bg-blue-600 hover:bg-blue-500 px-5 py-3 rounded-xl text-sm font-semibold">Start free <ArrowRight size={16}/></Link>
              <Link href="/pricing" className="px-5 py-3 rounded-xl border border-zinc-700 hover:bg-zinc-900 text-sm">College setup & pricing</Link>
            </div>
          </div>
          <div className="bg-gradient-to-br from-blue-950 to-zinc-900 rounded-3xl p-5 sm:p-9 border border-zinc-800">
            <div className="flex justify-between text-xs font-mono text-blue-200 mb-5"><span>Sample draft</span><span>.DOCX</span></div>
            <article className="bg-stone-50 text-zinc-900 p-7 sm:p-10 rounded-sm font-serif shadow-xl">
              <p className="text-xs font-sans text-zinc-500 uppercase tracking-widest border-b border-zinc-300 pb-4">Engineering project</p>
              <h2 className="text-3xl mt-5 mb-7">Monitoring water use in a campus garden</h2>
              <h3 className="text-blue-900 font-bold mb-1">01 &nbsp; Objective</h3>
              <p className="leading-relaxed text-sm">Compare a fixed watering schedule with one triggered by soil moisture readings.</p>
              <h3 className="text-blue-900 font-bold mt-5 mb-1">02 &nbsp; Method</h3>
              <p className="leading-relaxed text-sm">Record daily water use for both beds and note rainfall during the trial.</p>
              <div className="bg-amber-100 text-amber-950 text-xs px-3 py-2.5 font-sans mt-6">To complete · Add measured results and dates.</div>
            </article>
          </div>
        </section>
      </main>
      <PublicFooter/>
    </div>
  );
}
