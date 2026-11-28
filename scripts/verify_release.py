"""Verify release ZIPs and reconstruct both patched trees with networking disabled."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from unittest import mock
import zipfile

import manage
from upstream import KINDS, local_archives


def file_hashes(directory):
    return {p.relative_to(directory).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in directory.rglob('*') if p.is_file()
            and '.git' not in p.relative_to(directory).parts and p.name!='.downstream-ready'}


def verify(output):
    output=Path(output).resolve()
    manifest=json.loads((output/'release-manifest.json').read_text(encoding='utf-8'))
    for asset in manifest['assets']:
        path=output/asset['name']
        if path.parent!=output or hashlib.sha256(path.read_bytes()).hexdigest()!=asset['sha256']:
            raise ValueError('Release asset checksum differs: '+asset['name'])
        with zipfile.ZipFile(path) as archive:
            if any('.git' in Path(name).parts for name in archive.namelist()):
                raise ValueError('Git cache found in release ZIP')
            if asset['name'].startswith('downstream-patched-'):
                for name in archive.namelist():
                    parts=Path(name).parts
                    if '/patched/localization/' in name and ('extracted' in parts or 'release-assets' in parts
                            or any(part.lower().startswith('app.asar') for part in parts)):
                        raise ValueError('Old upstream client payload found in tool bundle: '+name)
    archives=local_archives([output/('upstream-source-'+manage.LOCK[k]['commit'][:12]+'.zip') for k in KINDS],KINDS,manage.LOCK)
    expected={kind:file_hashes(manage.prepare(kind)) for kind in KINDS}
    with tempfile.TemporaryDirectory(prefix='offline-restore-',dir=manage.WORK) as temporary:
        with mock.patch.object(manage,'WORK',Path(temporary)), mock.patch('urllib.request.urlretrieve',side_effect=AssertionError('Offline restore attempted a download')):
            for kind in KINDS:
                restored=manage.prepare(kind,archives)
                if file_hashes(restored)!=expected[kind]:
                    raise ValueError('Offline patched tree differs: '+kind)
    print('Verified all ZIP checksums, no .git caches, and exact offline reconstruction of both patched upstreams.')


if __name__=='__main__':verify(sys.argv[1] if len(sys.argv)>1 else manage.WORK/'release')
