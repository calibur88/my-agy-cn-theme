"""Pinned upstream + small downstream patches. No vendored upstream source in Git."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from asar import Asar
from upstream import KINDS, local_archives, source_archive, snapshot, verified_source

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / '.work'
LOCK = json.loads((ROOT / 'upstreams.lock.json').read_text(encoding='utf-8'))


def run(args, cwd=None, capture=False):
    result = subprocess.run([str(x) for x in args], cwd=cwd, check=True, stdin=subprocess.DEVNULL,
        text=True, encoding='utf-8', errors='replace', capture_output=capture)
    return result.stdout if capture else ''


def refresh_localization_fixture(source):
    """Sync both embedded translators in the upstream ASAR fixture used by regression tests."""
    archive_path = source / 'app.asar.ready'
    archive = Asar(archive_path)
    script = "process.stdout.write(require('./src/build-injection').buildDomTranslatorInjection());"
    injection = run(['node', '-e', script], cwd=source, capture=True).encode()
    start = b'// Antigravity 2.0 Chinese Localization Engine Enhanced'
    end = b'// Antigravity 2.0 Chinese Localization Engine End'
    with tempfile.TemporaryDirectory(prefix='localization-fixture-', dir=WORK) as temporary:
        stage = Path(temporary)
        for name in ('dist/preload.js', 'dist/ideInstall/wizardPreload.js'):
            original = archive.read(name)
            if original.count(start) != 1 or original.count(end) != 1:
                raise RuntimeError('Unexpected translator markers in upstream test fixture: ' + name)
            left, right = original.index(start), original.index(end) + len(end)
            if left >= right - len(end) or not injection.startswith(start) or not injection.endswith(end):
                raise RuntimeError('Unexpected translator payload in upstream test fixture: ' + name)
            updated = original[:left] + injection + original[right:]
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(updated)
            (source / 'extracted' / name).write_bytes(updated)
        staged_asar = stage / 'app.asar.ready'
        archive.rebuild(stage, staged_asar).validate()
        os.replace(staged_asar, archive_path)


def prepare(kind, archives=None):
    info = LOCK[kind]
    directory = WORK / kind
    marker = directory / '.downstream-ready'
    patches = [ROOT / 'patches' / (kind + '.patch')]
    if kind == 'theme':
        patches.extend(ROOT / 'patches' / name for name in ('appearance.patch', 'activity-view-state.patch'))
    signature = info['commit'] + info['sourceTreeSha256'] + ''.join(
        hashlib.sha256(patch.read_bytes()).hexdigest() for patch in patches)
    if kind == 'theme':
        visuals = appearance_source(offline=archives is not None)
        builder = ROOT / 'scripts/build-appearance.mjs'
        license_file = ROOT / 'LICENSES/antigravity-cn-theme-suite-MIT.txt'
        signature += hashlib.sha256(builder.read_bytes() + license_file.read_bytes()
            + json.dumps(LOCK['appearance'], sort_keys=True).encode()).hexdigest()
    if archives is not None:
        if kind not in archives:raise ValueError('Offline ZIP missing: ' + kind)
        verified_source(archives[kind], kind, LOCK)
    if marker.is_file() and marker.read_text() == signature:
        return directory
    if directory.exists():
        shutil.rmtree(directory)
    WORK.mkdir(exist_ok=True)
    _, files = source_archive(kind, WORK, LOCK, archives)
    for name, data in files.items():
        target = directory / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    run(['git', 'init', '-q', directory])
    for patch in patches:
        if patch.stat().st_size:
            run(['git', 'apply', '--ignore-space-change', '--ignore-whitespace', patch], cwd=directory)
    if kind == 'theme':
        run(['node', builder, visuals, directory / 'core'])
        shutil.copy2(license_file, directory / 'core/appearance-LICENSE.txt')
        run(['node', 'install.mjs', 'build-manifest'], cwd=directory)
    elif (directory / 'app.asar.ready').is_file() and (directory / 'tests/verify-ready-asar.js').is_file():
        refresh_localization_fixture(directory)
    marker.write_text(signature)
    return directory


def check(kind, archives=None):
    source = prepare(kind, archives)
    if kind == 'theme':
        run(['npm.cmd' if os.name == 'nt' else 'npm', 'run', 'check'], cwd=source)
        run(['npm.cmd' if os.name == 'nt' else 'npm', 'test'], cwd=source)
    else:
        run(['node', 'tests/run-all-tests.js'], cwd=source)


def appearance_source(offline=False):
    """Verify the complete visual input set before importing any JS."""
    suite = LOCK['appearance']
    bundled = ROOT / 'appearance-source'
    folder = bundled if bundled.is_dir() else WORK / 'appearance-source'
    base = f'https://raw.githubusercontent.com/{suite["repository"]}/{suite["commit"]}/{suite["directory"]}'
    for name, spec in suite['files'].items():
        path = folder / name
        if path.is_file():
            data = path.read_bytes()
        elif offline or folder == bundled:
            raise ValueError('Missing appearance-source/' + name + ' (use the unpacked downstream bundle)')
        else:
            with urllib.request.urlopen(f'{base}/{name}', timeout=30) as response:
                data = response.read(spec['bytes'] + 1)
        if len(data) != spec['bytes'] or hashlib.sha256(data).hexdigest() != spec['sha256']:
            raise ValueError('Appearance checksum mismatch: ' + name)
        if not path.exists():
            folder.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    return folder


def apply_theme_defaults(config_path):
    config = json.loads(config_path.read_text(encoding='utf-8-sig'))
    defaults = json.loads((ROOT / 'config/theme.json').read_text(encoding='utf-8'))
    config.setdefault('modules', {}).update(defaults.pop('modules'))
    config.update(defaults)
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')


def stage_theme(source, stage):
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir()
    for name in ['core', 'user']:
        shutil.copytree(source / name, stage / name)
    for name in ['install.mjs', 'package.json', 'LICENSE']:
        shutil.copy2(source / name, stage / name)
    excluded = ['core/i18n.json', 'core/runtime/60-i18n-engine.js', 'user/i18n.override.json',
        'core/daemon/prompt-suggest.mjs', 'core/runtime/70-prompt-suggestions.js', 'core/styles/40-prompt-suggestions.css']
    for name in excluded:
        (stage / name).unlink(missing_ok=True)
    apply_theme_defaults(stage / 'user/config.json')
    run(['node', stage/'install.mjs', 'build-manifest'], cwd=stage)
    return stage


def install_theme(archives=None):
    source = prepare('theme', archives)
    stage = stage_theme(source, WORK / 'theme-install')
    target = Path.home() / '.gemini/antigravity/codex-theme'
    target.mkdir(parents=True, exist_ok=True)
    # Staging excludes translation and prediction. The installer preserves optional feature preferences.
    run(['node', '--disable-warning=ExperimentalWarning', stage/'install.mjs', 'install'], cwd=target)
    apply_theme_defaults(target / 'user/config.json')
    print('Theme installed; plugin localization is independent; app translation and predictions disabled; prediction module excluded.')


def default_asar():
    if os.name != 'nt':
        raise RuntimeError('Specify --asar on non-Windows systems')
    return Path(os.environ['LOCALAPPDATA']) / 'Programs/antigravity/resources/app.asar'


def build_localization(input_path, archives=None):
    source = prepare('localization', archives)
    original = Asar(input_path)
    if original.version != LOCK['targetClient']:
        raise RuntimeError(f'Expected client {LOCK["targetClient"]}, found {original.version}; update the lock and audit first')
    if b'Chinese Localization Engine' in original.read('dist/preload.js'):
        raise RuntimeError('Build input must be the clean official archive, not an already localized copy')
    unpacked = Path(str(input_path)+'.unpacked')
    original.validate(unpacked if unpacked.exists() else None)
    extracted = WORK / 'native'
    if extracted.exists():
        shutil.rmtree(extracted)
    original.extract(extracted)
    script = 'require(process.argv[1]).applyTranslations(process.argv[2]);'
    result = run(['node','-e',script,source/'localize.js',extracted],capture=True)
    (WORK/'localization-build.log').write_text(result,encoding='utf-8')
    if '未找到匹配目标内容' in result:
        raise RuntimeError('Unmatched native patch target; inspect .work/localization-build.log before installing')
    for file in (extracted/'dist').rglob('*.js'):
        run(['node','--check',file],capture=True)
    artifact = original.rebuild(extracted, WORK/'build/app.asar.ready')
    artifact.validate(unpacked if unpacked.exists() else None)
    changed = [name for name,e in original.entries.items() if not e.get('unpacked') and 'link' not in e and original.read(name)!=artifact.read(name)]
    receipt = {'clientVersion':original.version,'upstreamCommit':LOCK['localization']['commit'],
        'originalSha256':original.sha256,'localizedSha256':artifact.sha256,'bytes':len(artifact.data),'changedFiles':changed}
    (WORK/'build/receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=False,indent=2))
    return artifact


def clean():
    resolved = WORK.resolve()
    if resolved.parent != ROOT.resolve() or resolved.name != '.work':
        raise RuntimeError('Refusing cleanup outside the downstream workspace')
    if WORK.exists():
        for item in WORK.iterdir():
            if item.is_symlink():
                item.unlink()
            elif item.is_dir():
                shutil.rmtree(item)
            elif item.suffix.lower() != '.md':
                item.unlink()
    print('Removed temporary upstream sources, downloads and build outputs.')


def known_localization(current_sha, version, original_sha, records):
    return any(record.get('clientVersion')==version and record.get('originalSha256')==original_sha
               and record.get('localizedSha256')==current_sha for record in records)


def install_localization(target, *, launch=True):
    target=Path(target).resolve()
    artifact_path=WORK/'build/app.asar.ready'
    receipt_path=WORK/'build/receipt.json'
    if not artifact_path.exists() or not receipt_path.exists():
        raise RuntimeError('Run build-localization and inspect its receipt before installing')
    receipt=json.loads(receipt_path.read_text(encoding='utf-8'))
    current=Asar(target)
    artifact=Asar(artifact_path)
    if current.sha256==artifact.sha256:
        print('Matching localization is already installed.');return
    records=[]
    installed_receipt=target.with_name('app.asar.downstream-receipt.json')
    for record_path in [installed_receipt, ROOT/'docs'/('validation-'+current.version+'.json')]:
        if record_path.is_file():records.append(json.loads(record_path.read_text(encoding='utf-8')))
    is_original=current.sha256==receipt['originalSha256']
    recognized=known_localization(current.sha256,current.version,receipt['originalSha256'],records)
    if (not (is_original or recognized) or current.version!=LOCK['targetClient']
            or artifact.version!=current.version or artifact.sha256!=receipt['localizedSha256']):
        raise RuntimeError('Client changed or build version mismatches; no process stopped')
    artifact.validate(Path(str(target)+'.unpacked'))
    backup=target.with_name('app.asar.bak')
    if backup.exists() and hashlib.sha256(backup.read_bytes()).hexdigest()!=receipt['originalSha256']:
        backup=target.with_name('app.asar.original-'+current.version+'.bak')
    if backup.exists() and hashlib.sha256(backup.read_bytes()).hexdigest()!=receipt['originalSha256']:
        raise RuntimeError('Different backup exists; not overwriting')
    if not backup.exists():
        if not is_original:raise RuntimeError('A clean matching official backup is required before updating localization')
        shutil.copy2(target,backup)
    if hashlib.sha256(backup.read_bytes()).hexdigest()!=receipt['originalSha256']:raise RuntimeError('Backup check failed')
    if os.name!='nt':raise RuntimeError('This downstream installer currently targets Windows')
    run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',ROOT/'scripts/stop-antigravity.ps1','-AppDirectory',target.parent.parent])
    staged=target.with_name('app.asar.downstream-staged')
    staged_receipt=target.with_name('app.asar.downstream-receipt.tmp')
    if staged.exists():raise RuntimeError('Unexpected staged archive exists')
    try:
        shutil.copy2(artifact_path,staged)
        if Asar(staged).sha256!=artifact.sha256:raise RuntimeError('Staged check failed')
        os.replace(staged,target)
        if Asar(target).sha256!=artifact.sha256:raise RuntimeError('Installed check failed')
        staged_receipt.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        os.replace(staged_receipt,installed_receipt)
    except Exception:
        target.write_bytes(current.data)
        raise
    finally:
        staged.unlink(missing_ok=True)
        staged_receipt.unlink(missing_ok=True)
    if not launch:
        print('Localization installed. Start Antigravity from its Windows shortcut.')
        return
    subprocess.Popen([str(target.parent.parent/'Antigravity.exe'),'--remote-debugging-port=0'],
        cwd=target.parent.parent,
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
        creationflags=subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP)
    print('Installed client '+current.version+' localization; matching official backup retained.')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','check','snapshot','package-release','install-theme',
        'theme-shortcuts','restore-shortcuts','build-localization','install-localization','clean'])
    parser.add_argument('--kind',choices=['theme','localization','all'],default='all')
    parser.add_argument('--asar',type=Path)
    parser.add_argument('--no-launch', action='store_true', help='Leave the client closed after install-localization')
    parser.add_argument('--upstream-zip',type=Path,action='append',default=[],help='Pristine local source ZIP; repeat for both upstreams; disables downloads')
    parser.add_argument('--output-dir',type=Path,default=WORK/'release')
    args=parser.parse_args()
    kinds = [args.kind] if args.kind != 'all' else list(KINDS)
    if args.command == 'install-theme':kinds=['theme']
    if args.command == 'build-localization':kinds=['localization']
    if args.command == 'package-release':kinds=list(KINDS)
    archives = local_archives(args.upstream_zip, kinds, LOCK) if args.upstream_zip else None
    if args.command in ['prepare','check']:
        for kind in kinds:
            (prepare if args.command=='prepare' else check)(kind, archives)
    elif args.command=='snapshot':
        for kind in kinds:print(snapshot(kind, WORK, LOCK, args.output_dir, archives))
    elif args.command=='package-release':
        from release import package_release
        package_release(args.output_dir, archives)
    elif args.command=='install-theme':install_theme(archives)
    elif args.command in ('theme-shortcuts', 'restore-shortcuts'):
        if os.name != 'nt':
            parser.error('Theme shortcuts require Windows')
        flags = ['-Restore'] if args.command == 'restore-shortcuts' else []
        run(['powershell.exe', '-NoProfile', '-File', ROOT/'scripts/theme-shortcuts.ps1', *flags])
    elif args.command=='build-localization':build_localization(args.asar or default_asar(), archives)
    elif args.command=='install-localization':install_localization(args.asar or default_asar(), launch=not args.no_launch)
    elif args.command=='clean':clean()
