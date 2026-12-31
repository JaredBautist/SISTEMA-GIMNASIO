import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { apiFetch, type Paginated } from '../lib/api';
import { errorMsg, fmtDateTime, fmtMoney, todayIso } from '../lib/format';
import {
  btnPrimary,
  btnSecondary,
  cardCls,
  EmptyState,
  ErrorBanner,
  inputCls,
  labelCls,
  Spinner,
} from '../components/ui';

interface Preview {
  open_transaction_count: number;
  total_income_cash: string;
  total_income_transfer: string;
  total_income_other: string;
  total_expenses: string;
  expected_cash_in_drawer: string;
  net_balance: string;
}

interface ClosingItem {
  id: number;
  period_type: string;
  total_income_cash: string;
  total_income_transfer: string;
  total_expenses: string;
  net_balance: string;
  counted_cash: string | null;
  cash_difference: string | null;
  closed_at: string;
}

export function CashClosingsPage() {
  const [fromDate, setFromDate] = useState(todayIso());
  const [toDate, setToDate] = useState(todayIso());
  const [preview, setPreview] = useState<Preview | null>(null);
  const [countedCash, setCountedCash] = useState('');
  const [notes, setNotes] = useState('');
  const [history, setHistory] = useState<ClosingItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadHistory = useCallback(() => {
    setLoading(true);
    apiFetch<Paginated<ClosingItem>>('/api/v1/cash-closings?page_size=30')
      .then((res) => setHistory(res.items))
      .catch((e) => setError(errorMsg(e)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const loadPreview = async () => {
    setError(null);
    setNotice(null);
    try {
      const res = await apiFetch<Preview>(
        `/api/v1/cash-closings/preview?from_date=${fromDate}&to_date=${toDate}`,
      );
      setPreview(res);
    } catch (e) {
      setError(errorMsg(e));
    }
  };

  const confirmClosing = async (e: FormEvent) => {
    e.preventDefault();
    if (!window.confirm('¿Confirmar cierre de caja? Los movimientos incluidos quedarán bloqueados.')) return;
    setBusy(true);
    setError(null);
    try {
      await apiFetch('/api/v1/cash-closings', {
        method: 'POST',
        body: JSON.stringify({
          period_type: fromDate === toDate ? 'DAILY' : 'CUSTOM',
          from_date: fromDate,
          to_date: toDate,
          counted_cash: countedCash ? Number(countedCash) : null,
          notes: notes.trim() || null,
        }),
      });
      setPreview(null);
      setCountedCash('');
      setNotes('');
      setNotice('Cierre de caja confirmado correctamente.');
      loadHistory();
    } catch (err) {
      setError(errorMsg(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <h1 className="text-xl font-semibold tracking-tight">Cortes y Cierres de Caja</h1>
      {error && <ErrorBanner message={error} onRetry={loadHistory} />}
      {notice && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800">
          {notice}
        </div>
      )}

      <section className={`${cardCls} space-y-4 p-4`}>
        <h2 className="text-sm font-semibold">Generar nuevo cierre</h2>
        <div className="flex flex-wrap items-end gap-3">
          <div>
            <label className={labelCls}>Desde</label>
            <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>Hasta</label>
            <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} className={inputCls} />
          </div>
          <button type="button" onClick={() => void loadPreview()} className={btnSecondary}>
            Previsualizar
          </button>
        </div>

        {preview && (
          <form onSubmit={confirmClosing} className="space-y-3 rounded-lg border border-[var(--border)] bg-slate-50 p-4">
            <div className="grid gap-3 text-sm sm:grid-cols-3 tabular-nums">
              <div><span className="text-xs text-[var(--fg-muted)]">Movimientos abiertos</span><p className="font-semibold">{preview.open_transaction_count}</p></div>
              <div><span className="text-xs text-[var(--fg-muted)]">Ingresos efectivo</span><p className="font-semibold">{fmtMoney(preview.total_income_cash)}</p></div>
              <div><span className="text-xs text-[var(--fg-muted)]">Ingresos transf.</span><p className="font-semibold">{fmtMoney(preview.total_income_transfer)}</p></div>
              <div><span className="text-xs text-[var(--fg-muted)]">Egresos</span><p className="font-semibold text-[var(--status-expired)]">{fmtMoney(preview.total_expenses)}</p></div>
              <div><span className="text-xs text-[var(--fg-muted)]">Efectivo esperado</span><p className="font-semibold">{fmtMoney(preview.expected_cash_in_drawer)}</p></div>
              <div><span className="text-xs text-[var(--fg-muted)]">Balance neto</span><p className="font-semibold">{fmtMoney(preview.net_balance)}</p></div>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className={labelCls}>Efectivo contado en caja (opcional)</label>
                <input type="number" min={0} value={countedCash} onChange={(e) => setCountedCash(e.target.value)} className={inputCls} />
              </div>
              <div>
                <label className={labelCls}>Observaciones</label>
                <input value={notes} onChange={(e) => setNotes(e.target.value)} className={inputCls} />
              </div>
            </div>
            <button type="submit" disabled={busy || preview.open_transaction_count === 0} className={btnPrimary}>
              {busy ? 'Confirmando…' : 'Confirmar cierre de caja'}
            </button>
          </form>
        )}
      </section>

      <section className="space-y-2.5">
        <h2 className="text-sm font-semibold">Historial de cierres</h2>
        {loading ? (
          <Spinner />
        ) : history.length === 0 ? (
          <EmptyState title="Aún no hay cierres registrados" />
        ) : (
          <div className={`${cardCls} overflow-x-auto`}>
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[var(--border)] bg-slate-50 text-xs text-[var(--fg-muted)]">
                <tr>
                  <th className="px-4 py-2.5">#</th>
                  <th className="px-4 py-2.5">Fecha cierre</th>
                  <th className="px-4 py-2.5">Efectivo</th>
                  <th className="px-4 py-2.5">Transf.</th>
                  <th className="px-4 py-2.5">Egresos</th>
                  <th className="px-4 py-2.5 text-right">Balance</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)] tabular-nums">
                {history.map((c) => (
                  <tr key={c.id}>
                    <td className="px-4 py-2.5 font-mono text-xs">#{c.id}</td>
                    <td className="px-4 py-2.5 text-xs">{fmtDateTime(c.closed_at)}</td>
                    <td className="px-4 py-2.5">{fmtMoney(c.total_income_cash)}</td>
                    <td className="px-4 py-2.5">{fmtMoney(c.total_income_transfer)}</td>
                    <td className="px-4 py-2.5 text-[var(--status-expired)]">{fmtMoney(c.total_expenses)}</td>
                    <td className="px-4 py-2.5 text-right font-semibold">{fmtMoney(c.net_balance)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
