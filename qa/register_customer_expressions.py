"""Register image_gen expression atlases by copying their original PNG bytes."""
import hashlib
import json
import shutil
import sys
from pathlib import Path
from png_info import inspect_png

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'assets/customers/expressions'
FOLDER.mkdir(parents=True,exist_ok=True)

def main():
    sources=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    entries=[]
    for item in sources:
        source=Path(item['generated_file'])
        target=FOLDER/(item['id']+'.png')
        if source.resolve()!=target.resolve():shutil.copyfile(source,target)
        info=inspect_png(target)
        assert info['color_type']==6 and info['transparent_pixels']>10000,'Real alpha is required'
        assert info['width']==info['height'],'The 3 x 2 sheet must have portrait cells'
        reference=ROOT/item['reference']
        entries.append({
            'id':item['id'],'file':target.relative_to(ROOT).as_posix(),'reference':item['reference'],
            'reference_sha256':hashlib.sha256(reference.read_bytes()).hexdigest(),
            'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
            'generator':'Built-in image_gen.imagegen','transparent_background':True,
            'columns':3,'rows':2,'frames':['watchful','impatient','critical','delighted','content','disappointed'],
            'prompt':item['prompt'],**info
        })
        print(item['id'],info['width'],info['height'],info['transparent_pixels'],flush=True)
    (FOLDER/'manifest.json').write_text(json.dumps({'created':'2026-12-06','assets':entries},ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':main()
