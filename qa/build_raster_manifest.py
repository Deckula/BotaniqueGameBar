"""Register imagegen PNGs and their alpha bounds; does not modify any image."""
import json
from pathlib import Path
from png_info import inspect_png

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'/'realistic'
GEOMETRY={
 'low':{'frame':[26,69,78,97],'shape':'M29 79H101L98 139Q65 151 32 139Z','top':79,'bottom':146,'left':29,'right':101},
 'coupe':{'frame':[21,51,88,116],'shape':'M24 59C25 77 43 88 65 90C87 88 105 77 106 59Z','top':59,'bottom':90,'left':24,'right':106,'stem':True},
 'high':{'frame':[36,24,58,140],'shape':'M39 31H91L88 142Q65 150 42 142Z','top':31,'bottom':146,'left':39,'right':91},
 'balloon':{'frame':[23,25,84,142],'shape':'M35 33Q20 60 28 79Q35 96 65 100Q95 96 102 79Q110 60 95 33Z','top':33,'bottom':99,'left':35,'right':95,'stem':True},
 'aperol':{'frame':[29,25,72,142],'shape':'M40 32Q23 74 34 87Q43 100 65 102Q87 100 96 87Q107 74 90 32Z','top':32,'bottom':99,'left':40,'right':90,'stem':True},
 'mug':{'frame':[26,69,101,98],'shape':'M31 79H97L96 141Q65 152 33 141Z','top':79,'bottom':147,'left':31,'right':97}
}


def main():
    cache_path=ASSETS/'alpha-info.json'
    cache=json.loads(cache_path.read_text(encoding='utf-8')) if cache_path.exists() else {}
    entries=[];images={}
    for path in sorted(ASSETS.glob('*.json')):
        item=json.loads(path.read_text(encoding='utf-8'))
        if 'file' not in item or item['file'].startswith('tools/'):continue
        png=ASSETS/item['file']
        if not png.exists():raise FileNotFoundError(png)
        key=item['file'];signature=[png.stat().st_size,png.stat().st_mtime_ns]
        if cache.get(key,{}).get('signature')!=signature:
            print('Inspecting '+key,flush=True)
            cache[key]={'signature':signature,'info':inspect_png(png)}
        info=cache[key]['info']
        if not info['transparent_pixels'] or info['color_type']!=6:raise ValueError('Missing real transparency: '+key)
        images[key]={'file':key,**info};entries.append({**item,**info})
    cache_path.write_text(json.dumps(cache,ensure_ascii=False,indent=2),encoding='utf-8')
    glasses={}
    for name,geometry in GEOMETRY.items():
        back=images.get('glasses/'+name+'-back.png');front=images.get('glasses/'+name+'-front.png')
        if back and front:
            if (back['width'],back['height'])!=(front['width'],front['height']):raise ValueError('Layer canvases differ: '+name)
            glasses[name]={'back':back,'front':front,**geometry}
    ice={name:images['ice/'+name+'.png'] for name in ['cube-a','cube-b','large'] if 'ice/'+name+'.png' in images}
    garnishes={Path(key).stem:value for key,value in images.items() if key.startswith('garnishes/')}
    if 'orange-peel' in garnishes:garnishes['orange-aroma']={**garnishes['orange-peel'],'alias_of':'orange-peel'}
    manifest={'generator':'Built-in image_gen.imagegen; no CLI/API fallback','created':'2026-11-08','assets':entries,
              'composition':['glass back PNG','dynamic clipped liquid','real ice PNGs','glass front PNG','garnish PNGs'],
              'glass_count':len(glasses),'garnish_count':len(garnishes),'ice_count':len(ice)}
    (ASSETS/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    runtime={'glasses':glasses,'ice':ice,'garnishes':garnishes}
    source='/* Generated asset registry. All artwork is stored locally as transparent PNG. */\n(()=>{const base=new URL(".",document.currentScript.src);const data='+json.dumps(runtime,ensure_ascii=False,separators=(',',':'))+';data.base=base.href;window.BAR_RASTER=data;})();\n'
    (ASSETS/'runtime.js').write_text(source,encoding='utf-8')
    print(json.dumps({'glasses':len(glasses),'ice':len(ice),'garnishes':len(garnishes),'pngs':len(entries)}),flush=True)


if __name__=='__main__':main()
