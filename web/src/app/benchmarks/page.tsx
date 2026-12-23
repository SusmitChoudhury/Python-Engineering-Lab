import React from "react";
import { getBenchmarksData } from "@/lib/data";
import { BenchmarksView } from "@/components/BenchmarksView";

export default function BenchmarksPage() {
  const data = getBenchmarksData();
  return <BenchmarksView suites={data.items} />;
}
