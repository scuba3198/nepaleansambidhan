"""Extract (font, glyph id) runs per line from page content streams. Throwaway trial code."""
import fitz, re, io, json, sys
from fontTools.ttLib import TTFont
import pathlib
PDF=str(pathlib.Path(__file__).resolve().parent.parent/"sources"/"constitution-ne-2081.pdf")
d=fitz.open(PDF)
FONTX={}  # xref -> TTFont
def tt(x):
    if x not in FONTX: FONTX[x]=TTFont(io.BytesIO(d.extract_font(x)[3]))
    return FONTX[x]
tok=re.compile(rb"<([0-9A-Fa-f\s]*)>|\((?:\\.|[^\\)])*\)|\[|\]|/[^\s/\[\]<>()]+|[-+]?\d*\.?\d+|[A-Za-z'\"*]+")
def unesc(s):
    out=bytearray(); i=0; s=s[1:-1]
    while i<len(s):
        c=s[i]
        if c==0x5c:
            i+=1; n=s[i:i+1]
            if n in b"nrtbf": out.append({b'n':10,b'r':13,b't':9,b'b':8,b'f':12}[n])
            elif n.isdigit():
                j=i
                while j<i+3 and s[j:j+1].isdigit(): j+=1
                out.append(int(s[i:j],8)&255); i=j-1
            else: out+=n
        else: out.append(c)
        i+=1
    return bytes(out)
def page_runs(pn):
    p=d[pn-1]; res={f[4]:f for f in p.get_fonts(full=True)}
    x=p.read_contents(); stack=[]; font=None; y=0.0; ops=[]; gs=[]
    for m in tok.finditer(x):
        t=m.group(0)
        if m.group(1) is not None or t.startswith(b"("):
            stack.append(("s", bytes.fromhex(re.sub(rb"\s",b"",m.group(1)).decode()) if m.group(1) is not None else unesc(t)))
        elif t==b"[": stack.append(("[",))
        elif t==b"]":
            items=[]
            while stack[-1]!=("[",): items.append(stack.pop())
            stack.pop(); stack.append(("a",items[::-1]))
        elif t.startswith(b"/"): stack.append(("n",t[1:].decode()))
        elif re.fullmatch(rb"[-+]?\d*\.?\d+",t): stack.append(("f",float(t)))
        else:
            op=t.decode()
            if op=="q": gs.append(font)
            elif op=="Q" and gs: font=gs.pop()
            if op=="Tf": font=[v for k,*v in stack if k=="n"][-1][0] if any(k=="n" for k,*_ in stack) else font
            elif op=="Tm": y=[v[0] for k,*v in stack if k=="f"][-1]
            elif op in("Td","TD"): y+=[v[0] for k,*v in stack if k=="f"][-1]
            elif op in("Tj","'",'"'):
                ops.append((font,round(y,1),[v[0] for k,*v in stack if k=="s"][-1]))
            elif op=="TJ":
                for k,*v in stack:
                    if k=="a":
                        for it in v[0]:
                            if it[0]=="s": ops.append((font,round(y,1),it[1]))
            stack=[]
    out=[]
    for fn,yy,b in ops:
        xr=res[fn][0]
        if not d.extract_font(xr)[3]:
            out.append({"font":xr,"y":yy,"gids":list(b),"ascii":True}); continue
        f=tt(xr)
        if res[fn][2]=="Type0":
            if len(b)%2: print('ODD',pn,fn,y,b[:20])
            ids=[(b[i]<<8)|b[i+1] for i in range(0,len(b)-1,2)]
        else:
            cm=f.getBestCmap(); go=f.getGlyphOrder()
            ids=[go.index(cm[c]) if c in cm else -1 for c in b]
        out.append({"font":xr,"y":yy,"gids":ids})
    return out
if __name__=="__main__":
    allr={}
    for pn in map(int,sys.argv[1:]): allr[pn]=page_runs(pn)
    json.dump(allr,open("trial/runs.json","w"))
    from collections import Counter
    c=Counter((r["font"],g) for rs in allr.values() for r in rs if not r.get('ascii') for g in r["gids"])
    print(len(c), Counter(k[0] for k in c))
