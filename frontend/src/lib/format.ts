const copFormatter = new Intl.NumberFormat('es-CO', {
  style: 'currency',
  currency: 'COP',
  maximumFractionDigits: 0,
});

export function fmtMoney(val: string | number | null | undefined): string {
  if (val === null || val === undefined || val === '') return '$0';
  const n = typeof val === 'string' ? Number(val) : val;
  return Number.isFinite(n) ? copFormatter.format(n) : '$0';
}

export function fmtDate(val: string | null | undefined): string {
  if (!val) return '—';
  const d = val.length === 10 ? new Date(`${val}T12:00:00`) : new Date(val);
  if (Number.isNaN(d.getTime())) return val;
  return d.toLocaleDateString('es-CO', { year: 'numeric', month: '2-digit', day: '2-digit' });
}

export function fmtDateTime(val: string | null | undefined): string {
  if (!val) return '—';
  const d = new Date(val);
  if (Number.isNaN(d.getTime())) return val;
  return d.toLocaleString('es-CO', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function todayIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

export function monthStartIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  return `${y}-${m}-01`;
}

export function genIdempotencyKey(prefix = 'pay'): string {
  const rand = typeof crypto !== 'undefined' && crypto.randomUUID
    ? crypto.randomUUID().replace(/-/g, '')
    : `${Date.now()}${Math.random().toString(36).slice(2, 10)}`;
  return `${prefix}_${rand}`.slice(0, 48);
}

export const PAYMENT_METHOD_LABEL: Record<string, string> = {
  CASH: 'Efectivo',
  TRANSFER: 'Transferencia',
  OTHER: 'Otro',
};

export const MEMBERSHIP_STATUS_LABEL: Record<string, string> = {
  ACTIVE: 'Activa',
  EXPIRING_SOON: 'Por vencer',
  EXPIRED: 'Vencida',
  SUSPENDED: 'Suspendida',
  CANCELLED: 'Cancelada',
  SCHEDULED: 'Programada',
  INACTIVE: 'Inactivo',
  COMPLETED: 'Completado',
  VOIDED: 'Anulado',
  NONE: 'Sin membresía',
};

export function errorMsg(err: unknown): string {
  return err instanceof Error ? err.message : 'Ocurrió un error inesperado.';
}
