"""Bundle only authored sources and docs. Verify the archive and the soundtracks."""
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile,ZIP_DEFLATED
import os,hashlib
os.chdir(Path(__file__).resolve().parent)
base=Path('final')
base.mkdir(exist_ok=True)
for a,b in [('music.wav','Music.wav'),('soundtrack.wav','Soundtrack.wav'),('README.md','README.md')]:
    copyfile(a,base/b)
    assert Path(a).read_bytes()==(base/b).read_bytes()
src = [
    'bike.py', 'city.py', 'cover.py', 'culture.py', 'frame.py', 'future.py',
    'ink.py', 'landscape.py', 'make.py', 'score.py', 'shanghai.py', 'street.py',
    'check.py', 'share.py', 'verify.py', 'pack.py', 'requirements.txt',
    'README.md', '剧本.md',
]
for pkg in ('blender', 'post'):
    if Path(pkg).is_dir():
        for p in sorted(Path(pkg).rglob('*.py')):
            if '__pycache__' not in p.parts:
                src.append(p.as_posix())
with ZipFile(base/'Shanghai-source.zip','w',compression=ZIP_DEFLATED,compresslevel=9) as z:
    for name in src:
        if name.endswith('.py'):compile(Path(name).read_text(encoding='utf-8-sig'),name,'exec')
        z.write(name)
with ZipFile(base/'Shanghai-source.zip') as z:
    assert z.testzip() is None
    assert all(z.read(n)==Path(n).read_bytes() for n in src)
    print('Source files checked',len(z.namelist()))
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
(base/'SHA256SUMS.txt').write_text(''.join(digest(p)+'  '+p.name+'\n' for p in sorted(base.iterdir()) if p.is_file() and p.name!='SHA256SUMS.txt'),encoding='utf-8')

