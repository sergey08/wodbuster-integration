"""Regenerate brand assets from the chosen icon (option 4, Iván
2026-12-29): neon W with lime discs at the ends, like a barbell.
The 512x512 master is brand/icon@2x.png; this script derives
icon.png and the logos from it so the set stays coherent."""
from PIL import Image, ImageDraw, ImageFont
import pathlib

out = pathlib.Path(__file__).resolve().parent.parent / \
    "custom_components/wodbuster/brand"
master = Image.open(out / "icon@2x.png").convert("RGBA")
assert master.size == (512, 512), master.size
master.resize((256, 256), Image.LANCZOS).save(out / "icon.png")

for scale, name in [(1, "logo.png"), (2, "logo@2x.png")]:
    W, H = 500 * scale, 200 * scale
    logo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ic = master.resize((180 * scale, 180 * scale), Image.LANCZOS)
    logo.alpha_composite(ic, (10 * scale, 10 * scale))
    ld = ImageDraw.Draw(logo)
    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44 * scale)
    small = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 26 * scale)
    ld.text((210 * scale, 48 * scale), "WodBuster", font=font,
            fill=(17, 20, 24, 255))
    ld.text((212 * scale, 118 * scale), "Gym booking", font=small,
            fill=(90, 98, 108, 255))
    logo.save(out / name)
print([(p.name, Image.open(p).size, p.stat().st_size)
       for p in sorted(out.glob("*.png"))])
