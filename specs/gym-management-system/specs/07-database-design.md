# 07 — Diseño de Base de Datos (`07-database-design.md`)

Modelo relacional normalizado (3FN) para **PostgreSQL 16**. Todas las tablas usan `id` entero autoincremental (`BIGINT` / `INTEGER`) o `UUID` (se adopta **`BIGINT GENERATED ALWAYS AS IDENTITY`** por simplicidad, ordenamiento natural e índices compactos; los comprobantes usan código legible `REC-000001`).

---

## 1. Diagrama Entidad-Relación (ER)

```mermaid
erDiagram
    roles ||--o{ users : "asigna"
    roles ||--o{ role_permissions : "tiene"
    permissions ||--o{ role_permissions : "pertenece"

    customers ||--o{ memberships : "contrata"
    membership_plans ||--o{ memberships : "define"
    memberships ||--o| memberships : "renueva_desde"

    customers ||--o{ payments : "realiza"
    memberships ||--o{ payments : "cubre"
    users ||--o{ payments : "registra"
    payments ||--|| payment_receipts : "genera"

    customers ||--o{ attendance_records : "registra"
    users ||--o{ attendance_records : "autoriza_excepcion"

    routines ||--o{ routine_exercises : "contiene"
    exercises ||--o{ routine_exercises : "compone"
    customers ||--o{ customer_routines : "tiene_asignada"
    routines ||--o{ customer_routines : "plantilla"
    users ||--o{ customer_routines : "asigna"

    financial_categories ||--o{ financial_transactions : "clasifica"
    payments ||--o| financial_transactions : "origina"
    cash_closings ||--o{ financial_transactions : "agrupa"
    users ||--o{ financial_transactions : "registra"
    users ||--o{ cash_closings : "confirma"
    users ||--o{ audit_logs : "ejecuta"
```

---

## 2. Definición de Entidades, Atributos y Restricciones

### 2.1. Seguridad y Configuración
1. **`roles`**: `id` (PK), `code` (`UNIQUE`: `ADMIN`, `RECEPTIONIST`, `TRAINER`), `name`, `description`, `created_at`.
2. **`permissions`**: `id` (PK), `code` (`UNIQUE`, ej. `customers:create`, `payments:void`), `module`, `description`.
3. **`role_permissions`**: `role_id` (PK, FK → `roles.id`), `permission_id` (PK, FK → `permissions.id`).
4. **`users`**: `id` (PK), `role_id` (FK → `roles.id`), `username` (`UNIQUE`), `email` (`UNIQUE`), `full_name`, `password_hash`, `is_active` (bool, default `true`), `last_login_at` (`TIMESTAMPTZ`), `created_at`, `updated_at`.
5. **`gym_settings`**: `id` (PK, singleton `id=1`), `gym_name`, `tax_id` (opcional), `phone`, `address`, `timezone` (default `'America/Bogota'`), `expiring_soon_days` (int, default `5`, `CHECK >= 0`), `printer_mode` (`BROWSER_PRINT` | `ESCPOS_NETWORK` | `ESCPOS_USB`), `printer_width_mm` (`58` | `80`), `printer_host` (nullable), `printer_port` (nullable), `updated_at`.

### 2.2. Clientes y Membresías
6. **`customers`**:
   - `id` (PK), `internal_code` (`UNIQUE`, ej. `CLI-000123`), `first_name`, `last_name`, `document_number` (`UNIQUE`, normalizado), `phone`, `email` (nullable), `birth_date` (`DATE`, nullable), `address` (nullable), `photo_url` (nullable), `notes` (TEXT, nullable), `data_consent` (bool, default `false`), `data_consent_at` (`TIMESTAMPTZ`, nullable), `status` (`ACTIVE` | `INACTIVE`, default `'ACTIVE'`), `deleted_at` (`TIMESTAMPTZ`, nullable), `created_at`, `updated_at`.
   - **Índices:** `idx_customers_document` (`UNIQUE`), `idx_customers_phone`, `idx_customers_name` (GIN/trigram o `LOWER(first_name || ' ' || last_name)`).
7. **`membership_plans`**:
   - `id` (PK), `name` (`UNIQUE`), `description` (nullable), `duration_unit` (`DAYS` | `MONTHS`), `duration_value` (int, `CHECK > 0`), `price` (`NUMERIC(12,2)`, `CHECK >= 0`), `is_active` (bool, default `true`), `created_at`, `updated_at`.
8. **`memberships`**:
   - `id` (PK), `customer_id` (FK → `customers.id`), `plan_id` (FK → `membership_plans.id`), `previous_membership_id` (FK nullable → `memberships.id`), `plan_name_snapshot` (`VARCHAR(100)`), `price_snapshot` (`NUMERIC(12,2)`), `start_date` (`DATE`), `end_date` (`DATE`), `status` (`ACTIVE` | `SUSPENDED` | `CANCELLED`), `notes` (nullable), `created_by` (FK → `users.id`), `created_at`, `updated_at`.
   - **Restricciones:** `CHECK (end_date >= start_date)`.
   - **Índices:** `idx_memberships_customer_dates (customer_id, end_date DESC)`.

### 2.3. Pagos y Comprobantes
9. **`payments`**:
   - `id` (PK), `customer_id` (FK → `customers.id`), `membership_id` (FK nullable → `memberships.id`), `concept` (`VARCHAR(200)`), `amount` (`NUMERIC(12,2)`, `CHECK > 0`), `payment_method` (`CASH` | `TRANSFER` | `OTHER`), `payment_method_detail` (nullable), `paid_at` (`TIMESTAMPTZ`), `status` (`COMPLETED` | `VOIDED`, default `'COMPLETED'`), `idempotency_key` (`UUID`, `UNIQUE`), `registered_by` (FK → `users.id`), `voided_by` (FK nullable → `users.id`), `voided_at` (`TIMESTAMPTZ`, nullable), `void_reason` (nullable), `notes` (nullable), `created_at`.
   - **Índices:** `idx_payments_customer (customer_id, paid_at DESC)`, `idx_payments_paid_at (paid_at)`.
10. **`payment_receipts`**:
    - `id` (PK), `payment_id` (FK `UNIQUE` → `payments.id`), `receipt_number` (`UNIQUE`, ej. `REC-000001`), `issued_at` (`TIMESTAMPTZ`), `print_status` (`PENDING` | `PRINTED` | `FAILED`), `printed_at` (`TIMESTAMPTZ`, nullable), `printer_width_mm` (`58` | `80`), `receipt_snapshot` (`JSONB` con datos congelados del gimnasio, cliente, concepto y monto).

### 2.4. Control de Asistencia
11. **`attendance_records`**:
    - `id` (PK), `customer_id` (FK → `customers.id`), `membership_id` (FK nullable → `memberships.id`), `attendance_date` (`DATE`, fecha local en `America/Bogota`), `check_in_at` (`TIMESTAMPTZ`), `check_out_at` (`TIMESTAMPTZ`, nullable), `identification_method` (`MANUAL` | `QR`, default `'MANUAL'`), `is_exception` (bool, default `false`), `override_reason` (nullable), `authorized_by` (FK nullable → `users.id`), `registered_by` (FK → `users.id`), `status` (`OPEN` | `CLOSED` | `AUTO_CLOSED`, default `'OPEN'`).
    - **Restricciones:** Índice único parcial para impedir doble entrada abierta el mismo día:
      `CREATE UNIQUE INDEX uq_attendance_open_customer_day ON attendance_records (customer_id, attendance_date) WHERE check_out_at IS NULL;`
    - **Índices:** `idx_attendance_date (attendance_date DESC, check_in_at DESC)`.

### 2.5. Rutinas (Etapa 2)
12. **`exercises`**: `id` (PK), `name` (`UNIQUE`), `muscle_group`, `description` (nullable), `is_active` (bool, default `true`), `created_at`.
13. **`routines`**: `id` (PK), `name`, `description` (nullable), `goal` (nullable), `created_by` (FK → `users.id`), `is_active` (bool, default `true`), `created_at`, `updated_at`.
14. **`routine_exercises`**: `id` (PK), `routine_id` (FK → `routines.id` ON DELETE CASCADE), `exercise_id` (FK → `exercises.id`), `sort_order` (int), `sets` (int, `CHECK > 0`), `reps` (`VARCHAR(50)`), `rest_seconds` (int, `CHECK >= 0`), `notes` (nullable).
15. **`customer_routines`**: `id` (PK), `customer_id` (FK → `customers.id`), `routine_id` (FK → `routines.id`), `assigned_by` (FK → `users.id`), `assigned_date` (`DATE`), `end_date` (`DATE`, nullable), `is_active` (bool, default `true`), `notes` (nullable), `created_at`.
    - **Índice único parcial:** Solo una rutina activa a la vez por cliente:
      `CREATE UNIQUE INDEX uq_customer_active_routine ON customer_routines (customer_id) WHERE is_active = true;`

### 2.6. Contabilidad Básica y Cierres de Caja (Etapa 2)
16. **`financial_categories`**: `id` (PK), `name` (`UNIQUE`), `type` (`INCOME` | `EXPENSE`), `is_system` (bool), `is_active` (bool, default `true`).
17. **`cash_closings`**:
    - `id` (PK), `period_type` (`DAILY` | `WEEKLY` | `MONTHLY` | `CUSTOM`), `period_start` (`TIMESTAMPTZ`), `period_end` (`TIMESTAMPTZ`), `total_income_cash` (`NUMERIC(12,2)`), `total_income_transfer` (`NUMERIC(12,2)`), `total_income_other` (`NUMERIC(12,2)`), `total_expenses` (`NUMERIC(12,2)`), `net_balance` (`NUMERIC(12,2)`), `counted_cash` (`NUMERIC(12,2)`, nullable), `cash_difference` (`NUMERIC(12,2)`, nullable), `notes` (nullable), `status` (`CONFIRMED`), `closed_by` (FK → `users.id`), `closed_at` (`TIMESTAMPTZ`).
18. **`financial_transactions`**:
    - `id` (PK), `type` (`INCOME` | `EXPENSE`), `category_id` (FK → `financial_categories.id`), `payment_id` (FK nullable `UNIQUE` → `payments.id`), `cash_closing_id` (FK nullable → `cash_closings.id`), `concept` (`VARCHAR(200)`), `amount` (`NUMERIC(12,2)`, `CHECK > 0`), `payment_method` (`CASH` | `TRANSFER` | `OTHER`), `transaction_at` (`TIMESTAMPTZ`), `status` (`ACTIVE` | `VOIDED`, default `'ACTIVE'`), `registered_by` (FK → `users.id`), `notes` (nullable), `created_at`.
    - **Índices:** `idx_fin_tx_open (cash_closing_id, status, transaction_at)` para cierres rápidos.

### 2.7. Auditoría
19. **`audit_logs`**:
    - `id` (PK), `user_id` (FK nullable → `users.id`), `action` (`VARCHAR(80)`, ej. `PAYMENT_VOIDED`, `ATTENDANCE_OVERRIDE`, `CUSTOMER_DEACTIVATED`), `entity_type` (`VARCHAR(50)`), `entity_id` (`BIGINT`), `old_values` (`JSONB`, nullable), `new_values` (`JSONB`, nullable), `ip_address` (`VARCHAR(45)`, nullable), `created_at` (`TIMESTAMPTZ`).
    - **Política:** Tabla *append-only* (nunca `UPDATE` ni `DELETE` desde la aplicación).
