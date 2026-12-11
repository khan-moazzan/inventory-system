from decimal import Decimal, ROUND_HALF_UP

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.config import pixelCount, pixelsPerInch


def pixelAt(inches: Decimal) -> int:
    return int((inches * pixelsPerInch).to_integral_value(rounding=ROUND_HALF_UP))


class Placement(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    startInches: Decimal = Field(ge=0, max_digits=6, decimal_places=3)
    lengthInches: Decimal = Field(gt=0, max_digits=6, decimal_places=3)

    @property
    def start(self):
        return pixelAt(self.startInches)

    @property
    def stop(self):
        return pixelAt(self.startInches + self.lengthInches)

    @model_validator(mode="after")
    def checkRange(self):
        if (self.startInches + self.lengthInches) * pixelsPerInch > pixelCount:
            raise ValueError("The item extends past the end of the strip.")
        if self.start == self.stop:
            raise ValueError("Increase the length to cover at least one LED.")
        return self


class Item(Placement):
    name: str = Field(min_length=1, max_length=80)
