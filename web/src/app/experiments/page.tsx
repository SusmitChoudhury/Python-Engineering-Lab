import React from "react";
import { getExperimentsData } from "@/lib/data";
import { ExperimentsView } from "@/components/ExperimentsView";

export default function ExperimentsPage() {
  const data = getExperimentsData();
  return <ExperimentsView items={data.items} />;
}
