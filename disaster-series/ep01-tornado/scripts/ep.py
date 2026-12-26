"""usage: ep.py list | ep.py shot[,shot] frames(all | i,j | mid) scale% spp [--out dir]"""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import kit,plans
if __name__=='__main__':
    o=kit.times();a=sys.argv[1:];out=kit.EP+'/renders/scene'
    if a[0]=='list':
        for k in o: d=kit.SH[k];print(k,d['fn'].__name__,d['a'],d['b'],f"{(d['b']-d['a'])/30:.2f}s plate{d['s']}+{d['off']}",'!! plate' if not d['calm'] and __import__('shots').SHOTS[d['s']][0]+d['off']+d['b']-d['a']>__import__('shots').SHOTS[d['s']][1] else '','LONG' if d['b']-d['a']>45 else '')
        sys.exit()
    if '--out' in a:i=a.index('--out');out=a[i+1];del a[i:i+2]
    for k in map(int,a[0].split(',')):
        d=kit.SH[k];n=d['b']-d['a'];fr=range(n) if a[1]=='all' else [n//2] if a[1]=='mid' else [min(int(x),n-1) for x in a[1].split(',')]
        todo=[i for i in fr if os.environ.get('FORCE') or not os.path.exists(f"{out}/{d['a']+i:04d}.exr")]
        if todo: kit.render_shot(k,todo,int(a[2]),int(a[3]),out)
