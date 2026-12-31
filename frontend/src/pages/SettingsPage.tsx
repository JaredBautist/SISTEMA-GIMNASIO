import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Plus } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { errorMsg } from '../lib/format';
import {
  btnPrimary,
  btnSecondary,
  cardCls,
  ErrorBanner,
  inputCls,
  labelCls,
  Modal,
  Spinner,
  StatusBadge,
} from '../components/ui';

interface GymSettings {
  gym_name: string;
  tax_id: string | null;
  phone: string | null;
  address: string | null;
  timezone: string;
  expiring_soon_days: number;
  printer_mode: 'BROWSER_PRINT' | 'ESCPOS_NETWORK' | 'ESCPOS_USB';
  printer_width_mm: 58 | 80;
  printer_host: string | null;
  printer_port: number | null;
}

interface UserItem {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: string;
  role_name: string;
  is_active: boolean;
}

export function SettingsPage() {
  const [cfg, setCfg] = useState<GymSettings | null>(null);
  const [users, setUsers] = useState<UserItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [userOpen, setUserOpen] = useState(false);
  const [uForm, setUForm] = useState({
    username: '',
    email: '',
    full_name: '',
    password: '',
    role_code: 'RECEPTIONIST',
  });

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    Promise.all([
      apiFetch<GymSettings>('/api/v1/settings'),
      apiFetch<UserItem[]>('/api/v1/users'),
    ])
      .then(([s, u]) => {
        setCfg(s);
        setUsers(u);
      })
      .catch((e) => setError(errorMsg(e)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const saveSettings = async (e: FormEvent) => {
    e.preventDefault();
    if (!cfg) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await apiFetch<GymSettings>('/api/v1/settings', {
        method: 'PATCH',
        body: JSON.stringify(cfg),
      });
      setCfg(updated);
      setNotice('Configuración guardada.');
    } catch (err) {
      setError(errorMsg(err));
    } finally {
      setSaving(false);
    }
  };

  const createUser = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/v1/users', { method: 'POST', body: JSON.stringify(uForm) });
      setUserOpen(false);
      setUForm({ username: '', email: '', full_name: '', password: '', role_code: 'RECEPTIONIST' });
      load();
    } catch (err) {
      setError(errorMsg(err));
    }
  };

  if (loading) return <Spinner />;
  if (error && !cfg) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-5">
      <h1 className="text-xl font-semibold tracking-tight">Configuración y Usuarios</h1>
      {error && <ErrorBanner message={error} />}
      {notice && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800">
          {notice}
        </div>
      )}

      {cfg && (
        <form onSubmit={saveSettings} className={`${cardCls} space-y-4 p-5`}>
          <h2 className="text-sm font-semibold">Datos del gimnasio e impresora térmica</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Nombre del gimnasio</label>
              <input value={cfg.gym_name} onChange={(e) => setCfg({ ...cfg, gym_name: e.target.value })} className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>NIT / Identificación</label>
              <input value={cfg.tax_id ?? ''} onChange={(e) => setCfg({ ...cfg, tax_id: e.target.value || null })} className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Teléfono</label>
              <input value={cfg.phone ?? ''} onChange={(e) => setCfg({ ...cfg, phone: e.target.value || null })} className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Dirección</label>
              <input value={cfg.address ?? ''} onChange={(e) => setCfg({ ...cfg, address: e.target.value || null })} className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Días de alerta "Por vencer"</label>
              <input
                type="number"
                min={0}
                max={60}
                value={cfg.expiring_soon_days}
                onChange={(e) => setCfg({ ...cfg, expiring_soon_days: Number(e.target.value) })}
                className={inputCls}
              />
            </div>
            <div>
              <label className={labelCls}>Modo de impresión</label>
              <select
                value={cfg.printer_mode}
                onChange={(e) => setCfg({ ...cfg, printer_mode: e.target.value as GymSettings['printer_mode'] })}
                className={inputCls}
              >
                <option value="BROWSER_PRINT">Navegador (58mm/80mm)</option>
                <option value="ESCPOS_NETWORK">ESC/POS Red</option>
                <option value="ESCPOS_USB">ESC/POS USB</option>
              </select>
            </div>
            <div>
              <label className={labelCls}>Ancho de ticket</label>
              <select
                value={cfg.printer_width_mm}
                onChange={(e) => setCfg({ ...cfg, printer_width_mm: Number(e.target.value) as 58 | 80 })}
                className={inputCls}
              >
                <option value={80}>80mm</option>
                <option value={58}>58mm</option>
              </select>
            </div>
            <div>
              <label className={labelCls}>Zona horaria</label>
              <input value={cfg.timezone} onChange={(e) => setCfg({ ...cfg, timezone: e.target.value })} className={inputCls} />
            </div>
          </div>
          <button type="submit" disabled={saving} className={btnPrimary}>
            {saving ? 'Guardando…' : 'Guardar configuración'}
          </button>
        </form>
      )}

      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold">Usuarios del sistema ({users.length})</h2>
          <button type="button" onClick={() => setUserOpen(true)} className={btnSecondary}>
            <Plus className="h-4 w-4" />
            Nuevo usuario
          </button>
        </div>
        <div className={`${cardCls} overflow-x-auto`}>
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[var(--border)] bg-slate-50 text-xs text-[var(--fg-muted)]">
              <tr>
                <th className="px-4 py-2.5">Usuario</th>
                <th className="px-4 py-2.5">Correo</th>
                <th className="px-4 py-2.5">Rol</th>
                <th className="px-4 py-2.5">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-2.5">
                    <p className="font-medium">{u.full_name}</p>
                    <p className="text-xs text-[var(--fg-muted)]">@{u.username}</p>
                  </td>
                  <td className="px-4 py-2.5">{u.email}</td>
                  <td className="px-4 py-2.5">{u.role_name}</td>
                  <td className="px-4 py-2.5"><StatusBadge status={u.is_active ? 'ACTIVE' : 'INACTIVE'} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <Modal title="Nuevo usuario" open={userOpen} onClose={() => setUserOpen(false)}>
        <form onSubmit={createUser} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Usuario *</label>
              <input required minLength={3} value={uForm.username} onChange={(e) => setUForm({ ...uForm, username: e.target.value })} className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Rol *</label>
              <select value={uForm.role_code} onChange={(e) => setUForm({ ...uForm, role_code: e.target.value })} className={inputCls}>
                <option value="RECEPTIONIST">Recepcionista</option>
                <option value="TRAINER">Entrenador</option>
                <option value="ADMIN">Administrador</option>
              </select>
            </div>
          </div>
          <div>
            <label className={labelCls}>Nombre completo *</label>
            <input required value={uForm.full_name} onChange={(e) => setUForm({ ...uForm, full_name: e.target.value })} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>Correo *</label>
            <input required type="email" value={uForm.email} onChange={(e) => setUForm({ ...uForm, email: e.target.value })} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>Contraseña (mín. 8 caracteres) *</label>
            <input required minLength={8} type="password" value={uForm.password} onChange={(e) => setUForm({ ...uForm, password: e.target.value })} className={inputCls} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setUserOpen(false)} className={btnSecondary}>Cancelar</button>
            <button type="submit" className={btnPrimary}>Crear usuario</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
