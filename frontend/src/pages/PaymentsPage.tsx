import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { Plus, Printer, Ban, ShieldCheck } from 'lucide-react';
import { apiFetch, type Paginated } from '../lib/api';
import { useAuth } from '../lib/auth';
import {
  errorMsg,
  fmtDateTime,
  fmtMoney,
  genIdempotencyKey,
  PAYMENT_METHOD_LABEL,
} from '../lib/format';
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
import { ReceiptModal } from '../components/ReceiptModal';
import type { CustomerItem } from './CustomersPage';

interface PaymentItem {
  id: number;
  customer_id: number;
  customer_name: string | null;
  concept: string;
  amount: string;
  payment_method: string;
  paid_at: string;
  status: string;
  receipt_number: string | null;
  void_reason: string | null;
}

export function PaymentsPage() {
  const { hasPermission } = useAuth();
  const canVoid = hasPermission('payments:void');

  const [items, setItems] = useState<PaymentItem[]>([]);
  const [customers, setCustomers] = useState<CustomerItem[]>([]);
  const [methodFilter, setMethodFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [createOpen, setCreateOpen] = useState(false);
  const [form, setForm] = useState({
    customer_id: '',
    concept: '',
    amount: '',
    payment_method: 'CASH' as 'CASH' | 'TRANSFER' | 'OTHER',
    notes: '',
  });
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const [voidTarget, setVoidTarget] = useState<PaymentItem | null>(null);
  const [voidReason, setVoidReason] = useState('');
  const [receiptPaymentId, setReceiptPaymentId] = useState<number | null>(null);

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({ page_size: '50' });
    if (methodFilter) params.set('method', methodFilter);
    Promise.all([
      apiFetch<Paginated<PaymentItem>>(`/api/v1/payments?${params}`),
      apiFetch<Paginated<CustomerItem>>('/api/v1/customers?status=ACTIVE&page_size=100'),
    ])
      .then(([p, c]) => {
        setItems(p.items);
        setCustomers(c.items);
      })
      .catch((e) => setError(errorMsg(e)))
      .finally(() => setLoading(false));
  }, [methodFilter]);

  useEffect(() => {
    load();
  }, [load]);

  const onCreate = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      const res = await apiFetch<PaymentItem>('/api/v1/payments', {
        method: 'POST',
        body: JSON.stringify({
          customer_id: Number(form.customer_id),
          concept: form.concept.trim(),
          amount: Number(form.amount),
          payment_method: form.payment_method,
          idempotency_key: genIdempotencyKey('pay'),
          notes: form.notes.trim() || null,
        }),
      });
      setCreateOpen(false);
      setForm({ customer_id: '', concept: '', amount: '', payment_method: 'CASH', notes: '' });
      load();
      setReceiptPaymentId(res.id);
    } catch (err) {
      setFormError(errorMsg(err));
    } finally {
      setSaving(false);
    }
  };

  const onVoid = async (e: FormEvent) => {
    e.preventDefault();
    if (!voidTarget) return;
    setSaving(true);
    setError(null);
    try {
      await apiFetch(`/api/v1/payments/${voidTarget.id}/void`, {
        method: 'POST',
        body: JSON.stringify({ void_reason: voidReason.trim() }),
      });
      setVoidTarget(null);
      setVoidReason('');
      load();
    } catch (err) {
      setError(errorMsg(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold tracking-tight">Pagos y Comprobantes</h1>
        <div className="flex gap-2">
          <select
            value={methodFilter}
            onChange={(e) => setMethodFilter(e.target.value)}
            className={`${inputCls} w-auto`}
          >
            <option value="">Todos los métodos</option>
            <option value="CASH">Efectivo</option>
            <option value="TRANSFER">Transferencia</option>
            <option value="OTHER">Otro</option>
          </select>
          <Link to="/payment-validation" className={btnSecondary}>
            <ShieldCheck className="h-4 w-4" />
            Validar referencia
          </Link>
          <button type="button" onClick={() => setCreateOpen(true)} className={btnPrimary}>
            <Plus className="h-4 w-4" />
            Registrar pago
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={load} />}
      {loading && <Spinner />}
      {!loading && items.length === 0 && <EmptyState title="No hay pagos registrados" />}

      {!loading && items.length > 0 && (
        <div className={`${cardCls} overflow-x-auto`}>
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[var(--border)] bg-slate-50 text-xs text-[var(--fg-muted)]">
              <tr>
                <th className="px-4 py-2.5">Comprobante</th>
                <th className="px-4 py-2.5">Cliente</th>
                <th className="px-4 py-2.5">Concepto</th>
                <th className="px-4 py-2.5">Método</th>
                <th className="px-4 py-2.5">Valor</th>
                <th className="px-4 py-2.5">Estado</th>
                <th className="px-4 py-2.5"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {items.map((p) => (
                <tr key={p.id}>
                  <td className="px-4 py-2.5 font-mono text-xs">{p.receipt_number ?? '—'}</td>
                  <td className="px-4 py-2.5 font-medium">
                    <Link to={`/customers/${p.customer_id}`} className="hover:underline">
                      {p.customer_name ?? `Cliente #${p.customer_id}`}
                    </Link>
                  </td>
                  <td className="px-4 py-2.5">
                    <div>{p.concept}</div>
                    <div className="text-[11px] text-[var(--fg-muted)] tabular-nums">{fmtDateTime(p.paid_at)}</div>
                  </td>
                  <td className="px-4 py-2.5">{PAYMENT_METHOD_LABEL[p.payment_method] ?? p.payment_method}</td>
                  <td className="px-4 py-2.5 font-medium tabular-nums">{fmtMoney(p.amount)}</td>
                  <td className="px-4 py-2.5"><StatusBadge status={p.status} /></td>
                  <td className="px-4 py-2.5">
                    <div className="flex justify-end gap-1.5">
                      <button type="button" onClick={() => setReceiptPaymentId(p.id)} className={btnSecondary}>
                        <Printer className="h-3.5 w-3.5" />
                        Ticket
                      </button>
                      {canVoid && p.status === 'COMPLETED' && (
                        <button
                          type="button"
                          onClick={() => setVoidTarget(p)}
                          className="rounded-lg border border-red-200 px-2.5 py-2 text-xs font-medium text-red-700 hover:bg-red-50"
                          title="Anular pago"
                        >
                          <Ban className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Modal title="Registrar pago" open={createOpen} onClose={() => setCreateOpen(false)}>
        <form onSubmit={onCreate} className="space-y-3">
          {formError && <ErrorBanner message={formError} />}
          <div>
            <label className={labelCls}>Cliente *</label>
            <select
              required
              value={form.customer_id}
              onChange={(e) => setForm({ ...form, customer_id: e.target.value })}
              className={inputCls}
            >
              <option value="">Selecciona un cliente…</option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>{c.full_name} — {c.document_number}</option>
              ))}
            </select>
          </div>
          <div>
            <label className={labelCls}>Concepto *</label>
            <input required value={form.concept} onChange={(e) => setForm({ ...form, concept: e.target.value })} className={inputCls} placeholder="Ej: Inscripción / Bebida" />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Valor (COP) *</label>
              <input type="number" min={1} required value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Método *</label>
              <select value={form.payment_method} onChange={(e) => setForm({ ...form, payment_method: e.target.value as 'CASH' | 'TRANSFER' | 'OTHER' })} className={inputCls}>
                <option value="CASH">Efectivo</option>
                <option value="TRANSFER">Transferencia</option>
                <option value="OTHER">Otro</option>
              </select>
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setCreateOpen(false)} className={btnSecondary}>Cancelar</button>
            <button type="submit" disabled={saving} className={btnPrimary}>
              {saving ? 'Registrando…' : 'Confirmar pago'}
            </button>
          </div>
        </form>
      </Modal>

      <Modal title="Anular pago" open={voidTarget !== null} onClose={() => setVoidTarget(null)}>
        <form onSubmit={onVoid} className="space-y-3">
          <p className="text-sm text-[var(--fg-muted)]">
            Se anulará el pago <strong>{voidTarget?.receipt_number}</strong> por{' '}
            <strong>{fmtMoney(voidTarget?.amount)}</strong>. Esta acción queda auditada.
          </p>
          <div>
            <label className={labelCls}>Motivo de anulación *</label>
            <textarea
              required
              minLength={5}
              rows={2}
              value={voidReason}
              onChange={(e) => setVoidReason(e.target.value)}
              className={inputCls}
            />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setVoidTarget(null)} className={btnSecondary}>Cancelar</button>
            <button type="submit" disabled={saving} className={btnDanger}>Anular pago</button>
          </div>
        </form>
      </Modal>

      <ReceiptModal paymentId={receiptPaymentId} onClose={() => setReceiptPaymentId(null)} />
    </div>
  );
}
