"use client";

import React, { useState } from "react";
import { Check, Copy } from "lucide-react";

export function CodeBlock({
  code,
  filename,
  maxHeight = "440px",
}: {
  code: string;
  filename?: string;
  maxHeight?: string;
}) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="border border-hairline bg-[#212420] text-[#ECE9E1]">
      <div className="flex items-center justify-between border-b border-[#343832] bg-[#1A1C19] px-3.5 py-2">
        <span className="font-mono text-[11px] text-[#B7B3A8]">
          {filename || "source.py"}
        </span>
        <button
          type="button"
          onClick={handleCopy}
          className="inline-flex items-center gap-1.5 border border-[#3E433B] px-2 py-0.5 font-mono text-[10px] uppercase tracking-[0.06em] text-[#D7D3C9] hover:bg-[#2B2E29]"
        >
          {copied ? <Check className="h-3 w-3 text-[#9BB7A1]" /> : <Copy className="h-3 w-3" />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre
        style={{ maxHeight }}
        className="overflow-auto p-4 font-mono text-[12px] leading-[1.6] tabular-nums"
      >
        <code>{code}</code>
      </pre>
    </div>
  );
}
