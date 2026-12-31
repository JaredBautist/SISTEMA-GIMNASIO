# Seguridad de Pagos y Vinculación de Referencias

Este documento resume cómo el módulo `payment_references` impide **comprobantes clonados**, **capturas alteradas** y **pagos reutilizados** en el sistema del gimnasio.

## 1. Amenazas mitigadas
- **Capturas alteradas (Photoshop/PDF falso):** Ninguna imagen, PDF, QR o monto enviado por el cliente activa servicios. El servidor exige que exista un movimiento confirmado en `PaymentProvider` (extracto bancario, webhook o agregador).
- **Comprobantes reutilizados o clonados:** Cada intento de cobro genera un `payment_reference` único no secuencial (`REF-` + `secrets.token_urlsafe(24)`, **192 bits** de entropía). Una vez pasa a `PAID`, cualquier nuevo intento con la misma referencia o el mismo `provider_tx_id` se rechaza (`409`) y se registra como `DUPLICATE_ATTEMPT`.
- **Pago usado por otro socio:** Cada referencia queda ligada estrictamente a un `customer_id`, `concept`, `expected_amount` en COP y `expires_at`. Presentarla en otro socio marca `WRONG_CUSTOMER` + `DUPLICATE_REFERENCE` y la envía a `MANUAL_REVIEW`.
- **Condiciones de carrera (doble confirmación simultánea):** Todas las transiciones (`PENDING → PAID`, `PENDING → EXPIRED`) se ejecutan en una transacción SQL con `SELECT ... FOR UPDATE` y restricciones `UNIQUE` en `payment_reference`, `provider_tx_id` y `payment_id`.
- **Fuerza bruta:** `AttemptLimiter` bloquea temporalmente (`429`) y audita (`RATE_LIMITED`) a un socio o IP tras 5 intentos fallidos en 10 minutos.

## 2. Flujo de validación
1. **Generación:** `POST /api/v1/payment-references` crea una fila `PENDING` con TTL por defecto de **15 minutos** y la registra en `payment_audit_log`.
2. **Validación server-side:** `POST /api/v1/payment-references/validate`:
   - Verifica socio, estado `PENDING`, expiración, monto exacto y destinatario (`expected_recipient_alias`).
   - Consulta `PaymentProvider.find_movement_by_reference(...)`.
   - Si coincide todo en tiempo y monto, marca `PAID`, crea `Payment` + `PaymentReceipt` + `FinancialTransaction` y **solo entonces** activa la membresía.
3. **Conciliación automática (cada 5 min):** `POST /api/v1/payment-references/reconcile` (o tarea cron llamando `reconcile_movements`) expira `PENDING` vencidas, confirma coincidencias exactas y envía movimientos sin referencia (`UNMATCHED_MOVEMENT`) o tardíos a revisión manual.

## 3. Privacidad y proveedores
- No se asume ninguna API pública de Nequi. La interfaz abstracta `PaymentProvider` (`provider.py`) permite enchufar cualquier banco, pasarela o importador de extractos.
- No se almacenan números de cuenta completos, claves ni datos bancarios sensibles en texto plano; solo el `provider_tx_id` y un alias público del destinatario.
- `payment_audit_log` es *append-only* y solo consultable (sin endpoints de edición ni borrado).
