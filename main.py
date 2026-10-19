"""UNDERWATER WORLD - moving pixel-art aquarium on Raspberry Pi Pico RP2040.

Only the underwater scene is displayed; no slideshows or other modes.
The detailed background lives in one RGB565 RAW file on Pico flash.
Small animated sprites are composed over the correct background pixels.

Hardware: original Raspberry Pi Pico + 176x220 ILI9225 module.
Existing wiring (unchanged):
  display CLK -> GP6 (SPI0 SCK)     display SDI -> GP7 (SPI0 TX/MOSI)
  display RS  -> GP8                display RST -> GP9
  display CS  -> GP10               display LED -> GP11
  GND and power: keep exactly the VERIFIED setup for your own J1 module.

Requires: original burgrp/micropython-ili9225 driver called ili9225.py.
No buttons, speaker, amplifier, microSD, Wi-Fi or additional parts.
"""

from machine import Pin, SPI
import gc
import math
import time
import ili9225


# ==========================================================================
# 01. SETTINGS - experiment here, no additional hardware needed
# ==========================================================================
WIDTH = 220
HEIGHT = 176
BACKGROUND = "underwater_world_220x176.raw"

# Safe SPI speed already verified for your old slideshow.
# After confirming that everything works you can try 4_000_000 or 8_000_000.
SPI_HZ = 1_000_000
FRAME_INTERVAL_MS = 150  # target frame spacing; real rate depends on SPI
USE_RAM_BACKGROUND_CACHE = True  # speeds up moving objects when memory allows

ENABLE_FISH = True
ENABLE_JELLYFISH = True
ENABLE_BUBBLES = True
ENABLE_SWAYING_KELP = True
ENABLE_SUN_GLINTS = True

FISH_SPEED = 1       # set 2 for faster swimming
BUBBLE_SPEED = 1     # set 2 for quicker rising bubbles

PIN_SCK = 6
PIN_MOSI = 7
PIN_RS = 8
PIN_RST = 9
PIN_CS = 10
PIN_LED = 11

# Every RAW pixel is two bytes in RGB565 big-endian.
EXPECTED_BYTES = WIDTH * HEIGHT * 2


# ==========================================================================
# 02. RGB565 SPRITE COLORS
# ==========================================================================
def rgb565(r, g, b):
    """Convert ordinary 0..255 RGB channels to two LCD-ready bytes."""
    value = ((r & 248) << 8) | ((g & 252) << 3) | (b >> 3)
    return (value >> 8, value & 255)


COLORS = {
    "o": rgb565(255, 144, 39),  # clownfish body
    "t": rgb565(255, 190, 67),  # fins and tail
    "w": rgb565(245, 251, 236),  # white fish stripes
    "e": rgb565(16, 32, 53),    # fish eyes
    "k": rgb565(21, 52, 89),    # dark outlines
    "y": rgb565(254, 218, 77),  # tropical yellow
    "c": rgb565(49, 214, 238),  # cyan fish / bubbles
    "u": rgb565(65, 134, 242),  # blue fish
    "p": rgb565(233, 126, 238), # jellyfish dome
    "q": rgb565(251, 183, 249), # jellyfish highlights
    "v": rgb565(138, 107, 232), # jellyfish dark edge
    "g": rgb565(48, 194, 107),  # kelp blades
    "l": rgb565(124, 231, 121), # kelp highlights
    "s": rgb565(189, 248, 253), # light sparkle
}


# ==========================================================================
# 03. PIXEL-ART TEMPLATES (a period is a transparent pixel)
# ==========================================================================
# Fish points LEFT in its original template; horizontal flipping is used
# for the fish swimming right. The sprite sheet is stored in Python text,
# not another RAW file: background RAW is the ONLY background asset.
CLOWNFISH = (
    "........kk..........",
    "....kkkooook...tt...",
    "...koooooooooktttt..",
    "..keoowooowooookttt.",
    ".koooowooowoooooktt.",
    "..koooowooowooookttt.",
    "...koooooooooktttt..",
    "....kkkooook...tt...",
    "........kk..........",
)

MINIFISH = (
    "...kkk......",
    ".kcyyyyk.tt..",
    "kecyyyyykttt.",
    ".kcyyyyk.tt..",
    "...kkk......",
)

JELLY_A = (
    "....vvv.....",
    "..vpppppv...",
    ".vppqqpppv..",
    "vpppppppppv.",
    "vpppppppppv.",
    ".vvvvvvvvv..",
    "..p.p.p.p...",
    "..p.p.p.p...",
    ".p..p..p.p..",
    ".p..p..p.p..",
    "p...p...p...",
)

JELLY_B = (
    "....vvv.....",
    "..vpppppv...",
    ".vppqqpppv..",
    "vpppppppppv.",
    "vpppppppppv.",
    ".vvvvvvvvv..",
    "..p.p.p.p...",
    "...p.p.p....",
    "..p...p.p...",
    ".p.....p....",
    "..p...p..p..",
)


# ==========================================================================
# 04. TINY PROCEDURAL PIXEL-ART SPRITES
# ==========================================================================
def flip_horizontal(rows):
    # MicroPython on RP2040 does not support string slicing with step=-1.
    # Reverse each row by indexing through a descending range instead.
    return tuple(
        "".join(row[i] for i in range(len(row) - 1, -1, -1))
        for row in rows
    )


def bubble_art(size):
    """Outline + specular dot; transparent elsewhere."""
    rows = []
    center = (size - 1) / 2
    radius = (size - 1) / 2
    for y in range(size):
        row = []
        for x in range(size):
            d = math.sqrt((x - center) ** 2 + (y - center) ** 2)
            if abs(d - radius * 0.80) < 0.72:
                row.append("s" if x < center else "c")
            else:
                row.append(".")
        rows.append("".join(row))
    if size >= 5:
        row = list(rows[1])
        row[1] = "s"
        rows[1] = "".join(row)
    return tuple(rows)


def kelp_art(phase):
    """Build slightly different stems to imitate underwater water flow."""
    width = 15
    height = 26
    canvas = [["." for _ in range(width)] for _ in range(height)]
    for row in range(height):
        # Root is at x=7, top sways back and forth.
        sway = int(3 * math.sin(row * 0.15 + phase * 0.60))
        x = 7 + int(sway * (height - row) / height)
        if x < 1:
            x = 1
        if x > width - 2:
            x = width - 2
        canvas[row][x] = "g"
        if row % 6 == 2 and x > 2:
            canvas[row][x - 1] = "l"
            canvas[max(0, row - 1)][x - 2] = "g"
        elif row % 6 == 5 and x < width - 3:
            canvas[row][x + 1] = "l"
            canvas[max(0, row - 1)][x + 2] = "g"
    return tuple("".join(row) for row in canvas)


def glint_art(phase):
    if phase == 0:
        return ("..s..", ".scs.", "..s..")
    return (".....", ".sss.", ".....")


BUBBLE_3 = bubble_art(3)
BUBBLE_5 = bubble_art(5)
BUBBLE_7 = bubble_art(7)
KELP_FRAMES = tuple(kelp_art(i) for i in range(8))
FISH_RIGHT = flip_horizontal(CLOWNFISH)
SMALL_RIGHT = flip_horizontal(MINIFISH)


# ==========================================================================
# 05. SPRITE INSTANCE DATA
# ==========================================================================
# Each sprite is (x, y, rows). The symbols in rows are converted to RGB565.
# Instances are drawn in list order, with the last one on top.

def make_sprite(x, y, art):
    return (int(x), int(y), art)


def sprite_rect(sprite):
    x, y, art = sprite
    return (x, y, max(len(row) for row in art), len(art))


def make_scene():
    """Create small persistent scene objects, without allocating frames."""
    scene = []
    if ENABLE_BUBBLES:
        # Several columns, staggered in height so the display looks alive.
        for idx in range(10):
            scene.append({
                "kind": "bubble",
                "x": [19, 24, 59, 98, 129, 177, 184, 199, 73, 157][idx],
                "y": 12 + (idx * 31) % 152,
                "seed": idx * 19,
                "size": (3, 5, 7)[idx % 3],
                "rate": 1 + (idx % 2),
            })
    if ENABLE_FISH:
        scene.extend((
            {"kind": "fish", "x": -25, "lane": 62, "vx": 2,
             "phase": 0, "art": FISH_RIGHT},
            {"kind": "fish", "x": 222, "lane": 97, "vx": -1,
             "phase": 24, "art": CLOWNFISH},
            {"kind": "fish", "x": 90, "lane": 126, "vx": 1,
             "phase": 13, "art": SMALL_RIGHT},
            {"kind": "fish", "x": 160, "lane": 40, "vx": -1,
             "phase": 50, "art": MINIFISH},
        ))
    if ENABLE_JELLYFISH:
        scene.extend((
            {"kind": "jelly", "x": 43, "lane": 86, "phase": 2},
            {"kind": "jelly", "x": 170, "lane": 112, "phase": 28},
        ))
    if ENABLE_SUN_GLINTS:
        for idx, x in enumerate((63, 110, 155)):
            scene.append({"kind": "glint", "x": x, "y": 15 + idx * 7,
                          "phase": idx * 5})
    if ENABLE_SWAYING_KELP:
        for idx, x in enumerate((54, 112, 198)):
            scene.append({"kind": "kelp", "x": x, "y": HEIGHT - 27,
                          "phase": idx * 2})
    return scene


def next_sprite(obj, frame):
    """Compute the sprite's current image and position, no hardware access."""
    kind = obj["kind"]
    if kind == "bubble":
        size = obj["size"]
        # Each bubble wraps to the seabed and drifts gently side to side.
        vertical = (frame * obj["rate"] * BUBBLE_SPEED + obj["seed"])
        y = HEIGHT - 7 - (vertical % (HEIGHT + 14))
        x = obj["x"] + int(3 * math.sin(frame * 0.15 + obj["seed"]))
        rows = BUBBLE_3 if size == 3 else BUBBLE_5 if size == 5 else BUBBLE_7
        return make_sprite(x, y, rows)

    if kind == "fish":
        x = obj["x"] + frame * obj["vx"] * FISH_SPEED
        width = len(obj["art"][0])
        travel = WIDTH + width + 24
        if obj["vx"] > 0:
            x = (x + width + 12) % travel - width - 12
        else:
            x = WIDTH + 12 - ((WIDTH + 12 - x) % travel)
        y = obj["lane"] + int(3 * math.sin((frame + obj["phase"]) * 0.16))
        return make_sprite(x, y, obj["art"])

    if kind == "jelly":
        phase = frame + obj["phase"]
        x = obj["x"] + int(8 * math.sin(phase * 0.055))
        y = obj["lane"] + int(6 * math.cos(phase * 0.047))
        rows = JELLY_A if (phase // 5) % 2 else JELLY_B
        return make_sprite(x, y, rows)

    if kind == "glint":
        phase = frame + obj["phase"]
        x = obj["x"] + int(6 * math.sin(phase * 0.05))
        rows = glint_art((phase // 7) % 2)
        return make_sprite(x, obj["y"], rows)

    if kind == "kelp":
        phase = ((frame // 5) + obj["phase"]) % len(KELP_FRAMES)
        return make_sprite(obj["x"], obj["y"], KELP_FRAMES[phase])

    return make_sprite(0, 0, (".",))


# ==========================================================================
# 06. DIRTY RECTANGLE COMPOSITING / RESTORE TRUE BACKGROUND
# ==========================================================================
def clip_rect(rect):
    x, y, w, h = rect
    x1 = max(0, x)
    y1 = max(0, y)
    x2 = min(WIDTH, x + w)
    y2 = min(HEIGHT, y + h)
    if x1 >= x2 or y1 >= y2:
        return None
    return (x1, y1, x2 - x1, y2 - y1)


def intersect(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def joined(a, b):
    x1 = min(a[0], b[0])
    y1 = min(a[1], b[1])
    x2 = max(a[0] + a[2], b[0] + b[2])
    y2 = max(a[1] + a[3], b[1] + b[3])
    return (x1, y1, x2 - x1, y2 - y1)


def gather_dirty(previous, current):
    """Redraw old and new sprite positions; optimize small overlaps."""
    rects = []
    for old, new in zip(previous, current):
        if old == new:
            continue
        old_box = clip_rect(sprite_rect(old))
        new_box = clip_rect(sprite_rect(new))
        if old_box is not None:
            rects.append(old_box)
        if new_box is not None:
            rects.append(new_box)

    # Merge close/overlapping rectangles only if the merged region is small.
    # Avoid flushing expensive full-screen rectangles over a slow SPI link.
    result = []
    for candidate in rects:
        merged = True
        while merged:
            merged = False
            for index in range(len(result)):
                other = result[index]
                combined = joined(candidate, other)
                if (intersect(candidate, other) and
                        combined[2] * combined[3] <= 900):
                    candidate = combined
                    result.pop(index)
                    merged = True
                    break
        result.append(candidate)
    return result


def paint_region(raw_file, display, spi, box, sprites, cache=None):
    """Rebuild a rectangle from flash and overlay all intersecting sprites.

    Unlike drawing over the previous sprite, this never leaves trails:
    the old pixel colors are restored from the exact RAW background.
    Memory usage depends only on rectangle size, not screen size.
    """
    x, y, width, height = box
    row_bytes = width * 2
    buffer = bytearray(row_bytes * height)

    # Source pixels from RAM if there is room, or fall back to flash.
    for row in range(height):
        src_offset = ((y + row) * WIDTH + x) * 2
        start = row * row_bytes
        if cache is not None:
            buffer[start:start + row_bytes] = cache[src_offset:src_offset + row_bytes]
        else:
            raw_file.seek(src_offset)
            pixels = raw_file.read(row_bytes)
            if len(pixels) != row_bytes:
                raise OSError("Background RAW incomplete")
            buffer[start:start + row_bytes] = pixels

    # Composite nontransparent pixel-art sprites on that background.
    for sprite in sprites:
        if not intersect(box, sprite_rect(sprite)):
            continue
        sx, sy, art = sprite
        first_y = max(y, sy)
        last_y = min(y + height, sy + len(art))
        for screen_y in range(first_y, last_y):
            art_row = art[screen_y - sy]
            first_x = max(x, sx)
            last_x = min(x + width, sx + len(art_row))
            for screen_x in range(first_x, last_x):
                color = COLORS.get(art_row[screen_x - sx])
                if color is None:
                    continue  # Period means transparent
                index = ((screen_y - y) * width + (screen_x - x)) * 2
                buffer[index] = color[0]
                buffer[index + 1] = color[1]

    # One LCD transaction, instead of thousands of fill_rect() calls.
    display.window_begin(x, y, width, height)
    try:
        spi.write(buffer)
    finally:
        display.window_end()


# ==========================================================================
# 07. LOAD BACKGROUND EXACTLY ONCE
# ==========================================================================
def show_background(display, spi):
    """Fill the LCD in small slices: no 77-KB framebuffer is required."""
    display.window_begin(0, 0, WIDTH, HEIGHT)
    try:
        with open(BACKGROUND, "rb") as background:
            remaining = EXPECTED_BYTES
            while remaining:
                block = background.read(min(4096, remaining))
                if not block:
                    raise OSError("Background file too short: " + BACKGROUND)
                spi.write(block)
                remaining -= len(block)
    finally:
        display.window_end()


def validate_background():
    try:
        import os
        length = os.stat(BACKGROUND)[6]
    except OSError:
        raise OSError("Missing " + BACKGROUND + " in Pico root folder")
    if length != EXPECTED_BYTES:
        raise OSError("Wrong RAW length: {} != {}".format(length, EXPECTED_BYTES))


# ==========================================================================
# 08. MICROCONTROLLER / DISPLAY SETUP
# ==========================================================================
def initialize_display():
    # Identical tested wiring from the landscape slideshow project.
    backlight = Pin(PIN_LED, Pin.OUT, value=1)
    spi = SPI(0, baudrate=SPI_HZ, polarity=0, phase=0,
              sck=Pin(PIN_SCK), mosi=Pin(PIN_MOSI))
    display = ili9225.ILI9225(spi, ss_pin=PIN_CS,
                              rs_pin=PIN_RS, rst_pin=PIN_RST, rotation=1)
    return backlight, spi, display


# ==========================================================================
# 09. ANIMATION LOOP
# ==========================================================================
def run_aquarium(display, spi):
    print("Loading underwater world, {} bytes".format(EXPECTED_BYTES))
    validate_background()
    show_background(display, spi)
    gc.collect()

    objects = make_scene()
    print("Underwater world running with {} moving objects".format(len(objects)))

    # Keep the background file open for efficient row-level random reads.
    with open(BACKGROUND, "rb") as raw_file:
        cache = None
        if USE_RAM_BACKGROUND_CACHE:
            gc.collect()
            try:
                free = gc.mem_free()
            except AttributeError:
                free = 0
            if free >= EXPECTED_BYTES + 30000:
                try:
                    cache = memoryview(raw_file.read(EXPECTED_BYTES))
                    print("Background cached in RAM for smoother movement")
                except MemoryError:
                    cache = None
                    gc.collect()
            if cache is None:
                print("Limited heap: using safe flash streaming instead")
        frame = 0
        previous = []
        while True:
            started = time.ticks_ms()
            current = [next_sprite(obj, frame) for obj in objects]
            if not previous:
                dirty = [r for r in (clip_rect(sprite_rect(s)) for s in current)
                         if r is not None]
            else:
                dirty = gather_dirty(previous, current)

            for box in dirty:
                paint_region(raw_file, display, spi, box, current, cache)

            previous = current
            frame += 1
            if frame % 40 == 0:
                gc.collect()

            elapsed = time.ticks_diff(time.ticks_ms(), started)
            if elapsed < FRAME_INTERVAL_MS:
                time.sleep_ms(FRAME_INTERVAL_MS - elapsed)


def main():
    _backlight, spi, display = initialize_display()
    try:
        run_aquarium(display, spi)
    except KeyboardInterrupt:
        print("Aquarium stopped by user")
    except Exception as exc:
        print("UNDERWATER ERROR:", exc)
        # Avoid hiding the underlying problem behind a complicated GUI.
        # The traceback will be visible in your Ubuntu terminal.
        raise


if __name__ == "__main__":
    main()
