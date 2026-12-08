"""Content-addressed source releases, including files outside the src package."""
import hashlib
import json
import platform
import tarfile
from importlib.metadata import version
from pathlib import Path

from src.storage import write_json_atomic

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ('scikit-learn', 'numpy', 'pandas', 'optuna', 'openai', 'joblib', 'threadpoolctl')


def source_sha256():
    digest = hashlib.sha256()
    for path in sorted((ROOT / 'src').rglob('*.py')):
        digest.update(str(path.relative_to(ROOT / 'src')).encode())
        digest.update(b'\0' + path.read_bytes() + b'\0')
    return digest.hexdigest()


def release_files():
    files = [p for pattern in ('src/**/*.py', 'scripts/*.py', 'configs/*.json', 'tests/*.py') for p in ROOT.glob(pattern)]
    files += [ROOT / p for p in ('pyproject.toml', 'uv.lock', '.python-version', '.env.example',
               'docs/EVALUATION_PROTOCOL.md', 'docs/REASONING_RUBRIC.md', 'docs/WEEK6_DESIGN.md',
               'artifacts/week1/data_audit.json')]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}


def freeze_release(folder, *, version_name='week6-v1'):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    files = release_files()
    with tarfile.open(folder / 'source.tar.gz', 'w:gz') as archive:
        for name in files:
            archive.add(ROOT / name, arcname=name)
    manifest = {'version': version_name, 'files': files, 'source_sha256': source_sha256(),
                'python_version': platform.python_version(), 'versions': {p: version(p) for p in PACKAGES},
                'archive_sha256': hashlib.sha256((folder / 'source.tar.gz').read_bytes()).hexdigest()}
    write_json_atomic(folder / 'manifest.json', manifest)
    return manifest


def verify_release(manifest_path):
    manifest_path = Path(manifest_path)
    manifest = json.loads(manifest_path.read_text())
    if manifest['files'] != release_files():
        raise ValueError('Frozen source/config/protocol differs; create a new release and separate runs')
    if manifest['python_version'] != platform.python_version() or manifest['versions'] != {p: version(p) for p in PACKAGES}:
        raise ValueError('Frozen runtime/dependencies differ')
    if hashlib.sha256((manifest_path.parent / 'source.tar.gz').read_bytes()).hexdigest() != manifest['archive_sha256']:
        raise ValueError('Frozen source archive differs')
    return manifest
