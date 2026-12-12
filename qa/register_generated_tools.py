"""Register the new tool PNGs without altering artwork or the existing utensils."""
import json
from pathlib import Path
from png_info import inspect_png

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'assets/realistic'
TOOLS=FOLDER/'tools'
names=['shaker-closed','shaker-open','shaker-lid','mixing-back','mixing-front','jigger-30','jigger-60']
cache_path=TOOLS/'alpha-info.json'
cache=json.loads(cache_path.read_text(encoding='utf-8')) if cache_path.exists() else {}
assets={};entries=[]
for name in names:
    meta=json.loads((FOLDER/('tool-'+name+'.json')).read_text(encoding='utf-8'))
    path=FOLDER/meta['file'];signature=[path.stat().st_size,path.stat().st_mtime_ns]
    if cache.get(name,{}).get('signature')!=signature:
        print('Inspecting '+name,flush=True);cache[name]={'signature':signature,'info':inspect_png(path)}
    info=cache[name]['info'];assert info['transparent_pixels']>10000 and info['color_type']==6,name
    assets[name]={'file':meta['file'],**info};entries.append({**meta,**info})
for name in ['shaker-open','shaker-lid']:
    assert (assets[name]['width'],assets[name]['height'])==(assets['shaker-closed']['width'],assets['shaker-closed']['height'])
assert (assets['mixing-back']['width'],assets['mixing-back']['height'])==(assets['mixing-front']['width'],assets['mixing-front']['height'])
cache_path.write_text(json.dumps(cache,indent=2),encoding='utf-8')
(TOOLS/'manifest.json').write_text(json.dumps({'generator':'Built-in image_gen.imagegen','created':'2026-11-15','assets':entries},ensure_ascii=False,indent=2),encoding='utf-8')
data=json.dumps(assets,ensure_ascii=False,separators=(',',':'))
source='/* Generated PNGs, copied without raster edits. Existing utensil sprites are preserved. */\n(()=>{const assets='+data+';assets.base=new URL("../",document.currentScript.src).href;window.BAR_TOOL_ART=assets;Object.assign(window.BAR_RASTER.glasses.mixing,{back:assets["mixing-back"],front:assets["mixing-front"]});})();\n'
(TOOLS/'runtime.js').write_text(source,encoding='utf-8')
print(json.dumps({'new_tool_pngs':len(assets),'registered_layers':True}),flush=True)
