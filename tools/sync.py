"""Fast-forward only the model projection. No upstream checkout or code execution."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from upstream import PATHS, project

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://github.com/snq666/zhilan-campus.git'
LOCK = 'model/upstream.sha'
ALLOWED = {*PATHS.values(), LOCK}


def commit(value):
    if not re.fullmatch('[0-9a-f]{40}', value):
        raise ValueError('Expected a full Git commit id')
    return value


def git(repository, *args):
    return subprocess.run(['git', '-C', str(repository), *args], stdout=subprocess.PIPE,
                          check=True).stdout


def merge(path, local, base, incoming):
    if local == base or local == incoming:
        return incoming
    if incoming == base:
        return local
    if path.endswith('.bin'):
        raise ValueError(f'{path}: binary changed on both sides')
    with TemporaryDirectory() as temp:
        inputs = [Path(temp, name) for name in ('local', 'base', 'incoming')]
        for file, data in zip(inputs, (local, base, incoming)):
            file.write_bytes(data)
        result = subprocess.run(['git', 'merge-file', '-p', '--diff3', *inputs],
                                stdout=subprocess.PIPE)
        if result.returncode:
            raise ValueError(f'{path}: conflicting edits, review both model revisions')
        return result.stdout


def read_source(repo, sha, name):
    item = git(repo, 'ls-tree', sha, '--', name)
    if not item.startswith(b'100644 blob '):
        raise ValueError(f'{name}: expected an ordinary file in {sha}')
    key = f'{sha}:{name}'
    if int(git(repo, 'cat-file', '-s', key)) > 4_000_000:
        raise ValueError(f'{name}: input unexpectedly large')
    return project(name, git(repo, 'show', key))


def plan_update(root, repo, tip):
    base = commit((root/LOCK).read_text('ascii').strip())
    tip = commit(tip)
    if base == tip:
        return {}
    git(repo, 'merge-base', '--is-ancestor', base, tip)
    paths = git(repo, 'diff', '--no-renames', '--name-only', '-z', base, tip).decode().split('\0')
    unknown = [p for p in paths if p.endswith(('.sculta', '.glb')) and p not in PATHS and p!='assets/forms.glb']
    if unknown:
        raise ValueError('New/renamed model assets need a placement rule in tools/upstream.py')
    updates = {}
    changed = False
    for src, target in PATHS.items():
        if src not in paths:
            continue
        before, after = [read_source(repo, ref, src) for ref in (base, tip)]
        if before == after:
            continue
        changed = True
        file = root/target
        if file.resolve()!=file.absolute() or not file.is_file():
            raise ValueError(f'{target}: missing or indirect target')
        if git(root,'status','--porcelain','--',target):
            raise ValueError(f'{target}: uncommitted local changes')
        ours = file.read_bytes()
        data = merge(target, ours, before, after)
        if data != ours:
            updates[target] = data
    # A page-only commit does not dirty the lock or generate a model release.
    if changed:
        updates[LOCK] = (tip+'\n').encode('ascii')
    return updates


def fingerprint(updates):
    return sha256(b''.join(path.encode()+b'\0'+sha256(data).digest()
                            for path,data in sorted(updates.items()))).hexdigest()


def synchronize(root, repo, target=None, expected=None, check=False, report=False):
    tip = commit(git(repo,'rev-parse','refs/heads/main').decode().strip())
    if target:
        # A newer main may arrive during CI. Only the tested revision may land.
        git(repo,'merge-base','--is-ancestor',commit(target),tip)
        tip = target
    updates = plan_update(root,repo,tip)
    digest = fingerprint(updates)
    if expected and digest != expected:
        raise ValueError('Projected model differs from the verified changes')
    if not updates.keys() <= ALLOWED:
        raise ValueError('Unexpected destination')
    for path in updates:
        if git(root,'status','--porcelain','--',path):
            raise ValueError(f'{path}: uncommitted local changes')
    if updates:
        print('Model changes at',tip, *sorted(updates))
        if not check:
            for path, data in updates.items():
                (root/path).write_bytes(data)
    else:
        print('No model changes at',tip)
    if report and 'GITHUB_OUTPUT' in os.environ:
        with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as f:
            print('sha='+tip, 'digest='+digest, 'changed='+str(bool(updates)).lower(), sep='\n',file=f)
    return updates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='project and check conflicts without writing')
    parser.add_argument('--sha',type=commit)
    parser.add_argument('--digest',help='require the exact projection tested in the read-only job')
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        repo = Path(temp,'source.git')
        # Only trees, history, and requested model blobs are needed. No web files
        # are checked out, and no remote is added to the model repository.
        subprocess.run(['git','clone','--bare','--filter=blob:none','--single-branch',
                        '--branch','main','--no-tags',ORIGIN,str(repo)],check=True)
        synchronize(ROOT,repo,args.sha,args.digest,args.check,report=True)


if __name__=='__main__':
    main()
