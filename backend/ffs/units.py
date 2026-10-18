"""Convert at the boundary. The initial source reproduction kernel uses inch/psi."""
import math

from .models import Inputs

MM_PER_INCH = 25.4
MPA_PER_PSI = 0.006894757293168361
MPA_ROOT_M_PER_PSI_ROOT_IN = MPA_PER_PSI * (0.0254 ** 0.5)


def to_us(inputs: Inputs) -> dict:
    values = inputs.model_dump()
    if inputs.unit_system == "SI":
        for name in ("inside_radius", "thickness", "depth", "half_length"):
            if values[name] is not None:
                values[name] /= MM_PER_INCH
        for name in ("pressure", "residual_stress", "yield_strength"):
            if values[name] is not None:
                values[name] /= MPA_PER_PSI
        values["primary_stress"] = [v / MPA_PER_PSI for v in values["primary_stress"]]
        if values["toughness"] is not None:
            values["toughness"] /= MPA_ROOT_M_PER_PSI_ROOT_IN
        if values["temperature"] is not None:
            values["temperature"] = values["temperature"] * 9 / 5 + 32
    numeric = [v for k, v in values.items() if k not in ('unit_system', 'primary_stress') and v is not None]+values['primary_stress']
    if not all(math.isfinite(v) for v in numeric):
        raise ValueError('Unit conversion exceeds the supported numerical range.')
    values["unit_system"] = "US"
    return values

