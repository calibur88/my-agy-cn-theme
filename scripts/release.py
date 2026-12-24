"""Build a pristine theme snapshot and a patched downstream tool bundle."""
import hashlib
import json
from pathlib import Path

from upstream import KINDS, snapshot, write_zip


def is_tool_file(kind, relative):
    parts = relative.parts
    if '.git' in parts or relative.name == '.downstream-ready':
        return False
    if kind != 'theme':
        return False
    return True


def package_release(output, archives=None):
    import manage

    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    revision = manage.run(['git', 'rev-parse', 'HEAD'], cwd=manage.ROOT, capture=True).strip()
    artifacts = [snapshot(kind, manage.WORK, manage.LOCK, output, archives) for kind in KINDS]
    theme = manage.stage_theme(manage.prepare('theme', archives), manage.WORK/'release-theme')
    appearance = manage.appearance_source(offline=archives is not None)
    files = {'appearance-source/'+name:(appearance/name).read_bytes() for name in manage.LOCK['appearance']['files']}
    for name in ['README.md', 'UPSTREAMS.md', 'AGENTS.md', 'LICENSE', 'upstreams.lock.json',
                 'docs/source-snapshots.md', 'docs/appearance-suite-validation.md']:
        files[name] = (manage.ROOT/name).read_bytes()
    for name in ['scripts', 'patches', 'config', 'LICENSES']:
        for file in sorted((manage.ROOT/name).rglob('*')):
            if file.is_file() and '__pycache__' not in file.parts and file.suffix != '.pyc':
                files[file.relative_to(manage.ROOT).as_posix()] = file.read_bytes()
    for file in sorted(theme.rglob('*')):
        relative = file.relative_to(theme)
        if file.is_file() and is_tool_file('theme', relative):
            files['patched/theme/'+relative.as_posix()] = file.read_bytes()
    files['BUNDLE.md'] = (
        '# Patched downstream tools\n\n'
        'Use the native language setting in Antigravity. The theme installer leaves the client archive intact.\n'
        'Keep appearance-source and the matching upstream-source ZIP for offline builds. See docs/source-snapshots.md.\n'
    ).encode()
    stem = 'downstream-patched-' + revision[:12]
    artifacts.append(write_zip(output/(stem+'.zip'), files, stem))
    manifest = {'format':1, 'downstreamCommit':revision, 'targetClient':manage.LOCK['targetClient'],
                'downstreamDirty':bool(manage.run(['git','status','--porcelain'],cwd=manage.ROOT,capture=True).strip()),
                'upstreams':{kind:manage.LOCK[kind] for kind in (*KINDS, 'appearance')},
                'assets':[{'name':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in artifacts]}
    manifest_path = output/'release-manifest.json'
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    artifacts.append(manifest_path)
    checksum_path = output/'SHA256SUMS'
    checksum_path.write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in artifacts),encoding='utf-8')
    for path in [*artifacts, checksum_path]:
        print(path)
    return [*artifacts, checksum_path]
