"""Interfaz abstracta de conciliación bancaria / proveedor de pagos (sin asumir API pública de Nequi)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True)
class BankMovement:
    """Movimiento confirmado proveniente de un banco, agregador o extracto importado.

    Nunca incluye números de cuenta completos ni credenciales en texto plano.
    """

    provider_tx_id: str
    reference: str | None
    amount: Decimal
    occurred_at: datetime
    recipient_alias: str | None = None
    payment_method: str = "TRANSFER"
    payer_hint: str | None = None  # solo pista no sensible (ej. últimos 4 o alias)


class PaymentProvider(ABC):
    """Puerto de conciliación implementable por banco, pasarela o carga de extracto CSV/OFX."""

    @abstractmethod
    def find_movement_by_reference(self, reference: str) -> BankMovement | None:
        """Consulta el movimiento oficial asociado a una referencia exacta."""

    @abstractmethod
    def list_movements_since(self, since: datetime) -> list[BankMovement]:
        """Lista movimientos confirmados desde una marca de tiempo para conciliación periódica."""


class InMemoryStatementProvider(PaymentProvider):
    """Implementación en memoria útil para pruebas y carga manual de extractos importados."""

    def __init__(self, movements: list[BankMovement] | None = None) -> None:
        self._movements: list[BankMovement] = list(movements or [])

    def load_movements(self, movements: list[BankMovement]) -> None:
        self._movements = list(movements)

    def add_movement(self, movement: BankMovement) -> None:
        self._movements.append(movement)

    def find_movement_by_reference(self, reference: str) -> BankMovement | None:
        for mv in self._movements:
            if mv.reference == reference:
                return mv
        return None

    def list_movements_since(self, since: datetime) -> list[BankMovement]:
        return [mv for mv in self._movements if mv.occurred_at >= since]


_default_provider = InMemoryStatementProvider()


def get_payment_provider() -> PaymentProvider:
    return _default_provider
