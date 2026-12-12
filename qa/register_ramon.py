"""Register Ramon's generated portrait without changing any image pixels."""
import hashlib
import json
from pathlib import Path
from png_info import inspect_png

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'assets/customers'
generation=json.loads((FOLDER/'ramon-generation.json').read_text(encoding='utf-8'))
info=inspect_png(FOLDER/generation['file'])
assert info['color_type']==6 and info['transparent_pixels']>10000,'Ramon needs true PNG transparency'
entry={**generation,**info,'key':'ramon','name':'Ramon',
       'reference_sha256':hashlib.sha256((ROOT/generation['reference']).read_bytes()).hexdigest(),
       'reference_hashes':{reference['file']:hashlib.sha256((ROOT/reference['file']).read_bytes()).hexdigest() for reference in generation.get('references',[])},
       'note':'Personagem de ficção baseado nas referências fornecidas; pede whisky e prefere o Chopp Patanegra.'}
path=FOLDER/'manifest.json'
manifest=json.loads(path.read_text(encoding='utf-8'))
index=next((i for i,a in enumerate(manifest['assets']) if a.get('key')=='ramon'),None)
if index is None:manifest['assets'].append(entry)
else:manifest['assets'][index]=entry
manifest['updated']='2026-12-06'
path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'portraits':len(manifest['assets']),'new_guest':'ramon','transparent_pixels':info['transparent_pixels']}))
