"""用 docs/requirements.md 重建 docs/requirements.html 各章节：python3 design/tools/md2html.py。加 --check 只核对。"""
import re,html,sys
def inl(s): 
    s=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',html.escape(s,quote=False))
    return re.sub(r'\[([^\]]+)\]\(([^)]+)\)',r'<a href="\2">\1</a>',s)
def section(num,title,lines):
    out=[f'<section id="s{num}"><h2><span>{num}</span>{inl(title)}</h2>']; i=0; blocks=[]
    while i<len(lines):
        l=lines[i]
        if not l.strip(): i+=1; continue
        if l.startswith('```'):
            j=i+1; b=[]
            while not lines[j].startswith('```'): b.append(lines[j]); j+=1
            blocks.append('<pre>'+html.escape('\n'.join(b),quote=False)+'</pre>'); i=j+1; continue
        if l.startswith('|'):
            t=[]
            while i<len(lines) and lines[i].startswith('|'):
                t.append([c.strip() for c in lines[i].strip().strip('|').split('|')]); i+=1
            h=t[0]; rows=t[2:]
            x=f'<table class="c{len(h)}"><thead><tr>'+''.join(f'<th scope="col">{inl(c)}</th>' for c in h)+'</tr></thead><tbody>'
            for r in rows:
                assert len(r)==len(h),(h,r)
                x+=f'<tr><th scope="row">{inl(r[0])}</th>'+''.join(f'<td data-title="{html.escape(h[k])}">{inl(r[k])}</td>' for k in range(1,len(h)))+'</tr>'
            blocks.append(x+'</tbody></table>'); continue
        m=re.match(r'(\d+\.|-) ',l)
        if m:
            tag='ul' if m[1]=='-' else 'ol'; it=[]
            while i<len(lines) and re.match(r'(\d+\.|-) ',lines[i]): it.append(re.sub(r'^(\d+\.|-) ','',lines[i])); i+=1
            blocks.append(f'<{tag}>'+''.join(f'<li>{inl(z)}</li>' for z in it)+f'</{tag}>'); continue
        blocks.append(f'<p>{inl(l.strip())}</p>'); i+=1
    return out[0]+'\n'.join(blocks)+'</section>'
def build(md):
    parts=re.split(r'^## (\d\d)　(.+)$',md,flags=re.M)
    return {parts[k]:section(parts[k],parts[k+1],parts[k+2].split('\n')) for k in range(1,len(parts),3)}
def secs(h): return {m[1]:m[0] for m in re.finditer(r'<section id="s(\d\d)">.*?</section>',h,re.S)}

if __name__=='__main__':
    from pathlib import Path
    D=Path(__file__).resolve().parents[2]/'docs';h=(D/'requirements.html').read_text(encoding='utf-8');new=h;o=secs(h);b=build((D/'requirements.md').read_text(encoding='utf-8'))
    assert o.keys()==b.keys(),'章节数量不同，须先改网页目录'
    for k,v in b.items():new=new.replace(o[k],v)
    n=lambda z:re.sub(r'>\s+<','><',z)
    if '--check' in sys.argv:print('一致' if n(new)==n(h) else '不一致')
    else:(D/'requirements.html').write_text(new,encoding='utf-8');print('已重建')
