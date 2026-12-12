"""Read generated PNG dimensions and alpha without altering image files."""
import json
import struct
import sys
import zlib
from pathlib import Path


def inspect_png(path):
    data=Path(path).read_bytes()
    if data[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError('Not a PNG: '+str(path))
    width,height,depth,color,_,_,interlace=struct.unpack('>IIBBBBB',data[16:29])
    if depth!=8 or color not in (2,6) or interlace:raise ValueError('Expected noninterlaced 8-bit RGB/RGBA')
    compressed=[];pos=8
    while pos<len(data):
        size=struct.unpack('>I',data[pos:pos+4])[0];kind=data[pos+4:pos+8]
        if kind==b'IDAT':compressed.append(data[pos+8:pos+8+size])
        pos+=size+12
    raw=zlib.decompress(b''.join(compressed));channels=4 if color==6 else 3;stride=width*channels
    previous=bytearray(stride);alpha=bytearray(width*height);offset=0
    for y in range(height):
        method=raw[offset];offset+=1;row=bytearray(raw[offset:offset+stride]);offset+=stride
        for i in range(stride):
            left=row[i-channels] if i>=channels else 0;above=previous[i];upper=previous[i-channels] if i>=channels else 0
            if method==1:prediction=left
            elif method==2:prediction=above
            elif method==3:prediction=(left+above)//2
            elif method==4:
                p=left+above-upper;a=abs(p-left);b=abs(p-above);c=abs(p-upper)
                prediction=left if a<=b and a<=c else above if b<=c else upper
            elif method==0:prediction=0
            else:raise ValueError('Unknown PNG row filter')
            row[i]=(row[i]+prediction)&255
        alpha[y*width:(y+1)*width]=row[3::4] if channels==4 else b'\xff'*width
        previous=row
    xs=[];ys=[];histogram=[0]*256
    for i,a in enumerate(alpha):
        histogram[a]+=1
        if a>96:xs.append(i%width);ys.append(i//width)
    bounds=[min(xs),min(ys),max(xs)+1,max(ys)+1] if xs else None
    return {'width':width,'height':height,'color_type':color,'bounds':bounds,'transparent_pixels':histogram[0],
            'partial_alpha_pixels':sum(histogram[1:255]),'opaque_pixels':histogram[255],
            'center_alpha':alpha[(height//2)*width+width//2],
            'alpha_samples':[[alpha[int(height*y)*width+int(width*x)] for x in [.02,.25,.5,.75,.98]] for y in [.02,.25,.5,.75,.98]]}


if __name__=='__main__':
    for name in sys.argv[1:]:print(json.dumps({'file':name,**inspect_png(name)}))
