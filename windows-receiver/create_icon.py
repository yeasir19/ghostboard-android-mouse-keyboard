"""Convert GhostBoard's existing app artwork into the Windows ICO format."""
from pathlib import Path
from PIL import Image

repo_dir = Path(__file__).resolve().parent.parent
source = repo_dir / "docs" / "assets" / "ghostboard-icon.png"
output = Path(__file__).resolve().parent / "assets" / "ghostboard.ico"
output.parent.mkdir(parents=True, exist_ok=True)

with Image.open(source) as original:
    icon = original.convert("RGBA")
    icon.save(output, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

print(output)
