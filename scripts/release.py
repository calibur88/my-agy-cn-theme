"""Build separate pristine snapshots and a patched downstream tool bundle."""
import hashlib
import json
from pathlib import Path

from upstream import KINDS, snapshot, write_zip


def is_tool_file(kind, relative):
    parts = relative.parts
    if '.git' in parts or relative.name == '.downstream-ready':
        return False
    if kind == 'localization':
        # Tests, IDE settings, launchers and prebuilt archives belong only in the pristine snapshot.
        return (parts[0] == 'src' and relative.suffix == '.js') or (
            len(parts) == 1 and (relative.suffix == '.js' or relative.name in {'LICENSE', 'index.html', 'package.json'}))
    return True


def package_release(output, archives=None):
    import manage

    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    revision = manage.run(['git', 'rev-parse', 'HEAD'], cwd=manage.ROOT, capture=True).strip()
    artifacts = [snapshot(kind, manage.WORK, manage.LOCK, output, archives) for kind in KINDS]
    sources = {kind: manage.prepare(kind, archives) for kind in KINDS}
    theme = manage.stage_theme(sources['theme'], manage.WORK/'release-theme')
    appearance = manage.appearance_source(offline=archives is not None)
    files = {'appearance-source/'+name:(appearance/name).read_bytes() for name in manage.LOCK['appearance']['files']}
    for name in ['README.md', 'UPSTREAMS.md', 'AGENTS.md', 'LICENSE', 'upstreams.lock.json',
                 'docs/source-snapshots.md', 'docs/appearance-suite-validation.md']:
        files[name] = (manage.ROOT/name).read_bytes()
    for name in ['scripts', 'patches', 'config', 'LICENSES']:
        for file in sorted((manage.ROOT/name).rglob('*')):
            if file.is_file() and '__pycache__' not in file.parts and file.suffix != '.pyc':
                files[file.relative_to(manage.ROOT).as_posix()] = file.read_bytes()
    for kind, directory in [('theme',theme), ('localization',sources['localization'])]:
        for file in sorted(directory.rglob('*')):
            relative = file.relative_to(directory)
            if file.is_file() and is_tool_file(kind, relative):
                files['patched/'+kind+'/'+relative.as_posix()] = file.read_bytes()
    files['BUNDLE.md'] = (
        '# Patched downstream tools\n\n'
        'patched/theme contains the configured theme installer; app translation and prediction modules are excluded.\n'
        'patched/localization contains the patched localization engine. This bundle contains no Antigravity client binary.\n'
        'Keep appearance-source (verified visual modules) in place. For a complete offline rebuild, place the two upstream-source ZIP assets beside this bundle, then follow docs/source-snapshots.md.\n'
        'The upstream-source ZIP assets contain pristine source, before these downstream patches.\n'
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
