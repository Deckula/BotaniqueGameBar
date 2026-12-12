"""Read PNG alpha metadata and register the original, unmodified generated sprites."""
from pathlib import Path
import json
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'assets' / 'utensils'
assets = {}
for path in sorted(TARGET.glob('*.png')):
    with Image.open(path) as image:
        alpha = image.getchannel('A')
        histogram = alpha.histogram()
        bounds = alpha.point(lambda a: 255 if a > 96 else 0).getbbox()
        assets[path.stem] = dict(file=path.name, width=image.width, height=image.height,
            bounds=bounds, transparent_pixels=histogram[0], partial_alpha_pixels=sum(histogram[1:255]),
            center_alpha=alpha.getpixel((image.width//2, image.height//2)))
        assert histogram[0] > image.width * image.height * .05, path.name + ' must have real alpha'
        print(path.name, image.size, bounds, 'center alpha', assets[path.stem]['center_alpha'])
data = json.dumps(assets, separators=(',', ':'))
mixing = dict(back={**assets['mixing-glass-back'], 'file':'../utensils/mixing-glass-back.png'},
    front={**assets['mixing-glass-front'], 'file':'../utensils/mixing-glass-front.png'},
    frame=[24, 32, 82, 133], shape='M34 43H102L99 148Q65 158 34 148Z', top=43, bottom=153, left=34, right=102)
(TARGET / 'runtime.js').write_text('/* Original generated PNGs; no raster edits. */\n(()=>{window.BAR_UTENSILS=' + data +
    ';Object.assign(window.BAR_RASTER.glasses,{mixing:' + json.dumps(mixing, separators=(',', ':')) + '});})();\n', encoding='utf-8')
(TARGET / 'alpha-info.json').write_text(json.dumps(assets, indent=2), encoding='utf-8')
