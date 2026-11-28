"""Keep release history limited to downstream-owned maintenance files."""
from pathlib import PurePosixPath
import subprocess


def check():
    allowed_roots={'scripts','patches','config','docs','tests','LICENSES','.github'}
    allowed_files={'README.md','UPSTREAMS.md','AGENTS.md','LICENSE','upstreams.lock.json','.gitignore','.gitattributes'}
    output=subprocess.check_output(['git','rev-list','--objects','HEAD'],text=True,encoding='utf-8')
    rejected=set()
    for line in output.splitlines():
        _,separator,name=line.partition(' ')
        if not separator or not name:continue
        path=PurePosixPath(name)
        if (name not in allowed_files and path.parts[0] not in allowed_roots
            or any(p in {'.git','node_modules','.work','dist'} for p in path.parts)
            or path.suffix.lower() in {'.zip','.asar','.exe','.tar','.tgz','.gz'}):
            rejected.add(name)
    if rejected:raise SystemExit('Unexpected source/archive paths in release history: '+', '.join(sorted(rejected)))
    print('Release history contains only downstream patches, configuration, scripts, tests, docs and license notices.')


if __name__=='__main__':check()
