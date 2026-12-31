import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Plus } from 'lucide-react';
import { apiFetch, type Paginated } from '../lib/api';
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
} from '../components/ui';
import type { CustomerItem } from './CustomersPage';

interface Exercise {
  id: number;
  name: string;
  muscle_group: string;
  description: string | null;
}

interface Routine {
  id: number;
  name: string;
  description: string | null;
  goal: string | null;
  items: Array<{
    id: number;
    exercise_name: string | null;
    muscle_group: string | null;
    sets: number;
    reps: string;
    rest_seconds: number;
  }>;
}

export function RoutinesPage() {
  const [exercises, setExercises] = useState<Exercise[]>([]);
  const [routines, setRoutines] = useState<Routine[]>([]);
  const [customers, setCustomers] = useState<CustomerItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [exOpen, setExOpen] = useState(false);
  const [exForm, setExForm] = useState({ name: '', muscle_group: '', description: '' });

  const [rtOpen, setRtOpen] = useState(false);
  const [rtForm, setRtForm] = useState({
    name: '',
    goal: '',
    exercise_id: '',
    sets: '3',
    reps: '12',
    rest_seconds: '60',
  });

  const [assignOpen, setAssignOpen] = useState(false);
  const [assignForm, setAssignForm] = useState({ customer_id: '', routine_id: '', notes: '' });

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    Promise.all([
      apiFetch<Exercise[]>('/api/v1/exercises'),
      apiFetch<Routine[]>('/api/v1/routines'),
      apiFetch<Paginated<CustomerItem>>('/api/v1/customers?status=ACTIVE&page_size=100'),
    ])
      .then(([e, r, c]) => {
        setExercises(e);
        setRoutines(r);
        setCustomers(c.items);
      })
      .catch((e) => setError(errorMsg(e)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const submitEx = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/v1/exercises', { method: 'POST', body: JSON.stringify(exForm) });
      setExOpen(false);
      setExForm({ name: '', muscle_group: '', description: '' });
      load();
    } catch (err) {
      setError(errorMsg(err));
    }
  };

  const submitRt = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/v1/routines', {
        method: 'POST',
        body: JSON.stringify({
          name: rtForm.name.trim(),
          goal: rtForm.goal.trim() || null,
          items: rtForm.exercise_id
            ? [
                {
                  exercise_id: Number(rtForm.exercise_id),
                  sort_order: 1,
                  sets: Number(rtForm.sets),
                  reps: rtForm.reps.trim(),
                  rest_seconds: Number(rtForm.rest_seconds),
                },
              ]
            : [],
        }),
      });
      setRtOpen(false);
      setRtForm({ name: '', goal: '', exercise_id: '', sets: '3', reps: '12', rest_seconds: '60' });
      load();
    } catch (err) {
      setError(errorMsg(err));
    }
  };

  const submitAssign = async (e: FormEvent) => {
    e.preventDefault();
    setNotice(null);
    try {
      await apiFetch(`/api/v1/customers/${assignForm.customer_id}/routines`, {
        method: 'POST',
        body: JSON.stringify({
          routine_id: Number(assignForm.routine_id),
          notes: assignForm.notes.trim() || null,
        }),
      });
      setAssignOpen(false);
      setAssignForm({ customer_id: '', routine_id: '', notes: '' });
      setNotice('Rutina asignada al cliente (historial previo conservado).');
    } catch (err) {
      setError(errorMsg(err));
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold tracking-tight">Rutinas y Ejercicios</h1>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => setExOpen(true)} className={btnSecondary}>
            <Plus className="h-4 w-4" />
            Ejercicio
          </button>
          <button type="button" onClick={() => setRtOpen(true)} className={btnSecondary}>
            <Plus className="h-4 w-4" />
            Rutina
          </button>
          <button type="button" onClick={() => setAssignOpen(true)} className={btnPrimary}>
            Asignar a cliente
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={load} />}
      {notice && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800">
          {notice}
        </div>
      )}
      {loading && <Spinner />}

      {!loading && (
        <div className="grid gap-4 lg:grid-cols-2">
          <section className="space-y-2.5">
            <h2 className="text-sm font-semibold">Plantillas de rutina ({routines.length})</h2>
            {routines.length === 0 ? (
              <EmptyState title="Sin rutinas creadas" />
            ) : (
              routines.map((r) => (
                <div key={r.id} className={`${cardCls} p-4`}>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="font-medium">{r.name}</p>
                      {r.goal && <p className="text-xs text-[var(--fg-muted)]">{r.goal}</p>}
                    </div>
                    <span className="text-xs text-[var(--fg-muted)]">{r.items.length} ejerc.</span>
                  </div>
                  {r.items.length > 0 && (
                    <ul className="mt-2 space-y-1 border-t border-[var(--border)] pt-2 text-xs text-[var(--fg-muted)]">
                      {r.items.map((it) => (
                        <li key={it.id} className="tabular-nums">
                          {it.exercise_name} — {it.sets}×{it.reps} ({it.rest_seconds}s)
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              ))
            )}
          </section>

          <section className="space-y-2.5">
            <h2 className="text-sm font-semibold">Catálogo de ejercicios ({exercises.length})</h2>
            {exercises.length === 0 ? (
              <EmptyState title="Sin ejercicios registrados" />
            ) : (
              <div className={`${cardCls} divide-y divide-[var(--border)]`}>
                {exercises.map((ex) => (
                  <div key={ex.id} className="flex items-center justify-between px-4 py-2.5 text-sm">
                    <span className="font-medium">{ex.name}</span>
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-[var(--fg-muted)]">
                      {ex.muscle_group}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      )}

      <Modal title="Nuevo ejercicio" open={exOpen} onClose={() => setExOpen(false)}>
        <form onSubmit={submitEx} className="space-y-3">
          <div>
            <label className={labelCls}>Nombre *</label>
            <input required value={exForm.name} onChange={(e) => setExForm({ ...exForm, name: e.target.value })} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>Grupo muscular *</label>
            <input required value={exForm.muscle_group} onChange={(e) => setExForm({ ...exForm, muscle_group: e.target.value })} className={inputCls} placeholder="Pecho, Pierna, Espalda…" />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setExOpen(false)} className={btnSecondary}>Cancelar</button>
            <button type="submit" className={btnPrimary}>Guardar</button>
          </div>
        </form>
      </Modal>

      <Modal title="Nueva rutina" open={rtOpen} onClose={() => setRtOpen(false)}>
        <form onSubmit={submitRt} className="space-y-3">
          <div>
            <label className={labelCls}>Nombre *</label>
            <input required value={rtForm.name} onChange={(e) => setRtForm({ ...rtForm, name: e.target.value })} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>Objetivo</label>
            <input value={rtForm.goal} onChange={(e) => setRtForm({ ...rtForm, goal: e.target.value })} className={inputCls} placeholder="Hipertrofia, Resistencia…" />
          </div>
          <div>
            <label className={labelCls}>Ejercicio inicial (opcional)</label>
            <select value={rtForm.exercise_id} onChange={(e) => setRtForm({ ...rtForm, exercise_id: e.target.value })} className={inputCls}>
              <option value="">Ninguno por ahora</option>
              {exercises.map((ex) => (
                <option key={ex.id} value={ex.id}>{ex.name} ({ex.muscle_group})</option>
              ))}
            </select>
          </div>
          {rtForm.exercise_id && (
            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className={labelCls}>Series</label>
                <input type="number" min={1} value={rtForm.sets} onChange={(e) => setRtForm({ ...rtForm, sets: e.target.value })} className={inputCls} />
              </div>
              <div>
                <label className={labelCls}>Reps</label>
                <input value={rtForm.reps} onChange={(e) => setRtForm({ ...rtForm, reps: e.target.value })} className={inputCls} />
              </div>
              <div>
                <label className={labelCls}>Descanso (s)</label>
                <input type="number" min={0} value={rtForm.rest_seconds} onChange={(e) => setRtForm({ ...rtForm, rest_seconds: e.target.value })} className={inputCls} />
              </div>
            </div>
          )}
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setRtOpen(false)} className={btnSecondary}>Cancelar</button>
            <button type="submit" className={btnPrimary}>Crear rutina</button>
          </div>
        </form>
      </Modal>

      <Modal title="Asignar rutina a cliente" open={assignOpen} onClose={() => setAssignOpen(false)}>
        <form onSubmit={submitAssign} className="space-y-3">
          <div>
            <label className={labelCls}>Cliente *</label>
            <select required value={assignForm.customer_id} onChange={(e) => setAssignForm({ ...assignForm, customer_id: e.target.value })} className={inputCls}>
              <option value="">Selecciona…</option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>{c.full_name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className={labelCls}>Rutina *</label>
            <select required value={assignForm.routine_id} onChange={(e) => setAssignForm({ ...assignForm, routine_id: e.target.value })} className={inputCls}>
              <option value="">Selecciona…</option>
              {routines.map((r) => (
                <option key={r.id} value={r.id}>{r.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className={labelCls}>Notas</label>
            <input value={assignForm.notes} onChange={(e) => setAssignForm({ ...assignForm, notes: e.target.value })} className={inputCls} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setAssignOpen(false)} className={btnSecondary}>Cancelar</button>
            <button type="submit" className={btnPrimary}>Asignar</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
