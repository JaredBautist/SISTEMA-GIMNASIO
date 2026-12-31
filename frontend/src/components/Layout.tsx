import { useEffect, useRef, useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  ClipboardCheck,
  Users,
  IdCard,
  CreditCard,
  ShieldCheck,
  Dumbbell,
  Wallet,
  Calculator,
  FileBarChart2,
  Settings,
  LogOut,
  Menu,
  Search,
  X,
} from 'lucide-react';
import { useAuth } from '../lib/auth';
import { apiFetch, type Paginated } from '../lib/api';
import { StatusBadge } from './ui';

interface QuickCustomer {
  id: number;
  full_name: string;
  document_number: string;
  phone: string;
  status: string;
  current_membership: {
    effective_status: string;
    remaining_days: number;
  } | null;
}

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard, roles: ['ADMIN', 'RECEPTIONIST'] },
  { to: '/attendance', label: 'Asistencia', icon: ClipboardCheck, roles: ['ADMIN', 'RECEPTIONIST'] },
  { to: '/customers', label: 'Clientes', icon: Users, roles: ['ADMIN', 'RECEPTIONIST', 'TRAINER'] },
  { to: '/memberships', label: 'Membresías', icon: IdCard, roles: ['ADMIN', 'RECEPTIONIST'] },
  { to: '/payments', label: 'Pagos', icon: CreditCard, roles: ['ADMIN', 'RECEPTIONIST'] },
  { to: '/payment-validation', label: 'Validar Pagos', icon: ShieldCheck, roles: ['ADMIN', 'RECEPTIONIST'] },
  { to: '/routines', label: 'Rutinas', icon: Dumbbell, roles: ['ADMIN', 'TRAINER'] },
  { to: '/finance', label: 'Finanzas', icon: Wallet, roles: ['ADMIN'] },
  { to: '/cash-closings', label: 'Cierres de Caja', icon: Calculator, roles: ['ADMIN'] },
  { to: '/reports', label: 'Reportes', icon: FileBarChart2, roles: ['ADMIN', 'RECEPTIONIST'] },
  { to: '/settings', label: 'Configuración', icon: Settings, roles: ['ADMIN'] },
];

export function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [drawerOpen, setDrawerOpen] = useState(false);

  const canQuickSearch = user?.role === 'ADMIN' || user?.role === 'RECEPTIONIST';
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<QuickCustomer[]>([]);
  const [searchOpen, setSearchOpen] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!canQuickSearch) return;
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const typing = target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName);
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        inputRef.current?.focus();
        setSearchOpen(true);
      } else if (e.key === '/' && !typing) {
        e.preventDefault();
        inputRef.current?.focus();
        setSearchOpen(true);
      } else if (e.key === 'Escape') {
        setSearchOpen(false);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [canQuickSearch]);

  useEffect(() => {
    if (!canQuickSearch || query.trim().length < 2) {
      setResults([]);
      return;
    }
    const timer = setTimeout(() => {
      apiFetch<Paginated<QuickCustomer>>(
        `/api/v1/customers?q=${encodeURIComponent(query.trim())}&page_size=6`,
      )
        .then((res) => setResults(res.items))
        .catch(() => setResults([]));
    }, 180);
    return () => clearTimeout(timer);
  }, [query, canQuickSearch]);

  const items = NAV_ITEMS.filter((i) => user && i.roles.includes(user.role));

  const goQuick = (path: string) => {
    setSearchOpen(false);
    setQuery('');
    navigate(path);
  };

  const sidebarContent = (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-[var(--border)] px-4 py-3.5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--accent)] text-[var(--accent-fg)]">
            <Dumbbell className="h-4 w-4" />
          </div>
          <span className="text-sm font-semibold tracking-tight">Sistema Gimnasio</span>
        </div>
        <button
          type="button"
          onClick={() => setDrawerOpen(false)}
          className="rounded-md p-1 text-[var(--fg-muted)] lg:hidden"
          aria-label="Cerrar menú"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <nav className="flex-1 space-y-0.5 overflow-y-auto p-3">
        {items.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            onClick={() => setDrawerOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
                isActive
                  ? 'bg-slate-900 text-white'
                  : 'text-[var(--fg-muted)] hover:bg-slate-100 hover:text-[var(--fg)]'
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-[var(--border)] p-3">
        <div className="mb-2 px-2">
          <p className="truncate text-xs font-medium text-[var(--fg)]">{user?.full_name}</p>
          <p className="text-[11px] text-[var(--fg-muted)]">{user?.role_name}</p>
        </div>
        <button
          type="button"
          onClick={() => void logout().then(() => navigate('/login'))}
          className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium text-[var(--fg-muted)] transition hover:bg-slate-100 hover:text-[var(--fg)]"
        >
          <LogOut className="h-4 w-4" />
          Cerrar sesión
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-dvh bg-[var(--bg)]">
      {/* Sidebar desktop */}
      <aside className="hidden w-60 shrink-0 border-r border-[var(--border)] bg-[var(--surface)] lg:block">
        <div className="sticky top-0 h-dvh">{sidebarContent}</div>
      </aside>

      {/* Drawer móvil */}
      {drawerOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden" onClick={() => setDrawerOpen(false)}>
          <div className="fixed inset-0 bg-slate-900/40" />
          <aside
            className="relative z-10 h-full w-64 bg-[var(--surface)] shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            {sidebarContent}
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b border-[var(--border)] bg-[var(--surface)]/95 px-4 backdrop-blur-xs">
          <button
            type="button"
            onClick={() => setDrawerOpen(true)}
            className="rounded-lg p-1.5 text-[var(--fg-muted)] hover:bg-slate-100 lg:hidden"
            aria-label="Abrir menú"
          >
            <Menu className="h-5 w-5" />
          </button>

          {canQuickSearch ? (
            <div className="relative flex-1 max-w-md">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--fg-muted)]" />
              <input
                ref={inputRef}
                type="search"
                value={query}
                onFocus={() => setSearchOpen(true)}
                onChange={(e) => {
                  setQuery(e.target.value);
                  setSearchOpen(true);
                }}
                placeholder="Buscar cliente… (Ctrl+K)"
                className="w-full rounded-lg border border-[var(--border)] bg-slate-50 py-1.5 pl-9 pr-3 text-sm outline-none transition focus:border-slate-900 focus:bg-white"
              />
              {searchOpen && query.trim().length >= 2 && (
                <div className="absolute left-0 right-0 top-full mt-1.5 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-1.5 shadow-lg">
                  {results.length === 0 ? (
                    <p className="px-3 py-2 text-xs text-[var(--fg-muted)]">Sin coincidencias.</p>
                  ) : (
                    results.map((c) => (
                      <div
                        key={c.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg px-3 py-2 hover:bg-slate-50"
                      >
                        <button
                          type="button"
                          onClick={() => goQuick(`/customers/${c.id}`)}
                          className="min-w-0 flex-1 text-left"
                        >
                          <p className="truncate text-sm font-medium">{c.full_name}</p>
                          <p className="text-xs text-[var(--fg-muted)] tabular-nums">
                            {c.document_number} · {c.phone}
                          </p>
                        </button>
                        <div className="flex items-center gap-1.5">
                          <StatusBadge
                            status={c.current_membership?.effective_status ?? 'NONE'}
                            remainingDays={c.current_membership?.remaining_days}
                          />
                          <button
                            type="button"
                            onClick={() => goQuick(`/attendance?customer=${c.id}`)}
                            className="rounded-md bg-slate-900 px-2 py-1 text-[11px] font-medium text-white hover:opacity-90"
                          >
                            Entrada
                          </button>
                          <button
                            type="button"
                            onClick={() => goQuick(`/memberships?assign=${c.id}`)}
                            className="rounded-md border border-[var(--border)] bg-white px-2 py-1 text-[11px] font-medium hover:bg-slate-100"
                          >
                            Cobrar
                          </button>
                        </div>
                      </div>
                    ))
                  )}
                  <button
                    type="button"
                    onClick={() => setSearchOpen(false)}
                    className="mt-1 w-full rounded-md py-1 text-center text-[11px] text-[var(--fg-muted)] hover:bg-slate-50"
                  >
                    Cerrar (Esc)
                  </button>
                </div>
              )}
            </div>
          ) : (
            <div className="flex-1" />
          )}
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 p-4 md:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
