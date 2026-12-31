import { type ReactNode } from 'react';
import { AlertCircle, Loader2, X } from 'lucide-react';
import { MEMBERSHIP_STATUS_LABEL } from '../lib/format';

export function StatusBadge({
  status,
  remainingDays,
}: {
  status: string;
  remainingDays?: number | null;
}) {
  const label = MEMBERSHIP_STATUS_LABEL[status] ?? status;
  const showDays =
    typeof remainingDays === 'number' && (status === 'ACTIVE' || status === 'EXPIRING_SOON');
  const style =
    status === 'ACTIVE' || status === 'COMPLETED' || status === 'CONFIRMED'
      ? 'bg-[var(--status-active-bg)] text-[var(--status-active)]'
      : status === 'EXPIRING_SOON' || status === 'SCHEDULED'
        ? 'bg-[var(--status-expiring-bg)] text-[var(--status-expiring)]'
        : status === 'EXPIRED' || status === 'CANCELLED' || status === 'VOIDED'
          ? 'bg-[var(--status-expired-bg)] text-[var(--status-expired)]'
          : 'bg-[var(--status-suspended-bg)] text-[var(--status-suspended)]';

  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium tabular-nums ${style}`}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {label}
      {showDays ? ` · ${remainingDays}d` : ''}
    </span>
  );
}

export function Spinner({ label = 'Cargando…' }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 py-10 text-sm text-[var(--fg-muted)]">
      <Loader2 className="h-4 w-4 animate-spin" />
      <span>{label}</span>
    </div>
  );
}

export function ErrorBanner({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
      <span className="flex items-center gap-2">
        <AlertCircle className="h-4 w-4 shrink-0" />
        {message}
      </span>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="rounded-md border border-red-300 bg-white px-2.5 py-1 text-xs font-medium text-red-800 hover:bg-red-100"
        >
          Reintentar
        </button>
      )}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="rounded-xl border border-dashed border-[var(--border)] bg-[var(--surface)] px-6 py-10 text-center">
      <p className="text-sm font-medium text-[var(--fg)]">{title}</p>
      {description && <p className="mt-1 text-xs text-[var(--fg-muted)]">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function Modal({
  title,
  open,
  onClose,
  children,
  maxWidth = 'max-w-lg',
}: {
  title: string;
  open: boolean;
  onClose: () => void;
  children: ReactNode;
  maxWidth?: string;
}) {
  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/45 p-4"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label={title}
        className={`w-full ${maxWidth} max-h-[90dvh] overflow-y-auto rounded-xl border border-[var(--border)] bg-[var(--surface)] shadow-xl`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="sticky top-0 z-10 flex items-center justify-between border-b border-[var(--border)] bg-[var(--surface)] px-5 py-3.5">
          <h2 className="text-base font-semibold">{title}</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar"
            className="rounded-md p-1 text-[var(--fg-muted)] hover:bg-slate-100 hover:text-[var(--fg)]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
}

export const btnPrimary =
  'inline-flex items-center justify-center gap-1.5 rounded-lg bg-[var(--accent)] px-3.5 py-2 text-sm font-medium text-[var(--accent-fg)] transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50';
export const btnSecondary =
  'inline-flex items-center justify-center gap-1.5 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3.5 py-2 text-sm font-medium text-[var(--fg)] transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50';
export const btnDanger =
  'inline-flex items-center justify-center gap-1.5 rounded-lg bg-[var(--status-expired)] px-3.5 py-2 text-sm font-medium text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50';
export const inputCls =
  'w-full rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-sm outline-none transition focus:border-slate-900 focus:ring-2 focus:ring-slate-900/10';
export const labelCls = 'mb-1 block text-xs font-medium text-[var(--fg-muted)]';
export const cardCls = 'rounded-xl border border-[var(--border)] bg-[var(--surface)]';
