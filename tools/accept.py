"""Only accept a self-contained model, never a tree of files from the build."""
import json
from pathlib import Path
import struct
import sys


def accept(path, destination):
    if path.is_symlink() or not path.is_file() or not 1024 < path.stat().st_size < 100*1024**2:
        raise ValueError('Expected a regular GLB below the GitHub file limit')
    data = path.read_bytes()
    magic, version, size, length, tag = struct.unpack_from('<4sIII4s', data)
    if (magic,version,size,tag) != (b'glTF',2,len(data),b'JSON'):
        raise ValueError('Bad glTF header')
    end = 20 + length
    if struct.unpack_from('<I4s',data,end) != (len(data)-end-8,b'BIN\0'):
        raise ValueError('Bad GLB binary payload')
    model = json.loads(data[20:end])
    if model['asset']['version'] != '2.0' or len(model['buffers'])!=1 or len(model['scenes'][0]['nodes'])!=28:
        raise ValueError('Missing campus sections')
    if any('uri' in x for x in model['buffers'] + model.get('images', [])):
        raise ValueError('Unexpected external resource')
    if destination.is_symlink():
        raise ValueError('Refusing indirect destination')
    destination.write_bytes(data)


if __name__=='__main__':
    accept(Path(sys.argv[1]),Path('campus.glb'))
