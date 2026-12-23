import React from "react";
import { getReportsData } from "@/lib/data";
import { ReportsView } from "@/components/ReportsView";

export default function ReportsPage() {
  const data = getReportsData();
  return <ReportsView data={data} />;
}
