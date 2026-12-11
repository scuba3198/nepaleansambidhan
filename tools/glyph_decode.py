"""Glyph-ID route, strict version.
Every glyph id must have a label made from its drawn shape (sheets in trial/). An unlabelled glyph, an unknown
font, or a mark with nothing to attach to raises DecodeError. Nothing is guessed.
Text produced from glyphs labelled after the first five-page trial is wrapped in NEW_OPEN/NEW_CLOSE so it can be highlighted."""
import json, unicodedata
NEW_OPEN, NEW_CLOSE = "", ""
class DecodeError(Exception): pass
OVERLAID=[]
def N(s): return NEW_OPEN+s+NEW_CLOSE
# ---- Kalimati (fonts 12 and 19 share one font file) -----------------------------------------------
lab={3:(" ","S"),10:("(","O"),11:(")","O"),16:(".","O"),45:("–","O"),64:("।","O"),81:("्","M"),91:("र्","R"),
 92:("अ","V"),93:("आ","V"),94:("इ","V"),95:("ई","V"),96:("उ","V"),102:("ए","V"),103:("ऐ","V")}
for i,ch in enumerate("०१२३४५६७८९"): lab[66+i]=(ch,"O")
full={128:"क",129:"ख",130:"ग",131:"घ",133:"च",134:"छ",135:"ज",136:"झ",138:"ट",139:"ठ",140:"ड",141:"ढ",142:"ण",143:"त",144:"थ",145:"द",146:"ध",147:"न",148:"प",149:"फ",150:"ब",151:"भ",152:"म",153:"य",154:"र",155:"ल",157:"व",158:"श",159:"ष",160:"स",161:"ह",162:"क्ष",163:"ज्ञ",
 272:"क्र",274:"ग्र",282:"ट्र",287:"त्र",289:"द्र",290:"ध्र",292:"प्र",302:"श्र",304:"स्र",416:"क्त",419:"त्त",424:"द्ध",429:"द्य",430:"द्व",436:"ष्ट",437:"ष्ठ",438:"ष्ट्र",440:"स्त्र",459:"ङ्क",461:"ङ्ग",509:"रु",510:"रू"}
half={200:"क्",201:"ख्",202:"ग्",205:"च्",207:"ज्",209:"ञ्",214:"ण्",215:"त्",216:"थ्",217:"द्",218:"ध्",219:"न्",220:"प्",221:"फ्",224:"म्",227:"ल्",229:"व्",230:"श्",231:"ष्",232:"स्",616:"ङ्"}
for g,s in full.items(): lab[g]=(s,"C")
for g,s in half.items(): lab[g]=(s,"H")
for g in (464,465,466,467,468): lab[g]=("ि","P")
for g,s in {469:"ु",471:"ू",473:"ृ",545:"ा",546:"ी",547:"ी",554:"ो",555:"ौ",556:"ः",559:"े",560:"ै",561:"ँ",562:"ं"}.items(): lab[g]=(s,"M")
for g,m in {566:"े",567:"ै",568:"ी",574:"ो"}.items(): lab[g]=(m,"MR")
# ---- labelled in the second round (all 53 remaining Kalimati glyphs, by shape and in-page context) ----
NEWK={14:(",","O"),15:("-","O"),97:("ऊ","V"),98:("ऋ","V"),106:("ओ","V"),107:("औ","V"),132:("ङ","C"),137:("ञ","C"),
 203:("घ्","H"),204:("ङ्","H"),208:("झ्","H"),211:("ठ्","H"),212:("ड्","H"),213:("ढ्","H"),222:("ब्","H"),223:("भ्","H"),
 226:("र्","H"),233:("ह्","H"),234:("क्ष्","H"),275:("घ्र","C"),278:("छ्र","C"),293:("फ्र","C"),294:("ब्र","C"),295:("भ्र","C"),
 296:("म्र","C"),301:("व्र","C"),305:("ह्र","C"),361:("द्र्","H"),373:("र्व्","H"),423:("द्द","C"),431:("प्त","C"),433:("श्च","C"),
 434:("श्ल","C"),443:("ह्य","C"),446:("ह्व","C"),506:("दृ","C"),548:("ी","M"),551:("ी","M"),582:("ैं","M"),587:("ौं","M"),
 589:("ं","MR"),622:("द्","H"),668:("े","M"),670:("क्क","C"),675:("ट्ट","C"),676:("ट्ठ","C"),679:("ठ्ठ","C"),680:("ड्ड","C"),
 683:("ट्य","C"),684:("ठ्य","C"),685:("ड्य","C"),694:("ञ्च","C"),695:("ञ्ज","C"),
 583:("ैं","M")}   # 583 relabelled: the page prints a dot beside the ai-sign (it is not the dot of the ङ), same shape as 582
for g,(s,k) in NEWK.items(): lab[g]=(N(s),k)
# ---- other fonts, by xref -----------------------------------------------------------------------------
HIM={19:"०",20:"१",21:"२",22:"३",23:"४",24:"५",25:"६",26:"७",27:"८",28:"९",3:" "}          # Himalaya TT (page numbers)
HIM_NEW={21,23,24,26,28}
PRE={3:(" ","S"),15:(",","O"),11:(N("९"),"O"),80:("","PH"),113:("र्","H"),116:("","K")}   # Preeti (simple font)
PRE_NEW={11,80,113,116}
OTHER={25:{179:"“",180:"”"},60:{148:N("◈")},65:{3:N(" ")},115:{3:N(" ")},152:{105:N("-")},347:{11:N("(")},354:{9:N("\U0001F56E"),19:N("\U0001F4C1")}}
def tokens(r):
    f=r["font"]
    if r.get("ascii"):
        out=[]
        for g in r["gids"]:
            if g==171: out.append(("«","O")); continue   # Times New Roman WinAnsi 0xAB; page 178 prints it inside टे«डमार्क (image checked)
            if not 32<=g<127: raise DecodeError(f"non-ASCII code {g} in unembedded font {f}")
            out.append((chr(g),"A"))
        return out
    out=[]
    for g in r["gids"]:
        if f in (12,19):
            if g not in lab: raise DecodeError(f"unlabelled Kalimati glyph {g}")
            out.append(lab[g])
        elif f==10:
            if g not in HIM: raise DecodeError(f"unlabelled Himalaya glyph {g}")
            out.append((N(HIM[g]) if g in HIM_NEW else HIM[g], "S" if g==3 else "O"))
        elif f==17:
            if g not in PRE: raise DecodeError(f"unlabelled Preeti glyph {g}")
            s,k=PRE[g]; out.append((N(s) if (g in PRE_NEW and s) else s,k) if g!=11 else (s,k))
            if g in (80,116): out[-1]=(NEW_OPEN+NEW_CLOSE,k)
        elif f in OTHER:
            if g not in OTHER[f]: raise DecodeError(f"unlabelled glyph {g} in font {f}")
            s=OTHER[f][g]; out.append((s,"S" if s.strip("")==" " else "O"))
        else: raise DecodeError(f"unknown font xref {f}")
    return out
def logical(toks):
    out=[]; st={"pre":False,"cons":[],"mat":[],"reph":False,"lastC":False}
    def open_(): return bool(st["cons"] or st["pre"])
    def flush():
        if st["cons"] or st["pre"] or st["mat"] or st["reph"]:
            out.append(("र्" if st["reph"] else "")+"".join(st["cons"])+("ि" if st["pre"] else "")+"".join(st["mat"]))
        st.update(pre=False,cons=[],mat=[],reph=False,lastC=False)
    for s,k in toks:
        if k=="P":
            if not (st["cons"] and not st["lastC"]): flush()
            st["pre"]=True
        elif k in "CH":
            if st["lastC"] or st["mat"]: flush()
            st["cons"].append(s); st["lastC"]=(k=="C")
        elif k=="M":
            if not st["cons"]: raise DecodeError(f"mark {s!r} with no consonant to attach to")
            st["mat"].append(s)
        elif k=="MR":
            if not st["cons"]: raise DecodeError(f"mark {s!r} with no consonant to attach to")
            st["mat"].append(s); st["reph"]=True
        elif k=="R":
            if not st["cons"]: raise DecodeError("reph with no consonant to attach to")
            if st["cons"]==["ई"] and not st["mat"]:   # p79 and p125: a reph glyph drawn over the curl of ई, 76 px of extra ink, no separate mark
                OVERLAID.append("reph over ई"); continue
            if st["cons"]==["इ"] and not st["mat"]:   # p125 (पुर्‍याई): इ plus a reph glyph draws the curl that makes ई; the page shows ई
                st["cons"]=["ई"]; OVERLAID.append("इ+reph = ई"); continue
            st["reph"]=True
        elif k=="K":                                   # ra-below sign drawn as its own glyph
            if not st["cons"]: raise DecodeError("ra-below sign with no consonant")
            st["cons"][-1]+=("्र"+s); st["lastC"]=True
        elif k=="PH":                                  # the Preeti stroke that turns प into फ
            for i in range(len(st["cons"])-1,-1,-1):
                if "प" in st["cons"][i]:
                    st["cons"][i]=st["cons"][i].replace("प","फ",1); st["cons"][i]=st["cons"][i].replace(NEW_OPEN,"",1).replace(NEW_CLOSE,"",1) if False else st["cons"][i]; break
            else: raise DecodeError("प-to-फ stroke with no प before it")
            st["cons"][i]=NEW_OPEN+st["cons"][i]+NEW_CLOSE
        elif k=="V": flush(); st["cons"]=[s]; st["lastC"]=True   # independent vowel can carry ँ ं ः
        elif k=="S" and st["cons"] and not st["lastC"]: pass   # space glyph right after a half-form is not a word gap
        else: flush(); out.append(s)
    flush(); return "".join(out)
def decode_page(pn,runs):
    lines=[]; cur=[]; y=None
    for r in runs:
        if y is not None and abs(r["y"]-y)>4: lines.append(cur); cur=[]
        y=r["y"]
        try: cur+=tokens(r)
        except DecodeError as e: raise DecodeError(f"page {pn}: {e}")
    lines.append(cur)
    res=[]
    for l in lines:
        try: res.append(logical(l))
        except DecodeError as e: raise DecodeError(f"page {pn}: {e}")
    return res
def strip_marks(s): return s.replace(NEW_OPEN,"").replace(NEW_CLOSE,"")
def nfc(s): return unicodedata.normalize("NFC",strip_marks(s))
if __name__=="__main__":
    import sys
    runs=json.load(open("trial/runs.json")); res={}
    for pn,rs in runs.items():
        res[pn]=[l for l in decode_page(pn,rs) if l.strip()]
    json.dump(res,open("trial/glyph_text.json","w"),ensure_ascii=False,indent=1)
    print("ok",{k:len(v) for k,v in res.items()})
