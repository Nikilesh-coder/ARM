import React from "react";
import { PublicNav } from "@/components/layout/public-nav";
import { PublicFooter } from "@/components/layout/public-footer";
import { GetStartedSection } from "@/components/arm/get-started-section";
import { Badge } from "@/components/ui/badge";

export default function FAQPage() {
  const faqs = [
    { q: "What is ARM?", a: "ARM helps students organize project notes into an editable academic report. You are responsible for checking the draft and following your institution’s rules on AI use." },
    { q: "Do I need a template?", a: "No. Start a guided report with a title and a problem statement. Add your method, tools, observations and references to make it specific to your work." },
    { q: "How do I use a college template?", a: "Attach a single Word .docx template in the workspace, then describe your project. Check the final layout, names and figures in Word. Formats vary between colleges." },
    { q: "Does ARM verify my references?", a: "Guided reports copy the references you provide. Check each citation against its original source. Missing results and references are marked for you to complete." },
    { q: "What happens if AI drafting is unavailable?", a: "ARM can prepare a starter outline. The draft card will tell you when this happens. Complete the open sections before submitting." },
    { q: "Can I download a PDF?", a: "ARM exports editable DOCX files. Once you have checked the document, use your word processor to export a PDF." },
    { q: "What does ARM cost?", a: "Student drafts are free. Departments can request a quote on the pricing page for help setting up a college template." },
  ];

  return (
    <div className="min-h-screen bg-white dark:bg-black text-zinc-900 dark:text-zinc-100 flex flex-col transition-colors duration-300">
      <PublicNav />

      <main className="flex-1 max-w-4xl mx-auto px-6 py-20 w-full">
        <div className="text-center mb-16">
          <Badge variant="accent" className="mb-4">
            Knowledge Base
          </Badge>
          <h1 className="text-3xl sm:text-5xl font-light text-zinc-900 dark:text-white tracking-tight mb-4">
            Frequently Asked Questions
          </h1>
          <p className="text-sm sm:text-base text-zinc-600 dark:text-zinc-400 max-w-xl mx-auto">
            Everything you need to know about ARM&apos;s deterministic document synthesis, template compliance, and evidence tracking.
          </p>
        </div>

        <div className="space-y-4">
          {faqs.map((faq, idx) => (
            <div
              key={idx}
              className="p-6 rounded-xl border border-zinc-800 bg-zinc-950/70 hover:border-zinc-700 transition-colors"
            >
              <h3 className="text-base font-semibold text-white mb-2 tracking-tight">
                {faq.q}
              </h3>
              <p className="text-xs sm:text-sm text-zinc-400 leading-relaxed">
                {faq.a}
              </p>
            </div>
          ))}
        </div>
      </main>

      <GetStartedSection />
      <PublicFooter />
    </div>
  );
}
