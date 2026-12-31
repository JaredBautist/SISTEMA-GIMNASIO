import { useState } from 'react';
import { Download } from 'lucide-react';
import { apiDownload } from '../lib/api';
import { useAuth } from '../lib/auth';
import { errorMsg, monthStartIso, todayIso } from '../lib/format';
import { btnPrimary, btnSecondary, cardCls, ErrorBanner, inputCls, labelCls } from '../components/ui';

const REPORT_TYPES = [
  { id: 'customers', label: 'Clientes' },
  { id: 'memberships', label: 'Membresías y vencimientos' },
  { id: 'payments', label: 'Pagos' },
  { id: 'attendance', label: 'Asistencia' },
  { id: 'visit-frequency', label: 'Frecuencia de visitas' },
  { id: 'finance', label: 'Finanzas y balance', adminOnly: true },
];

export function ReportsPage() {
  const { user } = useAuth();
  const [fromDate, setFromDate] = useState(monthStartIso());
  const [toDate, setToDate] = useState(todayIso());
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const visible = REPORT_TYPES.filter((r) => !r.adminOnly || user?.role === 'ADMIN');

  const download = async (type: string, format: 'csv' | 'pdf') => {
    setBusy(`${type}-${format}`);
    setError(null);
    try {
      const qs = `format=${format}&from_date=${fromDate}&to_date=${toDate}`;
      await apiDownload(`/api/v1/reports/${type}?${qs}`, `reporte_${type}.${format}`);
    } catch (e) {
      setError(errorMsg(e));
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold tracking-tight">Reportes y Exportación</h1>
      {error && <ErrorBanner message={error} />}

      <div className={`${cardCls} flex flex-wrap items-end gap-3 p-4`}>
        <div>
          <label className={labelCls}>Desde</label>
          <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} className={inputCls} />
        </div>
        <div>
          <label className={labelCls}>Hasta</label>
          <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} className={inputCls} />
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {visible.map((r) => (
          <div key={r.id} className={`${cardCls} flex flex-col justify-between gap-3 p-4`}>
            <p className="text-sm font-semibold">{r.label}</p>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={busy !== null}
                onClick={() => void download(r.id, 'csv')}
                className={`${btnSecondary} flex-1`}
              >
                <Download className="h-3.5 w-3.5" />
                CSV
              </button>
              <button
                type="button"
                disabled={busy !== null}
                onClick={() => void download(r.id, 'pdf')}
                className={`${btnPrimary} flex-1`}
              >
                <Download className="h-3.5 w-3.5" />
                PDF
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
