import React from "react";
import { getHistoryData } from "@/lib/data";
import { HistoryView } from "@/components/HistoryView";

export default function HistoryPage() {
  const data = getHistoryData();
  return <HistoryView data={data} />;
}
