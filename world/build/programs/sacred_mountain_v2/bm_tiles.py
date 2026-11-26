"""fetch BlueMap lowres tiles (lod 1, 500-block tiles, colour = top half) round the build and compose one top view"""
import urllib.request, io, sys
from PIL import Image
x1, z1, x2, z2 = -4600, -1100, -4180, -680
out = Image.new('RGB', (x2 - x1, z2 - z1))
for tx in range(x1 // 500, (x2 - 1) // 500 + 1):
    for tz in range(z1 // 500, (z2 - 1) // 500 + 1):
        d = urllib.request.urlopen(f'http://localhost:8101/maps/tensura/tiles/1/x{tx}/z{tz}.png').read()
        im = Image.open(io.BytesIO(d)).convert('RGB').crop((0, 0, 500, 500))
        out.paste(im, (tx * 500 - x1, tz * 500 - z1))
out.resize((out.width * 2 // 2, out.height * 2 // 2), Image.NEAREST).save(sys.argv[1] if len(sys.argv) > 1 else 'bm_top.png')
