import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { Pencil, Plus, Search } from 'lucide-react';
import { apiFetch, type Paginated } from '../lib/api';
import { useAuth } from '../lib/auth';
import { errorMsg } from '../lib/format';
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

export interface CustomerItem {
  id: number;
  internal_code: string;
  first_name: string;
  last_name: string;
  full_name: string;
  document_number: string;
  phone: string;
  email: string | null;
  birth_date: string | null;
  address: string | null;
  notes: string | null;
  data_consent: boolean;
  status: string;
  current_membership: {
    id: number;
    plan_name_snapshot: string;
    end_date: string;
    effective_status: string;
    remaining_days: number;
  } | null;
}

const emptyForm = {
  first_name: '',
  last_name: '',
  document_number: '',
  phone: '',
  email: '',
  birth_date: '',
  address: '',
  notes: '',
  data_consent: true,
};

export function CustomersPage() {
  const { hasPermission } = useAuth();
  const canCreate = hasPermission('customers:create');
  const canUpdate = hasPermission('customers:update');
  const [items, setItems] = useState<CustomerItem[]>([]);
  const [total, setTotal] = useState(0);
  const [q, setQ] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState(emptyForm);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const openCreate = () => {
    setEditingId(null);
    setForm(emptyForm);
    setFormError(null);
    setModalOpen(true);
  };

  const openEdit = (c: CustomerItem) => {
    setEditingId(c.id);
    setForm({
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
    setFormError(null);
    setModalOpen(true);
  };

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({ page_size: '50' });
    if (q.trim()) params.set('q', q.trim());
    if (statusFilter) params.set('status', statusFilter);
    apiFetch<Paginated<CustomerItem>>(`/api/v1/customers?${params}`)
      .then((res) => {
        setItems(res.items);
        setTotal(res.total);
      })
      .catch((e) => setError(errorMsg(e)))
      .finally(() => setLoading(false));
  }, [q, statusFilter]);

  useEffect(() => {
    const t = setTimeout(load, 180);
    return () => clearTimeout(t);
  }, [load]);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      const payload = {
        first_name: form.first_name.trim(),
        last_name: form.last_name.trim(),
        document_number: form.document_number.trim(),
        phone: form.phone.trim(),
        email: form.email.trim() || null,
        birth_date: form.birth_date || null,
        address: form.address.trim() || null,
        notes: form.notes.trim() || null,
        data_consent: form.data_consent,
      };
      if (editingId !== null) {
        await apiFetch(`/api/v1/customers/${editingId}`, {
          method: 'PATCH',
          body: JSON.stringify(payload),
        });
      } else {
        await apiFetch('/api/v1/customers', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
      }
      setModalOpen(false);
      setEditingId(null);
      setForm(emptyForm);
      load();
    } catch (err) {
      setFormError(errorMsg(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Clientes</h1>
          <p className="text-xs text-[var(--fg-muted)] tabular-nums">{total} registrados</p>
        </div>
        {canCreate && (
          <button type="button" onClick={openCreate} className={btnPrimary}>
            <Plus className="h-4 w-4" />
            Nuevo cliente
          </button>
        )}
      </div>

      <div className="flex flex-wrap gap-2">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--fg-muted)]" />
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Buscar por nombre, documento o teléfono…"
            className={`${inputCls} pl-9`}
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className={`${inputCls} w-auto`}
        >
          <option value="">Todos los estados</option>
          <option value="ACTIVE">Activos</option>
          <option value="INACTIVE">Inactivos</option>
        </select>
      </div>

      {error && <ErrorBanner message={error} onRetry={load} />}
      {loading && <Spinner />}
      {!loading && !error && items.length === 0 && (
        <EmptyState
          title="No se encontraron clientes"
          description="Ajusta la búsqueda o registra un nuevo cliente."
          action={
            canCreate && (
              <button type="button" onClick={() => setModalOpen(true)} className={btnSecondary}>
                + Nuevo cliente
              </button>
            )
          }
        />
      )}

      {!loading && items.length > 0 && (
        <div className={`${cardCls} overflow-x-auto`}>
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[var(--border)] bg-slate-50 text-xs font-medium text-[var(--fg-muted)]">
              <tr>
                <th className="px-4 py-2.5">Cliente</th>
                <th className="px-4 py-2.5">Documento</th>
                <th className="px-4 py-2.5">Teléfono</th>
                <th className="px-4 py-2.5">Membresía</th>
                <th className="px-4 py-2.5">Estado</th>
                {canUpdate && <th className="px-4 py-2.5 text-right">Acciones</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {items.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50/70">
                  <td className="px-4 py-2.5 font-medium">
                    <Link to={`/customers/${c.id}`} className="hover:underline">
                      {c.full_name}
                    </Link>
                    <div className="text-[11px] font-normal text-[var(--fg-muted)]">{c.internal_code}</div>
                  </td>
                  <td className="px-4 py-2.5 tabular-nums">{c.document_number}</td>
                  <td className="px-4 py-2.5 tabular-nums">{c.phone}</td>
                  <td className="px-4 py-2.5">
                    {c.current_membership ? (
                      <div className="flex flex-col gap-0.5">
                        <StatusBadge
                          status={c.current_membership.effective_status}
                          remainingDays={c.current_membership.remaining_days}
                        />
                        <span className="text-[11px] text-[var(--fg-muted)]">
                          {c.current_membership.plan_name_snapshot}
                        </span>
                      </div>
                    ) : (
                      <StatusBadge status="NONE" />
                    )}
                  </td>
                  <td className="px-4 py-2.5">
                    <StatusBadge status={c.status} />
                  </td>
                  {canUpdate && (
                    <td className="px-4 py-2.5 text-right">
                      <button type="button" onClick={() => openEdit(c)} className={btnSecondary}>
                        <Pencil className="h-3.5 w-3.5" />
                        Editar
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Modal
        title={editingId !== null ? 'Editar cliente' : 'Nuevo cliente'}
        open={modalOpen}
        onClose={() => setModalOpen(false)}
      >
        <form onSubmit={onSubmit} className="space-y-3">
          {formError && <ErrorBanner message={formError} />}
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Nombres *</label>
              <input
                required
                value={form.first_name}
                onChange={(e) => setForm({ ...form, first_name: e.target.value })}
                className={inputCls}
              />
            </div>
            <div>
              <label className={labelCls}>Apellidos *</label>
              <input
                required
                value={form.last_name}
                onChange={(e) => setForm({ ...form, last_name: e.target.value })}
                className={inputCls}
              />
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Documento *</label>
              <input
                required
                value={form.document_number}
                onChange={(e) => setForm({ ...form, document_number: e.target.value })}
                className={inputCls}
              />
            </div>
            <div>
              <label className={labelCls}>Teléfono *</label>
              <input
                required
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className={inputCls}
              />
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Correo</label>
              <input
                type="email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className={inputCls}
              />
            </div>
            <div>
              <label className={labelCls}>Dirección</label>
              <input
                value={form.address}
                onChange={(e) => setForm({ ...form, address: e.target.value })}
                className={inputCls}
              />
            </div>
          </div>
          <div>
            <label className={labelCls}>Notas</label>
            <textarea
              rows={2}
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              className={inputCls}
            />
          </div>
          <label className="flex items-center gap-2 text-xs text-[var(--fg-muted)]">
            <input
              type="checkbox"
              checked={form.data_consent}
              onChange={(e) => setForm({ ...form, data_consent: e.target.checked })}
            />
            Autorización de tratamiento de datos personales (Ley 1581/2012)
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className={btnSecondary}>
              Cancelar
            </button>
            <button type="submit" disabled={saving} className={btnPrimary}>
              {saving ? 'Guardando…' : editingId !== null ? 'Guardar cambios' : 'Crear cliente'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
