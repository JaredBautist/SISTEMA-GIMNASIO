"""Puerto e implementaciones de impresión térmica (ADR-02, FR-PRT-01 a FR-PRT-03)."""

from dataclasses import dataclass
import html
import socket
from typing import Any

from app.db.models import GymSettings

DISCLAIMER_TEXT = "Comprobante interno de pago - No valido como factura electronica de venta"


@dataclass
class PrintResult:
    printed: bool
    mode_used: str
    width_mm: int
    text_ticket: str
    html_ticket: str
    error_message: str | None = None


def format_text_ticket(snapshot: dict[str, Any], width_mm: int = 80) -> str:
    cols = 32 if width_mm == 58 else 48
    sep = "-" * cols

    def center(text: str) -> str:
        return text[:cols].center(cols)

    def kv(label: str, value: str) -> str:
        line = f"{label}: {value}"
        return line if len(line) <= cols else f"{label}:\n  {value}"

    lines = [
        center(str(snapshot.get("gym_name", "GIMNASIO")).upper()),
    ]
    if snapshot.get("gym_tax_id"):
        lines.append(center(f"ID: {snapshot['gym_tax_id']}"))
    if snapshot.get("gym_address"):
        lines.append(center(str(snapshot["gym_address"])))
    if snapshot.get("gym_phone"):
        lines.append(center(f"Tel: {snapshot['gym_phone']}"))

    lines.extend(
        [
            sep,
            kv("Comprobante", str(snapshot["receipt_number"])),
            kv("Fecha", str(snapshot["issued_at_local"])),
            kv("Cliente", str(snapshot["customer_name"])),
            kv("Documento", str(snapshot["customer_document"])),
            sep,
            kv("Concepto", str(snapshot["concept"])),
            kv("Valor", f"${snapshot['amount']}"),
            kv("Metodo", str(snapshot["payment_method"])),
        ]
    )

    if snapshot.get("membership_plan"):
        lines.extend(
            [
                sep,
                kv("Plan", str(snapshot["membership_plan"])),
                kv("Vigencia", f"{snapshot['membership_start']} a {snapshot['membership_end']}"),
            ]
        )

    lines.extend(
        [
            sep,
            DISCLAIMER_TEXT,
            sep,
        ]
    )
    return "\n".join(lines)


def format_html_ticket(snapshot: dict[str, Any], width_mm: int = 80) -> str:
    esc = {k: html.escape(str(v)) if v is not None else "" for k, v in snapshot.items()}
    mem_block = ""
    if snapshot.get("membership_plan"):
        mem_block = (
            f"<hr/><div><strong>Plan:</strong> {esc['membership_plan']}</div>"
            f"<div><strong>Vigencia:</strong> {esc['membership_start']} a {esc['membership_end']}</div>"
        )
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8"/>
<title>Comprobante {esc.get('receipt_number', '')}</title>
<style>
  @page {{ size: {width_mm}mm auto; margin: 2mm; }}
  body {{ font-family: monospace; width: {width_mm - 4}mm; margin: 0 auto; font-size: 12px; color: #000; }}
  .center {{ text-align: center; }}
  hr {{ border: none; border-top: 1px dashed #000; margin: 6px 0; }}
  .disclaimer {{ font-size: 10px; text-align: center; margin-top: 8px; }}
</style>
</head>
<body>
  <div class="center"><strong>{esc.get('gym_name', '')}</strong></div>
  {f"<div class='center'>ID: {esc['gym_tax_id']}</div>" if esc.get('gym_tax_id') else ""}
  {f"<div class='center'>{esc['gym_address']}</div>" if esc.get('gym_address') else ""}
  {f"<div class='center'>Tel: {esc['gym_phone']}</div>" if esc.get('gym_phone') else ""}
  <hr/>
  <div><strong>Comprobante:</strong> {esc.get('receipt_number', '')}</div>
  <div><strong>Fecha:</strong> {esc.get('issued_at_local', '')}</div>
  <div><strong>Cliente:</strong> {esc.get('customer_name', '')}</div>
  <div><strong>Documento:</strong> {esc.get('customer_document', '')}</div>
  <hr/>
  <div><strong>Concepto:</strong> {esc.get('concept', '')}</div>
  <div><strong>Valor:</strong> ${esc.get('amount', '')}</div>
  <div><strong>Método:</strong> {esc.get('payment_method', '')}</div>
  {mem_block}
  <hr/>
  <div class="disclaimer">{html.escape(DISCLAIMER_TEXT)}</div>
</body>
</html>"""


def build_escpos_bytes(text_ticket: str) -> bytes:
    """Construye secuencia básica ESC/POS (Init + texto ASCII/Latin1 + avance + corte parcial)."""
    init = b"\x1b\x40"
    body = text_ticket.encode("latin-1", errors="replace") + b"\n\n\n\n"
    cut = b"\x1d\x56\x01"
    return init + body + cut


def dispatch_print(snapshot: dict[str, Any], cfg: GymSettings) -> PrintResult:
    width = cfg.printer_width_mm if cfg.printer_width_mm in (58, 80) else 80
    text_ticket = format_text_ticket(snapshot, width)
    html_ticket = format_html_ticket(snapshot, width)
    mode = cfg.printer_mode or "BROWSER_PRINT"

    if mode == "BROWSER_PRINT":
        return PrintResult(
            printed=True,
            mode_used="BROWSER_PRINT",
            width_mm=width,
            text_ticket=text_ticket,
            html_ticket=html_ticket,
        )

    raw_bytes = build_escpos_bytes(text_ticket)

    if mode == "ESCPOS_NETWORK":
        host = cfg.printer_host
        port = cfg.printer_port or 9100
        if not host:
            return PrintResult(
                printed=False,
                mode_used=mode,
                width_mm=width,
                text_ticket=text_ticket,
                html_ticket=html_ticket,
                error_message="No se ha configurado printer_host para impresión en red. Use impresión de navegador.",
            )
        try:
            with socket.create_connection((host, port), timeout=3.0) as sock:
                sock.sendall(raw_bytes)
            return PrintResult(
                printed=True,
                mode_used=mode,
                width_mm=width,
                text_ticket=text_ticket,
                html_ticket=html_ticket,
            )
        except OSError as exc:
            return PrintResult(
                printed=False,
                mode_used=mode,
                width_mm=width,
                text_ticket=text_ticket,
                html_ticket=html_ticket,
                error_message=f"Impresora de red no disponible ({exc}). Puede imprimir desde el navegador.",
            )

    if mode == "ESCPOS_USB":
        device_path = cfg.printer_host or "/dev/usb/lp0"
        try:
            with open(device_path, "wb") as dev:
                dev.write(raw_bytes)
            return PrintResult(
                printed=True,
                mode_used=mode,
                width_mm=width,
                text_ticket=text_ticket,
                html_ticket=html_ticket,
            )
        except OSError as exc:
            return PrintResult(
                printed=False,
                mode_used=mode,
                width_mm=width,
                text_ticket=text_ticket,
                html_ticket=html_ticket,
                error_message=f"Impresora USB no disponible en {device_path} ({exc}). Puede imprimir desde el navegador.",
            )

    return PrintResult(
        printed=True,
        mode_used="BROWSER_PRINT",
        width_mm=width,
        text_ticket=text_ticket,
        html_ticket=html_ticket,
    )
