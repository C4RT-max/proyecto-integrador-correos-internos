#!/usr/bin/env python3
"""Valida rutas, secretos habituales y manifiesto de los archivos publicables."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def files():
    # El índice original y los archivos nuevos publicables; nada de .env/runtime/venv.
    if not (ROOT/'.git').exists():
        excluded={'.venv','runtime','go-cache','__pycache__','tmp','.git'}
        return sorted(p.relative_to(ROOT) for p in ROOT.rglob('*') if p.is_file() and not excluded.intersection(p.relative_to(ROOT).parts) and p.name!='.DS_Store' and not (p.name.startswith('.env') and p.name!='.env.example') and p.suffix not in ('.pyc','.bak','.pem','.key'))
    data=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT)
    return sorted({Path(x.decode()) for x in data.split(b'\0') if x and (ROOT/x.decode()).is_file()})
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--write',action='store_true');args=parser.parse_args()
    items=files();errors=[]
    for rel in items:
        if rel.name in ('.env','server.key') or any(p in rel.parts for p in ('.venv','runtime','go-cache','__pycache__')):errors.append('Archivo privado incluido: '+str(rel))
        data=(ROOT/rel).read_bytes()
        if len(data)<2_000_000 and rel.suffix in ('.md','.py','.go','.txt','.html','.json','.sh','.yml'):
            if re.search(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}',data):errors.append('Posible secreto, revisar sin imprimir: '+str(rel))
    readme=(ROOT/'README.md').read_text()
    for link in re.findall(r'\]\(([^)]+)\)',readme):
        if '://' not in link and not link.startswith('#') and not (ROOT/link.split('#')[0]).exists():errors.append('Enlace local roto: '+link)
    manifest=ROOT/'INTEGRIDAD_REVISION.sha256'
    expected=''.join(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()+'  '+p.as_posix()+'\n' for p in items if p.name!='INTEGRIDAD_REVISION.sha256')
    if args.write and not errors:manifest.write_text(expected)
    elif not manifest.exists() or manifest.read_text()!=expected:errors.append('Manifiesto desactualizado; regenerar con --write tras revisar.')
    if errors:raise SystemExit('\n'.join(errors))
    print(f'{len(items)} archivos publicables; enlaces README, exclusiones, búsqueda de secretos y manifiesto correctos.')
if __name__=='__main__':main()
