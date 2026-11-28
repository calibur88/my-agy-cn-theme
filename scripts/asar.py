"""Read and rebuild Electron ASAR archives while preserving unpacked dependencies."""
import copy
import hashlib
import json
import struct
from pathlib import Path


class Asar:
    def __init__(self, path):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        self.base = 8 + struct.unpack_from('<I', self.data, 4)[0]
        size = struct.unpack_from('<I', self.data, 12)[0]
        self.header = json.loads(self.data[16:16 + size])
        self.entries = {}
        self._walk(self.header)

    def _walk(self, node, prefix=''):
        for name, entry in node.get('files', {}).items():
            path = prefix + name
            if 'files' in entry:
                self._walk(entry, path + '/')
            else:
                self.entries[path] = entry

    def read(self, name):
        entry = self.entries[name]
        if entry.get('unpacked') or 'link' in entry:
            raise ValueError('Not a packed file: ' + name)
        start = self.base + int(entry['offset'])
        return self.data[start:start + entry['size']]

    @property
    def version(self):
        return json.loads(self.read('package.json'))['version']

    @property
    def sha256(self):
        return hashlib.sha256(self.data).hexdigest()

    def extract(self, destination):
        destination = Path(destination).resolve()
        for name, entry in self.entries.items():
            if entry.get('unpacked') or 'link' in entry:
                continue
            output = (destination / name).resolve()
            if not output.is_relative_to(destination):
                raise ValueError('Unsafe ASAR path')
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(self.read(name))

    def rebuild(self, source, output):
        header = copy.deepcopy(self.header)
        chunks = []
        offset = 0
        def pack(node, prefix=''):
            nonlocal offset
            for name, entry in node.get('files', {}).items():
                path = prefix + name
                if 'files' in entry:
                    pack(entry, path + '/')
                elif not entry.get('unpacked') and 'link' not in entry:
                    local = Path(source) / path
                    payload = local.read_bytes() if local.is_file() else self.read(path)
                    entry['size'] = len(payload)
                    entry['offset'] = str(offset)
                    if 'integrity' in entry:
                        block = entry['integrity'].get('blockSize', 4194304)
                        entry['integrity'] = {'algorithm': 'SHA256', 'hash': hashlib.sha256(payload).hexdigest(),
                            'blockSize': block, 'blocks': [hashlib.sha256(payload[i:i+block]).hexdigest() for i in range(0,len(payload),block)]}
                    chunks.append(payload)
                    offset += len(payload)
        pack(header)
        raw = json.dumps(header, ensure_ascii=False, separators=(',', ':')).encode()
        payload = struct.pack('<I', len(raw)) + raw
        payload += b'\0' * (-len(payload) % 4)
        pickle = struct.pack('<I', len(payload)) + payload
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(struct.pack('<II', 4, len(pickle)) + pickle + b''.join(chunks))
        return Asar(output)

    def validate(self, unpacked_directory=None):
        for name, entry in self.entries.items():
            if 'link' in entry:
                continue
            if entry.get('unpacked'):
                if unpacked_directory:
                    file = Path(unpacked_directory) / name
                    if not file.is_file() or file.stat().st_size != entry['size']:
                        raise ValueError('Missing/mismatched dependency: ' + name)
                continue
            data = self.read(name)
            if len(data) != entry['size']:
                raise ValueError('Truncated ASAR entry: ' + name)
            if 'integrity' in entry:
                integrity = entry['integrity']
                if hashlib.sha256(data).hexdigest() != integrity['hash']:
                    raise ValueError('Integrity mismatch: ' + name)
                size = integrity['blockSize']
                actual = [hashlib.sha256(data[i:i+size]).hexdigest() for i in range(0,len(data),size)]
                if actual != integrity['blocks']:
                    raise ValueError('Block integrity mismatch: ' + name)
