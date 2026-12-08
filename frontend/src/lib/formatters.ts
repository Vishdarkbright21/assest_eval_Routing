export function formatDuration(seconds: number): string {
  const totalMin = Math.round(seconds / 60);
  const h = Math.floor(totalMin / 60);
  const m = totalMin % 60;
  if (h === 0) return `${m}m`;
  return `${h}h ${m}m`;
}

export function formatLocalTime(utcIso: string, utcOffsetSec: number): string {
  const utcMs = new Date(utcIso).getTime();
  const localMs = utcMs + utcOffsetSec * 1000;
  const d = new Date(localMs);
  const days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const day = days[d.getUTCDay()];
  const hours = d.getUTCHours();
  const mins = d.getUTCMinutes().toString().padStart(2, "0");
  const ampm = hours >= 12 ? "PM" : "AM";
  const h12 = hours % 12 || 12;
  return `${day} ${h12}:${mins} ${ampm}`;
}

export function formatOffsetHourLabel(
  departureUtcIso: string,
  utcOffsetSec: number,
  hourOffset: number
): string {
  const baseMs = new Date(departureUtcIso).getTime() + hourOffset * 3600_000;
  const localStr = formatLocalTime(new Date(baseMs).toISOString(), utcOffsetSec);
  return `${localStr} (+${hourOffset}h)`;
}

export function nextFullHourLocalInputValue(): string {
  const d = new Date();
  d.setHours(d.getHours() + 1, 0, 0, 0);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(
    d.getHours()
  )}:${pad(d.getMinutes())}`;
}
