import type { ReactNode } from "react";

function inline(text: string): ReactNode[] {
  return text.split(/(\*\*[^*]+\*\*)/g).filter(Boolean).map((part, index) =>
    part.startsWith("**") && part.endsWith("**")
      ? <strong key={index}>{part.slice(2, -2)}</strong>
      : part,
  );
}

export function StructuredAnswer({ text }: { text: string }) {
  const blocks = text.split(/\n\s*\n/).filter((block) => block.trim());
  return <div className="space-y-2.5 whitespace-normal">{blocks.map((block, index) => {
    const lines = block.split("\n").map((line) => line.trim()).filter(Boolean);
    if (lines.every((line) => /^\d+[.)]\s+/.test(line))) {
      return <ol key={index} className="list-decimal pl-5 space-y-1">{lines.map((line, item) => <li key={item}>{inline(line.replace(/^\d+[.)]\s+/, ""))}</li>)}</ol>;
    }
    if (lines.every((line) => /^[-*•]\s+/.test(line))) {
      return <ul key={index} className="list-disc pl-5 space-y-1">{lines.map((line, item) => <li key={item}>{inline(line.replace(/^[-*•]\s+/, ""))}</li>)}</ul>;
    }
    if (lines.length === 1 && (/^#{1,3}\s+/.test(lines[0]) || (lines[0].endsWith(":") && lines[0].length < 80))) {
      return <h3 key={index} className="font-semibold text-slate-800">{inline(lines[0].replace(/^#{1,3}\s+/, ""))}</h3>;
    }
    return <p key={index} className="whitespace-pre-wrap">{inline(lines.join("\n"))}</p>;
  })}</div>;
}
