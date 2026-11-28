"""Verified pristine source snapshots, independent of upstream availability."""
import hashlib
import json
import stat
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

KINDS = ('theme', 'localization')
METADATA = '_upstream_snapshot.json'


def tree_hash(files):
    records = [[name, len(data), hashlib.sha256(data).hexdigest()] for name, data in sorted(files.items())]
    return hashlib.sha256(json.dumps(records, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def read_archive(path):
    """Accept one top-level source directory, rejecting ambiguous/unsafe entries."""
    files = {}
    prefix = None
    seen = set()
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            name = entry.orig_filename
            parts = PurePosixPath(name).parts
            if not parts or name.startswith('/') or '\\' in name or ':' in name or '..' in parts:
                raise ValueError('Unsafe upstream ZIP path: ' + name)
            if prefix is None:
                prefix = parts[0]
            if parts[0] != prefix or (len(parts) == 1 and not entry.is_dir()):
                raise ValueError('Expected exactly one top-level source directory')
            if '.git' in parts or entry.is_dir():
                continue
            if stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError('Source ZIP symlinks are not supported: ' + name)
            relative = '/'.join(parts[1:])
            if relative in seen:
                raise ValueError('Duplicate upstream ZIP path: ' + relative)
            seen.add(relative)
            files[relative] = archive.read(entry)
    if not files:
        raise ValueError('Upstream ZIP contains no source files')
    metadata = json.loads(files.pop(METADATA)) if METADATA in files else None
    return files, metadata


def verified_source(path, kind, lock):
    info = lock[kind]
    files, metadata = read_archive(path)
    digest = tree_hash(files)
    expected = info.get('sourceTreeSha256')
    if not expected or digest != expected:
        raise ValueError('Source tree does not match the locked commit: ' + kind)
    if metadata is not None:
        if (metadata.get('format') != 1 or metadata.get('repository') != info['repository']
                or metadata.get('commit') != info['commit'] or metadata.get('sourceTreeSha256') != digest):
            raise ValueError('Snapshot metadata differs from the lock: ' + kind)
    elif hashlib.sha256(Path(path).read_bytes()).hexdigest() != info['archiveSha256']:
        raise ValueError('Original upstream archive checksum differs: ' + kind)
    return files


def local_archives(paths, kinds, lock):
    """Any local input means fully offline: never silently fetch another component."""
    if not paths:
        return None
    result = {}
    for path in paths:
        path = Path(path).expanduser().resolve()
        files, metadata = read_archive(path)
        digest = tree_hash(files)
        matches = [kind for kind in KINDS if digest == lock[kind].get('sourceTreeSha256')]
        if len(matches) != 1:
            raise ValueError('Local ZIP does not identify one locked upstream: ' + str(path))
        kind = matches[0]
        verified_source(path, kind, lock)
        if kind in result:
            raise ValueError('Duplicate local upstream ZIP: ' + kind)
        result[kind] = path
    missing = set(kinds) - result.keys()
    if missing:
        raise ValueError('Offline mode needs a ZIP for: ' + ', '.join(sorted(missing)))
    return result


def source_archive(kind, work, lock, archives=None):
    if archives is not None:
        if kind not in archives:
            raise ValueError('Offline ZIP missing: ' + kind)
        path = archives[kind]
    else:
        info = lock[kind]
        path = work / (kind + '.zip')
        work.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            url = f"https://codeload.github.com/{info['repository']}/zip/{info['commit']}"
            urllib.request.urlretrieve(url, path)
    return Path(path), verified_source(path, kind, lock)


def write_zip(path, files, prefix):
    """Stable ZIP bytes; never include nested Git caches or absolute paths."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files.items()):
            parts = PurePosixPath(name).parts
            if '.git' in parts:
                continue
            if not parts or name.startswith('/') or '\\' in name or ':' in name or '..' in parts:
                raise ValueError('Unsafe output ZIP path: ' + name)
            entry = zipfile.ZipInfo(prefix + '/' + name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return path


def snapshot(kind, work, lock, output, archives=None):
    _, files = source_archive(kind, work, lock, archives)
    info = lock[kind]
    metadata = {'format': 1, 'repository': info['repository'], 'commit': info['commit'],
                'sourceTreeSha256': tree_hash(files), 'state': 'pristine-before-downstream-patches'}
    payload = {**files, METADATA: (json.dumps(metadata, ensure_ascii=False, indent=2) + '\n').encode()}
    stem = 'upstream-source-' + info['commit'][:12]
    return write_zip(Path(output) / (stem + '.zip'), payload, stem)
