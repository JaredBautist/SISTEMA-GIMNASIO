import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Plus } from 'lucide-react';
import { apiFetch, type Paginated } from '../lib/api';
import { errorMsg, fmtDateTime, fmtMoney, PAYMENT_METHOD_LABEL } from '../lib/format';
import {
  btnPrimary,
  btnSecondary,
  cardCls,
  EmptyState,
  ErrorBanner,
  inputCls,
  labelCls,
  Modal,
  Spinner,
} from '../components/ui';

interface Category {
  id: number;
  name: string;
  type: 'INCOME' | 'EXPENSE';
  is_system: boolean;
}

interface Transaction {
  id: number;
  type: 'INCOME' | 'EXPENSE';
  category_name: string | null;
  concept: string;
  amount: string;
  payment_method: string;
  transaction_at: string;
  cash_closing_id: number | null;
}

interface Balance {
  total_income: string;
  total_expenses: string;
  net_balance: string;
}

export function FinancePage() {
  const [balance, setBalance] = useState<Balance | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);
  const [txs, setTxs] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [txOpen, setTxOpen] = useState(false);
  const [form, setForm] = useState({
    type: 'EXPENSE' as 'INCOME' | 'EXPENSE',
    category_id: '',
    concept: '',
    amount: '',
    payment_method: 'CASH' as 'CASH' | 'TRANSFER' | 'OTHER',
  });

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    Promise.all([
      apiFetch<Balance>('/api/v1/finance/balance'),
      apiFetch<Category[]>('/api/v1/finance/categories'),
      apiFetch<Paginated<Transaction>>('/api/v1/finance/transactions?page_size=50'),
    ])
      .then(([b, c, t]) => {
        setBalance(b);
        setCategories(c);
        setTxs(t.items);
      })
      .catch((e) => setError(errorMsg(e)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const availableCats = categories.filter((c) => c.type === form.type && !c.is_system);

  const submitTx = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/v1/finance/transactions', {
        method: 'POST',
        body: JSON.stringify({
          type: form.type,
          category_id: Number(form.category_id),
          concept: form.concept.trim(),
          amount: Number(form.amount),
          payment_method: form.payment_method,
        }),
      });
      setTxOpen(false);
      setForm({ type: 'EXPENSE', category_id: '', concept: '', amount: '', payment_method: 'CASH' });
      load();
    } catch (err) {
      setError(errorMsg(err));
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold tracking-tight">Ingresos y Egresos</h1>
        <button type="button" onClick={() => setTxOpen(true)} className={btnPrimary}>
          <Plus className="h-4 w-4" />
          Nuevo movimiento
        </button>
      </div>

      {error && <ErrorBanner message={error} onRetry={load} />}
      {loading && <Spinner />}

      {!loading && balance && (
        <>
          <section className="grid gap-3 sm:grid-cols-3">
            <div className={`${cardCls} p-4`}>
              <p className="text-xs text-[var(--fg-muted)]">Ingresos del mes</p>
              <p className="mt-1 text-2xl font-semibold text-[var(--status-active)] tabular-nums">
                {fmtMoney(balance.total_income)}
              </p>
            </div>
            <div className={`${cardCls} p-4`}>
              <p className="text-xs text-[var(--fg-muted)]">Egresos del mes</p>
              <p className="mt-1 text-2xl font-semibold text-[var(--status-expired)] tabular-nums">
                {fmtMoney(balance.total_expenses)}
              </p>
            </div>
            <div className={`${cardCls} p-4`}>
              <p className="text-xs text-[var(--fg-muted)]">Balance neto</p>
              <p className="mt-1 text-2xl font-semibold tabular-nums">{fmtMoney(balance.net_balance)}</p>
            </div>
          </section>

          {txs.length === 0 ? (
            <EmptyState title="Sin movimientos financieros registrados" />
          ) : (
            <div className={`${cardCls} overflow-x-auto`}>
              <table className="w-full text-left text-sm">
                <thead className="border-b border-[var(--border)] bg-slate-50 text-xs text-[var(--fg-muted)]">
                  <tr>
                    <th className="px-4 py-2.5">Fecha</th>
                    <th className="px-4 py-2.5">Tipo</th>
                    <th className="px-4 py-2.5">Categoría</th>
                    <th className="px-4 py-2.5">Concepto</th>
                    <th className="px-4 py-2.5">Método</th>
                    <th className="px-4 py-2.5 text-right">Valor</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {txs.map((tx) => (
                    <tr key={tx.id}>
                      <td className="px-4 py-2.5 tabular-nums text-xs">{fmtDateTime(tx.transaction_at)}</td>
                      <td className="px-4 py-2.5">
                        <span
                          className={`text-xs font-medium ${
                            tx.type === 'INCOME' ? 'text-[var(--status-active)]' : 'text-[var(--status-expired)]'
                          }`}
                        >
                          {tx.type === 'INCOME' ? 'Ingreso' : 'Egreso'}
                        </span>
                      </td>
                      <td className="px-4 py-2.5">{tx.category_name}</td>
                      <td className="px-4 py-2.5">
                        {tx.concept}
                        {tx.cash_closing_id && (
                          <span className="ml-2 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-[var(--fg-muted)]">
                            Cierre #{tx.cash_closing_id}
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-2.5">{PAYMENT_METHOD_LABEL[tx.payment_method] ?? tx.payment_method}</td>
                      <td className="px-4 py-2.5 text-right font-medium tabular-nums">
                        {tx.type === 'EXPENSE' ? '-' : ''}{fmtMoney(tx.amount)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}

      <Modal title="Nuevo movimiento manual" open={txOpen} onClose={() => setTxOpen(false)}>
        <form onSubmit={submitTx} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Tipo *</label>
              <select
                value={form.type}
                onChange={(e) => setForm({ ...form, type: e.target.value as 'INCOME' | 'EXPENSE', category_id: '' })}
                className={inputCls}
              >
                <option value="EXPENSE">Egreso</option>
                <option value="INCOME">Ingreso manual</option>
              </select>
            </div>
            <div>
              <label className={labelCls}>Categoría *</label>
              <select
                required
                value={form.category_id}
                onChange={(e) => setForm({ ...form, category_id: e.target.value })}
                className={inputCls}
              >
                <option value="">Selecciona…</option>
                {availableCats.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className={labelCls}>Concepto *</label>
            <input required value={form.concept} onChange={(e) => setForm({ ...form, concept: e.target.value })} className={inputCls} />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Valor (COP) *</label>
              <input type="number" min={1} required value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Método *</label>
              <select
                value={form.payment_method}
                onChange={(e) => setForm({ ...form, payment_method: e.target.value as 'CASH' | 'TRANSFER' | 'OTHER' })}
                className={inputCls}
              >
                <option value="CASH">Efectivo</option>
                <option value="TRANSFER">Transferencia</option>
                <option value="OTHER">Otro</option>
              </select>
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setTxOpen(false)} className={btnSecondary}>Cancelar</button>
            <button type="submit" className={btnPrimary}>Guardar</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
