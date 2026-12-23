"""Flatten a trusted DecisionTrace GitHub ZIP for the historical run_poc.py.
Preserves file bytes and Git comment; writes a separate deterministic ZIP.
Usage: python normalize_archive.py input.zip output.zip
"""
import argparse, zipfile
from pathlib import Path, PurePosixPath
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
if a.source.resolve()==a.output.resolve(): raise ValueError('Use a separate output file')
with zipfile.ZipFile(a.source) as src:
    names=[n for n in src.namelist() if not n.endswith('/')]
    for n in names:
        q=PurePosixPath(n)
        if q.is_absolute() or '..' in q.parts or '\\' in n: raise ValueError('Unsafe path')
    if 'backend/app/main.py' in names: prefix=''
    else:
        prefixes={n.split('/')[0] for n in names}
        if len(prefixes)!=1: raise ValueError('Expected one repository directory')
        prefix=next(iter(prefixes))+'/'
    if prefix+'backend/app/main.py' not in names: raise ValueError('Not a DecisionTrace source archive')
    with zipfile.ZipFile(a.output,'w',zipfile.ZIP_DEFLATED) as dst:
        dst.comment=src.comment
        for n in sorted(names):
            zi=zipfile.ZipInfo(n[len(prefix):],(1980,1,1,0,0,0)); zi.compress_type=zipfile.ZIP_DEFLATED
            dst.writestr(zi,src.read(n))
