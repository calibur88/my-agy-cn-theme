"""Pinned upstream + small downstream patches. No vendored upstream source in Git."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path
from asar import Asar

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / '.work'
LOCK = json.loads((ROOT / 'upstreams.lock.json').read_text(encoding='utf-8'))


def run(args, cwd=None, capture=False):
    result = subprocess.run([str(x) for x in args], cwd=cwd, check=True,
        text=True, encoding='utf-8', errors='replace', capture_output=capture)
    return result.stdout if capture else ''


def prepare(kind):
    info = LOCK[kind]
    directory = WORK / kind
    marker = directory / '.downstream-ready'
    patch = ROOT / 'patches' / (kind + '.patch')
    signature = info['commit'] + hashlib.sha256(patch.read_bytes()).hexdigest()
    if marker.is_file() and marker.read_text() == signature:
        return directory
    if directory.exists():
        shutil.rmtree(directory)
    WORK.mkdir(exist_ok=True)
    archive = WORK / (kind + '.zip')
    url = f"https://codeload.github.com/{info['repository']}/zip/{info['commit']}"
    urllib.request.urlretrieve(url, archive)
    expected = info.get('archiveSha256')
    if expected and hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
        raise RuntimeError('Pinned upstream archive checksum differs: ' + kind)
    with zipfile.ZipFile(archive) as bundle:
        prefix = bundle.namelist()[0].split('/')[0] + '/'
        directory.mkdir()
        for entry in bundle.infolist():
            relative = entry.filename.removeprefix(prefix)
            if not relative:
                continue
            target = (directory / relative).resolve()
            if not target.is_relative_to(directory.resolve()):
                raise RuntimeError('Unsafe upstream archive path')
            if entry.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(bundle.read(entry))
    run(['git', 'init', '-q', directory])
    if patch.stat().st_size:
        run(['git', 'apply', '--ignore-space-change', '--ignore-whitespace', patch], cwd=directory)
    if kind == 'theme':
        run(['node', 'install.mjs', 'build-manifest'], cwd=directory)
    marker.write_text(signature)
    return directory


def check(kind):
    source = prepare(kind)
    if kind == 'theme':
        run(['npm.cmd' if os.name == 'nt' else 'npm', 'run', 'check'], cwd=source)
        run(['npm.cmd' if os.name == 'nt' else 'npm', 'test'], cwd=source)
    else:
        run(['node', 'tests/run-all-tests.js'], cwd=source)


def install_theme():
    source = prepare('theme')
    stage = WORK / 'theme-install'
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir()
    for name in ['core', 'user']:
        shutil.copytree(source / name, stage / name)
    for name in ['install.mjs', 'package.json', 'LICENSE', 'SKILL.md']:
        shutil.copy2(source / name, stage / name)
    excluded = ['core/i18n.json', 'core/runtime/60-i18n-engine.js', 'user/i18n.override.json',
        'core/daemon/prompt-suggest.mjs', 'core/runtime/70-prompt-suggestions.js', 'core/styles/40-prompt-suggestions.css']
    for name in excluded:
        (stage / name).unlink(missing_ok=True)
    target = Path.home() / '.gemini/antigravity/codex-theme'
    target.mkdir(parents=True, exist_ok=True)
    run(['node', '--disable-warning=ExperimentalWarning', stage/'install.mjs', 'install', '--only', 'theme,metrics,fixes', '--minimal'], cwd=target)
    config_path = target / 'user/config.json'
    current = json.loads(config_path.read_text(encoding='utf-8-sig'))
    defaults = json.loads((ROOT / 'config/theme.json').read_text(encoding='utf-8'))
    for key,value in defaults.items():
        if key == 'modules':
            current.setdefault(key, {}).update(value)
        else:
            current[key] = value
    current['modules']['promptSuggestions'] = False
    config_path.write_text(json.dumps(current,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Theme installed; plugin localization is independent; app translation and predictions disabled; prediction module excluded.')


def default_asar():
    if os.name != 'nt':
        raise RuntimeError('Specify --asar on non-Windows systems')
    return Path(os.environ['LOCALAPPDATA']) / 'Programs/antigravity/resources/app.asar'


def build_localization(input_path):
    source = prepare('localization')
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
        shutil.rmtree(WORK)
    print('Removed temporary upstream sources, downloads and build outputs.')


def install_localization(target):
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
    if current.sha256!=receipt['originalSha256'] or current.version!=LOCK['targetClient'] or artifact.version!=current.version:
        raise RuntimeError('Client changed or build version mismatches; no process stopped')
    artifact.validate(Path(str(target)+'.unpacked'))
    backup=target.with_name('app.asar.bak')
    if backup.exists() and hashlib.sha256(backup.read_bytes()).hexdigest()!=current.sha256:
        backup=target.with_name('app.asar.original-'+current.version+'.bak')
    if backup.exists() and hashlib.sha256(backup.read_bytes()).hexdigest()!=current.sha256:
        raise RuntimeError('Different backup exists; not overwriting')
    if not backup.exists():shutil.copy2(target,backup)
    if hashlib.sha256(backup.read_bytes()).hexdigest()!=current.sha256:raise RuntimeError('Backup check failed')
    if os.name!='nt':raise RuntimeError('This downstream installer currently targets Windows')
    run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',ROOT/'scripts/stop-antigravity.ps1','-AppDirectory',target.parent.parent])
    staged=target.with_name('app.asar.downstream-staged')
    if staged.exists():raise RuntimeError('Unexpected staged archive exists')
    try:
        shutil.copy2(artifact_path,staged)
        if Asar(staged).sha256!=artifact.sha256:raise RuntimeError('Staged check failed')
        os.replace(staged,target)
        if Asar(target).sha256!=artifact.sha256:raise RuntimeError('Installed check failed')
    except Exception:
        shutil.copy2(backup,target)
        raise
    finally:
        staged.unlink(missing_ok=True)
    subprocess.Popen([str(target.parent.parent/'Antigravity.exe'),'--remote-debugging-port=0'],
        cwd=target.parent.parent,
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
        creationflags=subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP)
    print('Installed client '+current.version+' localization; matching official backup retained.')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','check','install-theme','build-localization','install-localization','clean'])
    parser.add_argument('--kind',choices=['theme','localization','all'],default='all')
    parser.add_argument('--asar',type=Path)
    args=parser.parse_args()
    if args.command in ['prepare','check']:
        for kind in (['theme','localization'] if args.kind=='all' else [args.kind]):
            (prepare if args.command=='prepare' else check)(kind)
    elif args.command=='install-theme':install_theme()
    elif args.command=='build-localization':build_localization(args.asar or default_asar())
    elif args.command=='install-localization':install_localization(args.asar or default_asar())
    elif args.command=='clean':clean()
