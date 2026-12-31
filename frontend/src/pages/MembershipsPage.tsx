import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Plus } from 'lucide-react';
import { apiFetch, type Paginated } from '../lib/api';
import { useAuth } from '../lib/auth';
import { errorMsg, fmtDate, fmtMoney, genIdempotencyKey } from '../lib/format';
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
  StatusBadge,
} from '../components/ui';
import { ReceiptModal } from '../components/ReceiptModal';
import type { CustomerItem } from './CustomersPage';

interface PlanItem {
  id: number;
  name: string;
  description: string | null;
  duration_unit: 'DAYS' | 'MONTHS';
  duration_value: number;
  price: string;
  is_active: boolean;
}

interface MembershipItem {
  id: number;
  customer_id: number;
  customer_name: string | null;
  plan_name_snapshot: string;
  start_date: string;
  end_date: string;
  price_snapshot: string;
  effective_status: string;
  remaining_days: number;
}

export function MembershipsPage() {
  const { hasPermission } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const canManagePlans = hasPermission('plans:manage');

  const [plans, setPlans] = useState<PlanItem[]>([]);
  const [memberships, setMemberships] = useState<MembershipItem[]>([]);
  const [customers, setCustomers] = useState<CustomerItem[]>([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [assignOpen, setAssignOpen] = useState(false);
  const [assignForm, setAssignForm] = useState({
    customer_id: '',
    plan_id: '',
    payment_method: 'CASH' as 'CASH' | 'TRANSFER' | 'OTHER',
    register_payment: true,
    notes: '',
  });
  const [assignSaving, setAssignSaving] = useState(false);
  const [assignError, setAssignError] = useState<string | null>(null);
  const [receiptPaymentId, setReceiptPaymentId] = useState<number | null>(null);

  const [planOpen, setPlanOpen] = useState(false);
  const [planForm, setPlanForm] = useState({
    name: '',
    description: '',
    duration_unit: 'MONTHS' as 'DAYS' | 'MONTHS',
    duration_value: '1',
    price: '',
  });

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({ page_size: '50' });
    if (statusFilter) params.set('status', statusFilter);
    Promise.all([
      apiFetch<PlanItem[]>('/api/v1/membership-plans?include_inactive=true'),
      apiFetch<Paginated<MembershipItem>>(`/api/v1/memberships?${params}`),
      apiFetch<Paginated<CustomerItem>>('/api/v1/customers?status=ACTIVE&page_size=100'),
    ])
      .then(([p, m, c]) => {
        setPlans(p);
        setMemberships(m.items);
        setCustomers(c.items);
      })
      .catch((e) => setError(errorMsg(e)))
      .finally(() => setLoading(false));
  }, [statusFilter]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    const cid = searchParams.get('assign');
    if (cid) {
      setAssignForm((f) => ({ ...f, customer_id: cid }));
      setAssignOpen(true);
    }
  }, [searchParams]);

  const submitAssign = async (e: FormEvent) => {
    e.preventDefault();
    setAssignSaving(true);
    setAssignError(null);
    try {
      const res = await apiFetch<{ payment_id: number | null }>('/api/v1/memberships/assign', {
        method: 'POST',
        body: JSON.stringify({
          customer_id: Number(assignForm.customer_id),
          plan_id: Number(assignForm.plan_id),
          notes: assignForm.notes.trim() || null,
          payment: assignForm.register_payment
            ? {
                payment_method: assignForm.payment_method,
                idempotency_key: genIdempotencyKey('mem'),
              }
            : null,
        }),
      });
      setAssignOpen(false);
      setSearchParams({});
      load();
      if (res.payment_id) setReceiptPaymentId(res.payment_id);
    } catch (err) {
      setAssignError(errorMsg(err));
    } finally {
      setAssignSaving(false);
    }
  };

  const submitPlan = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/v1/membership-plans', {
        method: 'POST',
        body: JSON.stringify({
          name: planForm.name.trim(),
          description: planForm.description.trim() || null,
          duration_unit: planForm.duration_unit,
          duration_value: Number(planForm.duration_value),
          price: Number(planForm.price),
        }),
      });
      setPlanOpen(false);
      setPlanForm({ name: '', description: '', duration_unit: 'MONTHS', duration_value: '1', price: '' });
      load();
    } catch (err) {
      setError(errorMsg(err));
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold tracking-tight">Membresías y Planes</h1>
        <div className="flex flex-wrap gap-2">
          {canManagePlans && (
            <button type="button" onClick={() => setPlanOpen(true)} className={btnSecondary}>
              <Plus className="h-4 w-4" />
              Nuevo plan
            </button>
          )}
          <button type="button" onClick={() => setAssignOpen(true)} className={btnPrimary}>
            Asignar / Renovar
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={load} />}
      {loading && <Spinner />}

      {!loading && (
        <>
          <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {plans.filter((p) => p.is_active).map((p) => (
              <div key={p.id} className={`${cardCls} p-4`}>
                <div className="flex items-start justify-between gap-2">
                  <p className="font-medium">{p.name}</p>
                  <span className="text-base font-semibold tabular-nums">{fmtMoney(p.price)}</span>
                </div>
                <p className="mt-1 text-xs text-[var(--fg-muted)]">
                  {p.duration_value} {p.duration_unit === 'DAYS' ? 'día(s)' : 'mes(es)'}
                  {p.description ? ` · ${p.description}` : ''}
                </p>
              </div>
            ))}
          </section>

          <section className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold">Suscripciones</h2>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className={`${inputCls} w-auto`}
              >
                <option value="">Todos los estados</option>
                <option value="ACTIVE">Activas</option>
                <option value="EXPIRING_SOON">Por vencer</option>
                <option value="EXPIRED">Vencidas</option>
                <option value="SUSPENDED">Suspendidas</option>
                <option value="CANCELLED">Canceladas</option>
              </select>
            </div>

            {memberships.length === 0 ? (
              <EmptyState title="No hay membresías para este filtro" />
            ) : (
              <div className={`${cardCls} overflow-x-auto`}>
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-[var(--border)] bg-slate-50 text-xs text-[var(--fg-muted)]">
                    <tr>
                      <th className="px-4 py-2.5">Cliente</th>
                      <th className="px-4 py-2.5">Plan</th>
                      <th className="px-4 py-2.5">Vigencia</th>
                      <th className="px-4 py-2.5">Valor</th>
                      <th className="px-4 py-2.5">Estado</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]">
                    {memberships.map((m) => (
                      <tr key={m.id}>
                        <td className="px-4 py-2.5 font-medium">
                          <Link to={`/customers/${m.customer_id}`} className="hover:underline">
                            {m.customer_name ?? `Cliente #${m.customer_id}`}
                          </Link>
                        </td>
                        <td className="px-4 py-2.5">{m.plan_name_snapshot}</td>
                        <td className="px-4 py-2.5 tabular-nums">{fmtDate(m.start_date)} — {fmtDate(m.end_date)}</td>
                        <td className="px-4 py-2.5 tabular-nums">{fmtMoney(m.price_snapshot)}</td>
                        <td className="px-4 py-2.5">
                          <StatusBadge status={m.effective_status} remainingDays={m.remaining_days} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}

      <Modal title="Asignar / Renovar membresía" open={assignOpen} onClose={() => { setAssignOpen(false); setSearchParams({}); }}>
        <form onSubmit={submitAssign} className="space-y-3">
          {assignError && <ErrorBanner message={assignError} />}
          <div>
            <label className={labelCls}>Cliente *</label>
            <select
              required
              value={assignForm.customer_id}
              onChange={(e) => setAssignForm({ ...assignForm, customer_id: e.target.value })}
              className={inputCls}
            >
              <option value="">Selecciona un cliente…</option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>{c.full_name} — {c.document_number}</option>
              ))}
            </select>
          </div>
          <div>
            <label className={labelCls}>Plan *</label>
            <select
              required
              value={assignForm.plan_id}
              onChange={(e) => setAssignForm({ ...assignForm, plan_id: e.target.value })}
              className={inputCls}
            >
              <option value="">Selecciona un plan…</option>
              {plans.filter((p) => p.is_active).map((p) => (
                <option key={p.id} value={p.id}>{p.name} — {fmtMoney(p.price)}</option>
              ))}
            </select>
          </div>
          <label className="flex items-center gap-2 text-xs text-[var(--fg-muted)]">
            <input
              type="checkbox"
              checked={assignForm.register_payment}
              onChange={(e) => setAssignForm({ ...assignForm, register_payment: e.target.checked })}
            />
            Registrar pago y emitir comprobante en esta misma operación
          </label>
          {assignForm.register_payment && (
            <div>
              <label className={labelCls}>Método de pago</label>
              <select
                value={assignForm.payment_method}
                onChange={(e) => setAssignForm({ ...assignForm, payment_method: e.target.value as 'CASH' | 'TRANSFER' | 'OTHER' })}
                className={inputCls}
              >
                <option value="CASH">Efectivo</option>
                <option value="TRANSFER">Transferencia</option>
                <option value="OTHER">Otro</option>
              </select>
            </div>
          )}
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setAssignOpen(false)} className={btnSecondary}>Cancelar</button>
            <button type="submit" disabled={assignSaving} className={btnPrimary}>
              {assignSaving ? 'Procesando…' : 'Confirmar'}
            </button>
          </div>
        </form>
      </Modal>

      <Modal title="Nuevo plan de membresía" open={planOpen} onClose={() => setPlanOpen(false)}>
        <form onSubmit={submitPlan} className="space-y-3">
          <div>
            <label className={labelCls}>Nombre *</label>
            <input required value={planForm.name} onChange={(e) => setPlanForm({ ...planForm, name: e.target.value })} className={inputCls} />
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className={labelCls}>Unidad *</label>
              <select value={planForm.duration_unit} onChange={(e) => setPlanForm({ ...planForm, duration_unit: e.target.value as 'DAYS' | 'MONTHS' })} className={inputCls}>
                <option value="DAYS">Días</option>
                <option value="MONTHS">Meses</option>
              </select>
            </div>
            <div>
              <label className={labelCls}>Duración *</label>
              <input type="number" min={1} required value={planForm.duration_value} onChange={(e) => setPlanForm({ ...planForm, duration_value: e.target.value })} className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Precio (COP) *</label>
              <input type="number" min={0} required value={planForm.price} onChange={(e) => setPlanForm({ ...planForm, price: e.target.value })} className={inputCls} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setPlanOpen(false)} className={btnSecondary}>Cancelar</button>
            <button type="submit" className={btnPrimary}>Guardar plan</button>
          </div>
        </form>
      </Modal>

      <ReceiptModal paymentId={receiptPaymentId} onClose={() => setReceiptPaymentId(null)} />
    </div>
  );
}
