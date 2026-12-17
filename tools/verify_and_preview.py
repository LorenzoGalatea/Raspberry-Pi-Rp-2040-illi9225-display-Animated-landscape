"""Desktop-only verification/preview tool. Run from the project root.
Requires Pillow. Does not communicate with the Pico.
"""
import sys
import types
import importlib.util
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.modules.setdefault('machine', types.SimpleNamespace(Pin=object, SPI=object))
sys.modules.setdefault('ili9225', types.SimpleNamespace(ILI9225=object))
spec = importlib.util.spec_from_file_location('underwater_source', ROOT/'main.py')
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)

BASE = (ROOT/'raw'/app.BACKGROUND).read_bytes()
assert len(BASE) == app.EXPECTED_BYTES
app.BACKGROUND = "raw/" + app.BACKGROUND

class EmulatedDisplay:
    def __init__(self):
        self.fb = bytearray(app.EXPECTED_BYTES)
        self.region = None
        self.cursor = 0
    def window_begin(self, x, y, w, h):
        if self.region is not None:
            raise AssertionError('nested transactions')
        self.region = (x,y,w,h)
        self.cursor = 0
    def window_end(self):
        x,y,w,h = self.region
        assert self.cursor == w*h*2, (self.region, self.cursor)
        self.region = None
    def write(self, data):
        x,y,w,h = self.region
        assert len(data)%2 == 0
        for i in range(0, len(data), 2):
            off=(self.cursor+i)//2
            dest=((y+off//w)*app.WIDTH+(x+off%w))*2
            self.fb[dest:dest+2]=data[i:i+2]
        self.cursor += len(data)
        assert self.cursor <= w*h*2


def expected(current):
    fb=bytearray(BASE)
    for sx,sy,rows in current:
        for iy, row in enumerate(rows):
            y=sy+iy
            if y<0 or y>=app.HEIGHT:
                continue
            for ix, symbol in enumerate(row):
                x=sx+ix
                if x<0 or x>=app.WIDTH:
                    continue
                c=app.COLORS.get(symbol)
                if c:
                    pos=(y*app.WIDTH+x)*2
                    fb[pos],fb[pos+1]=c
    return bytes(fb)


def fb_to_image(fb):
    return Image.frombytes('RGB', (app.WIDTH,app.HEIGHT),
                           bytes(fb), 'raw', 'BGR;16B')

# Pillow raw mode BGR;16B may not exist in all versions; manually reconstruct
# via scalar RGB565 -> RGB888 lookups if necessary.
def image_from_rgb565(fb):
    pixels=[]
    for i in range(0, len(fb), 2):
        v=(fb[i]<<8)|fb[i+1]
        r=(v>>11)&31; g=(v>>5)&63; b=v&31
        pixels.append(((r*255)//31,(g*255)//63,(b*255)//31))
    im=Image.new('RGB',(app.WIDTH,app.HEIGHT))
    im.putdata(pixels)
    return im


def test_and_animate():
    display=EmulatedDisplay()
    with (ROOT/app.BACKGROUND).open('rb') as raw:
        app.show_background(display,display)
        assert bytes(display.fb)==BASE
        scene=app.make_scene()
        assert len(scene)>10
        print('Sprite count:',len(scene))
        previous=[]
        for frame in [0,1,2,3,4,5,6,10,20,35,60,90,120,180,210,280]:
            current=[app.next_sprite(obj,frame) for obj in scene]
            dirty = app.gather_dirty(previous,current) if previous else [r for r in (app.clip_rect(app.sprite_rect(s)) for s in current) if r]
            for box in dirty:
                app.paint_region(raw, display, display, box, current)
            assert bytes(display.fb)==expected(current), f'PIXEL MISMATCH flash frame={frame}'
            # Repaint with RAM cache and compare to the same ground truth.
            for box in dirty:
                app.paint_region(raw, display, display, box, current, memoryview(BASE))
            assert bytes(display.fb)==expected(current), f'PIXEL MISMATCH cache frame={frame}'
            previous=current
    print('PASS: flash and RAM-cached patch rendering both match expected pixels')

    frame_images=[]
    frames=[]
    for frame in range(0,84,3):
        sprites=[app.next_sprite(o,frame) for o in scene]
        im=image_from_rgb565(expected(sprites))
        frame_images.append(im)
        frames.append(frame)
    first=frame_images[1].resize((880,704),Image.Resampling.NEAREST)
    first.save(ROOT/'previews'/'underwater_animated_frame.png')
    frame_images[0].save(ROOT/'previews'/'underwater_animated_frame_220x176.png')
    frame_images[0].save(ROOT/'previews'/'underwater_world_animation.gif',save_all=True,
                         append_images=frame_images[1:],duration=240,loop=0,optimize=True)
    print('Saved PNG and animated GIF. GIF size:',(ROOT/'previews'/'underwater_world_animation.gif').stat().st_size)

if __name__=='__main__':
    test_and_animate()
