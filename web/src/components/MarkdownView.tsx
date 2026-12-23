import React from "react";

/**
 * Lightweight, XSS-safe Markdown renderer supporting headings, tables,
 * fenced code blocks, lists, blockquotes, and inline code/bold formatting.
 */
function renderInline(text: string): React.ReactNode[] {
  const tokens: React.ReactNode[] = [];
  const regex = /(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let key = 0;

  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      tokens.push(text.slice(lastIndex, match.index));
    }
    const raw = match[0];
    if (raw.startsWith("**") && raw.endsWith("**")) {
      tokens.push(
        <strong key={key++} className="font-semibold text-charcoal">
          {raw.slice(2, -2)}
        </strong>
      );
    } else if (raw.startsWith("`") && raw.endsWith("`")) {
      tokens.push(
        <code
          key={key++}
          className="border border-hairline bg-panel px-1 py-0.5 font-mono text-[12px] text-charcoal"
        >
          {raw.slice(1, -1)}
        </code>
      );
    } else if (raw.startsWith("[")) {
      const m = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(raw);
      if (m) {
        const href = m[2];
        const safe = href.startsWith("http://") || href.startsWith("https://") || href.startsWith("#");
        tokens.push(
          safe ? (
            <a
              key={key++}
              href={href}
              target={href.startsWith("http") ? "_blank" : undefined}
              rel="noreferrer"
              className="underline decoration-forest/50 underline-offset-2 text-forest hover:decoration-forest"
            >
              {m[1]}
            </a>
          ) : (
            <span key={key++} className="font-mono text-[12px] text-graphite">
              {m[1]}
            </span>
          )
        );
      } else {
        tokens.push(raw);
      }
    }
    lastIndex = match.index + raw.length;
  }

  if (lastIndex < text.length) {
    tokens.push(text.slice(lastIndex));
  }
  return tokens;
}

export function MarkdownView({ content }: { content: string }) {
  const lines = content.replace(/\r\n/g, "\n").split("\n");
  const blocks: React.ReactNode[] = [];
  let i = 0;
  let key = 0;

  while (i < lines.length) {
    const line = lines[i];

    // Skip HTML marker comments
    if (line.trim().startsWith("<!--") && line.trim().endsWith("-->")) {
      i++;
      continue;
    }

    // Fenced code block
    if (line.trim().startsWith("```")) {
      const lang = line.trim().slice(3);
      const codeLines: string[] = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(lines[i]);
        i++;
      }
      i++; // closing fence
      blocks.push(
        <pre
          key={key++}
          className="my-3 overflow-x-auto border border-hairline bg-[#212420] p-3.5 font-mono text-[12px] leading-relaxed text-[#ECE9E1]"
        >
          {lang && (
            <div className="mb-1.5 text-[10px] uppercase tracking-[0.1em] text-[#9A968B]">
              {lang}
            </div>
          )}
          <code>{codeLines.join("\n")}</code>
        </pre>
      );
      continue;
    }

    // Markdown table
    if (line.trim().startsWith("|") && i + 1 < lines.length && lines[i + 1].trim().startsWith("|")) {
      const tableLines: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) {
        tableLines.push(lines[i].trim());
        i++;
      }
      const splitRow = (r: string) =>
        r
          .slice(1, r.endsWith("|") ? -1 : r.length)
          .split("|")
          .map((c) => c.trim());
      const headers = splitRow(tableLines[0]);
      const rows = tableLines.slice(2).map(splitRow);
      blocks.push(
        <div key={key++} className="my-4 overflow-x-auto border border-hairline">
          <table className="min-w-full divide-y divide-hairline text-[13px]">
            <thead className="bg-panel">
              <tr>
                {headers.map((h, idx) => (
                  <th
                    key={idx}
                    className="px-3 py-2 text-left font-mono text-[10.5px] font-semibold uppercase tracking-[0.06em] text-stone"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline bg-ivory">
              {rows.map((row, rIdx) => (
                <tr key={rIdx}>
                  {row.map((cell, cIdx) => (
                    <td key={cIdx} className="px-3 py-2 text-graphite tabular-nums">
                      {renderInline(cell)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      continue;
    }

    // Headings
    if (line.startsWith("# ")) {
      blocks.push(
        <h1
          key={key++}
          className="mt-2 mb-3 border-b border-hairline pb-2 text-[22px] font-semibold tracking-tight text-charcoal"
        >
          {renderInline(line.slice(2))}
        </h1>
      );
      i++;
      continue;
    }
    if (line.startsWith("## ")) {
      blocks.push(
        <h2
          key={key++}
          className="mt-6 mb-2 text-[16px] font-semibold tracking-tight text-charcoal"
        >
          {renderInline(line.slice(3))}
        </h2>
      );
      i++;
      continue;
    }
    if (line.startsWith("### ")) {
      blocks.push(
        <h3 key={key++} className="mt-4 mb-1.5 text-[14px] font-semibold text-charcoal">
          {renderInline(line.slice(4))}
        </h3>
      );
      i++;
      continue;
    }

    // Blockquote
    if (line.startsWith("> ")) {
      blocks.push(
        <blockquote
          key={key++}
          className="my-3 border-l-2 border-olive bg-panel/60 px-3.5 py-2 text-[13px] text-graphite"
        >
          {renderInline(line.slice(2))}
        </blockquote>
      );
      i++;
      continue;
    }

    // Unordered list
    if (/^[-*]\s+/.test(line.trim())) {
      const items: string[] = [];
      while (i < lines.length && /^[-*]\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^[-*]\s+/, ""));
        i++;
      }
      blocks.push(
        <ul key={key++} className="my-2 ml-4 list-disc space-y-1 text-[13.5px] leading-relaxed text-graphite">
          {items.map((it, idx) => (
            <li key={idx}>{renderInline(it)}</li>
          ))}
        </ul>
      );
      continue;
    }

    // Ordered list
    if (/^\d+\.\s+/.test(line.trim())) {
      const items: string[] = [];
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+\.\s+/, ""));
        i++;
      }
      blocks.push(
        <ol key={key++} className="my-2 ml-5 list-decimal space-y-1 text-[13.5px] leading-relaxed text-graphite">
          {items.map((it, idx) => (
            <li key={idx}>{renderInline(it)}</li>
          ))}
        </ol>
      );
      continue;
    }

    // Skip standalone image syntax pointing at local filenames (shown separately as real <img>)
    if (/^!\[.*\]\(.*\)$/.test(line.trim())) {
      i++;
      continue;
    }

    if (!line.trim()) {
      i++;
      continue;
    }

    blocks.push(
      <p key={key++} className="my-2 text-[13.5px] leading-[1.65] text-graphite">
        {renderInline(line)}
      </p>
    );
    i++;
  }

  return <div>{blocks}</div>;
}
