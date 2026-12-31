import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { ShieldCheck, Banknote, Building2, Search } from 'lucide-react';
import { apiFetch, type Paginated } from '../lib/api';
import { useAuth } from '../lib/auth';
import { errorMsg, fmtDateTime, fmtMoney } from '../lib/format';
import {
  btnPrimary,
  btnSecondary,
  cardCls,
  ErrorBanner,
  inputCls,
  labelCls,
  Spinner,
  StatusBadge,
} from '../components/ui';
import { ReceiptModal } from '../components/ReceiptModal';
import type { CustomerItem } from './CustomersPage';

interface PlanItem {
  id: number;
  name: string;
  price: string;
  is_active: boolean;
}

interface PayRefOut {
  id: number;
  payment_reference: string;
  customer_id: number;
  concept: string;
  expected_amount: string;
  status: string;
  anomaly_flags: string[];
  payment_id: number | null;
  expires_at: string;
  confirmed_at: string | null;
}

interface AuditEntry {
  id: number;
  payment_reference_code: string | null;
  action: string;
  result: string;
  ip_address: string | null;
  created_at: string;
}

export function PaymentValidationPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === 'ADMIN';

  const [customers, setCustomers] = useState<CustomerItem[]>([]);
  const [plans, setPlans] = useState<PlanItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [genForm, setGenForm] = useState({
    customer_id: '',
    concept_type: 'MEMBERSHIP' as 'MEMBERSHIP' | 'REGISTRATION' | 'CLASS' | 'PRODUCT',
    plan_id: '',
    concept: '',
    expected_amount: '',
    expected_recipient_alias: '',
  });
  const [createdRef, setCreatedRef] = useState<PayRefOut | null>(null);

  const [valCode, setValCode] = useState('');
  const [valCustomerId, setValCustomerId] = useState('');
  const [valAmount, setValAmount] = useState('');
  const [valMode, setValMode] = useState<'CASH' | 'PROVIDER'>('CASH');
  const [currentRef, setCurrentRef] = useState<PayRefOut | null>(null);
  const [busy, setBusy] = useState(false);

  const [audit, setAudit] = useState<AuditEntry[]>([]);
  const [receiptPaymentId, setReceiptPaymentId] = useState<number | null>(null);

  const loadAudit = useCallback(() => {
    if (!isAdmin) return;
    apiFetch<AuditEntry[]>('/api/v1/payment-references/audit-log/entries?limit=25')
      .then(setAudit)
      .catch(() => {});
  }, [isAdmin]);

  useEffect(() => {
    Promise.all([
      apiFetch<Paginated<CustomerItem>>('/api/v1/customers?status=ACTIVE&page_size=100'),
      apiFetch<PlanItem[]>('/api/v1/membership-plans'),
    ])
      .then(([c, p]) => {
        setCustomers(c.items);
        setPlans(p);
      })
      .catch((e) => setError(errorMsg(e)))
      .finally(() => setLoading(false));
    loadAudit();
  }, [loadAudit]);

  const onPlanChange = (planId: string) => {
    const plan = plans.find((p) => String(p.id) === planId);
    setGenForm((f) => ({
      ...f,
      plan_id: planId,
      concept: plan ? `Membresía ${plan.name}` : f.concept,
      expected_amount: plan ? String(plan.price) : f.expected_amount,
    }));
  };

  const onCreateRef = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiFetch<PayRefOut>('/api/v1/payment-references', {
        method: 'POST',
        body: JSON.stringify({
          customer_id: Number(genForm.customer_id),
          concept_type: genForm.concept_type,
          plan_id: genForm.concept_type === 'MEMBERSHIP' && genForm.plan_id ? Number(genForm.plan_id) : null,
          concept: genForm.concept.trim(),
          expected_amount: Number(genForm.expected_amount),
          expected_recipient_alias: genForm.expected_recipient_alias.trim() || null,
          ttl_minutes: 15,
        }),
      });
      setCreatedRef(res);
      setCurrentRef(res);
      setValCode(res.payment_reference);
      setValCustomerId(String(res.customer_id));
      setValAmount(String(res.expected_amount));
      setNotice(`Referencia ${res.payment_reference} creada en estado PENDING (expira en 15 min).`);
      loadAudit();
    } catch (err) {
      setError(errorMsg(err));
    } finally {
      setBusy(false);
    }
  };

  const onLookup = async () => {
    if (!valCode.trim()) return;
    setError(null);
    setNotice(null);
    try {
      const res = await apiFetch<PayRefOut>(`/api/v1/payment-references/${encodeURIComponent(valCode.trim())}`);
      setCurrentRef(res);
      setValCustomerId(String(res.customer_id));
      setValAmount(String(res.expected_amount));
    } catch (err) {
      setError(errorMsg(err));
    }
  };

  const onValidate = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const res =
        valMode === 'CASH'
          ? await apiFetch<PayRefOut>('/api/v1/payment-references/confirm-cash', {
              method: 'POST',
              body: JSON.stringify({
                payment_reference: valCode.trim(),
                customer_id: Number(valCustomerId),
                received_amount: Number(valAmount),
              }),
            })
          : await (async () => {
              const refCode = valCode.trim();
              const tok = await apiFetch<{ validation_token: string }>(
                `/api/v1/payment-references/${encodeURIComponent(refCode)}/validation-tokens`,
                { method: 'POST' },
              );
              return apiFetch<PayRefOut>('/api/v1/payment-references/validate', {
                method: 'POST',
                body: JSON.stringify({
                  payment_reference: refCode,
                  validation_token: tok.validation_token,
                  customer_id: Number(valCustomerId),
                  claimed_amount: Number(valAmount),
                }),
              });
            })();
      setCurrentRef(res);
      setNotice(`Referencia ${res.payment_reference} confirmada como PAID.`);
      if (res.payment_id) setReceiptPaymentId(res.payment_id);
      loadAudit();
    } catch (err) {
      setError(errorMsg(err));
      loadAudit();
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <Spinner />;

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-2.5">
        <ShieldCheck className="h-5 w-5 text-[var(--fg)]" />
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Validación Segura de Pagos</h1>
          <p className="text-xs text-[var(--fg-muted)]">
            Referencias únicas (192 bits) · Efectivo en recepción o verificación bancaria
          </p>
        </div>
      </div>

      {error && <ErrorBanner message={error} />}
      {notice && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800">
          {notice}
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        {/* 1. Generar referencia */}
        <form onSubmit={onCreateRef} className={`${cardCls} space-y-3 p-4`}>
          <h2 className="text-sm font-semibold">1. Generar referencia de cobro</h2>
          <div>
            <label className={labelCls}>Socio *</label>
            <select
              required
              value={genForm.customer_id}
              onChange={(e) => setGenForm({ ...genForm, customer_id: e.target.value })}
              className={inputCls}
            >
              <option value="">Selecciona un socio…</option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>{c.full_name} — {c.document_number}</option>
              ))}
            </select>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Tipo *</label>
              <select
                value={genForm.concept_type}
                onChange={(e) =>
                  setGenForm({ ...genForm, concept_type: e.target.value as typeof genForm.concept_type })
                }
                className={inputCls}
              >
                <option value="MEMBERSHIP">Membresía</option>
                <option value="REGISTRATION">Inscripción</option>
                <option value="CLASS">Clase</option>
                <option value="PRODUCT">Producto</option>
              </select>
            </div>
            {genForm.concept_type === 'MEMBERSHIP' && (
              <div>
                <label className={labelCls}>Plan *</label>
                <select
                  required
                  value={genForm.plan_id}
                  onChange={(e) => onPlanChange(e.target.value)}
                  className={inputCls}
                >
                  <option value="">Selecciona…</option>
                  {plans.map((p) => (
                    <option key={p.id} value={p.id}>{p.name} ({fmtMoney(p.price)})</option>
                  ))}
                </select>
              </div>
            )}
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Concepto *</label>
              <input
                required
                value={genForm.concept}
                onChange={(e) => setGenForm({ ...genForm, concept: e.target.value })}
                className={inputCls}
              />
            </div>
            <div>
              <label className={labelCls}>Monto exacto (COP) *</label>
              <input
                type="number"
                min={1}
                required
                value={genForm.expected_amount}
                onChange={(e) => setGenForm({ ...genForm, expected_amount: e.target.value })}
                className={inputCls}
              />
            </div>
          </div>
          <button type="submit" disabled={busy} className={`${btnPrimary} w-full`}>
            Generar referencia PENDING
          </button>
          {createdRef && (
            <div className="rounded-lg border border-[var(--border)] bg-slate-50 p-3 text-xs">
              <p className="text-[var(--fg-muted)]">Referencia generada:</p>
              <p className="mt-0.5 font-mono text-sm font-semibold break-all">{createdRef.payment_reference}</p>
            </div>
          )}
        </form>

        {/* 2. Validar / Confirmar */}
        <form onSubmit={onValidate} className={`${cardCls} space-y-3 p-4`}>
          <h2 className="text-sm font-semibold">2. Validar o confirmar pago</h2>
          <div className="flex gap-2">
            <input
              required
              value={valCode}
              onChange={(e) => setValCode(e.target.value)}
              placeholder="REF-..."
              className={`${inputCls} font-mono text-xs`}
            />
            <button type="button" onClick={() => void onLookup()} className={btnSecondary}>
              <Search className="h-4 w-4" />
            </button>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => setValMode('CASH')}
              className={valMode === 'CASH' ? btnPrimary : btnSecondary}
            >
              <Banknote className="h-4 w-4" />
              Efectivo en caja
            </button>
            <button
              type="button"
              onClick={() => setValMode('PROVIDER')}
              className={valMode === 'PROVIDER' ? btnPrimary : btnSecondary}
            >
              <Building2 className="h-4 w-4" />
              Transferencia / Banco
            </button>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls}>ID Socio *</label>
              <select
                required
                value={valCustomerId}
                onChange={(e) => setValCustomerId(e.target.value)}
                className={inputCls}
              >
                <option value="">Selecciona…</option>
                {customers.map((c) => (
                  <option key={c.id} value={c.id}>{c.full_name} (#{c.id})</option>
                ))}
              </select>
            </div>
            <div>
              <label className={labelCls}>Monto COP *</label>
              <input
                type="number"
                min={1}
                required
                value={valAmount}
                onChange={(e) => setValAmount(e.target.value)}
                className={inputCls}
              />
            </div>
          </div>

          {currentRef && (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--border)] bg-slate-50 px-3 py-2 text-xs">
              <span>Estado: <StatusBadge status={currentRef.status === 'PAID' ? 'COMPLETED' : currentRef.status === 'MANUAL_REVIEW' ? 'EXPIRING_SOON' : currentRef.status} /></span>
              <span className="tabular-nums text-[var(--fg-muted)]">Expira: {fmtDateTime(currentRef.expires_at)}</span>
            </div>
          )}

          <button type="submit" disabled={busy} className={`${btnPrimary} w-full`}>
            {busy
              ? 'Validando…'
              : valMode === 'CASH'
                ? 'Confirmar efectivo y activar'
                : 'Validar contra banco / proveedor'}
          </button>
        </form>
      </div>

      {isAdmin && audit.length > 0 && (
        <section className={`${cardCls} overflow-x-auto`}>
          <div className="border-b border-[var(--border)] px-4 py-3">
            <h2 className="text-sm font-semibold">Auditoría inmutable (payment_audit_log)</h2>
          </div>
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[var(--border)] bg-slate-50 text-[var(--fg-muted)]">
              <tr>
                <th className="px-4 py-2">Fecha</th>
                <th className="px-4 py-2">Acción</th>
                <th className="px-4 py-2">Referencia</th>
                <th className="px-4 py-2">Resultado</th>
                <th className="px-4 py-2">IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)] tabular-nums">
              {audit.map((a) => (
                <tr key={a.id}>
                  <td className="px-4 py-2">{fmtDateTime(a.created_at)}</td>
                  <td className="px-4 py-2 font-medium">{a.action}</td>
                  <td className="px-4 py-2 font-mono">{a.payment_reference_code ?? '—'}</td>
                  <td className="px-4 py-2">{a.result}</td>
                  <td className="px-4 py-2 text-[var(--fg-muted)]">{a.ip_address ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      <ReceiptModal paymentId={receiptPaymentId} onClose={() => setReceiptPaymentId(null)} />
    </div>
  );
}
