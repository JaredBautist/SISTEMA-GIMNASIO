import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Pencil, Printer } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuth } from '../lib/auth';
import { errorMsg, fmtDate, fmtDateTime, fmtMoney, PAYMENT_METHOD_LABEL } from '../lib/format';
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

interface HistoryPayload {
  customer: CustomerItem;
  memberships: Array<{
    id: number;
    plan_name_snapshot: string;
    start_date: string;
    end_date: string;
    price_snapshot: string;
    effective_status: string;
    remaining_days: number;
  }>;
  payments: Array<{
    id: number;
    concept: string;
    amount: string;
    payment_method: string;
    paid_at: string;
    status: string;
    receipt_number: string | null;
    void_reason: string | null;
  }>;
  attendance: Array<{
    id: number;
    attendance_date: string;
    check_in_at: string;
    check_out_at: string | null;
    is_exception: boolean;
    override_reason: string | null;
    status: string;
  }>;
  routines: Array<{
    id: number;
    routine_name: string | null;
    assigned_date: string;
    end_date: string | null;
    is_active: boolean;
    notes: string | null;
  }>;
}

type Tab = 'memberships' | 'payments' | 'attendance' | 'routines';

export function CustomerDetailPage() {
  const { id } = useParams();
  const { user, hasPermission } = useAuth();
  const [data, setData] = useState<HistoryPayload | null>(null);
  const [tab, setTab] = useState<Tab>(user?.role === 'TRAINER' ? 'routines' : 'memberships');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [receiptPaymentId, setReceiptPaymentId] = useState<number | null>(null);
  const [toggling, setToggling] = useState(false);

  const [editOpen, setEditOpen] = useState(false);
  const [editForm, setEditForm] = useState({
    first_name: '',
    last_name: '',
    document_number: '',
    phone: '',
    email: '',
    birth_date: '',
    address: '',
    notes: '',
    data_consent: false,
  });
  const [saving, setSaving] = useState(false);
  const [editError, setEditError] = useState<string | null>(null);

  const openEdit = () => {
    if (!data) return;
    const c = data.customer;
    setEditForm({
      first_name: c.first_name,
      last_name: c.last_name,
      document_number: c.document_number,
      phone: c.phone,
      email: c.email ?? '',
      birth_date: c.birth_date ?? '',
      address: c.address ?? '',
      notes: c.notes ?? '',
      data_consent: c.data_consent,
    });
    setEditError(null);
    setEditOpen(true);
  };

  const onSaveEdit = async (e: FormEvent) => {
    e.preventDefault();
    if (!data) return;
    setSaving(true);
    setEditError(null);
    try {
      await apiFetch(`/api/v1/customers/${data.customer.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          first_name: editForm.first_name.trim(),
          last_name: editForm.last_name.trim(),
          document_number: editForm.document_number.trim(),
          phone: editForm.phone.trim(),
          email: editForm.email.trim() || null,
          birth_date: editForm.birth_date || null,
          address: editForm.address.trim() || null,
          notes: editForm.notes.trim() || null,
          data_consent: editForm.data_consent,
        }),
      });
      setEditOpen(false);
      load();
    } catch (err) {
      setEditError(errorMsg(err));
    } finally {
      setSaving(false);
    }
  };

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    apiFetch<HistoryPayload>(`/api/v1/customers/${id}/history`)
      .then((res) => setData(res))
      .catch((e) => setError(errorMsg(e)))
      .finally(() => setLoading(false));
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const toggleStatus = async () => {
    if (!data) return;
    const action = data.customer.status === 'ACTIVE' ? 'deactivate' : 'reactivate';
    const label = action === 'deactivate' ? 'desactivar' : 'reactivar';
    if (!window.confirm(`¿Confirmas ${label} a ${data.customer.full_name}?`)) return;
    setToggling(true);
    try {
      await apiFetch(`/api/v1/customers/${data.customer.id}/${action}`, { method: 'POST' });
      load();
    } catch (e) {
      setError(errorMsg(e));
    } finally {
      setToggling(false);
    }
  };

  if (loading) return <Spinner />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data) return null;

  const { customer } = data;
  const isTrainer = user?.role === 'TRAINER';
  const tabs: Array<{ id: Tab; label: string }> = isTrainer
    ? [{ id: 'routines', label: `Rutinas (${data.routines.length})` }]
    : [
        { id: 'memberships', label: `Membresías (${data.memberships.length})` },
        { id: 'payments', label: `Pagos (${data.payments.length})` },
        { id: 'attendance', label: `Asistencias (${data.attendance.length})` },
        { id: 'routines', label: `Rutinas (${data.routines.length})` },
      ];

  return (
    <div className="space-y-4">
      <Link to="/customers" className="inline-flex items-center gap-1.5 text-xs font-medium text-[var(--fg-muted)] hover:text-[var(--fg)]">
        <ArrowLeft className="h-3.5 w-3.5" />
        Volver a clientes
      </Link>

      <div className={`${cardCls} flex flex-wrap items-start justify-between gap-4 p-5`}>
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-semibold">{customer.full_name}</h1>
            <StatusBadge status={customer.status} />
            {customer.current_membership && (
              <StatusBadge
                status={customer.current_membership.effective_status}
                remainingDays={customer.current_membership.remaining_days}
              />
            )}
          </div>
          <p className="text-xs text-[var(--fg-muted)] tabular-nums">
            {customer.internal_code} · Doc: {customer.document_number} · Tel: {customer.phone}
            {customer.email ? ` · ${customer.email}` : ''}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {hasPermission('customers:update') && (
            <button type="button" onClick={openEdit} className={btnSecondary}>
              <Pencil className="h-3.5 w-3.5" />
              Editar
            </button>
          )}
          {!isTrainer && (
            <>
              <Link to={`/attendance?customer=${customer.id}`} className={btnSecondary}>
                Check-in
              </Link>
              <Link to={`/memberships?assign=${customer.id}`} className={btnPrimary}>
                Renovar / Cobrar
              </Link>
            </>
          )}
          {hasPermission('customers:deactivate') && (
            <button type="button" onClick={toggleStatus} disabled={toggling} className={btnSecondary}>
              {customer.status === 'ACTIVE' ? 'Desactivar' : 'Reactivar'}
            </button>
          )}
        </div>
      </div>

      <div className="flex gap-1 overflow-x-auto border-b border-[var(--border)]">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`whitespace-nowrap border-b-2 px-3.5 py-2 text-sm font-medium transition ${
              tab === t.id
                ? 'border-slate-900 text-[var(--fg)]'
                : 'border-transparent text-[var(--fg-muted)] hover:text-[var(--fg)]'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'memberships' && (
        data.memberships.length === 0 ? (
          <EmptyState title="Sin membresías registradas" />
        ) : (
          <div className={`${cardCls} overflow-x-auto`}>
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[var(--border)] bg-slate-50 text-xs text-[var(--fg-muted)]">
                <tr>
                  <th className="px-4 py-2.5">Plan</th>
                  <th className="px-4 py-2.5">Vigencia</th>
                  <th className="px-4 py-2.5">Valor</th>
                  <th className="px-4 py-2.5">Estado</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {data.memberships.map((m) => (
                  <tr key={m.id}>
                    <td className="px-4 py-2.5 font-medium">{m.plan_name_snapshot}</td>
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
        )
      )}

      {tab === 'payments' && (
        data.payments.length === 0 ? (
          <EmptyState title="Sin pagos registrados" />
        ) : (
          <div className={`${cardCls} overflow-x-auto`}>
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[var(--border)] bg-slate-50 text-xs text-[var(--fg-muted)]">
                <tr>
                  <th className="px-4 py-2.5">Comprobante</th>
                  <th className="px-4 py-2.5">Concepto</th>
                  <th className="px-4 py-2.5">Método</th>
                  <th className="px-4 py-2.5">Valor</th>
                  <th className="px-4 py-2.5">Estado</th>
                  <th className="px-4 py-2.5"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {data.payments.map((p) => (
                  <tr key={p.id}>
                    <td className="px-4 py-2.5 font-mono text-xs">{p.receipt_number ?? '—'}</td>
                    <td className="px-4 py-2.5">
                      <div>{p.concept}</div>
                      <div className="text-[11px] text-[var(--fg-muted)] tabular-nums">{fmtDateTime(p.paid_at)}</div>
                    </td>
                    <td className="px-4 py-2.5">{PAYMENT_METHOD_LABEL[p.payment_method] ?? p.payment_method}</td>
                    <td className="px-4 py-2.5 font-medium tabular-nums">{fmtMoney(p.amount)}</td>
                    <td className="px-4 py-2.5"><StatusBadge status={p.status} /></td>
                    <td className="px-4 py-2.5 text-right">
                      <button type="button" onClick={() => setReceiptPaymentId(p.id)} className={btnSecondary}>
                        <Printer className="h-3.5 w-3.5" />
                        Ticket
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      )}

      {tab === 'attendance' && (
        data.attendance.length === 0 ? (
          <EmptyState title="Sin asistencias registradas" />
        ) : (
          <div className={`${cardCls} overflow-x-auto`}>
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[var(--border)] bg-slate-50 text-xs text-[var(--fg-muted)]">
                <tr>
                  <th className="px-4 py-2.5">Fecha</th>
                  <th className="px-4 py-2.5">Entrada</th>
                  <th className="px-4 py-2.5">Salida</th>
                  <th className="px-4 py-2.5">Excepción</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {data.attendance.map((a) => (
                  <tr key={a.id}>
                    <td className="px-4 py-2.5 tabular-nums">{fmtDate(a.attendance_date)}</td>
                    <td className="px-4 py-2.5 tabular-nums">{fmtDateTime(a.check_in_at)}</td>
                    <td className="px-4 py-2.5 tabular-nums">{fmtDateTime(a.check_out_at)}</td>
                    <td className="px-4 py-2.5 text-xs">
                      {a.is_exception ? (
                        <span className="text-[var(--status-expiring)] font-medium">Sí: {a.override_reason}</span>
                      ) : (
                        'No'
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      )}

      {tab === 'routines' && (
        data.routines.length === 0 ? (
          <EmptyState title="Sin rutinas asignadas" />
        ) : (
          <div className="space-y-2">
            {data.routines.map((r) => (
              <div key={r.id} className={`${cardCls} flex items-center justify-between p-4`}>
                <div>
                  <p className="text-sm font-medium">{r.routine_name ?? `Rutina #${r.id}`}</p>
                  <p className="text-xs text-[var(--fg-muted)] tabular-nums">
                    Desde {fmtDate(r.assigned_date)}{r.end_date ? ` hasta ${fmtDate(r.end_date)}` : ''}
                    {r.notes ? ` · ${r.notes}` : ''}
                  </p>
                </div>
                <StatusBadge status={r.is_active ? 'ACTIVE' : 'SUSPENDED'} />
              </div>
            ))}
          </div>
        )
      )}

      <Modal open={editOpen} title="Editar datos del cliente" onClose={() => setEditOpen(false)}>
        <form onSubmit={onSaveEdit} className="space-y-3">
          {editError && <ErrorBanner message={editError} />}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls} htmlFor="edit-first-name">Nombres *</label>
              <input
                id="edit-first-name"
                className={inputCls}
                required
                value={editForm.first_name}
                onChange={(e) => setEditForm({ ...editForm, first_name: e.target.value })}
              />
            </div>
            <div>
              <label className={labelCls} htmlFor="edit-last-name">Apellidos *</label>
              <input
                id="edit-last-name"
                className={inputCls}
                required
                value={editForm.last_name}
                onChange={(e) => setEditForm({ ...editForm, last_name: e.target.value })}
              />
            </div>
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls} htmlFor="edit-doc">Documento *</label>
              <input
                id="edit-doc"
                className={inputCls}
                required
                value={editForm.document_number}
                onChange={(e) => setEditForm({ ...editForm, document_number: e.target.value })}
              />
            </div>
            <div>
              <label className={labelCls} htmlFor="edit-phone">Teléfono *</label>
              <input
                id="edit-phone"
                className={inputCls}
                required
                value={editForm.phone}
                onChange={(e) => setEditForm({ ...editForm, phone: e.target.value })}
              />
            </div>
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls} htmlFor="edit-email">Correo electrónico</label>
              <input
                id="edit-email"
                type="email"
                className={inputCls}
                value={editForm.email}
                onChange={(e) => setEditForm({ ...editForm, email: e.target.value })}
              />
            </div>
            <div>
              <label className={labelCls} htmlFor="edit-birth-date">Fecha de nacimiento</label>
              <input
                id="edit-birth-date"
                type="date"
                className={inputCls}
                value={editForm.birth_date}
                onChange={(e) => setEditForm({ ...editForm, birth_date: e.target.value })}
              />
            </div>
          </div>
          <div>
            <label className={labelCls} htmlFor="edit-address">Dirección</label>
            <input
              id="edit-address"
              className={inputCls}
              value={editForm.address}
              onChange={(e) => setEditForm({ ...editForm, address: e.target.value })}
            />
          </div>
          <div>
            <label className={labelCls} htmlFor="edit-notes">Observaciones</label>
            <textarea
              id="edit-notes"
              rows={2}
              className={inputCls}
              value={editForm.notes}
              onChange={(e) => setEditForm({ ...editForm, notes: e.target.value })}
            />
          </div>
          <label className="flex items-center gap-2 text-xs text-[var(--fg-muted)]">
            <input
              type="checkbox"
              checked={editForm.data_consent}
              onChange={(e) => setEditForm({ ...editForm, data_consent: e.target.checked })}
            />
            Autoriza tratamiento de datos personales (Ley 1581 de 2012)
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setEditOpen(false)} className={btnSecondary}>
              Cancelar
            </button>
            <button type="submit" disabled={saving} className={btnPrimary}>
              {saving ? 'Guardando...' : 'Guardar cambios'}
            </button>
          </div>
        </form>
      </Modal>

      <ReceiptModal paymentId={receiptPaymentId} onClose={() => setReceiptPaymentId(null)} />
    </div>
  );
}
