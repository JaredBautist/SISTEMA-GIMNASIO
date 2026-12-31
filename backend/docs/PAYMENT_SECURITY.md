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
2. **Emisión de token validador:** `POST /api/v1/payment-references/{ref}/validation-tokens` emite un token de un solo uso (`secrets.token_urlsafe(32)`, vigencia **2 minutos**) vinculado a `actor_id`, `ip_address` y `nonce`. Solo se guarda su hash **SHA-256** en `payment_validation_tokens`; emitir uno nuevo invalida el anterior `ACTIVE` (índice único parcial `uq_pay_val_tok_one_active_per_ref`). Nunca se registra el token en claro en `payment_audit_log` ni en logs.
3. **Validación server-side:** `POST /api/v1/payment-references/validate`:
   - Exige `payment_reference` y `validation_token`.
   - Verifica socio, estado `PENDING`, expiración, monto exacto y destinatario (`expected_recipient_alias`).
   - Con `SELECT ... FOR UPDATE`, valida vínculo (referencia, actor, IP, vigencia) y marca el token como `CONSUMED` (`commit`) **antes** de consultar `PaymentProvider.find_movement_by_reference(...)`.
   - Si el proveedor falla o no encuentra el movimiento, la referencia permanece `PENDING` y el token consumido no puede reutilizarse.
   - Si coincide todo en tiempo y monto, marca `PAID`, crea `Payment` + `PaymentReceipt` + `FinancialTransaction` y **solo entonces** activa la membresía en la misma transacción.
4. **Conciliación automática (sin tokens):** `POST /api/v1/payment-references/reconcile` (o tarea cron llamando `reconcile_movements`) opera sin tokens validadores respetando exactamente las mismas transiciones: expira `PENDING` vencidas, confirma coincidencias exactas y envía movimientos sin referencia (`UNMATCHED_MOVEMENT`) o tardíos a revisión manual.

## 3. Privacidad y proveedores
- No se asume ninguna API pública de Nequi. La interfaz abstracta `PaymentProvider` (`provider.py`) permite enchufar cualquier banco, pasarela o importador de extractos.
- No se almacenan números de cuenta completos, claves ni datos bancarios sensibles en texto plano; solo el `provider_tx_id` y un alias público del destinatario.
- `payment_audit_log` es *append-only* y solo consultable (sin endpoints de edición ni borrado).
