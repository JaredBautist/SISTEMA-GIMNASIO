# 09 — Especificación de UI/UX (`09-ui-ux-specification.md`)

## 1. Principios de diseño de interfaz
1. **Velocidad en recepción como prioridad #1:** Un recepcionista en hora pico debe poder buscar un cliente, ver el estado de su mensualidad y registrar su ingreso en **máximo 3 pasos** (escribir nombre/documento → seleccionar → pulsar "Registrar Entrada").
2. **Claridad visual inmediata (Semáforo de estados):**
   - `ACTIVE` → Verde (`#16A34A` / badge "Activa · X días").
   - `EXPIRING_SOON` → Ámbar (`#D97706` / badge "Por vencer · X días").
   - `EXPIRED` / `CANCELLED` → Rojo (`#DC2626` / badge "Vencida").
   - `SUSPENDED` → Gris/Pizarra (`#475569` / badge "Suspendida").
3. **Confirmación explícita en acciones críticas:** Anular pago, autorizar excepción de acceso, desactivar cliente y confirmar cierre de caja requieren modal de confirmación (y motivo obligatorio cuando aplica).
4. **Responsiva (Desktop + Móvil):** Navegación lateral colapsable en desktop (`>=1024px`) y cajón/menú inferior o hamburguesa en tablets/celulares (`<768px`) para entrenadores o administradores que consulten desde el celular.
5. **Sin sobrecarga visual:** Tablas limpias con búsqueda instantánea, filtros claros, estados vacíos útiles y mensajes de error en español comprensible.

---

## 2. Mapa de navegación lateral por Rol

| Ruta | Pantalla | ADMIN | RECEPTIONIST | TRAINER | Etapa |
|---|---|---|---|---|---|
| `/dashboard` | Dashboard Operativo | Sí | Sí | No (redirige a `/routines`) | MVP |
| `/attendance` | Control de Acceso (Check-in/out) | Sí | Sí | No | MVP |
| `/customers` | Clientes e Historial | Sí | Sí | Solo lectura autorizada | MVP |
| `/memberships` | Membresías y Planes | Sí | Sí (asignar/renovar) | No | MVP |
| `/payments` | Pagos y Comprobantes | Sí | Sí (sin anular) | No | MVP |
| `/routines` | Rutinas y Ejercicios | Sí | No | Sí | Etapa 2 |
| `/finance` | Ingresos y Egresos | Sí | No | No | Etapa 2 |
| `/cash-closings` | Cortes y Cierres de Caja | Sí | No | No | Etapa 2 |
| `/reports` | Reportes y Exportación | Sí | Limitado (asistencia/vencimientos) | No | MVP / Etapa 2 |
| `/settings` | Usuarios, Roles y Configuración | Sí | No | No | MVP |

---

## 3. Pantallas principales y flujos clave

### 3.1. Barra de Acción Rápida en Recepción (Header global)
- Disponible permanentemente en la parte superior para `ADMIN` y `RECEPTIONIST`.
- Atajo de teclado (`Ctrl+K` o `/`) enfoca el buscador global de clientes por nombre, documento o teléfono.
- Al seleccionar un resultado, abre un panel rápido con: foto, nombre, documento, badge de membresía, días restantes y botones directos: **"Registrar Entrada"**, **"Cobrar / Renovar"** y **"Ver Perfil"**.

### 3.2. Pantalla de Control de Asistencia (`/attendance`)
- **Columna izquierda:** Buscador rápido + tarjeta de estado del cliente seleccionado + botón primario "Registrar Entrada" (o modal de excepción si está vencido, o "Registrar Salida" si ya está dentro).
- **Columna derecha:** Lista en vivo de **"Presentes ahora"** (asistencias abiertas hoy) con botón de 1 clic para "Salida", y pestaña de historial del día con filtro de excepciones.

### 3.3. Ficha de Cliente (`/customers/:id`)
- Encabezado con datos básicos, estado (`ACTIVE`/`INACTIVE`) y tarjeta destacada de membresía vigente.
- Pestañas organizadas:
  1. **Membresías:** Vigente + historial cronológico inmutable + botón "Renovar".
  2. **Pagos:** Lista de pagos, estado (`COMPLETED`/`VOIDED`) y botón "Imprimir comprobante".
  3. **Asistencias:** Historial de entradas/salidas y excepciones.
  4. **Rutinas (Etapa 2):** Rutina activa actual e historial de rutinas previas.

### 3.4. Modal/Vista de Comprobante Térmico (`58mm` / `80mm`)
- Vista previa fiel al ancho configurado (`58mm` ≈ 32 caracteres por línea; `80mm` ≈ 48 caracteres).
- Botón principal **"Imprimir en Térmica"** (usa adaptador configurado) y botón secundario **"Imprimir / Guardar PDF (Navegador)"** como respaldo inmediato.

### 3.5. Manejo de estados de UI
Toda vista de datos debe implementar explícitamente:
- **Loading:** Skeletons o spinner discreto sin bloquear la navegación.
- **Empty State:** Mensaje claro + acción sugerida (ej. "No hay clientes con ese criterio. [+ Nuevo cliente]").
- **Error State:** Mensaje legible proveniente del `error.message` del backend + botón "Reintentar".
- **Double-submit prevention:** Deshabilitar botón de envío durante peticiones de mutación (`POST`/`PATCH`) y usar `idempotency_key` en pagos.
