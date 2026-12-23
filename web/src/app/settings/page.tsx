import React from "react";
import { getSettingsData } from "@/lib/data";
import { SettingsView } from "@/components/SettingsView";

export default function SettingsPage() {
  const settings = getSettingsData();
  return <SettingsView settings={settings} />;
}
