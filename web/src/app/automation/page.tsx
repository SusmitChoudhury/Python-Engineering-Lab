import React from "react";
import { getHistoryData, getSettingsData, getTasksData } from "@/lib/data";
import { AutomationView } from "@/components/AutomationView";

export default function AutomationPage() {
  const tasks = getTasksData();
  const history = getHistoryData();
  const settings = getSettingsData();
  return <AutomationView tasks={tasks.items} history={history.items} settings={settings} />;
}
