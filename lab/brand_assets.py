"""Generate crisp raster (PNG) brand logos for email CID embedding and web metadata."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from lab.config import REPO_ROOT

ASSETS_DIR = REPO_ROOT / "docs" / "assets"
WEB_PUBLIC_DIR = REPO_ROOT / "web" / "public"


def _load_bold_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path_str in candidates:
        p = Path(path_str)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def generate_lab_logo_png(output_path: Path, size: int = 256) -> Path:
    """Render an anti-aliased PNG version of the Gen-Z Python Engineering Lab logo."""
    scale = 3
    canvas_size = size * scale
    img = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = 18 * scale
    box_w = canvas_size - pad * 2
    rad = 44 * scale

    # Hard neo-brutalist offset shadows (Red + Sky Blue)
    draw.rounded_rectangle(
        [pad + 12 * scale, pad + 12 * scale, pad + box_w + 12 * scale, pad + box_w + 12 * scale],
        radius=rad,
        fill=(255, 59, 48, 255),
    )
    draw.rounded_rectangle(
        [pad + 6 * scale, pad + 6 * scale, pad + box_w + 6 * scale, pad + box_w + 6 * scale],
        radius=rad,
        fill=(56, 189, 248, 255),
    )

    # Obsidian base card + crisp white border
    draw.rounded_rectangle(
        [pad, pad, pad + box_w, pad + box_w],
        radius=rad,
        fill=(9, 13, 22, 255),
        outline=(255, 255, 255, 255),
        width=5 * scale,
    )

    # Top-left yellow tag strip
    tag_x1 = pad + 18 * scale
    tag_y1 = pad + 16 * scale
    draw.rounded_rectangle(
        [tag_x1, tag_y1, tag_x1 + 88 * scale, tag_y1 + 26 * scale],
        radius=8 * scale,
        fill=(255, 214, 10, 255),
    )
    font_small = _load_bold_font(13 * scale)
    draw.text((tag_x1 + 12 * scale, tag_y1 + 5 * scale), "LAB.OS", fill=(9, 13, 22, 255), font=font_small)

    # Top-right live red beacon
    bx = pad + box_w - 28 * scale
    by = pad + 29 * scale
    draw.ellipse([bx - 11 * scale, by - 11 * scale, bx + 11 * scale, by + 11 * scale], fill=(255, 59, 48, 90))
    draw.ellipse(
        [bx - 6 * scale, by - 6 * scale, bx + 6 * scale, by + 6 * scale],
        fill=(255, 59, 48, 255),
        outline=(255, 255, 255, 255),
        width=2 * scale,
    )

    # Geometric interlocked Python blocks (Sky Blue top, Yellow bottom, Red lightning spark)
    cx = canvas_size // 2
    cy = canvas_size // 2 - 4 * scale

    # Upper Sky Blue block
    draw.rounded_rectangle(
        [cx - 46 * scale, cy - 58 * scale, cx + 44 * scale, cy - 12 * scale],
        radius=16 * scale,
        fill=(56, 189, 248, 255),
        outline=(255, 255, 255, 255),
        width=3 * scale,
    )
    draw.rounded_rectangle(
        [cx - 72 * scale, cy - 28 * scale, cx + 8 * scale, cy + 16 * scale],
        radius=16 * scale,
        fill=(56, 189, 248, 255),
        outline=(255, 255, 255, 255),
        width=3 * scale,
    )
    draw.ellipse(
        [cx - 28 * scale, cy - 44 * scale, cx - 16 * scale, cy - 32 * scale],
        fill=(9, 13, 22, 255),
        outline=(255, 255, 255, 255),
        width=2 * scale,
    )

    # Lower Yellow block
    draw.rounded_rectangle(
        [cx - 44 * scale, cy + 14 * scale, cx + 46 * scale, cy + 60 * scale],
        radius=16 * scale,
        fill=(255, 214, 10, 255),
        outline=(255, 255, 255, 255),
        width=3 * scale,
    )
    draw.rounded_rectangle(
        [cx - 8 * scale, cy - 14 * scale, cx + 72 * scale, cy + 30 * scale],
        radius=16 * scale,
        fill=(255, 214, 10, 255),
        outline=(255, 255, 255, 255),
        width=3 * scale,
    )
    draw.ellipse(
        [cx + 16 * scale, cy + 34 * scale, cx + 28 * scale, cy + 46 * scale],
        fill=(9, 13, 22, 255),
        outline=(255, 255, 255, 255),
        width=2 * scale,
    )

    # Center Electric Red Lightning Bolt
    bolt = [
        (cx + 8 * scale, cy - 32 * scale),
        (cx - 18 * scale, cy + 4 * scale),
        (cx - 1 * scale, cy + 4 * scale),
        (cx - 11 * scale, cy + 34 * scale),
        (cx + 20 * scale, cy - 4 * scale),
        (cx + 3 * scale, cy - 4 * scale),
    ]
    draw.polygon(bolt, fill=(255, 59, 48, 255), outline=(255, 255, 255, 255), width=2 * scale)

    # Bottom crisp pill
    pill_w = 136 * scale
    pill_h = 28 * scale
    px1 = cx - pill_w // 2
    py1 = pad + box_w - 36 * scale
    draw.rounded_rectangle(
        [px1, py1, px1 + pill_w, py1 + pill_h],
        radius=pill_h // 2,
        fill=(255, 255, 255, 255),
        outline=(9, 13, 22, 255),
        width=3 * scale,
    )
    font_pill = _load_bold_font(14 * scale)
    draw.text((cx, py1 + pill_h // 2), "<PY // LAB>", fill=(9, 13, 22, 255), font=font_pill, anchor="mm")

    final = img.resize((size, size), Image.Resampling.LANCZOS)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    final.save(output_path, format="PNG")
    return output_path


def generate_github_mark_png(output_path: Path, size: int = 96) -> Path:
    """Render a crisp circular GitHub-inspired badge mark for email headers."""
    scale = 3
    cs = size * scale
    img = Image.new("RGBA", (cs, cs), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Dark ring with Sky Blue outline
    pad = 4 * scale
    draw.ellipse(
        [pad, pad, cs - pad, cs - pad],
        fill=(15, 23, 42, 255),
        outline=(56, 189, 248, 255),
        width=4 * scale,
    )
    # Stylized Octocat silhouette (ears + round head + shoulders) in crisp White
    cx, cy = cs // 2, cs // 2
    draw.polygon(
        [
            (cx - 22 * scale, cy - 6 * scale),
            (cx - 20 * scale, cy - 26 * scale),
            (cx - 6 * scale, cy - 16 * scale),
        ],
        fill=(255, 255, 255, 255),
    )
    draw.polygon(
        [
            (cx + 22 * scale, cy - 6 * scale),
            (cx + 20 * scale, cy - 26 * scale),
            (cx + 6 * scale, cy - 16 * scale),
        ],
        fill=(255, 255, 255, 255),
    )
    draw.ellipse(
        [cx - 23 * scale, cy - 18 * scale, cx + 23 * scale, cy + 16 * scale],
        fill=(255, 255, 255, 255),
    )
    draw.rounded_rectangle(
        [cx - 12 * scale, cy + 12 * scale, cx + 12 * scale, cs - 8 * scale],
        radius=6 * scale,
        fill=(255, 255, 255, 255),
    )
    # Inner sky-blue face visor + glowing white eyes
    draw.rounded_rectangle(
        [cx - 15 * scale, cy - 8 * scale, cx + 15 * scale, cy + 8 * scale],
        radius=7 * scale,
        fill=(15, 23, 42, 255),
    )
    draw.ellipse([cx - 10 * scale, cy - 4 * scale, cx - 4 * scale, cy + 3 * scale], fill=(56, 189, 248, 255))
    draw.ellipse([cx + 4 * scale, cy - 4 * scale, cx + 10 * scale, cy + 3 * scale], fill=(255, 214, 10, 255))

    final = img.resize((size, size), Image.Resampling.LANCZOS)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    final.save(output_path, format="PNG")
    return output_path


def generate_all_brand_assets() -> dict[str, str]:
    """Generate and mirror all raster brand assets for docs, email, and Next.js."""
    logo_docs = generate_lab_logo_png(ASSETS_DIR / "logo.png", size=256)
    logo_web = generate_lab_logo_png(WEB_PUBLIC_DIR / "logo.png", size=256)
    gh_docs = generate_github_mark_png(ASSETS_DIR / "github-mark.png", size=96)
    svg_src = ASSETS_DIR / "logo.svg"
    if svg_src.is_file():
        (WEB_PUBLIC_DIR / "logo.svg").write_text(svg_src.read_text(encoding="utf-8"), encoding="utf-8")
        (WEB_PUBLIC_DIR / "icon.svg").write_text(svg_src.read_text(encoding="utf-8"), encoding="utf-8")
    return {
        "logo_png": str(logo_docs),
        "web_logo_png": str(logo_web),
        "github_mark_png": str(gh_docs),
    }


if __name__ == "__main__":
    print(generate_all_brand_assets())
