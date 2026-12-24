"""Verify release ZIPs and reconstruct the patched theme with networking disabled."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from unittest import mock
import zipfile

import manage
from release import is_tool_file
from upstream import KINDS, local_archives


def file_hashes(directory):
    return {p.relative_to(directory).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in directory.rglob('*') if p.is_file()
            and '.git' not in p.relative_to(directory).parts and p.name!='.downstream-ready'}


def verify(output):
    output=Path(output).resolve()
    manifest=json.loads((output/'release-manifest.json').read_text(encoding='utf-8'))
    bundle = output/('downstream-patched-'+manifest['downstreamCommit'][:12]+'.zip')
    snapshots = [output/('upstream-source-'+manage.LOCK[k]['commit'][:12]+'.zip') for k in KINDS]
    expected_files = {bundle.name, 'release-manifest.json', 'SHA256SUMS', *(p.name for p in snapshots)}
    if {p.name for p in output.iterdir() if p.is_file()} != expected_files:
        raise ValueError('Expected only the theme snapshot, tools, manifest and checksums')
    if sorted(item['name'] for item in manifest['assets']) != sorted(p.name for p in [*snapshots, bundle]):
        raise ValueError('Release ZIP list differs from the locked inputs')
    if manifest['upstreams'] != {k:manage.LOCK[k] for k in (*KINDS,'appearance')}:
        raise ValueError('Release upstreams differ from the lock')
    sums = ''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n'
                   for p in [*snapshots, bundle, output/'release-manifest.json'])
    if (output/'SHA256SUMS').read_text(encoding='utf-8') != sums:
        raise ValueError('SHA256SUMS differs from the release files')
    for asset in manifest['assets']:
        path=output/asset['name']
        if path.stat().st_size!=asset['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest()!=asset['sha256']:
            raise ValueError('Release asset checksum differs: '+asset['name'])
        with zipfile.ZipFile(path) as archive:
            if any('.git' in Path(name).parts for name in archive.namelist()):
                raise ValueError('Git cache found in release ZIP')
    archives=local_archives(snapshots,KINDS,manage.LOCK)
    manage.WORK.mkdir(exist_ok=True)
    baseline = {kind:file_hashes(manage.WORK/kind) for kind in KINDS
                if (manage.WORK/kind/'.downstream-ready').is_file()}
    with tempfile.TemporaryDirectory(prefix='offline-restore-',dir=manage.WORK) as temporary:
        work = Path(temporary)
        source = work/'appearance-source'
        source.mkdir()
        with zipfile.ZipFile(bundle) as archive:
            if any('/patched/localization/' in n or n.endswith(('.asar', '.asar.ready', '/localization.patch'))
                   for n in archive.namelist()):
                raise ValueError('Unexpected client translation files')
            for name in manage.LOCK['appearance']['files']:
                (source/name).write_bytes(archive.read(f'{bundle.stem}/appearance-source/{name}'))
        with mock.patch.object(manage,'WORK',work), mock.patch('urllib.request.urlopen',side_effect=AssertionError('Offline restore attempted a download')):
            restored = {kind: manage.prepare(kind, archives) for kind in KINDS}
            for kind, files in baseline.items():
                if file_hashes(restored[kind]) != files:
                    raise ValueError('Offline patched tree differs: '+kind)
            restored['theme'] = manage.stage_theme(restored['theme'], work/'stage')
            with zipfile.ZipFile(bundle) as archive:
                for kind, directory in restored.items():
                    prefix=f'{bundle.stem}/patched/{kind}/'
                    packaged={n[len(prefix):]:hashlib.sha256(archive.read(n)).hexdigest()
                              for n in archive.namelist() if n.startswith(prefix)}
                    expected={n:h for n,h in file_hashes(directory).items() if is_tool_file(kind,Path(n))}
                    if packaged != expected:
                        raise ValueError('Offline files differ from bundled tools: '+kind)
    print('Verified all ZIP checksums, no .git caches, and exact offline reconstruction of the patched theme.')


if __name__=='__main__':verify(sys.argv[1] if len(sys.argv)>1 else manage.WORK/'release')
