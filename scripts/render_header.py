"""Render the profile header from header-art.json and the matching project rows.

Install Pillow, then run:
    python scripts/render_header.py --mono path/to/IBMPlexMono-Medium.ttf --body path/to/Inter.ttf

IBM Plex Mono and Inter are available from Google Fonts. The output files are
committed, so viewing the profile requires no renderer or external font requests.
"""

import argparse
import json
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 876, 427
SCALE = 4
SCRAMBLE = "01?/#%*+=:[]{}"
ACCENT = "#D0B5A6"
STEPS = 12
PROJECTS = (
    ("afterglow", "Afterglow", "Swift",
     "A macOS music display with synced lyrics, album colors, and audio-reactive visuals."),
    ("weave", "Weave", "TypeScript",
     "An Expo social app built around GitHub, developed with ACM VIT."),
)


def scaled_box(box):
    return tuple(value * SCALE for value in box)


def panel(width, height, *, first=False, last=False):
    image = Image.new("RGB", scaled_box((width, height)), "#080808")
    radius = 14
    bounds = (0, 0 if first else -radius, width - 1,
              height - 1 if last else height + radius)
    ImageDraw.Draw(image).rounded_rectangle(
        scaled_box(bounds), radius=radius * SCALE,
        fill="#000000", outline="#292929", width=SCALE,
    )
    return image


def load_art():
    source = json.loads((ROOT / "scripts/header-art.json").read_text())
    palette = source["palette"]

    def unpack(part):
        return [
            [(char, palette[int(index, 36)]) for char, index in zip(line, colors, strict=True)]
            for line, colors in zip(part["rows"], part["colors"], strict=True)
        ]

    return [unpack(word) for word in source["name"]], unpack(source["portrait"])


def draw_ascii(draw, rows, origin, spacing, font, progress, seed, noise_color, noise_density):
    x_origin, y_origin = origin
    column_width, row_height = spacing
    columns = max(map(len, rows))
    pattern = Random(seed)
    scramble = Random(seed + round(progress * 1000))
    for y, row in enumerate(rows):
        for x in range(columns):
            char, color = row[x] if x < len(row) else (" ", "")
            # A left-to-right reveal with a stagger per character.
            threshold = 0.07 + 0.62 * x / columns + 0.30 * pattern.random()
            if progress < threshold:
                is_background_dot = char == "." and color == "#2B2826"
                density = noise_density
                if char != " " and not is_background_dot:
                    density += 0.28 * progress
                if scramble.random() < density:
                    char, color = scramble.choice(SCRAMBLE), noise_color
                elif not is_background_dot:
                    continue
            if char != " ":
                draw.text(((x_origin + x * column_width) * SCALE,
                           (y_origin + y * row_height) * SCALE),
                          char, font=font, fill=color, anchor="la")


def build_frames(mono_path, body_path):
    names, portrait = load_art()
    handle = ImageFont.truetype(mono_path, 14 * SCALE)
    caption = ImageFont.truetype(mono_path, 10 * SCALE)
    name_font = ImageFont.truetype(mono_path, 30)
    portrait_font = ImageFont.truetype(mono_path, 8 * SCALE)
    body = ImageFont.truetype(body_path, 16 * SCALE)
    section_title = ImageFont.truetype(body_path, 23 * SCALE)
    base = panel(WIDTH, HEIGHT, first=True)
    draw = ImageDraw.Draw(base)
    draw.rounded_rectangle(scaled_box((551, 45, 840, 354)),
                           radius=9 * SCALE, fill="#090909", outline="#323232", width=SCALE)
    draw.rounded_rectangle(scaled_box((562, 57, 829, 342)),
                           radius=5 * SCALE, fill="#0B0B0B", outline="#242424", width=SCALE)
    draw.text(scaled_box((34, 72)), "@medhansh-19", font=handle, fill=ACCENT)
    draw.text(scaled_box((34, 314)), "I build native apps and experiment with applied ML.",
              font=body, fill="#B9B6B3")
    draw.text(scaled_box((696, 336)), "ASCII portrait", font=caption, fill=ACCENT, anchor="md")
    draw.text(scaled_box((34, 388)), "Featured projects", font=section_title, fill="#F2F0ED",
              stroke_width=1)

    for step in range(STEPS + 1):
        progress = step / STEPS
        canvas = base.copy()
        draw = ImageDraw.Draw(canvas)
        draw_ascii(draw, names[0], (34, 100), (4.5, 4.6), name_font, progress, 41, "#6E6964", 0.38)
        draw_ascii(draw, names[1], (34, 193), (4.5, 4.6), name_font, progress, 67, "#6E6964", 0.38)
        draw_ascii(draw, portrait, (571, 67), (4.8, 6.5), portrait_font, progress, 83, "#715856", 0.24)
        yield canvas.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)


def draw_project(width, name, language, description, mono_path, body_path, *, last):
    compact = width < WIDTH
    height = 109 if compact else 95
    inset = 24 if compact else 34
    image = panel(width, height, last=last)
    draw = ImageDraw.Draw(image)
    title = ImageFont.truetype(body_path, 25 * SCALE)
    copy = ImageFont.truetype(body_path, (19 if compact else 16) * SCALE)
    label = ImageFont.truetype(mono_path, 13 * SCALE)
    arrow = ImageFont.truetype(body_path, 19 * SCALE)
    draw.line(scaled_box((inset, 0, width - inset, 0)), fill="#2B2B2B", width=SCALE)
    draw.text(scaled_box((inset, 15)), name, font=title, fill="#F2F0ED", stroke_width=1)
    label_x = width - inset - 31
    draw.text(scaled_box((label_x, 30)), language, font=label, fill=ACCENT, anchor="rm")
    draw.text(scaled_box((width - inset, 30)), "↗", font=arrow, fill=ACCENT, anchor="rm")

    line = ""
    y = 48
    max_line_width = (width - 2 * inset) * SCALE
    for word in description.split():
        extended = f"{line} {word}" if line else word
        if draw.textlength(extended, font=copy) <= max_line_width:
            line = extended
        else:
            draw.text(scaled_box((inset, y)), line, font=copy, fill="#B9B6B3")
            y += 24
            line = word
    draw.text(scaled_box((inset, y)), line, font=copy, fill="#B9B6B3")
    return image.resize((width, height), Image.Resampling.LANCZOS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mono", required=True, type=Path, help="Path to IBM Plex Mono Medium")
    parser.add_argument("--body", required=True, type=Path, help="Path to Inter Regular or variable TTF")
    args = parser.parse_args()

    frames = list(build_frames(args.mono, args.body))
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    # Share a palette across frames so stable characters don't change color during the reveal.
    palette = frames[-1].quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    gif_frames = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    gif_frames[-1].convert("RGB").save(out / "profile-header.png", optimize=True)
    # With no GIF loop extension, playback stops on the final frame.
    gif_frames[0].save(out / "profile-header.gif", save_all=True, append_images=gif_frames[1:],
                       duration=[100] + [80] * (STEPS - 1) + [1000], optimize=True)
    for index, (slug, name, language, description) in enumerate(PROJECTS):
        for width, suffix in ((WIDTH, ""), (500, "-compact")):
            project = draw_project(width, name, language, description, args.mono, args.body,
                                   last=index == len(PROJECTS) - 1)
            project.save(out / f"project-{slug}{suffix}.png", optimize=True)


if __name__ == "__main__":
    main()
