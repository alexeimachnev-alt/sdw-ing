const STORAGE_KEY = 'sdv_lead_history_v1';
const MAX_ITEMS = 8;

export interface LocalLeadRecord {
  id: string;
  mode: string;
  title: string;
  at: string;
}

export function recordLead(payload: Record<string, unknown>): void {
  if (typeof window === 'undefined') return;
  const mode = String(payload.mode || 'request');
  const title =
    String(payload.contextBadge || payload.serviceTitle || payload.projectTitle || mode);
  const entry: LocalLeadRecord = {
    id: `${Date.now()}`,
    mode,
    title,
    at: new Date().toISOString(),
  };
  try {
    const prev = getLeadHistory();
    const next = [entry, ...prev].slice(0, MAX_ITEMS);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
  } catch {
    /* ignore quota */
  }
}

export function getLeadHistory(): LocalLeadRecord[] {
  if (typeof window === 'undefined') return [];
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as LocalLeadRecord[];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function formatLeadDate(iso: string): string {
  try {
    return new Date(iso).toLocaleString('ru-RU', {
      day: '2-digit',
      month: 'short',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return iso;
  }
}