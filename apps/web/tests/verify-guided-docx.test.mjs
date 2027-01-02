import test from "node:test";
import assert from "node:assert/strict";
import { DOMParser } from "@xmldom/xmldom";
import { strToU8, zipSync } from "fflate";
import { matchesGuidedPreview } from "../src/lib/verify-guided-docx.ts";

globalThis.DOMParser = DOMParser;
const title = "Rain & soil";
const sections = [
  { title: "Results", content: "Day 3 recorded 13.2 L.\nDay 4 missing." },
  { title: "References", content: "Log A\nLog B" },
];
const p = (style, text) => `<w:p><w:pPr><w:pStyle w:val="${style}"/></w:pPr><w:r><w:t>${text}</w:t></w:r></w:p>`;
const body = [
  p("Title", "Rain &amp; soil"), p("Normal", "Cover details"),
  p("Heading1", "Results"), p("Normal", "Day 3 recorded 13.2 L.</w:t><w:br/><w:t>Day 4 missing."),
  p("Heading1", "References"), p("ListBullet", "Log A"), p("ListBullet", "Log B"),
];
const bytes = zipSync({ "word/document.xml": strToU8(
  `<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>${body.join("")}</w:body></w:document>`
) });
test("matches escaped titles, line breaks and list paragraphs", () => {
  assert.equal(matchesGuidedPreview(bytes, title, sections), true);
});
test("detects altered observations and titles", () => {
  assert.equal(matchesGuidedPreview(bytes, title, [{ ...sections[0], content: "Day 4 dry." }, sections[1]]), false);
  assert.equal(matchesGuidedPreview(bytes, "Other report", sections), false);
});
test("detects missing, extra and reordered sections", () => {
  for (const preview of [[sections[0]], [...sections, sections[1]], sections.slice().reverse()]) {
    assert.equal(matchesGuidedPreview(bytes, title, preview), false);
  }
});
test("rejects truncated files and other ZIP formats", () => {
  assert.throws(() => matchesGuidedPreview(bytes.slice(0, 50), title, sections));
  assert.throws(() => matchesGuidedPreview(zipSync({ "other.xml": strToU8("x") }), title, sections));
});
