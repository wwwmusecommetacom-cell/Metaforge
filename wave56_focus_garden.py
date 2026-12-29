"""Wave56 Focus Garden — Privacy Witness for Metaforge/Chromium. Local, graded, gated."""
import re
from urllib.parse import urlparse
TRACKER_HINTS=['doubleclick','googlesyndication','facebook.net/tr','analytics','tracker','pixel','beacon','hotjar','mixpanel','segment.io','amplitude']
GATES={"auto_send":False,"auto_merge":False,"auto_deploy":False,"network":False}
def grade_request(url,proven=None):
    u=(url or '').lower()
    if proven and any(d in u for d in proven): return {"grade":"proven","reason":"observed blocklist domain"}
    if any(h in u for h in TRACKER_HINTS): return {"grade":"reported","reason":"known tracker pattern"}
    if re.search(r'[?&](utm_[a-z]+|fbclid|gclid|msclkid)=',u): return {"grade":"belief","reason":"campaign identifier heuristic"}
    return {"grade":"clean","reason":"no signal"}
def plant_health(tab,now_ms):
    age=max(0,(now_ms-tab.get('lastAccessed',now_ms))/60000); weeds=tab.get('weeds',0)
    h=100-min(70,age/3)-min(40,weeds*8)+(10 if tab.get('pinned') else 0)
    h=max(0,min(100,round(h)))
    stage='blooming 🌸' if h>=80 else 'growing 🌱' if h>=55 else 'wilting 🥀' if h>=30 else 'dormant 🍂'
    return {"health":h,"stage":stage,"ageMin":round(age)}
def garden_score(tabs,now_ms):
    if not tabs: return {"score":100,"label":"empty garden, plant a tab 🌱"}
    score=round(sum(plant_health(t,now_ms)['health'] for t in tabs)/len(tabs))
    return {"score":score,"label":"thriving garden 🌸" if score>=80 else "healthy garden 🌱" if score>=55 else "needs water 💧" if score>=30 else "overgrown — snooze dormant tabs 🍂"}
def duplicates(tabs):
    seen={};out=[]
    for t in tabs:
        u=urlparse(t.get('url','')); k=u._replace(fragment='').geturl()
        if k in seen: out.append({"id":t.get('id'),"duplicateOf":seen[k],"url":k})
        else: seen[k]=t.get('id')
    return out
def focus_plan(tabs,now_ms):
    cand=[t for t in tabs if not t.get('pinned') and not t.get('active') and plant_health(t,now_ms)['health']<35]
    d=duplicates(tabs)
    return {"snooze":len(cand),"duplicates":len(d),"minutesSaved":round(len(cand)*0.5+len(d)*0.25),"gates":GATES,"consciousness_established":False}
def handle(msg):
    m=(msg or '').lower()
    if 'wave56' in m or 'garden' in m or 'privacy witness' in m:
        return {"kind":"focus_garden","score":garden_score([],0),"plan":focus_plan([],0),"gates":GATES,"note":"Tabs are plants, trackers weeds, local journal graded proven/reported/belief, never uploaded."}
    return None
if __name__=='__main__': print(handle('run wave56'))
