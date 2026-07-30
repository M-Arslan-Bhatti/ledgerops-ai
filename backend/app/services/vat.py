from dataclasses import dataclass


@dataclass(frozen=True)
class VatValidation:
    valid_trn: bool
    valid_calculation: bool
    expected_vat: float


def validate_uae_vat(trn: str | None, subtotal: float, vat_amount: float) -> VatValidation:
    normalized = "".join(char for char in (trn or "") if char.isdigit())
    valid_trn = len(normalized) == 15 and normalized.startswith("100")
    expected = round(subtotal * 0.05, 2)
    valid_calculation = abs(expected - vat_amount) <= 0.02
    return VatValidation(valid_trn=valid_trn, valid_calculation=valid_calculation, expected_vat=expected)

