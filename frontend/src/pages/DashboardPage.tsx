import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiFetch } from '../lib/api';
import { errorMsg, fmtDateTime, fmtMoney, PAYMENT_METHOD_LABEL } from '../lib/format';
import { cardCls, ErrorBanner, Spinner, StatusBadge } from '../components/ui';

interface DashboardSummary {
  reference_date: string;
  timezone: string;
  kpis: {
    total_customers: number;
    active_memberships: number;
    expiring_soon_memberships: number;
    expired_memberships: number;
    today_income: string;
    today_checkins: number;
    period_checkins: number;
    period_income: string | null;
    period_expenses: string | null;
    net_balance: string | null;
  };
  recent_payments: Array<{
    id: number;
    customer_id: number;
    customer_name: string;
    concept: string;
    amount: string;
    payment_method: string;
    paid_at: string;
    receipt_number: string | null;
  }>;
  recent_attendance: Array<{
    id: number;
    customer_id: number;
    customer_name: string;
    check_in_at: string;
    check_out_at: string | null;
    is_exception: boolean;
  }>;
}

export function DashboardPage() {
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    apiFetch<DashboardSummary>('/api/v1/dashboard/summary')
      .then((res) => setData(res))
      .catch((e) => setError(errorMsg(e)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <Spinner />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data) return null;

  const { kpis } = data;
  const statCards = [
    { label: 'Clientes totales', value: String(kpis.total_customers) },
    { label: 'Membresías activas', value: String(kpis.active_memberships), tone: 'text-[var(--status-active)]' },
    { label: 'Por vencer', value: String(kpis.expiring_soon_memberships), tone: 'text-[var(--status-expiring)]' },
    { label: 'Vencidas', value: String(kpis.expired_memberships), tone: 'text-[var(--status-expired)]' },
    { label: 'Ingresos hoy', value: fmtMoney(kpis.today_income) },
    { label: 'Check-ins hoy', value: String(kpis.today_checkins) },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Dashboard</h1>
          <p className="text-xs text-[var(--fg-muted)] tabular-nums">
            Fecha operativa: {data.reference_date} ({data.timezone})
          </p>
        </div>
        <Link to="/attendance" className="rounded-lg bg-slate-900 px-3.5 py-2 text-sm font-medium text-white hover:opacity-90">
          Ir a Recepción / Check-in
        </Link>
      </div>

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {statCards.map((s) => (
          <div key={s.label} className={`${cardCls} p-4`}>
            <p className="text-xs font-medium text-[var(--fg-muted)]">{s.label}</p>
            <p className={`mt-1 text-2xl font-semibold tabular-nums ${s.tone ?? 'text-[var(--fg)]'}`}>
              {s.value}
            </p>
          </div>
        ))}
      </section>

      {kpis.net_balance !== null && (
        <section className="grid gap-3 sm:grid-cols-3">
          <div className={`${cardCls} p-4`}>
            <p className="text-xs text-[var(--fg-muted)]">Ingresos del mes</p>
            <p className="mt-1 text-xl font-semibold text-[var(--status-active)] tabular-nums">
              {fmtMoney(kpis.period_income)}
            </p>
          </div>
          <div className={`${cardCls} p-4`}>
            <p className="text-xs text-[var(--fg-muted)]">Egresos del mes</p>
            <p className="mt-1 text-xl font-semibold text-[var(--status-expired)] tabular-nums">
              {fmtMoney(kpis.period_expenses)}
            </p>
          </div>
          <div className={`${cardCls} p-4`}>
            <p className="text-xs text-[var(--fg-muted)]">Balance neto del mes</p>
            <p className="mt-1 text-xl font-semibold tabular-nums">{fmtMoney(kpis.net_balance)}</p>
          </div>
        </section>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <section className={`${cardCls} overflow-hidden`}>
          <div className="flex items-center justify-between border-b border-[var(--border)] px-4 py-3">
            <h2 className="text-sm font-semibold">Últimos pagos</h2>
            <Link to="/payments" className="text-xs font-medium text-[var(--fg-muted)] hover:text-[var(--fg)]">
              Ver todos
            </Link>
          </div>
          {data.recent_payments.length === 0 ? (
            <p className="px-4 py-6 text-center text-xs text-[var(--fg-muted)]">Sin pagos recientes.</p>
          ) : (
            <ul className="divide-y divide-[var(--border)] text-sm">
              {data.recent_payments.map((p) => (
                <li key={p.id} className="flex items-center justify-between gap-3 px-4 py-2.5">
                  <div className="min-w-0">
                    <Link to={`/customers/${p.customer_id}`} className="font-medium hover:underline">
                      {p.customer_name}
                    </Link>
                    <p className="truncate text-xs text-[var(--fg-muted)]">
                      {p.concept} · {PAYMENT_METHOD_LABEL[p.payment_method] ?? p.payment_method}
                    </p>
                  </div>
                  <span className="shrink-0 font-medium tabular-nums">{fmtMoney(p.amount)}</span>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className={`${cardCls} overflow-hidden`}>
          <div className="flex items-center justify-between border-b border-[var(--border)] px-4 py-3">
            <h2 className="text-sm font-semibold">Últimas entradas</h2>
            <Link to="/attendance" className="text-xs font-medium text-[var(--fg-muted)] hover:text-[var(--fg)]">
              Ver asistencia
            </Link>
          </div>
          {data.recent_attendance.length === 0 ? (
            <p className="px-4 py-6 text-center text-xs text-[var(--fg-muted)]">Sin entradas recientes.</p>
          ) : (
            <ul className="divide-y divide-[var(--border)] text-sm">
              {data.recent_attendance.map((a) => (
                <li key={a.id} className="flex items-center justify-between gap-3 px-4 py-2.5">
                  <div className="min-w-0">
                    <Link to={`/customers/${a.customer_id}`} className="font-medium hover:underline">
                      {a.customer_name}
                    </Link>
                    <p className="text-xs text-[var(--fg-muted)] tabular-nums">
                      {fmtDateTime(a.check_in_at)}
                    </p>
                  </div>
                  {a.is_exception ? (
                    <StatusBadge status="EXPIRING_SOON" />
                  ) : (
                    <StatusBadge status={a.check_out_at ? 'SUSPENDED' : 'ACTIVE'} />
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
