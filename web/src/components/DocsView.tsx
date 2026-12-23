"use client";

import React, { useState } from "react";
import type { DocsData } from "@/lib/types";
import { MarkdownView } from "./MarkdownView";

export function DocsView({ data }: { data: DocsData }) {
  const [activeId, setActiveId] = useState(data.sections[0]?.id ?? "readme");
  const current = data.sections.find((s) => s.id === activeId) ?? data.sections[0];

  return (
    <div className="space-y-6">
      <header className="border-b border-hairline pb-5">
        <div className="font-mono text-[10.5px] uppercase tracking-[0.14em] text-olive font-semibold">
          Documentation
        </div>
        <h1 className="mt-1 text-[28px] font-semibold tracking-tight text-charcoal">
          Architecture, Setup & Engineering Guide
        </h1>
        <p className="mt-1.5 text-[13.5px] text-graphite max-w-2xl">
          Rendered directly from the repository Markdown documents (<code className="font-mono">README.md</code>,{" "}
          <code className="font-mono">docs/ARCHITECTURE.md</code>, and{" "}
          <code className="font-mono">CONTRIBUTING.md</code>).
        </p>
      </header>

      <div className="flex flex-wrap border-b border-hairline gap-6">
        {data.sections.map((section) => (
          <button
            key={section.id}
            type="button"
            onClick={() => setActiveId(section.id)}
            className={`pb-2.5 text-[13px] font-medium border-b-2 transition-colors ${
              activeId === section.id
                ? "border-forest text-charcoal"
                : "border-transparent text-stone hover:text-charcoal"
            }`}
          >
            {section.title}
          </button>
        ))}
      </div>

      {current && (
        <article className="border border-hairline bg-ivory">
          <div className="border-b border-hairline bg-panel/50 px-6 py-2.5 font-mono text-[11px] text-stone">
            {current.filename}
          </div>
          <div className="px-6 py-6 max-w-4xl">
            <MarkdownView content={current.content} />
          </div>
        </article>
      )}
    </div>
  );
}
