/**
 * Compute next scheduled Mon–Fri 03:47 UTC (09:17 IST) execution deterministically.
 */
export function getNextScheduledRun(fromDate: Date = new Date()): {
  utcDate: Date;
  istLabel: string;
  utcLabel: string;
  relativeLabel: string;
} {
  const candidate = new Date(
    Date.UTC(
      fromDate.getUTCFullYear(),
      fromDate.getUTCMonth(),
      fromDate.getUTCDate(),
      3,
      47,
      0,
      0
    )
  );

  // Advance until weekday (Mon=1..Fri=5) strictly in the future
  for (let i = 0; i < 10; i++) {
    const day = candidate.getUTCDay();
    const isWeekday = day >= 1 && day <= 5;
    if (isWeekday && candidate.getTime() > fromDate.getTime()) {
      break;
    }
    candidate.setUTCDate(candidate.getUTCDate() + 1);
  }

  const diffMs = Math.max(0, candidate.getTime() - fromDate.getTime());
  const totalMinutes = Math.floor(diffMs / 60000);
  const days = Math.floor(totalMinutes / (60 * 24));
  const hours = Math.floor((totalMinutes % (60 * 24)) / 60);
  const mins = totalMinutes % 60;

  const relativeLabel =
    days > 0
      ? `in ${days}d ${hours}h`
      : hours > 0
        ? `in ${hours}h ${mins}m`
        : `in ${mins}m`;

  const istLabel = new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    weekday: "short",
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  }).format(candidate);

  const utcLabel = new Intl.DateTimeFormat("en-GB", {
    timeZone: "UTC",
    weekday: "short",
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(candidate);

  return { utcDate: candidate, istLabel: `${istLabel} IST`, utcLabel: `${utcLabel} UTC`, relativeLabel };
}

export function formatTimestampShort(iso: string | null | undefined): string {
  if (!iso) return "—";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(dt) + " IST";
}

export function formatDuration(ms: number | null | undefined): string {
  if (ms === null || ms === undefined) return "—";
  if (ms >= 1000) return `${(ms / 1000).toFixed(2)} s`;
  return `${ms.toFixed(1)} ms`;
}
