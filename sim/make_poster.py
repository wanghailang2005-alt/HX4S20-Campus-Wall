"""Write poster.hex: a 640x480 gradient standing in for the TF-card picture."""
from pathlib import Path

rows = (f"{x * 255 // 639:02x}{y * 255 // 479:02x}80" for y in range(480) for x in range(640))
(Path(__file__).parent / "poster.hex").write_text("\n".join(rows) + "\n", encoding="ascii")
