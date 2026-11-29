import json, sys
import numpy as np
sys.path.insert(0, 'tools/forge'); sys.path.insert(1, 'tools')
import mcp_server

def fetch(x1, z1, x2, z2, surface="terrain", y1=-64, y2=320, tile=512):
    """-> dict(heights[z,x], blocks[z,x] (str), biomes[z,x] (str), x0, z0). Tiles <=512x512, load=true."""
    W, L = x2 - x1 + 1, z2 - z1 + 1
    H = np.full((L, W), -9999, dtype=np.int32)
    B = np.empty((L, W), dtype=object); BI = np.empty((L, W), dtype=object)
    for tz in range(z1, z2 + 1, tile):
        for tx in range(x1, x2 + 1, tile):
            ex, ez = min(tx + tile - 1, x2), min(tz + tile - 1, z2)
            d = mcp_server._bridge().get("region", dim="minecraft:overworld", x1=tx, y1=y1, z1=tz, x2=ex, y2=y2, z2=ez,
                                         mode="heightmap", surface=surface, load="true")
            w, l = d["size"][0], d["size"][1]
            hs = [(-9999 if h is None else h) for h in d["heights"]]
            bl = []
            for c, v in d["blocks_rle"]:
                bl.extend([d["block_palette"][v] if v >= 0 else None] * c)
            bi = []
            for c, v in d["biomes_rle"]:
                bi.extend([d["biome_palette"][v] if v >= 0 else None] * c)
            H[tz - z1:tz - z1 + l, tx - x1:tx - x1 + w] = np.array(hs).reshape(l, w)
            B[tz - z1:tz - z1 + l, tx - x1:tx - x1 + w] = np.array(bl, dtype=object).reshape(l, w)
            BI[tz - z1:tz - z1 + l, tx - x1:tx - x1 + w] = np.array(bi, dtype=object).reshape(l, w)
    return dict(h=H, b=B, bi=BI, x0=x1, z0=z1)
