import mca, struct, zlib, glob, re, collections
def chunks(data):
    for i in range(1024):
        off = int.from_bytes(data[4*i:4*i+3], 'big')
        if not off: continue
        p = off * 4096; ln = struct.unpack_from('>i', data, p)[0]
        try: raw = zlib.decompress(data[p+5:p+4+ln])
        except Exception: continue
        if b'grave' not in raw and b'ttl' not in raw: continue
        yield mca.NBT(raw).root()
res = collections.defaultdict(list)
for f in glob.glob('regions/*.mca'):
    data = open(f, 'rb').read()
    for r in chunks(data):
        for be in r.get('block_entities', []):
            if 'grave' in be.get('id', ''):
                res[be.get('ownerName')].append((be['x'], be['y'], be['z']))
for k, v in res.items():
    xs = sorted(set((x // 16 * 16, z // 16 * 16) for x, y, z in v))
    print(k, len(v), xs[:4])
