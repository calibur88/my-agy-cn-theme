"""Pinned upstream + small downstream patches. No vendored upstream source in Git."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import urllib.request
from pathlib import Path
from upstream import KINDS, local_archives, source_archive, snapshot, verified_source

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / '.work'
LOCK = json.loads((ROOT / 'upstreams.lock.json').read_text(encoding='utf-8'))


def run(args, cwd=None, capture=False):
    result = subprocess.run([str(x) for x in args], cwd=cwd, check=True, stdin=subprocess.DEVNULL,
        text=True, encoding='utf-8', errors='replace', capture_output=capture)
    return result.stdout if capture else ''


def prepare(kind, archives=None):
    if kind not in KINDS:
        raise ValueError('Unsupported upstream: ' + kind)
    info = LOCK[kind]
    directory = WORK / kind
    marker = directory / '.downstream-ready'
    patches = [ROOT / 'patches' / (kind + '.patch')]
    patches.extend(ROOT / 'patches' / name for name in ('appearance.patch', 'activity-view-state.patch'))
    signature = info['commit'] + info['sourceTreeSha256'] + ''.join(
        hashlib.sha256(patch.read_bytes()).hexdigest() for patch in patches)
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
    run(['node', builder, visuals, directory / 'core'])
    shutil.copy2(license_file, directory / 'core/appearance-LICENSE.txt')
    run(['node', 'install.mjs', 'build-manifest'], cwd=directory)
    marker.write_text(signature)
    return directory


def check(kind, archives=None):
    source = prepare(kind, archives)
    run(['npm.cmd' if os.name == 'nt' else 'npm', 'run', 'check'], cwd=source)
    run(['npm.cmd' if os.name == 'nt' else 'npm', 'test'], cwd=source)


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


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','check','snapshot','package-release','install-theme',
        'theme-shortcuts','restore-shortcuts','clean'])
    parser.add_argument('--kind',choices=['theme','all'],default='all')
    parser.add_argument('--upstream-zip',type=Path,action='append',default=[],help='Pristine local source ZIP; disables downloads')
    parser.add_argument('--output-dir',type=Path,default=WORK/'release')
    args=parser.parse_args()
    kinds = [args.kind] if args.kind != 'all' else list(KINDS)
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
    elif args.command=='clean':clean()
