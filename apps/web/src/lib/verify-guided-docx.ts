import { unzipSync } from "fflate";

const word = "http://schemas.openxmlformats.org/wordprocessingml/2006/main";
const normalize = (value: string) => value.replace(/\s+/g, " ").trim();
type Section = { title: string; content: string };

// Only the guided writer guarantees a title followed by Heading1 sections.
// College templates can contain arbitrary tables, headings and cover pages.
export function matchesGuidedPreview(bytes: Uint8Array, title: string, sections: Section[]) {
  const part = "word/document.xml";
  const xml = unzipSync(bytes, {
    filter: entry => entry.name === part && entry.originalSize <= 2_000_000,
  })[part];
  if (!xml) throw new Error("Missing Word document");
  const doc = new DOMParser().parseFromString(new TextDecoder().decode(xml), "application/xml");
  if (doc.documentElement.localName !== "document" || doc.documentElement.namespaceURI !== word) {
    throw new Error("Invalid Word document");
  }
  const paragraphs = Array.from(doc.getElementsByTagNameNS(word, "p"));
  const actual: Section[] = [];
  let heading = "";
  for (const paragraph of paragraphs) {
    const style = paragraph.getElementsByTagNameNS(word, "pStyle")[0]?.getAttributeNS(word, "val");
    const text = Array.from(paragraph.getElementsByTagNameNS(word, "*"))
      .map(node => node.localName === "t" ? node.textContent : ["tab", "br", "cr"].includes(node.localName) ? " " : "")
      .join("");
    if (style === "Title") heading = text;
    else if (style === "Heading1") actual.push({ title: text, content: "" });
    else if (actual.length) actual[actual.length - 1].content += " " + text;
  }
  return normalize(heading) === normalize(title) && actual.length === sections.length && actual.length > 0 &&
    actual.every((section, i) => normalize(section.title) === normalize(sections[i].title)
      && normalize(section.content) === normalize(sections[i].content));
}
