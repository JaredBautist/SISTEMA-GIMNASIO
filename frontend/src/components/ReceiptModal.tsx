import { useEffect, useState } from 'react';
import { Printer, FileText } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { errorMsg } from '../lib/format';
import { btnPrimary, btnSecondary, ErrorBanner, Modal, Spinner } from './ui';

interface ReceiptData {
  payment_id: number;
  receipt_number: string;
  print_status: string;
  printer_width_mm: number;
  text_ticket: string;
  html_ticket: string;
}

export function ReceiptModal({
  paymentId,
  onClose,
}: {
  paymentId: number | null;
  onClose: () => void;
}) {
  const [data, setData] = useState<ReceiptData | null>(null);
  const [width, setWidth] = useState<58 | 80>(80);
  const [loading, setLoading] = useState(false);
  const [printing, setPrinting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!paymentId) return;
    setLoading(true);
    setError(null);
    setMessage(null);
    apiFetch<ReceiptData>(`/api/v1/receipts/${paymentId}?width_mm=${width}`)
      .then((res) => setData(res))
      .catch((e) => setError(errorMsg(e)))
      .finally(() => setLoading(false));
  }, [paymentId, width]);

  const handleThermalPrint = async () => {
    if (!paymentId) return;
    setPrinting(true);
    setError(null);
    setMessage(null);
    try {
      const res = await apiFetch<{
        printed: boolean;
        mode_used: string;
        error_message?: string | null;
        html_ticket: string;
      }>(`/api/v1/receipts/${paymentId}/print`, { method: 'POST' });
      if (res.mode_used === 'BROWSER_PRINT') {
        openBrowserPrint(res.html_ticket);
        setMessage('Comprobante enviado al diálogo de impresión del navegador.');
      } else if (res.printed) {
        setMessage('Comprobante enviado correctamente a la impresora térmica.');
      } else {
        setError(res.error_message || 'Falló la impresora térmica. Usa impresión del navegador.');
      }
    } catch (e) {
      setError(errorMsg(e));
    } finally {
      setPrinting(false);
    }
  };

  const openBrowserPrint = (html: string) => {
    const win = window.open('', '_blank', 'width=420,height=640');
    if (!win) return;
    win.document.open();
    win.document.write(html);
    win.document.close();
    win.focus();
    setTimeout(() => win.print(), 200);
  };

  return (
    <Modal title="Comprobante de pago" open={paymentId !== null} onClose={onClose} maxWidth="max-w-md">
      {loading && <Spinner />}
      {error && <div className="mb-3"><ErrorBanner message={error} /></div>}
      {message && (
        <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
          {message}
        </div>
      )}
      {data && !loading && (
        <div className="space-y-4">
          <div className="flex items-center justify-between text-xs text-[var(--fg-muted)]">
            <span>No. {data.receipt_number} · Estado: {data.print_status}</span>
            <div className="inline-flex overflow-hidden rounded-md border border-[var(--border)]">
              {[58, 80].map((w) => (
                <button
                  key={w}
                  type="button"
                  onClick={() => setWidth(w as 58 | 80)}
                  className={`px-2 py-1 text-xs font-medium ${
                    width === w ? 'bg-slate-900 text-white' : 'bg-white text-[var(--fg-muted)]'
                  }`}
                >
                  {w}mm
                </button>
              ))}
            </div>
          </div>

          <pre className="mx-auto max-h-80 overflow-auto rounded-lg border border-[var(--border)] bg-slate-50 p-3 font-mono text-[11px] leading-snug text-slate-800 whitespace-pre">
            {data.text_ticket}
          </pre>

          <div className="flex flex-col gap-2 sm:flex-row">
            <button type="button" onClick={handleThermalPrint} disabled={printing} className={`${btnPrimary} flex-1`}>
              <Printer className="h-4 w-4" />
              {printing ? 'Imprimiendo…' : 'Imprimir en Térmica'}
            </button>
            <button
              type="button"
              onClick={() => openBrowserPrint(data.html_ticket)}
              className={`${btnSecondary} flex-1`}
            >
              <FileText className="h-4 w-4" />
              Navegador / PDF
            </button>
          </div>
        </div>
      )}
    </Modal>
  );
}
