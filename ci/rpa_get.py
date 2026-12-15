"""Copy one file out of a Ren'Py RPA-3.0 archive (on the runner only).
usage: rpa_get.py <archive.rpa> <name inside> <out file>"""
import pickle, sys, zlib
arc, name, out = sys.argv[1:4]
with open(arc, 'rb') as f:
    head = f.readline().split()
    off, key = int(head[1], 16), int(head[2], 16)
    f.seek(off)
    idx = pickle.loads(zlib.decompress(f.read()), encoding='latin1')
    idx = {(k.decode('latin1') if isinstance(k, bytes) else k): v for k, v in idx.items()}
    if name not in idx:
        sys.exit("not in archive: " + name)
    o, l, *rest = idx[name][0]
    pre = rest[0] if rest else b''
    if isinstance(pre, str): pre = pre.encode('latin1')
    f.seek(o ^ key)
    data = pre + f.read((l ^ key) - len(pre))
open(out, 'wb').write(data)
print(out, len(data))
