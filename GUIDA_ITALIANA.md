# Acquario digitale su Raspberry Pi Pico

Il Pico RP2040 disegna pesci, meduse e bolle su uno sfondo fisso. Per usarlo bastano il display ILI9225 da 2,2″, i cavetti e un cavo USB dati. Le [foto del montaggio](README.md#photos-of-the-actual-assembly) mostrano il circuito reale.

## Collegamenti a scheda scollegata

Leggi le sigle sulla scheda e sul display. I numeri GP indicano i segnali e differiscono dai numeri fisici dei piedini.

| ILI9225 | Pico | Piedino fisico |
|---|---|---:|
| CLK | GP6 (SPI0 SCK) | 9 |
| SDI | GP7 (SPI0 MOSI) | 10 |
| RS | GP8 | 11 |
| RST | GP9 | 12 |
| CS | GP10 | 14 |
| LED | GP11 | 15 |
| GND | GND | 13 |
| VCC | Vedi avvertenza | — |

**Prima di alimentare il display**, verifica lo schema e il ponticello J1 del tuo modulo. Solo per la scheda in foto, verificata con J1 aperto, VCC è collegato a VBUS (piedino 40, circa 5 V da USB). Altre revisioni richiedono 3,3 V. Non applicare mai 5 V ai GPIO del Pico. Lascia scollegati i pin NC e quelli della microSD.

## Prima accensione da Ubuntu

Installa MicroPython per [Pico RP2040](https://micropython.org/download/RPI_PICO/) se necessario. Per installarlo, tieni premuto BOOTSEL mentre colleghi il Pico, rilascia il pulsante e copia il file UF2 sul volume RPI-RP2. Il Pico si riavvierà.

Dalla cartella del progetto, con Python 3, venv e curl disponibili, esegui questi comandi.

```bash
python3 -m venv ~/pico-env
source ~/pico-env/bin/activate
python -m pip install mpremote
ls /dev/ttyACM*
mpremote connect /dev/ttyACM0 fs ls
```

Sostituisci /dev/ttyACM0 se il dispositivo usa una porta diversa. Se sul Pico manca il [driver ILI9225](https://github.com/burgrp/micropython-ili9225), installalo con questi due comandi. Conserva il driver esistente se funziona già.

```bash
curl -fL https://raw.githubusercontent.com/burgrp/micropython-ili9225/master/ili9225.py -o ili9225.py
mpremote connect /dev/ttyACM0 fs cp ili9225.py :ili9225.py
```

Copia lo sfondo RGB565 da 77.440 byte nella directory principale del Pico e prova l’animazione.

```bash
mpremote connect /dev/ttyACM0 fs cp raw/underwater_world_220x176.raw :underwater_world_220x176.raw
mpremote connect /dev/ttyACM0 run main.py
```

Per interrompere la prova premi Ctrl+C. Se vuoi avviare l’acquario a ogni accensione, salva prima una copia di un eventuale main.py già presente sul Pico, poi esegui i comandi seguenti.

```bash
mpremote connect /dev/ttyACM0 fs cp main.py :main.py
mpremote connect /dev/ttyACM0 reset
```

## Verifica su PC

Con l’ambiente virtuale attivo, installa Pillow con `python -m pip install Pillow` ed esegui `python tools/verify_and_preview.py` dalla radice del progetto. Il test confronta i pixel dei fotogrammi simulati con quelli attesi, sia con lettura da flash sia con cache in RAM. Rigenera anche le anteprime in `previews/`. Il test non verifica il cablaggio o la velocità del display fisico.
