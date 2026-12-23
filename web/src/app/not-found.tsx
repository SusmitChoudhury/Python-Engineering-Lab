import React from "react";
import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-lg border border-hairline bg-ivory px-8 py-12 text-center">
      <div className="font-mono text-[11px] uppercase tracking-[0.14em] text-terracotta">
        404 · Not Found
      </div>
      <h1 className="mt-2 text-[22px] font-semibold text-charcoal">
        Page Not Found
      </h1>
      <p className="mt-2 text-[13.5px] text-graphite">
        The requested workspace route does not exist in this static laboratory export.
      </p>
      <Link
        href="/"
        className="mt-6 inline-block border border-forest bg-forest px-4 py-2 font-mono text-[11px] uppercase tracking-[0.08em] text-ivory hover:bg-forest/90"
      >
        Return to Overview
      </Link>
    </div>
  );
}
