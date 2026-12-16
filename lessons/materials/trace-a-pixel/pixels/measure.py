"""Only reads the supplied PNGs. It never edits or converts the files on disk."""
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent
cases=dict(A='badge-on',B='badge-off',C='matte-on',D='fake-off')
points={'P':(345,320),'Q':(724,356),'R':(706,382)}
def read(name):
    with Image.open(root/name) as raw:
        return raw.convert('RGB')
def diff(a,b):
    assert a.size==b.size
    x,y=a.tobytes(),b.tobytes()
    return sum(x[i:i+3]!=y[i:i+3] for i in range(0,len(x),3))
if __name__=='__main__':
    for prefix in ('','base-','rough-'):
        imgs={case:read(prefix+tag+'.png') for case,tag in cases.items()}
        print(prefix or 'final')
        for case,im in imgs.items():
            print(case,*(f'{k}={im.getpixel(pt)}' for k,pt in points.items()))
        print('A/B different pixels:',diff(imgs['A'],imgs['B']))
        if prefix=='base-':
            assert imgs['A'].tobytes()==imgs['B'].tobytes()==imgs['C'].tobytes()
            assert imgs['D'].getpixel(points['P'])!=imgs['A'].getpixel(points['P'])
        if prefix=='rough-':
            assert imgs['A'].tobytes()==imgs['B'].tobytes()==imgs['D'].tobytes()
            assert imgs['A'].getpixel(points['P'])!=imgs['C'].getpixel(points['P'])
    with Image.open(root.parent/'images'/'T_07.png') as img:
        q=img.convert('RGBA').getpixel((270,84))
        print('Q texel',q)
        assert q==(255,246,219,255)
    print('Checks passed.')
