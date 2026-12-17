#!/usr/bin/env python3
"""Convert one landscape picture into Pico ILI9225 RGB565 big-endian RAW.

Desktop usage from project root:
    python3 tools/convert_background.py path/to/photo.png

Requirements on desktop: pip install pillow
"""
from pathlib import Path
from PIL import Image, ImageEnhance
import sys

W = 220
H = 176
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'raw' / 'underwater_world_220x176.raw'
PREVIEW = ROOT / 'previews' / 'underwater_background_220x176.png'


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python3 tools/convert_background.py INPUT.png')
    original = Image.open(sys.argv[1]).convert('RGB')
    # Fill the screen exactly without introducing black bars.
    target_ratio = W/H
    input_ratio = original.width / original.height
    if input_ratio > target_ratio:
        crop_w = int(original.height * target_ratio)
        left = (original.width - crop_w)//2
        original = original.crop((left, 0, left+crop_w, original.height))
    elif input_ratio < target_ratio:
        crop_h = int(original.width / target_ratio)
        top = (original.height - crop_h)//2
        original = original.crop((0, top, original.width, top+crop_h))
    image = original.resize((W,H), Image.Resampling.LANCZOS)
    image = ImageEnhance.Contrast(image).enhance(1.06)
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    image.save(PREVIEW)
    with OUT.open('wb') as file:
        for r,g,b in image.getdata():
            pixel = ((r & 248)<<8) | ((g & 252)<<3) | (b>>3)
            file.write(bytes((pixel >> 8, pixel & 255)))
    assert OUT.stat().st_size == W*H*2
    print('Created:', OUT, '({} bytes)'.format(OUT.stat().st_size))
    print('Preview:', PREVIEW)

if __name__ == '__main__':
    main()
