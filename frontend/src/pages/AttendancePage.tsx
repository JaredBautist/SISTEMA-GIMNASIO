import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { LogIn, LogOut, Search } from 'lucide-react';
import { ApiError, apiFetch, type Paginated } from '../lib/api';
import { errorMsg, fmtDate, fmtDateTime } from '../lib/format';
import {
  btnDanger,
  btnPrimary,
  btnSecondary,
  cardCls,
  EmptyState,
  ErrorBanner,
  inputCls,
  labelCls,
  Modal,
  Spinner,
  StatusBadge,
} from '../components/ui';
import type { CustomerItem } from './CustomersPage';

interface AttendanceRow {
  id: number;
  customer_id: number;
  customer_name: string | null;
  customer_document: string | null;
  attendance_date: string;
  check_in_at: string;
  check_out_at: string | null;
  is_exception: boolean;
  override_reason: string | null;
  status: string;
}

export function AttendancePage() {
  const [searchParams] = useSearchParams();
  const [q, setQ] = useState('');
  const [matches, setMatches] = useState<CustomerItem[]>([]);
  const [selected, setSelected] = useState<CustomerItem | null>(null);
  const [openRows, setOpenRows] = useState<AttendanceRow[]>([]);
  const [loadingOpen, setLoadingOpen] = useState(true);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [overrideOpen, setOverrideOpen] = useState(false);
  const [overrideReason, setOverrideReason] = useState('');

  const loadOpen = useCallback(() => {
    setLoadingOpen(true);
    apiFetch<Paginated<AttendanceRow>>('/api/v1/attendance?only_open=true&page_size=50')
      .then((res) => setOpenRows(res.items))
      .catch((e) => setError(errorMsg(e)))
      .finally(() => setLoadingOpen(false));
  }, []);

  useEffect(() => {
    loadOpen();
  }, [loadOpen]);

  useEffect(() => {
    const cid = searchParams.get('customer');
    if (!cid) return;
    apiFetch<CustomerItem>(`/api/v1/customers/${cid}`)
      .then((c) => setSelected(c))
      .catch(() => {});
  }, [searchParams]);

  useEffect(() => {
    if (q.trim().length < 2) {
      setMatches([]);
      return;
    }
    const t = setTimeout(() => {
      apiFetch<Paginated<CustomerItem>>(`/api/v1/customers?q=${encodeURIComponent(q.trim())}&page_size=6`)
        .then((res) => setMatches(res.items))
        .catch(() => setMatches([]));
    }, 160);
    return () => clearTimeout(t);
  }, [q]);

  const openEntry = selected ? openRows.find((r) => r.customer_id === selected.id) : undefined;

  const doCheckIn = async (isException = false, reason?: string) => {
    if (!selected) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await apiFetch('/api/v1/attendance/check-in', {
        method: 'POST',
        body: JSON.stringify({
          customer_id: selected.id,
          identification_method: 'MANUAL',
          is_exception: isException,
          override_reason: reason?.trim() || null,
        }),
      });
      setNotice(`Entrada registrada para ${selected.full_name}.`);
      setOverrideOpen(false);
      setOverrideReason('');
      loadOpen();
    } catch (e) {
      if (e instanceof ApiError && e.code === 'MEMBERSHIP_NOT_ACTIVE') {
        setOverrideOpen(true);
      } else {
        setError(errorMsg(e));
      }
    } finally {
      setBusy(false);
    }
  };

  const doCheckOut = async (attendanceId: number) => {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await apiFetch(`/api/v1/attendance/${attendanceId}/check-out`, { method: 'POST' });
      setNotice('Salida registrada.');
      loadOpen();
    } catch (e) {
      setError(errorMsg(e));
    } finally {
      setBusy(false);
    }
  };

  const submitOverride = (e: FormEvent) => {
    e.preventDefault();
    void doCheckIn(true, overrideReason);
  };

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold tracking-tight">Control de Asistencia</h1>
      {error && <ErrorBanner message={error} onRetry={loadOpen} />}
      {notice && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800">
          {notice}
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Columna izquierda: buscador + acción rápida */}
        <section className={`${cardCls} space-y-4 p-4`}>
          <div>
            <label className={labelCls}>Buscar cliente (nombre, documento o teléfono)</label>
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--fg-muted)]" />
              <input
                autoFocus
                type="search"
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Ej: 10203040 o Ana"
                className={`${inputCls} pl-9`}
              />
            </div>
            {matches.length > 0 && (
              <ul className="mt-2 divide-y divide-[var(--border)] rounded-lg border border-[var(--border)]">
                {matches.map((m) => (
                  <li key={m.id}>
                    <button
                      type="button"
                      onClick={() => {
                        setSelected(m);
                        setMatches([]);
                        setQ('');
                      }}
                      className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-sm hover:bg-slate-50"
                    >
                      <div>
                        <p className="font-medium">{m.full_name}</p>
                        <p className="text-xs text-[var(--fg-muted)] tabular-nums">{m.document_number}</p>
                      </div>
                      <StatusBadge
                        status={m.current_membership?.effective_status ?? 'NONE'}
                        remainingDays={m.current_membership?.remaining_days}
                      />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {selected ? (
            <div className="space-y-3 rounded-lg border border-[var(--border)] bg-slate-50/70 p-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <Link to={`/customers/${selected.id}`} className="text-base font-semibold hover:underline">
                    {selected.full_name}
                  </Link>
                  <p className="text-xs text-[var(--fg-muted)] tabular-nums">
                    Doc: {selected.document_number} · Tel: {selected.phone}
                  </p>
                </div>
                <StatusBadge
                  status={selected.current_membership?.effective_status ?? 'NONE'}
                  remainingDays={selected.current_membership?.remaining_days}
                />
              </div>

              {selected.current_membership && (
                <p className="text-xs text-[var(--fg-muted)] tabular-nums">
                  {selected.current_membership.plan_name_snapshot} · vence {fmtDate(selected.current_membership.end_date)}
                </p>
              )}

              <div className="flex flex-wrap gap-2 pt-1">
                {openEntry ? (
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void doCheckOut(openEntry.id)}
                    className={`${btnSecondary} flex-1`}
                  >
                    <LogOut className="h-4 w-4" />
                    Registrar Salida
                  </button>
                ) : (
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void doCheckIn(false)}
                    className={`${btnPrimary} flex-1`}
                  >
                    <LogIn className="h-4 w-4" />
                    Registrar Entrada
                  </button>
                )}
                <Link to={`/memberships?assign=${selected.id}`} className={btnSecondary}>
                  Cobrar / Renovar
                </Link>
              </div>
            </div>
          ) : (
            <EmptyState
              title="Selecciona un cliente"
              description="Busca por nombre o documento para validar su membresía y registrar ingreso."
            />
          )}
        </section>

        {/* Columna derecha: presentes ahora */}
        <section className={`${cardCls} overflow-hidden`}>
          <div className="flex items-center justify-between border-b border-[var(--border)] px-4 py-3">
            <h2 className="text-sm font-semibold">Presentes ahora ({openRows.length})</h2>
            <button type="button" onClick={loadOpen} className="text-xs font-medium text-[var(--fg-muted)] hover:text-[var(--fg)]">
              Actualizar
            </button>
          </div>
          {loadingOpen ? (
            <Spinner />
          ) : openRows.length === 0 ? (
            <p className="px-4 py-10 text-center text-xs text-[var(--fg-muted)]">
              No hay clientes con entrada abierta.
            </p>
          ) : (
            <ul className="divide-y divide-[var(--border)] text-sm">
              {openRows.map((r) => (
                <li key={r.id} className="flex items-center justify-between gap-3 px-4 py-2.5">
                  <div className="min-w-0">
                    <Link to={`/customers/${r.customer_id}`} className="font-medium hover:underline">
                      {r.customer_name ?? `Cliente #${r.customer_id}`}
                    </Link>
                    <p className="text-xs text-[var(--fg-muted)] tabular-nums">
                      Entrada: {fmtDateTime(r.check_in_at)}
                      {r.is_exception ? ' · Excepción' : ''}
                    </p>
                  </div>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void doCheckOut(r.id)}
                    className={btnSecondary}
                  >
                    Salida
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <Modal title="Autorizar excepción de ingreso" open={overrideOpen} onClose={() => setOverrideOpen(false)}>
        <form onSubmit={submitOverride} className="space-y-3">
          <p className="text-sm text-[var(--fg-muted)]">
            La membresía de <strong>{selected?.full_name}</strong> no está activa. Si autorizas el ingreso,
            quedará auditado con tu usuario y el motivo.
          </p>
          <div>
            <label className={labelCls}>Motivo obligatorio (mín. 5 caracteres)</label>
            <textarea
              required
              minLength={5}
              rows={2}
              value={overrideReason}
              onChange={(e) => setOverrideReason(e.target.value)}
              className={inputCls}
              placeholder="Ej: Promesa de pago mañana en la mañana"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setOverrideOpen(false)} className={btnSecondary}>Cancelar</button>
            <button type="submit" disabled={busy} className={btnDanger}>Autorizar ingreso</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
