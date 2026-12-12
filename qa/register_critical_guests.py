"""Register generated character portraits, preserving all original assets and photos."""
import hashlib
import json
from pathlib import Path
from png_info import inspect_png

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'assets'/'customers'
manifest_path=FOLDER/'manifest.json'
manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
for key,name,reference in [('jean','Jean','Jean.jpeg'),('camila-critica','Camila · Paladar crítico','Camila.jpeg')]:
    generation=json.loads((FOLDER/(key+'-generation.json')).read_text(encoding='utf-8'))
    info=inspect_png(FOLDER/generation['file'])
    assert info['transparent_pixels']>10000 and info['color_type']==6,key+' needs true alpha'
    entry={**generation,**info,'key':key,'name':name,'reference':reference,
           'reference_sha256':hashlib.sha256((ROOT/reference).read_bytes()).hexdigest(),
           'note':'Personagem de ficção criado a partir da referência fornecida; retratos anteriores preservados.'}
    entries=manifest['assets'];previous=next((i for i,a in enumerate(entries) if a.get('key')==key),None)
    if previous is None:entries.append(entry)
    else:entries[previous]=entry
manifest['updated']='2026-11-15'
manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'portraits':len(manifest['assets']),'new':['jean','camila-critica']}),flush=True)
