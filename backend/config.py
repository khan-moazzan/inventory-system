from decimal import Decimal
from pathlib import Path

project = Path(__file__).resolve().parents[1]
pixelCount = 800
stripMillimeters = 5000
pixelsPerInch = pixelCount * Decimal("25.4") / stripMillimeters
previewSeconds = 3
