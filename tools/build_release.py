import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / 'ArenaZ_Jophin765_Ultimate_Complete_v2.zip'
SKIP_DIRS = {
    'env',
    '.venv',
    '__pycache__',
    '.git',
    '.freebuff',
    '.cloud-attachments',
    '_backup_original',
    '.pytest_cache',
    'staticfiles',
}
SKIP_FILES = {
    'arenaz_credentials.private.json',
    'ArenaZ_CAPTAIN_CREDENTIALS.txt',
    'ArenaZ_Jophin765_Enhanced_Portable.zip',
    'db.sqlite3.bak',
    'db.sqlite3-journal',
}
SKIP_SUFFIXES = ('.pyc', '.pyo', '.log', '.zip')


def include(path):
    if path.name in SKIP_FILES:
        return False
    if path.name.endswith(SKIP_SUFFIXES):
        return False
    return True


def main():
    if TARGET.exists():
        TARGET.unlink()
    count = 0
    with zipfile.ZipFile(TARGET, 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
        for folder, dirnames, filenames in os.walk(ROOT):
            folder_path = Path(folder)
            dirnames[:] = sorted(
                name for name in dirnames
                if name not in SKIP_DIRS and not name.startswith('.git')
            )
            for name in sorted(filenames):
                path = folder_path / name
                if not include(path):
                    continue
                arcname = Path('ArenaZ') / path.relative_to(ROOT)
                archive.write(path, arcname.as_posix())
                count += 1
    size = TARGET.stat().st_size
    print(f'wrote {count} files to {TARGET} ({size} bytes)')


if __name__ == '__main__':
    main()
