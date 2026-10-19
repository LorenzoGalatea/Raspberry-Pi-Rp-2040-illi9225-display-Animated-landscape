# Underwater World — Raspberry Pi Pico RP2040 + ILI9225

**Animated pixel-art aquarium** for a Raspberry Pi Pico (original RP2040) and a
2.2-inch **ILI9225 TFT (176 × 220; landscape 220 × 176)**. The display always
shows **one underwater background**; colorful fish swim across it, jellyfish
float, bubbles rise, kelp moves gently, and sunlight glints appear.

The project uses **MicroPython**, was prepared using an **Ubuntu Linux**
computer and uses the same SPI0 wiring as the working physical build shown
below. **No buttons, microSD connection, audio amplifier, speaker, or Wi-Fi
are required.** It is powered over USB.

**[Guida completa in italiano](GUIDA_ITALIANA.md)**

## Photos of the actual assembly

These three photographs are included in this repository, under `photos/`.

### 1 — The aquarium on the physical ILI9225

![Real underwater pixel-art aquarium displayed on the ILI9225 connected to Raspberry Pi Pico](photos/01_aquarium_running.jpeg)

The underwater background running on the real 2.2-inch TFT. The moving fish,
medusae and bubbles are drawn by MicroPython over the scene. This is a photo
of the hardware; the animation preview below is a PC-generated simulation.

### 2 — Back of the TFT module and its pin labels

![Back of the red ILI9225 display module showing SPI header, microSD connector and pin labels](photos/02_ili9225_back_pins.jpeg)

The display's main header is labelled with signals such as `CS`, `RST`, `RS`,
`SDI`, `CLK`, `LED`, `NC`, `GND` and `VCC`. The separate `SD_CS`, `SD_MOSI`,
`SD_MISO` and `SD_SCK` pins belong to the **microSD interface and are not used**
by this project. The extra `NC` pins are left disconnected.

### 3 — Raspberry Pi Pico headers and Dupont connections

![Back of Raspberry Pi Pico RP2040 with soldered male pin headers and connected female Dupont leads](photos/03_pico_gpio_headers.jpeg)

The Pico uses **male headers soldered to the board** and **female–female
Dupont wires** to connect to the display. Read the silkscreen `GPx` labels
carefully; GPIO numbering differs from physical pin numbering. Use the wiring
table below rather than inferring connections from wire colors.

## Animation preview

![Animated simulated underwater world](previews/underwater_world_animation.gif)

The GIF is a **desktop simulation**, not a measured recording of the Pico's
frame rate.

## What is in the project?

| File / directory | Purpose |
|---|---|
| `main.py` | MicroPython aquarium: animated fish, jellyfish, bubbles, waving plants, light glints |
| `raw/underwater_world_220x176.raw` | **Only background**, RGB565 big-endian, exactly **77,440 bytes** |
| `photos/` | Three photographs of the actual Pico + TFT build |
| `previews/underwater_background_220x176.png` | Still background preview |
| `previews/underwater_animated_frame.png` | Example simulated frame |
| `previews/underwater_world_animation.gif` | Simulated animation preview |
| `tools/` | Optional PC conversion and preview/verification utilities |
| `GUIDA_ITALIANA.md` | Italian installation and wiring instructions |

The ILI9225 driver (`ili9225.py`) is provided by the original author at
[burgrp/micropython-ili9225](https://github.com/burgrp/micropython-ili9225),
**not bundled here**. It must be present on the Pico filesystem.

## Parts and tools

- Raspberry Pi Pico **original RP2040** board.
- Compatible **ILI9225 2.2-inch** SPI TFT module, 176 × 220 pixels.
- **2 × 20-pin male header strips**, soldered to the Pico if not already fitted.
- **Female-to-female (F–F) Dupont jumper wires** for the Pico/TFT connection.
- USB **data** cable and an **Ubuntu Linux** computer.
- **Soldering station**, solder and appropriate ventilation **only if the male headers still need soldering**.

You do **not** need an SD card, external power supply, buttons or an amplifier.
The microSD slot visible in photo 2 is unused.

### Header soldering basics

With the Pico **unplugged**, position the two male header strips in its 40
through-holes. Use a suitable holder or a breadboard *only to keep the strips
aligned*; do not solder the breadboard. Tack an end pin on each row, check
alignment, then solder the remaining pins. Inspect for solder bridges and
cold joints before applying power. A soldering station's hot tip can cause
burns; work with adequate ventilation.

## Wiring (the existing working configuration)

**Disconnect USB power before moving any wire.** The software assumes the
following wiring:

| TFT module pin | Pico signal | Physical Pico pin | Meaning |
|---|---|---:|---|
| `CLK` | `GP6` / **SPI0 SCK** | **9** | Serial clock |
| `SDI` | `GP7` / **SPI0 TX (MOSI)** | **10** | Pixel/command data from Pico |
| `RS` | `GP8` | **11** | Data versus command |
| `RST` | `GP9` | **12** | Controller reset |
| `CS` | `GP10` | **14** | Chip select |
| `LED` | `GP11` | **15** | Backlight enable (on this module) |
| `GND` | `GND` | **13** | Shared electrical ground |
| `VCC` | `VBUS` **only on the specific module verified with J1 open** | **40** | Module supply via USB |

**Important electrical warning:** The photographed red TFT PCB has a `J1`
solder jumper and a regulator configuration that matters to its supply
voltage. The earlier verified setup for this *specific board* used `VBUS`
(approximately 5 V from USB) with **J1 open**. Other ILI9225 boards may
require **3.3 V instead**. Confirm your own board revision, jumper and
schematic before powering it; **never connect 5 V to a Pico GPIO**. The
logical GPIO signals use 3.3 V.

### Why `CLK` and `SDI` are different

- `CLK` on the TFT is the **SCK** signal from GP6. It times the transmission.
- `SDI` is the TFT's **serial data input**, driven by GP7 **MOSI/TX**.
- **SPI0**, not SPI1, is the hardware controller associated with GP6/GP7.

## Ubuntu setup — from the project directory

This guide uses **Ubuntu** and the Python virtual environment `~/pico-env`.
If the environment and `mpremote` are already installed, skip the initial
setup commands.

### 1. Prepare Ubuntu tools (one time)

```bash
sudo apt update
sudo apt install -y python3 python3-venv git curl unzip
python3 -m venv ~/pico-env
source ~/pico-env/bin/activate
python -m pip install --upgrade pip mpremote
```

If `~/pico-env` already exists, just activate it; do not recreate it.

### 2. Install MicroPython on Pico (only if needed)

If you already run MicroPython, leave the firmware unchanged. Otherwise,
download the **original Raspberry Pi Pico RP2040** UF2 from the official
[MicroPython download page](https://micropython.org/download/RPI_PICO/).
Unplug the Pico, hold **BOOTSEL** while reconnecting USB, then drag the UF2
onto the `RPI-RP2` drive. The board will reboot into MicroPython.

### 3. Check the USB serial port

```bash
source ~/pico-env/bin/activate
ls /dev/ttyACM*
mpremote connect /dev/ttyACM0 fs ls
```

The device might be `/dev/ttyACM1` instead. If the serial port is denied by
Linux, check whether your user belongs to `dialout` (`groups`). Ubuntu may
require `sudo usermod -aG dialout "$USER"` followed by logout/login.

### 4. Make sure the original display driver is installed

Check the `fs ls` output for `ili9225.py`. If missing, while in the extracted
project directory run:

```bash
curl -L https://raw.githubusercontent.com/burgrp/micropython-ili9225/master/ili9225.py -o ili9225.py
mpremote connect /dev/ttyACM0 fs cp ili9225.py :ili9225.py
```

**Do not** overwrite a working driver unless needed. The driver is only
required **on the Pico**, alongside the program and RAW background.

### 5. Upload the *one* underwater background

Open a terminal in the **extracted project folder** (the one containing
`main.py` and `raw/`), and run:

```bash
source ~/pico-env/bin/activate
mpremote connect /dev/ttyACM0 fs cp raw/underwater_world_220x176.raw :underwater_world_220x176.raw
```

The colon before the second filename means **the Pico's internal filesystem**.
The RAW belongs in its **root directory**, not under `raw/` on the device.

### 6. Run the aquarium

```bash
mpremote connect /dev/ttyACM0 run main.py
```

The background should appear, followed by movement. Use **Ctrl+C** in the
Ubuntu terminal to stop the running code.

### 7. Make it run automatically after USB power-up

Only after confirming the test works:

```bash
mpremote connect /dev/ttyACM0 fs cp main.py :main.py
mpremote connect /dev/ttyACM0 reset
```

This places `main.py` in the Pico filesystem. It starts on boot without the
Ubuntu PC needing to send the program again. The USB port still provides
power (or another suitable regulated source can power the Pico).

## Settings and performance

Change these settings near the start of `main.py`:

```python
SPI_HZ = 1_000_000
FRAME_INTERVAL_MS = 150
USE_RAM_BACKGROUND_CACHE = True
ENABLE_FISH = True
ENABLE_JELLYFISH = True
ENABLE_BUBBLES = True
ENABLE_SWAYING_KELP = True
ENABLE_SUN_GLINTS = True
FISH_SPEED = 1
BUBBLE_SPEED = 1
```

Start at **1 MHz**, a safe tested transfer rate for the existing cabling.
You may try **4 MHz** later, then return to 1 MHz if you see corrupted pixels
or unstable transfers. Higher `FISH_SPEED` or `BUBBLE_SPEED` values move
objects further between frames; actual frame time depends on hardware.

The Pico's screen is **220 × 176** in landscape, with **2 bytes per RGB565
pixel**. Thus the one background is **77,440 bytes**. The program initially
streams the whole image from Flash and subsequently updates only **small
rectangles** for moving objects. It restores the corresponding background
pixels before drawing each sprite, avoiding trails. If enough heap memory
is available, it keeps the image in RAM for smoother updates.

## Troubleshooting

| Symptom | What to check |
|---|---|
| `NotImplementedError: only slices with step=1 ...` | Use the included **fixed** `main.py`; its `flip_horizontal()` works on RP2040 MicroPython. |
| Black / white screen | Verify power and GND, J1 arrangement, `LED`/GP11, and driver. |
| `ValueError: bad SCK pin` | Use **SPI(0)** with GP6/GP7; not SPI1. |
| `ImportError: no module named ili9225` | Upload the driver as `:ili9225.py`. |
| `Missing underwater_world_220x176.raw` | Upload the single RAW to the Pico filesystem **root**. |
| Incorrect or distorted pixels | Confirm RGB565 **big-endian**, image size and SPI connections. |
| `mpremote` cannot connect | Check USB data cable, serial port, `dialout` permissions, and other serial monitors. |
| Choppy animation | First confirm reliable 1 MHz operation; then try 4 MHz or fewer enabled effects. |

## Credits

- **ILI9225 driver:** [burgrp/micropython-ili9225](https://github.com/burgrp/micropython-ili9225).
- Underwater pixel-art background, animated sprites and documentation are
  part of this project; the three assembly photographs were supplied by the
  project owner.
