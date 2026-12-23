import React from "react";
import { getDocsData } from "@/lib/data";
import { DocsView } from "@/components/DocsView";

export default function DocsPage() {
  const data = getDocsData();
  return <DocsView data={data} />;
}
