"""Register generated sprites and read alpha bounds without changing any image."""
from pathlib import Path
import hashlib
import json
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'assets/products'
manifest=json.loads((TARGET/'manifest.json').read_text(encoding='utf-8'))
additions=json.loads((TARGET/'additions.json').read_text(encoding='utf-8'))
by_key={a['key']:a for a in manifest['assets']}
for asset in additions['assets']:
    reference=(TARGET/asset['reference']).resolve()
    asset['reference_sha256']=hashlib.sha256(reference.read_bytes()).hexdigest()
    by_key[asset['key']]=asset
by_key['pink-lemonade']['in_game']=True
by_key['pink-lemonade']['game_note']='Aplicada a Tônica St. Pierre por indicação explícita do usuário.'
manifest['assets']=list(by_key.values())
manifest['count']=len(by_key)
manifest['format']='PNG transparente; dimensões originais do gerador, sem edição raster.'
(TARGET/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
catalog=[{k:a[k] for k in ['key','name','file','reference','in_game']} for a in manifest['assets']]
(TARGET/'catalog.js').write_text('window.BAR_PRODUCT_CATALOG = '+json.dumps(catalog,ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
geometry={}
house=json.loads((TARGET/'house-bottle-manifest.json').read_text(encoding='utf-8'))
for path in [*(TARGET/a['file'] for a in manifest['assets']),*(TARGET/a['file'] for a in house['assets']),*(ROOT/'assets/immersive'/name for name in ['rum-bacardi.png','licor-43.png'])]:
    with Image.open(path) as image:
        alpha=image.getchannel('A')
        histogram=alpha.histogram()
        bounds=alpha.point(lambda a:255 if a>96 else 0).getbbox()
        assert bounds and histogram[0]>0,path.name+' requires real alpha'
        geometry[path.name]={'width':image.width,'height':image.height,'bounds':bounds,
            'transparent_pixels':histogram[0],'partial_alpha_pixels':sum(histogram[1:255])}
        if path.stem in {a['key'] for a in additions['assets']}:print(path.name,image.size,bounds)
(TARGET/'geometry.js').write_text('/* Alpha bounds used only for CSS framing; original PNGs remain intact. */\nwindow.BAR_PRODUCT_GEOMETRY = '+json.dumps(geometry,separators=(',',':'))+';\n',encoding='utf-8')
(TARGET/'alpha-info.json').write_text(json.dumps(geometry,indent=2)+'\n',encoding='utf-8')
print('catalog',len(catalog),'in game',sum(a['in_game'] for a in catalog))
