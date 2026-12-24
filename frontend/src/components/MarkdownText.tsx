import React from "react";

function renderInline(text: string): React.ReactNode[] {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={i} className="font-semibold text-[#102A43]">{part.slice(2, -2)}</strong>;
    }
    return <React.Fragment key={i}>{part}</React.Fragment>;
  });
}

export const MarkdownText: React.FC<{ content: string }> = ({ content }) => {
  const lines = content.split("\n");
  const blocks: React.ReactNode[] = [];
  let listItems: string[] = [];
  let listOrdered = false;

  const flushList = (keyPrefix: string) => {
    if (listItems.length === 0) return;
    if (listOrdered) {
      blocks.push(
        <ol key={`${keyPrefix}-ol`} className="list-decimal pl-5 space-y-1 my-2">
          {listItems.map((item, idx) => (
            <li key={idx}>{renderInline(item)}</li>
          ))}
        </ol>
      );
    } else {
      blocks.push(
        <ul key={`${keyPrefix}-ul`} className="list-disc pl-5 space-y-1 my-2">
          {listItems.map((item, idx) => (
            <li key={idx}>{renderInline(item)}</li>
          ))}
        </ul>
      );
    }
    listItems = [];
  };

  lines.forEach((rawLine, idx) => {
    const line = rawLine.trim();
    if (!line || line === "---") {
      flushList(`b-${idx}`);
      return;
    }
    if (line.startsWith("### ")) {
      flushList(`h3-${idx}`);
      blocks.push(
        <h4 key={`h3-${idx}`} className="font-semibold text-[#102A43] text-sm mt-3 mb-1">
          {renderInline(line.slice(4))}
        </h4>
      );
      return;
    }
    if (line.startsWith("## ")) {
      flushList(`h2-${idx}`);
      blocks.push(
        <h3 key={`h2-${idx}`} className="font-bold text-[#102A43] text-base mt-3 mb-1">
          {renderInline(line.slice(3))}
        </h3>
      );
      return;
    }
    if (/^(\*|-)\s+/.test(line)) {
      if (listOrdered && listItems.length > 0) flushList(`sw-${idx}`);
      listOrdered = false;
      listItems.push(line.replace(/^(\*|-)\s+/, ""));
      return;
    }
    if (/^\d+\.\s+/.test(line)) {
      if (!listOrdered && listItems.length > 0) flushList(`sw-${idx}`);
      listOrdered = true;
      listItems.push(line.replace(/^\d+\.\s+/, ""));
      return;
    }
    if (line.startsWith("|")) {
      // Render table rows cleanly as bullet-like key/value lines if a table appears
      if (/^\|[\s-|]+\|$/.test(line)) return;
      const cells = line.split("|").map((c) => c.trim()).filter(Boolean);
      if (cells.length > 0) {
        flushList(`tbl-${idx}`);
        blocks.push(
          <div key={`tbl-${idx}`} className="py-1 px-2.5 my-1 rounded bg-white/80 border border-slate-200 text-xs">
            {cells.map((c, ci) => (
              <span key={ci}>
                {ci > 0 && <span className="mx-1.5 text-[#627D98]">•</span>}
                {renderInline(c)}
              </span>
            ))}
          </div>
        );
      }
      return;
    }

    flushList(`p-${idx}`);
    blocks.push(
      <p key={`p-${idx}`} className="my-1.5 leading-relaxed">
        {renderInline(line)}
      </p>
    );
  });

  flushList("end");
  return <div className="text-sm text-[#243B53]">{blocks}</div>;
};
