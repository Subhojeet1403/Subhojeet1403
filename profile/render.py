#!/usr/bin/env python3
"""Render Subhojeet's GitHub profile as self-contained, animated SVG cards.

The renderer deliberately has no JavaScript dependency. SVG animation is CSS/SMIL,
and STATIC=1 freezes the cards at an attractive resting frame for previews.
"""
from __future__ import annotations
import base64, json, math, os, random, re, urllib.error, urllib.parse, urllib.request
import html
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "profile" / "cards"
ICONS_FILE = ROOT / "profile" / "icons.json"
USER = os.getenv("GITHUB_USERNAME", "Subhojeet1403")
TOKEN = os.getenv("GITHUB_TOKEN", "")
STATIC = os.getenv("STATIC", "0") == "1"
SAMPLE_MODE = False
AVATAR_HREF = ""
C = {"bg":"#0F1012","border":"#26292E","text":"#F3EEE6","muted":"#A29C94","orange":"#FF8A3D","butter":"#FFD45C","sage":"#8FD694","blush":"#FF9EB1","heat":["#1C1E22","#2E4429","#4C7A38","#8FD694","#FFD45C","#FF8A3D"]}
NAME="Subhojeet Ghosh"
ROLES=["Cybersecurity student","SOC & threat hunting","AI + RAG security","Network defense"]
LOCATION="Bhubaneswar, India"
COLLEGE="KIIT University · M.Tech CSE (Cyber Security) · 2027"
LEARNING="Learning: LLM security, RAG, threat intelligence"
SKILLS=["Python","SIEM / QRadar","VAPT","Network Security","RAG","Cisco"]
PROJECTS=[
 {"name":"llm-rag-vulnerability-prioritization","desc":"Evidence-grounded vulnerability analysis and risk prioritization.","lang":"Python","tech":["python","streamlit","chroma","openvas"],"url":"https://github.com/Subhojeet1403/llm-rag-vulnerability-prioritization"},
 {"name":"NetSage-AI","desc":"AI-assisted Cisco network troubleshooting across L2–L7.","lang":"Python","tech":["python","cisco","openai"],"url":"https://github.com/Subhojeet1403/NetSage-AI"},
 {"name":"Cybersecurity Research","desc":"Exploring OSINT, digital forensics, and threat intelligence.","lang":"Security","tech":["linux","wireshark","python"],"url":"https://github.com/Subhojeet1403?tab=repositories"},
 {"name":"Security Operations Lab","desc":"Hands-on SIEM detection, log analysis, and response workflows.","lang":"Security","tech":["splunk","qradar","python"],"url":"https://github.com/Subhojeet1403?tab=repositories"},
]
LINKS=[("Email","mailto:asoksubho14@gmail.com","gmail"),("LinkedIn","https://www.linkedin.com/in/subhojeet-ghosh-713805220/","linkedin"),("LeetCode","https://leetcode.com/","leetcode"),("CodeChef","https://www.codechef.com/","codechef"),("GeeksforGeeks","https://www.geeksforgeeks.org/","geeksforgeeks"),("HackerRank","https://www.hackerrank.com/","hackerrank"),("GitHub","https://github.com/Subhojeet1403","github")]

def esc(s):
    return str(s).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;').replace("'",'&apos;')
def api(url, query=None, variables=None):
    if not TOKEN: return None
    payload=json.dumps({"query":query,"variables":variables or {}}).encode() if query else None
    req=urllib.request.Request(url,data=payload,headers={"Authorization":f"Bearer {TOKEN}","User-Agent":"profile-cards/1.0","Accept":"application/vnd.github+json","Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=25) as r:return json.loads(r.read())
    except Exception as e: print(f"GitHub API unavailable ({e}); using labelled sample data."); return None
def load_data():
    d={"sample":True,"name":NAME,"login":USER,"bio":"Cybersecurity · AI · Network defense","location":LOCATION,"company":"KIIT University","created":"2023-01-01T00:00:00Z","followers":0,"public_repos":4,"stars":0,"commits":0,"prs":0,"issues":0,"contributed":0,"contributions":0,"calendar":[],"languages":[],"repos":[]}
    if not TOKEN:return d
    q='''query($login:String!){user(login:$login){name login bio location company avatarUrl createdAt followers{totalCount} repositories(privacy:PUBLIC,first:100,ownerAffiliations:[OWNER],orderBy:{field:UPDATED_AT,direction:DESC}){totalCount nodes{name stargazerCount primaryLanguage{name color} description url languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}} contributionsCollection{totalCommitContributions restrictedContributionsCount totalPullRequestContributions totalIssueContributions totalRepositoryContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'''
    x=api("https://api.github.com/graphql",q,{"login":USER})
    if not x or x.get("errors"):return d
    u=x.get("data",{}).get("user")
    if not u:return d
    cc=u["contributionsCollection"]; repos=u["repositories"]["nodes"]
    d.update(sample=False,name=u.get("name") or NAME,login=u["login"],bio=u.get("bio") or "Cybersecurity · AI · Network defense",location=u.get("location") or LOCATION,company=u.get("company") or COLLEGE,created=u["createdAt"],followers=u["followers"]["totalCount"],public_repos=u["repositories"]["totalCount"],stars=sum(r["stargazerCount"] for r in repos),commits=cc["totalCommitContributions"],prs=cc["totalPullRequestContributions"],issues=cc["totalIssueContributions"],contributed=cc["totalRepositoryContributions"],contributions=cc["contributionCalendar"]["totalContributions"],calendar=[day for week in cc["contributionCalendar"]["weeks"] for day in week["contributionDays"]],repos=repos)
    langs={}
    for r in repos:
        for e in r.get("languages",{}).get("edges",[]):
            n=e["node"]["name"]; langs[n]=langs.get(n,0)+e["size"]
    d["languages"]=sorted(langs.items(),key=lambda p:p[1],reverse=True)[:6]
    try:
        req=urllib.request.Request(f"https://github.com/{USER}?tab=achievements",headers={"User-Agent":"Mozilla/5.0 profile-cards"})
        with urllib.request.urlopen(req,timeout=20) as r: page=r.read().decode("utf-8","ignore")
        d["achievements"]=re.findall(r'<img[^>]+alt="([^"]*(?:Achievement|Badge|Pull Shark|YOLO|Quickdraw|Galaxy Brain|Starstruck)[^"]*)"',page,re.I)
    except Exception:d["achievements"]=[]
    return d

def icon_map():
    try:
        data=json.loads(ICONS_FILE.read_text(encoding="utf-8"))
        return data.get("icons",data)
    except:return {}
ICONS=icon_map()
FONT_CACHE={}
FONT_BINARY={}
FONT_RAW={}
def measure(text,family="Bricolage Grotesque",weight=700):
    """Measure text from font hmtx advance widths, in em units."""
    try:
        from fontTools.ttLib import TTFont
        key=(family,weight)
        if key not in FONT_CACHE:
            url=f"https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.3.0/files/bricolage-grotesque-latin-{weight}-normal.woff"
            if key not in FONT_BINARY:
                with urllib.request.urlopen(url,timeout=15) as r: FONT_BINARY[key]=r.read()
            FONT_CACHE[key]=TTFont(__import__("io").BytesIO(FONT_BINARY[key]))
        f=FONT_CACHE[key]; cmap=f.getBestCmap(); hm=f["hmtx"].metrics
        return sum(hm[cmap[ord(ch)]][0] for ch in text if ord(ch) in cmap)/f["head"].unitsPerEm
    except Exception:return len(text)*.56
def prepare_assets():
    """Cache Simple Icons path data and subset the exact card text into WOFF."""
    global ICONS
    if not ICONS:
        url="https://cdn.jsdelivr.net/npm/simple-icons@v15.17.0/_data/simple-icons.json"
        try:
            with urllib.request.urlopen(url,timeout=20) as r: rows=json.loads(r.read())
            wanted={"python","java","mysql","csharp","kalilinux","nmap","burpsuite","wireshark","ibm","fortinet","metasploit","splunk","openvas","tenable","cisa","pfsense","cisco","autopsy","misp","visa","openai","amazonaws","redhat","streamlit","chromadb","faiss","linkedin","gmail","leetcode","codechef","geeksforgeeks","hackerrank","github"}
            ICONS={row.get("slug",row["title"].lower().replace(" ","")): {"title":row["title"],"hex":row["hex"],"path":row["path"]} for row in rows if row.get("slug",row.get("title","").lower().replace(" ","")) in wanted}
            ICONS_FILE.parent.mkdir(parents=True,exist_ok=True); ICONS_FILE.write_text(json.dumps(ICONS,indent=2),encoding="utf-8")
        except Exception as e: print(f"Simple Icons unavailable ({e}); using monogram fallbacks.")
def font_css(characters):
    try:
        from fontTools.ttLib import TTFont
        from fontTools.subset import Options, Subsetter
    except ImportError:
        print("fontTools unavailable; SVGs use system font fallbacks."); return ""
    sources={"Bricolage Grotesque 500":"https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.3.0/files/bricolage-grotesque-latin-500-normal.woff","Bricolage Grotesque 700":"https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.3.0/files/bricolage-grotesque-latin-700-normal.woff","Bricolage Grotesque 800":"https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.3.0/files/bricolage-grotesque-latin-800-normal.woff","Fragment Mono":"https://cdn.jsdelivr.net/npm/@fontsource/fragment-mono@5.3.0/files/fragment-mono-latin-400-normal.woff"}
    out=[]
    for family,url in sources.items():
        try:
            if url not in FONT_RAW:
                with urllib.request.urlopen(url,timeout=20) as r: FONT_RAW[url]=r.read()
            raw=FONT_RAW[url]
            font=TTFont(__import__("io").BytesIO(raw)); opts=Options(); opts.flavor="woff"; sub=Subsetter(options=opts); sub.populate(text=characters); sub.subset(font)
            buf=__import__("io").BytesIO(); font.flavor="woff"; font.save(buf); weight=family.rsplit(" ",1)[-1] if family.startswith("Bricolage") else "400"
            uri=base64.b64encode(buf.getvalue()).decode()
            out.append(f"@font-face{{font-family:'{family.rsplit(' ',1)[0] if family.startswith('Bricolage') else family}';font-style:normal;font-weight:{weight};src:url(data:font/woff;base64,{uri}) format('woff')}}")
        except Exception as e: print(f"Font subset unavailable for {family}: {e}")
    return "\n".join(out)
def logo(name,x,y,size=20,color=None):
    item=ICONS.get(name.lower(),{})
    path=item.get("path","")
    hexcolor=item.get("hex","222222")
    try:
        rgb=[int(hexcolor[i:i+2],16) for i in (0,2,4)]
        if sum(rgb)/3>210:hexcolor="".join(f"{int(v*.58):02X}" for v in rgb)
    except Exception:hexcolor="222222"
    brand=color or f"#{hexcolor}"
    if path:return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 24 24"><path fill="{brand}" d="{esc(path)}"/></svg>'
    return f'<circle cx="{x+size/2}" cy="{y+size/2}" r="{size/2}" fill="{color or C["orange"]}"/><text x="{x+size/2}" y="{y+size*.69}" text-anchor="middle" font-size="{size*.45}" font-weight="700" fill="#111">{esc(name[:1].upper())}</text>'

STYLE='''<style>
@keyframes rise{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:translateY(0)}}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes reverse{to{transform:rotate(-360deg)}}
@keyframes pulse{0%,100%{opacity:.5}50%{opacity:1}}
@keyframes sweep{0%{transform:translateX(-150px);opacity:0}20%{opacity:.6}80%{opacity:.5}100%{transform:translateX(800px);opacity:0}}
@keyframes blink{50%{opacity:0}}
@keyframes flip{0%,45%{transform:rotateY(0)}50%,95%{transform:rotateY(180deg)}100%{transform:rotateY(360deg)}}
@keyframes fill{from{stroke-dashoffset:var(--full)}to{stroke-dashoffset:var(--end)}}
@keyframes pop{0%{opacity:0;transform:scale(.65)}70%{transform:scale(1.08)}100%{opacity:1;transform:scale(1)}}
@keyframes tileAssembly{0%{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.3)}14%{opacity:1;transform:translate(0,0) rotate(0) scale(1)}62%{opacity:1;transform:translate(0,0) rotate(0) scale(1)}76%{opacity:0;transform:translate(calc(var(--dx)*-.65),calc(var(--dy)*-.65)) rotate(calc(var(--r)*-1)) scale(.5)}100%{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.3)}}
@keyframes photoReveal{0%,14%{opacity:1}22%,62%{opacity:0}76%,100%{opacity:1}}
@keyframes chatQuestion{0%,8%{opacity:0;transform:translateY(7px)}12%,84%{opacity:1;transform:translateY(0)}94%,100%{opacity:0}}
@keyframes chatDots{0%,13%{opacity:0}16%,21%{opacity:1}25%,100%{opacity:0}}
@keyframes chatAnswer{0%,21%{opacity:0;transform:translateY(5px)}26%,84%{opacity:1;transform:translateY(0)}94%,100%{opacity:0}}
.card{fill:#0F1012;stroke:#26292E;stroke-width:2}.title{font:700 27px 'Bricolage Grotesque',sans-serif;fill:#F3EEE6}.label{font:500 15px 'Bricolage Grotesque',sans-serif;fill:#A29C94}.mono{font:14px 'Fragment Mono',monospace;fill:#A29C94}.body{font:500 17px 'Bricolage Grotesque',sans-serif;fill:#F3EEE6}.num{font:800 35px 'Bricolage Grotesque',sans-serif;fill:#F3EEE6}
.rise{animation:rise .8s both}.bob{animation:bob 4s ease-in-out infinite}.spin{transform-box:fill-box;transform-origin:center;animation:spin 20s linear infinite}.reverse{transform-box:fill-box;transform-origin:center;animation:reverse 24s linear infinite}.pulse{animation:pulse 2s ease-in-out infinite}.sweep{animation:sweep 5s ease-in-out infinite}.blink{animation:blink 1s step-end infinite}.pop{transform-box:fill-box;transform-origin:center;animation:pop .55s both}.flip{transform-box:fill-box;transform-origin:center;animation:flip 6s ease-in-out infinite;transform-style:preserve-3d}.tile{animation:tileAssembly 14s ease-in-out infinite;transform-box:fill-box;transform-origin:center}.photo{animation:photoReveal 14s ease-in-out infinite}
.question{animation:chatQuestion 22s ease-in-out infinite}.chat-dots{animation:chatDots 22s ease-in-out infinite}.chat-answer{animation:chatAnswer 22s ease-in-out infinite}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}animate,animateMotion,animateTransform{display:none!important}.role-primary,.chat-answer{opacity:1!important}.chat-dots,.tile{display:none!important;opacity:0!important}}
</style>'''
def svg_start(w,h,title):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">{STYLE}<defs><linearGradient id="ring"><stop stop-color="#FF8A3D"/><stop offset=".5" stop-color="#FFD45C"/><stop offset="1" stop-color="#8FD694"/></linearGradient><radialGradient id="ball"><stop stop-color="#fff"/><stop offset=".7" stop-color="#D9D0C3"/><stop offset="1" stop-color="#82796e"/></radialGradient><linearGradient id="gold" x2="1" y2="1"><stop stop-color="#FFF0A8"/><stop offset=".5" stop-color="#D99E38"/><stop offset="1" stop-color="#754511"/></linearGradient><linearGradient id="shine"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><filter id="shadow" x="-30%" y="-30%" width="160%" height="180%"><feDropShadow dx="0" dy="5" stdDeviation="6" flood-color="#000" flood-opacity=".45"/></filter></defs><rect width="{w}" height="{h}" rx="18" class="card"/>'''
def end_svg(s):return s+'</svg>'
def heading(title,sub="",x=38,y=48):return f'<text x="{x}" y="{y}" class="title">{esc(title)}</text>'+ (f'<text x="{x}" y="{y+25}" class="label">{esc(sub)}</text>' if sub else '')
def stat(x,y,label,value,accent):return f'<text x="{x}" y="{y}" class="num" fill="{accent}">{esc(value)}</text><text x="{x}" y="{y+25}" class="label">{esc(label)}</text>'
def finish(name,body,w=1280,h=420,title=None):
    text_content="".join(html.unescape(x) for x in re.findall(r">([^<>]+)<",body))
    fonts=font_css(text_content)
    sample=(f'<g><rect x="{w-142}" y="12" width="122" height="24" rx="12" fill="#24272b" stroke="#FF8A3D"/><text x="{w-81}" y="28" text-anchor="middle" font-family="Fragment Mono,monospace" font-size="10" fill="#FF8A3D">SAMPLE DATA</text></g>' if SAMPLE_MODE else "")
    doc=end_svg(svg_start(w,h,title or name)+sample+body)
    if fonts:doc=doc.replace("<style>","<style>"+fonts,1)
    if STATIC:
        doc=re.sub(r"<animate(?:Motion|Transform)?\b[^>]*/>","",doc)
        doc=doc.replace("</style>",".spin,.reverse,.bob,.pulse,.sweep,.blink,.flip,.rise,.pop,.tile,.photo,.question,.chat-dots,.chat-answer{animation:none!important}.tile,.chat-dots{opacity:0!important}.photo{opacity:1!important}.question,.chat-answer{opacity:1!important}</style>",1)
    (OUT/name).write_text(doc,encoding="utf-8")

def header(d):
    global AVATAR_HREF
    w,h=1280,420; s=heading("~/github $ whoami","CYBERSECURITY  ·  AI  ·  NETWORK DEFENSE",520,57)
    local_photo=ROOT/"assets"/"profile-photo.png"
    avatar_url=f'https://avatars.githubusercontent.com/{urllib.parse.quote(USER)}?size=360'
    photo_bytes=None; photo_mime="image/png"
    if local_photo.exists():
        photo_bytes=local_photo.read_bytes()
    else:
        try:
            req=urllib.request.Request(avatar_url,headers={"User-Agent":"profile-cards/1.0"})
            with urllib.request.urlopen(req,timeout=15) as r:photo_bytes=r.read();photo_mime=r.headers.get("Content-Type","image/png").split(";")[0]
        except Exception:pass
    if photo_bytes:
        try:
            from PIL import Image
            buf=__import__("io").BytesIO();Image.open(__import__("io").BytesIO(photo_bytes)).convert("RGB").resize((360,360)).save(buf,format="JPEG",quality=84,optimize=True)
            photo_bytes=buf.getvalue();photo_mime="image/jpeg"
        except Exception:pass
    avatar=(f"data:{photo_mime};base64,"+base64.b64encode(photo_bytes).decode()) if photo_bytes else ""
    AVATAR_HREF=avatar
    s+='<circle cx="270" cy="206" r="160" fill="none" stroke="url(#ring)" stroke-width="4" class="spin"/><circle cx="270" cy="206" r="145" fill="#17191c" stroke="#32353a" stroke-width="2"/>'
    # Contribution halo: 52 radial bars, with a deterministic sample until live data exists.
    daily=d.get("calendar",[]); counts=[x.get("contributionCount",0) for x in daily[-52:]]
    while len(counts)<52:counts.insert(0,random.Random(len(counts)).randint(0,8))
    for i,v in enumerate(counts):
        a=2*math.pi*i/52-math.pi/2; r1,r2=167,176+min(8,v); color=C['heat'][min(5,int(v/2))]
        x1,y1=270+r1*math.cos(a),206+r1*math.sin(a); x2,y2=270+r2*math.cos(a),206+r2*math.sin(a)
        s+=f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="{color}" stroke-width="3" stroke-linecap="round" opacity=".9"/>'
    s+='<circle cx="270" cy="206" r="188" fill="none" stroke="#4a4c50" stroke-width="1" stroke-dasharray="3 9"/>'
    orbit=["python","java","linux","git","github","openai","amazonaws","wireshark"]
    for j,brand in enumerate(orbit):
        angle=2*math.pi*j/len(orbit)-math.pi/2; ox=270+188*math.cos(angle); oy=206+188*math.sin(angle)
        spin="" if STATIC else '<animateTransform attributeName="transform" type="rotate" from="0 270 206" to="360 270 206" dur="28s" repeatCount="indefinite"/>'
        s+=f'<g>{spin}<circle cx="{ox:.1f}" cy="{oy:.1f}" r="15" fill="#EAE4D9" stroke="#55585d" stroke-width="1"/>{logo(brand,ox-9,oy-9,18)}</g>'
    s+='<clipPath id="avatar"><circle cx="270" cy="206" r="135"/></clipPath>'
    if photo_bytes:
        s+=f'<image class="photo" href="{avatar}" x="135" y="71" width="270" height="270" preserveAspectRatio="xMidYMid slice" clip-path="url(#avatar)"/>'
    else:
        s+='<g clip-path="url(#avatar)"><circle cx="270" cy="206" r="135" fill="#788ca5"/><path d="M105 363q20-95 101-102h128q81 7 101 102" fill="#252a34"/><ellipse cx="270" cy="199" rx="75" ry="93" fill="#d69c83"/><path d="M193 193q-8-112 76-116 86 8 78 116l-18-43-24-22q-44 26-103 10z" fill="#1a1718"/><path d="M208 228q12 39 62 39t62-39q-5 75-62 80-58-5-62-80z" fill="#211a19"/><path d="M210 196h47q11 0 13 12l-4 28q-3 13-18 13h-25q-16 0-19-15l-4-25q-1-13 10-13zm71 0h47q11 0 10 13l-4 25q-3 15-19 15h-25q-15 0-18-13l-4-28q2-12 13-12z" fill="none" stroke="#16181d" stroke-width="8"/><path d="M257 207h26" stroke="#16181d" stroke-width="7"/></g>'
    pixels=[]
    try:
        from PIL import Image
        photo=Image.open(__import__("io").BytesIO(photo_bytes)).convert("RGB").resize((25,18)) if photo_bytes else None
        if photo is None:raise ValueError("portrait unavailable")
        pixels=list(photo.getdata())
    except Exception:
        for row in range(18):
            for col in range(25):pixels.append((63+col*3,78+row*4,96+row*3))
    for idx,(r,g,b) in enumerate(pixels[:450]):
        row,col=divmod(idx,25); x=135+col*10.8; y=111+row*10.8
        rng=random.Random(idx+509);dx=rng.randint(-210,210);dy=rng.randint(-210,210);rot=rng.randint(-130,130);delay=0
        s+=f'<rect class="tile" style="--dx:{dx}px;--dy:{dy}px;--r:{rot}deg;animation-delay:{delay:.2f}s" x="{x:.1f}" y="{y:.1f}" width="10.2" height="10.2" rx="1" fill="rgb({r},{g},{b})" clip-path="url(#avatar)"/>'
    name_px=min(70,720/max(.1,measure(d['name'],weight=800)))
    s+=f'<rect x="135" y="71" width="270" height="270" fill="url(#shine)" class="sweep" clip-path="url(#avatar)"/><circle cx="383" cy="304" r="14" fill="#8FD694" stroke="#0F1012" stroke-width="5"/><text x="520" y="143" class="num" style="font-size:{name_px:.1f}px" font-weight="800">{esc(d["name"])}</text>'
    # Role rotator uses native SMIL; lines cross-fade.
    for i,role in enumerate(ROLES):
        dur=len(ROLES)*3; begin=i*3
        op="1" if STATIC and i==0 else "0"
        # Give each role a disjoint 3-second slot in the 12-second cycle.
        # The earlier long hold overlapped the next role for several seconds.
        anim="" if STATIC else f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;.02;.23;.25;1" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/>'
        primary="role-primary" if i==0 else ""
        s+=f'<text class="{primary}" x="522" y="179" font-family="Fragment Mono,monospace" font-size="18" fill="#FF8A3D" opacity="{op}">{esc(role)}{anim}</text>'
    s+='<rect x="522" y="164" width="10" height="21" fill="#FF8A3D" class="blink"/>'
    for i,(label,textv) in enumerate([("⌖",LOCATION),("▦",COLLEGE),("↗",LEARNING)]):
        y=225+i*31;s+=f'<text x="524" y="{y}" fill="#FFD45C" font-size="17">{label}</text><text x="553" y="{y}" class="body">{esc(textv)}</text>'
    vals=[("FOLLOWERS",d['followers'],"#FF8A3D"),("STARS",d['stars'],"#FFD45C"),("REPOS",d['public_repos'],"#8FD694"),("YEAR CONTRIBUTIONS",d['contributions'],"#FF9EB1")]
    for i,(la,v,col) in enumerate(vals):
        x=522+i*178;s+=f'<text x="{x}" y="344" font-family="Fragment Mono,monospace" font-size="13" fill="{col}">{esc(la)}</text><text x="{x}" y="374" class="num" font-size="27">{v:,}</text>'
    s+='<text x="522" y="403" class="mono">github.com/'+esc(USER)+'</text>'
    badge=f'https://komarev.com/ghpvc/?username={urllib.parse.quote(USER)}&color=FF8A3D&style=flat-square&label=PROFILE+VIEWS'
    badge_data=None; badge_type="image/svg+xml"
    try:
        req=urllib.request.Request(badge,headers={"User-Agent":"profile-cards/1.0"})
        with urllib.request.urlopen(req,timeout=12) as r:badge_data=r.read();badge_type=r.headers.get("Content-Type","image/svg+xml").split(";")[0]
    except Exception:pass
    if badge_data:s+=f'<image href="data:{badge_type};base64,{base64.b64encode(badge_data).decode()}" x="38" y="389" width="150" height="22"/>'
    else:s+='<rect x="38" y="389" width="150" height="22" rx="5" fill="#26292E"/><path d="M48 400q7-9 14 0-7 9-14 0zm4 0a3 3 0 1 0 6 0 3 3 0 0 0-6 0" fill="none" stroke="#FF8A3D" stroke-width="1.5"/><text x="70" y="404" class="mono" font-size="11" fill="#FF8A3D">PROFILE VIEWS · KOMAREV</text>'
    finish("01-header.svg",s,w,h,"GitHub profile header")

def about(d):
    s=heading("A little about me","THE HUMAN BEHIND THE COMMITS",38,48)
    if AVATAR_HREF:s+=f'<clipPath id="mini-avatar"><circle cx="116" cy="92" r="21"/></clipPath><image href="{AVATAR_HREF}" x="95" y="71" width="42" height="42" preserveAspectRatio="xMidYMid slice" clip-path="url(#mini-avatar)"/>'
    else:s+='<circle cx="116" cy="92" r="21" fill="#788ca5"/><circle cx="116" cy="87" r="8" fill="#d69c83"/><path d="M99 108q4-14 17-14t17 14" fill="#252a34"/><path d="M108 87q-1-13 8-13t8 13" fill="#1a1718"/>'
    s+='<text x="151" y="88" class="body">Subhojeet</text><circle cx="244" cy="83" r="5" fill="#8FD694"/><text x="257" y="88" class="mono" font-size="12">online · usually replies in a commit</text>'
    questions=[("What are you studying?","M.Tech in Computer Science (Cyber Security) at KIIT University."),("What pulls you into security?","Understanding the attack helps me build a stronger defense."),("What are you building?","An LLM + RAG workflow to prioritize vulnerability risk."),("What else do you explore?","Network troubleshooting, SIEM, OSINT, and digital forensics."),("Your current toolbelt?","Python, QRadar, Cisco networking, and vulnerability tools."),("What are you learning now?","LLM security, embeddings, and threat intelligence."),("What do you want to do next?","Help teams detect threats and make security work smarter."),("Open to opportunities?","Cyber Security Analyst · SOC · VAPT · Information Security.")]
    for i,(q,a) in enumerate(questions[:4]):
        y=126+i*68; delay=i*4.5; words=a.split(); lines=[]; line=""
        for word in words:
            if line and len(line)+len(word)+1>57:lines.append(line);line=word
            else:line=(line+" "+word).strip()
        if line:lines.append(line)
        qx,qy=42,y; ax,ay=665,y
        s+=f'<g class="question" style="animation-delay:{delay}s"><rect x="{qx}" y="{qy}" width="570" height="54" rx="15" fill="#24272b"/><text x="{qx+18}" y="{qy+32}" class="body" font-size="15">{esc(q)}</text></g>'
        # Keep the bubble fill attached to its content so staggered timing never
        # leaves an empty orange slab visible before the typing indicator.
        s+=f'<g class="chat-dots" style="animation-delay:{delay}s"><rect x="{ax}" y="{ay}" width="570" height="54" rx="15" fill="#FF8A3D"/>{''.join(f'<circle cx="{ax+271+j*14}" cy="{ay+28}" r="4" fill="#211b16"><animate attributeName="cy" values="{ay+28};{ay+23};{ay+28}" dur=".55s" begin="{j*.13}s" repeatCount="indefinite"/></circle>' for j in range(3))}</g>'
        s+=f'<g class="chat-answer" style="animation-delay:{delay}s"><rect x="{ax}" y="{ay}" width="570" height="54" rx="15" fill="#FF8A3D"/><text x="{ax+18}" y="{ay+22}" font-family="Bricolage Grotesque,sans-serif" font-size="14" fill="#211b16">{esc(lines[0][:60])}</text>{f'<text x="{ax+18}" y="{ay+41}" font-family="Bricolage Grotesque,sans-serif" font-size="14" fill="#211b16">{esc(lines[1])}</text>' if len(lines)>1 else ""}</g>'
    finish("02-about.svg",s,h=440,title="About Subhojeet")

def tech(d):
    tools=[("Languages",[("Python","python"),("Java","java"),("C#","csharp"),("SQL","mysql"),("LLMs","openai"),("RAG","chromadb"),("FAISS","faiss"),("ChromaDB","chromadb"),("Streamlit","streamlit"),("Rule Engine","python"),("Embeddings","openai"),("Vector DB","faiss")]),("Security",[("Kali Linux","kalilinux"),("Nmap","nmap"),("Burp Suite","burpsuite"),("Metasploit","metasploit"),("Wireshark","wireshark"),("SIEM","splunk"),("IBM QRadar","ibm"),("OpenVAS","openvas"),("Nessus","tenable"),("VAPT","kalilinux"),("CVE / CVSS","cisa"),("EPSS / KEV","cisa")]),("AI + Cloud",[("Cisco","cisco"),("CCNA","cisco"),("Fortinet","fortinet"),("AWS","amazonaws"),("Red Hat","redhat"),("pfSense","pfsense"),("OSINT","python"),("Forensics","autopsy"),("Threat Intel","misp"),("VLAN / DHCP","cisco"),("Routing / ACL","cisco"),("PCI DSS","visa")])]
    s=heading("Tech stack","TOOLS I USE TO BUILD, INVESTIGATE, AND DEFEND",38,47)
    for row,(label,items) in enumerate(tools):
        y=135+row*102;s+=f'<text x="44" y="{y-27}" font-family="Fragment Mono,monospace" font-size="14" fill="{[C["orange"],C["sage"],C["butter"]][row]}">{label.upper()}</text><ellipse cx="640" cy="{y}" rx="530" ry="39" fill="none" stroke="#35383d" stroke-width="1.5" stroke-dasharray="5 8" class="{"spin" if row%2==0 else "reverse"}"/>'
        for i,(display,name) in enumerate(items):
            x=145+i*90; delay=(i*.13+row*.13)%2
            s+=f'<g class="bob" style="animation-delay:{delay}s"><circle cx="{x}" cy="{y}" r="25" fill="url(#ball)" filter="url(#shadow)"/><circle cx="{x}" cy="{y}" r="22" fill="none" stroke="#fff" stroke-opacity=".22" stroke-width="2"/>{logo(name,x-11,y-11,22)}<text x="{x}" y="{y+43}" text-anchor="middle" class="label" style="font-size:10px">{esc(display)}</text></g>'
    finish("03-tech-stack.svg",s,h=390,title="Technology stack")

def stats(d):
    s=heading("GitHub stats","A snapshot of public activity",30,43)
    vals=[("Commits",d["commits"],C["orange"]),("Pull requests",d["prs"],C["butter"]),("Issues",d["issues"],C["sage"]),("Stars",d["stars"],C["blush"])]
    maxv=max(1,*[v for _,v,_ in vals])
    s+='<path d="M55 320L550 320 580 340 85 340Z" fill="#22252a"/>'
    for i,(lab,v,col) in enumerate(vals):
        x=58+i*84; bh=35+125*math.log1p(v)/math.log1p(maxv)
        s+=f'<path d="M{x} {320-bh}h58l22 12v{bh}h-58l-22-12z" fill="{col}" opacity=".88"/><path d="M{x+58} {320-bh}l22 12v{bh}l-22-12z" fill="#80502c" opacity=".75"/><text x="{x+29}" y="{305-bh}" text-anchor="middle" class="body">{v}</text><text x="{x+29}" y="367" text-anchor="middle" class="label" font-size="12">{lab}</text>'
    s+='<circle cx="490" cy="205" r="76" fill="url(#gold)" stroke="#FFE9A0" stroke-width="4" filter="url(#shadow)" class="flip"/><circle cx="490" cy="205" r="60" fill="none" stroke="#754511" stroke-opacity=".65" stroke-width="2"/><text x="490" y="198" text-anchor="middle" font-size="42" font-weight="800" fill="#34210b">A</text><text x="490" y="228" text-anchor="middle" font-family="Fragment Mono,monospace" font-size="12" fill="#34210b">PROFILE RANK</text>'
    s+='<text x="40" y="402" class="mono">Rank is an illustrative activity score · live counters from GitHub</text>'
    finish("04a-github-stats.svg",s,w=630,h=420,title="GitHub statistics")

def languages(d):
    s=heading("Most used languages","BY SOURCE BYTES · PUBLIC REPOSITORIES",30,43)
    data=d.get("languages") or [("Python",1),("Java",1),("SQL",1),("Other",1)]
    total=sum(v for _,v in data) or 1; colors=[C["orange"],C["butter"],C["sage"],C["blush"],"#C9B8A4","#A8A193"]
    cx,cy,r=225,224,106; angle=-90
    for i,(lab,val) in enumerate(data[:6]):
        frac=val/total; end=angle+frac*360; large=1 if frac>.5 else 0
        def pt(a,rad):return cx+rad*math.cos(math.radians(a)),cy+rad*math.sin(math.radians(a))
        x1,y1=pt(angle,r);x2,y2=pt(end,r);x3,y3=pt(end,r-24);x4,y4=pt(angle,r-24); col=colors[i%len(colors)]
        wall=f"M{x1:.1f} {y1+15:.1f}A{r} {r} 0 {large} 1 {x2:.1f} {y2+15:.1f}L{x3:.1f} {y3+15:.1f}A{r-24} {r-24} 0 {large} 0 {x4:.1f} {y4+15:.1f}Z"
        top=f"M{x1:.1f} {y1:.1f}A{r} {r} 0 {large} 1 {x2:.1f} {y2:.1f}L{x3:.1f} {y3:.1f}A{r-24} {r-24} 0 {large} 0 {x4:.1f} {y4:.1f}Z"
        s+=f'<path d="{wall}" fill="#704a2f" opacity=".8"/><path d="{top}" fill="{col}" stroke="#0F1012" stroke-width="3"/>'
        angle=end
        yy=120+i*51;pct=val/total*100
        s+=f'<circle cx="390" cy="{yy-5}" r="6" fill="{col}"/><text x="408" y="{yy}" class="body" font-size="15">{esc(lab)}</text><text x="570" y="{yy}" text-anchor="end" class="mono">{pct:.1f}%</text>'
    s+=f'<text x="225" y="219" text-anchor="middle" class="num" font-size="28">{len(data)}</text><text x="225" y="242" text-anchor="middle" class="label" font-size="12">LANGUAGES</text>'
    finish("04b-languages.svg",s,w=630,h=420,title="Most used languages")

def streak(d):
    s=heading("Contribution streak","SHOWING YOUR CONSISTENCY",38,48)
    days=sorted([(date.fromisoformat(x["date"]),int(x.get("contributionCount",0))) for x in d.get("calendar",[]) if x.get("date")],key=lambda x:x[0])
    current=longest=run=0; end=date.today(); longest_end=end
    for day,count in days:
        run=run+1 if count else 0
        if run>longest:longest=run;longest_end=day
    positive=[day for day,count in days if count]
    if positive and (date.today()-positive[-1]).days<=1:
        current=1; day=positive[-1]
        for prev,count in reversed(days):
            if prev>=day:continue
            if (day-prev).days==1 and count:current+=1;day=prev
            elif prev<day:break
    cur_range=f"{(positive[-current] if current else date.today()).strftime('%b %d')} – {positive[-1].strftime('%b %d')}" if current else "No active streak"
    longest_start=(longest_end-timedelta(days=max(0,longest-1)))
    longest_range=f"{longest_start:%b %d} – {longest_end:%b %d}" if longest else "No streak recorded"
    vals=[("TOTAL CONTRIBUTIONS",d["contributions"],"last 12 months",C["orange"]),("CURRENT STREAK",current,f"{cur_range} · {'days' if current else '0 days'}",C["butter"]),("LONGEST STREAK",longest,longest_range,C["sage"])]
    for i,(lab,val,note,col) in enumerate(vals):
        x=60+i*410;s+=f'<rect x="{x}" y="110" width="360" height="230" rx="20" fill="#17191c" stroke="#303339"/><text x="{x+28}" y="151" class="mono" fill="{col}">{lab}</text><text x="{x+28}" y="207" class="num" font-size="45">{val:,}</text><text x="{x+28}" y="237" class="label">{note}</text>'
        if i==1:
            s+=f'<path d="M{x+294} 177c-20 22-22 41-8 51 15 10 35-2 35-20 0-9-6-15-6-26-8 9-10 16-10 22-3-8-2-17-11-27z" fill="{col}" class="pulse"/><circle cx="{x+315}" cy="268" r="31" fill="none" stroke="#383b40" stroke-width="6"/><circle cx="{x+315}" cy="268" r="31" fill="none" stroke="{col}" stroke-width="6" stroke-dasharray="100 195" transform="rotate(-90 {x+315} 268)"/>'
        else:s+=f'<path d="M{x+28} 291h290" stroke="#35383d" stroke-width="4" stroke-linecap="round"/><path d="M{x+28} 291h{90 if i==0 else 42}" stroke="{col}" stroke-width="4" stroke-linecap="round"/>'
    finish("05-streak.svg",s,h=390,title="Contribution streak")

def tetris(d):
    s=heading("Contribution Tetris","YOUR YEAR OF WORK · EACH SQUARE IS A DAY",38,47)
    cells=d.get("calendar") or [{"date":str(date.today()-timedelta(days=i)),"contributionCount":(i*7)%9} for i in range(371)][::-1]
    # Normalize to 53 columns × 7 rows and keep real dates as available from GraphQL.
    cells=cells[-371:]; cols=53; cw=15; gap=4; x0=92; y0=124
    busiest=max(cells,key=lambda item:int(item.get("contributionCount",0))) if cells else {}
    months=[]
    for idx,cell in enumerate(cells):
        col,row=divmod(idx,7); v=int(cell.get("contributionCount",0)); ci=min(5,v//2); x=x0+col*(cw+gap); y=y0+row*(cw+gap)
        day=cell.get("date","")
        delay=col*(16/53)+row*.015; tip=f'<title>{esc(day)}: {v} contributions</title>' if cell is busiest else ""; today="pulse" if day==str(date.today()) else ""
        s+=f'<rect x="{x}" y="{y}" width="{cw}" height="{cw}" rx="3" class="{today}" fill="{C["heat"][ci]}" stroke="#ffffff" stroke-opacity=".04">{tip}<animate attributeName="y" values="{y-48};{y+3};{y-2};{y}" keyTimes="0;.65;.82;1" dur="16s" begin="{delay:.2f}s" repeatCount="indefinite"/><animate attributeName="width" values="{cw};{cw};19;0;0;{cw}" keyTimes="0;.72;.82;.91;.99;1" dur="16s" begin="{delay:.2f}s" repeatCount="indefinite"/><animate attributeName="height" values="{cw};{cw};19;0;0;{cw}" keyTimes="0;.72;.82;.91;.99;1" dur="16s" begin="{delay:.2f}s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;.06;.75;.9;1" dur="16s" begin="{delay:.2f}s" repeatCount="indefinite"/></rect>'
        if day.endswith("-01"):months.append((col,day[5:7]))
    for col,m in months:
        try:mn=datetime.strptime(m,"%m").strftime("%b").upper()
        except:mn=m
        s+=f'<text x="{x0+col*(cw+gap)}" y="111" class="mono" font-size="11">{mn}</text>'
    for r,l in enumerate(["M","T","W","T","F","S","S"]):s+=f'<text x="70" y="{y0+r*(cw+gap)+12}" class="mono" font-size="11">{l}</text>'
    # crane above the calendar, moving column by column
    crane="" if STATIC else '<animateTransform attributeName="transform" type="translate" values="0 0;1070 0" dur="16s" repeatCount="indefinite"/>'
    s+=f'<path d="M80 101H1190" stroke="#53565c" stroke-width="3"/><g>{crane}<rect x="100" y="82" width="32" height="15" rx="5" fill="#FFD45C"/><path d="M116 97v16m-8 0h16m-8 0v10" stroke="#FFD45C" stroke-width="3"/></g>'
    s+='<rect x="92" y="259" width="2" height="110" fill="url(#shine)" class="sweep"/><text x="960" y="376" class="mono">LESS</text>'
    for i,col in enumerate(C["heat"]):s+=f'<rect x="{1010+i*18}" y="362" width="14" height="14" fill="{col}" rx="3"/>'
    s+='<text x="1125" y="376" class="mono">MORE</text>'
    finish("06-contribution-tetris.svg",s,h=410,title="Contribution activity grid")

def activity(d):
    s=heading("Contribution activity","LAST 60 DAYS · A RIDGE OF DAILY WORK",38,48)
    counts=[int(x.get("contributionCount",0)) for x in d.get("calendar",[])][-60:] or [((i*7+3)%11) for i in range(60)]
    base=332; step=17; peak=max(1,max(counts)); pts=[]
    for i,v in enumerate(counts):
        x=93+i*18; y=base-(20+120*v/peak); pts.append((x,y,v))
    for i in range(len(pts)-1):
        x,y,v=pts[i]; xx,yy,vv=pts[i+1]; col=C["heat"][min(5,int(v/peak*5))]
        s+=f'<path d="M{x} {base}L{x} {y}L{xx} {yy}L{xx} {base}Z" fill="{col}" opacity=".32"/><path d="M{x} {y}L{xx} {yy}" stroke="{col}" stroke-width="4"/>'
    s+='<path d="M90 340H1184M100 365L240 340M240 365L380 340M380 365L520 340M520 365L660 340M660 365L800 340M800 365L940 340M940 365L1080 340" stroke="#292c30" stroke-width="1"/>'
    px,py,pv=max(pts,key=lambda z:z[2]);s+=f'<circle cx="{px}" cy="{py}" r="7" fill="#FFD45C" stroke="#0F1012" stroke-width="3"/><rect x="{min(px-40,1120)}" y="{max(90,py-39)}" width="100" height="27" rx="8" fill="#FFD45C"/><text x="{min(px+10,1170)}" y="{max(109,py-20)}" text-anchor="middle" font-size="13" font-weight="700" fill="#1a160c">PEAK · {pv}</text>'
    s+='<circle cx="1110" cy="175" r="5" fill="#F3EEE6"><animateMotion dur="8s" repeatCount="indefinite" path="M93 280L1110 175"/></circle>'
    finish("07-activity.svg",s,h=410,title="Recent contribution activity")

def trophies(d):
    metrics=[("COMMITS",d["commits"],100,1000,"#D99E38"),("STARS",d["stars"],10,100,"#C8CCD2"),("PULL REQUESTS",d["prs"],25,250,"#D99E38"),("PUBLIC REPOS",d["public_repos"],10,50,"#CD8050"),("FOLLOWERS",d["followers"],25,250,"#C8CCD2"),("ISSUES",d["issues"],20,200,"#CD8050"),("YEARS ON GITHUB",max(0,(date.today()-date.fromisoformat(d["created"][:10])).days//365),2,8,"#D99E38")]
    s=heading("Trophy cabinet","AUTOMATICALLY RANKED FROM YOUR PROFILE METRICS",38,46)
    for i,(lab,v,bronze,silver,gold) in enumerate(metrics):
        x=105+i*177; y=183; metal=gold if v>=silver else ("#BFC4C9" if v>=bronze else "#A86C4A"); tier="GOLD" if v>=silver else ("SILVER" if v>=bronze else "BRONZE")
        s+=f'<ellipse cx="{x}" cy="310" rx="61" ry="13" fill="#24272b"/><path d="M{x-42} 269h84v30h-84z" fill="#30343a"/><path d="M{x-31} 255h62v18h-62z" fill="#44484e"/><path d="M{x-27} 151L{x-43} 210l28 17 15-25 15 25 28-17-16-59z" fill="url(#gold)" stroke="#765323" stroke-width="2"/><circle cx="{x}" cy="174" r="29" fill="{metal}" stroke="#fff4cf" stroke-width="2" class="spin"/><text x="{x}" y="181" text-anchor="middle" font-size="21" font-weight="800" fill="#292118">{i+1}</text><text x="{x}" y="239" text-anchor="middle" class="mono" font-size="10" fill="{metal}">{tier}</text><text x="{x}" y="337" text-anchor="middle" class="label" font-size="12">{lab}</text><text x="{x}" y="359" text-anchor="middle" class="body" font-size="15">{v:,}</text><rect x="{x-49}" y="374" width="98" height="5" rx="3" fill="#303339"/><rect x="{x-49}" y="374" width="{98*min(1,v/max(1,silver)):.1f}" height="5" rx="3" fill="{metal}"/>'
    finish("08-trophy-cabinet.svg",s,h=410,title="Achievement trophies")

def achievements(d):
    s=heading("GitHub achievements","BADGES AND TIERS · FRESH PROFILE DATA",38,48)
    badges=[("YOLO","Merged it all","—"),("PAIR EXTRA","Co-authored","—"),("PULL SHARK","Pull requests","—"),("QUICKDRAW","Fast close","—"),("GALAXY BRAIN","Discussions","—"),("STARSTRUCK","Repository stars","—"),("PUBLIC SPONSOR","Community","—")]
    scraped=d.get("achievements",[])
    if scraped:
        parsed=[]
        for x in scraped[:7]:
            tier_match=re.search(r"(?:\bx\s*([23])\b|\b([23])\s*x\b)",x,re.I)
            tier=("x"+(tier_match.group(1) or tier_match.group(2))) if tier_match else "—"
            name=re.sub(r"\s*(?:x\s*[23]|[23]\s*x|achievement.*)$","",x,flags=re.I)[:22].upper()
            parsed.append((name,"from GitHub profile",tier))
        badges=parsed
    glyphs=["M-12 10L0-12l12 22-12-7z","M-15 12v-2a8 8 0 0 1 16 0v2m-4-14a6 6 0 0 1 11 4v10","M-18 0q8-13 16 0-8 13-16 0zm9 0h17l5 7-5-7","M-5-16L-15 2h9l-2 14L9-4H0l2-12z","M-15 2q0-16 15-12t15 9q0 9-10 9l-6 8v-8q-14-1-14-6zm7-4h1m5 0h1m5 0h1","M0-17l5 11 12 1-9 8 3 12-11-6-11 6 3-12-9-8 12-1z","M0 14s-15-9-15-19a8 8 0 0 1 15-4 8 8 0 0 1 15 4C15 5 0 14 0 14z"]
    for i,(name,desc,tier) in enumerate(badges):
        x=140+i*165;y=208; c=[C["orange"],C["butter"],C["sage"],C["blush"]][i%4]
        pts=[]
        for j in range(6):
            a=math.pi/3*j-math.pi/2;pts.append(f"{x+53*math.cos(a):.1f},{y+53*math.sin(a):.1f}")
        s+=f'<polygon points="{" ".join(pts)}" fill="#24272b" stroke="{c}" stroke-width="3" filter="url(#shadow)" class="bob"/><circle cx="{x}" cy="{y}" r="29" fill="{c}" opacity=".17"/><path d="{glyphs[i%len(glyphs)]}" transform="translate({x} {y})" fill="none" stroke="{c}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/><text x="{x}" y="286" text-anchor="middle" class="body" font-size="13">{esc(name)}</text><text x="{x}" y="307" text-anchor="middle" class="label" font-size="11">{esc(desc)}</text><g class="flip"><rect x="{x-26}" y="323" width="52" height="20" rx="10" fill="#31343a"/><text x="{x}" y="337" text-anchor="middle" class="mono" font-size="10">{esc(tier)}</text></g>'
    s+='<text x="40" y="390" class="mono">Illustrative cabinet · achievements are populated when GitHub exposes your public badge page</text>'
    finish("09-achievements.svg",s,h=420,title="GitHub achievements")

def coding(d):
    s=heading("Competitive programming","PRACTICE PLATFORMS",38,48)
    platforms=[("LeetCode","Counts not supplied",C["orange"],"leetcode","https://leetcode.com/"),("CodeChef","Counts not supplied",C["blush"],"codechef","https://www.codechef.com/"),("GeeksforGeeks","Counts not supplied",C["sage"],"geeksforgeeks","https://www.geeksforgeeks.org/"),("HackerRank","Counts not supplied",C["butter"],"hackerrank","https://www.hackerrank.com/")]
    for i,(name,metric,col,icon,url) in enumerate(platforms):
        x=45+i*307;y=133
        s+=f'<a xlink:href="{esc(url)}"><g class="bob" style="animation-delay:{i*.28}s"><rect x="{x}" y="{y}" width="275" height="218" rx="20" fill="{col}"/>{logo(icon,x+22,y+20,30,"#191714")}<text x="{x+22}" y="{y+94}" font-size="24" font-weight="800" fill="#191714">{name}</text><text x="{x+22}" y="{y+129}" font-size="14" fill="#29251f">{metric}</text><text x="{x+22}" y="{y+177}" font-family="Fragment Mono,monospace" font-size="12" fill="#29251f">OPEN PROFILE</text><path d="M{x+20} {y+193}h230" stroke="#211d18" stroke-width="3"/><rect x="{x+21}" y="{y+192}" width="95" height="3" fill="#fff" class="sweep"/></g></a>'
    s+='<text x="40" y="392" class="mono">Add platform profile URLs to show live solved counts and contest ratings.</text>'
    finish("10-coding-platforms.svg",s,h=420,title="Competitive programming profiles")

def projects(d):
    s=heading("Selected projects","SECURITY WORK IN PROGRESS",38,48)
    cols=[C["orange"],C["blush"],C["sage"],C["butter"]]
    picks=PROJECTS[:2]
    if d.get("repos"):
        existing={p["name"].lower() for p in picks}
        for repo in d["repos"]:
            if repo["name"].lower() in existing:continue
            picks.append({"name":repo["name"],"desc":repo.get("description") or "Public security and software project.","lang":(repo.get("primaryLanguage") or {}).get("name") or "Code","tech":[],"url":repo["url"]})
            if len(picks)==4:break
    if len(picks)<4:picks.extend(PROJECTS[2:4][:4-len(picks)])
    picks=picks[:4]
    for i,p in enumerate(picks):
        x=40+(i%2)*610;y=105+(i//2)*142;col=cols[i]
        s+=f'<a xlink:href="{esc(p["url"])}"><rect x="{x}" y="{y}" width="580" height="120" rx="18" fill="{col}"/><text x="{x+20}" y="{y+30}" font-size="18" font-weight="800" fill="#171717">{esc(p["name"][:44])}</text><rect x="{x+493}" y="{y+15}" width="67" height="22" rx="11" fill="#29251f"/><text x="{x+526}" y="{y+30}" text-anchor="middle" font-size="11" font-weight="700" fill="#F3EEE6">PUBLIC</text><text x="{x+20}" y="{y+59}" font-size="14" fill="#29251f">{esc(p["desc"][:68])}</text><text x="{x+20}" y="{y+91}" font-family="Fragment Mono,monospace" font-size="12" fill="#29251f">{esc(p["lang"])}</text>'
        for j,tool in enumerate(p["tech"][:4]):
            tx=x+375+j*39;ty=y+76
            s+=f'<rect x="{tx}" y="{ty}" width="30" height="28" rx="8" fill="#29251f"/><g>{logo(tool,tx+7,ty+6,16,"#F3EEE6")}</g>'
        s+='</a>'
    finish("11-projects.svg",s,h=400,title="Featured projects")

def links(d):
    s=heading("Find me around the web","LET'S CONNECT AND BUILD SOMETHING THAT SCALES",38,48)
    for i,(name,url,iconname) in enumerate(LINKS):
        x=41+i*176;y=148
        s+=f'<a xlink:href="{esc(url)}"><rect x="{x}" y="{y}" width="160" height="96" rx="17" fill="#191b1f" stroke="#34373c"/><circle cx="{x+80}" cy="{y+30}" r="19" fill="#F3EEE6"/>{logo(iconname,x+68,y+18,24)}<text x="{x+80}" y="{y+67}" text-anchor="middle" class="body" font-size="15">{esc(name)}</text><path d="M{x+20} {y+82}h120" stroke="#FF8A3D" stroke-width="2.5" class="pulse"/></a>'
    typer="" if STATIC else '<animate attributeName="width" values="0;1060;1060;0" keyTimes="0;.35;.8;1" dur="10s" repeatCount="indefinite"/>'
    s+=f'<defs><clipPath id="typed-line"><rect x="110" y="289" width="1060" height="28">{typer}</rect></clipPath></defs><text x="640" y="310" text-anchor="middle" class="mono" clip-path="url(#typed-line)">Thanks for stopping by &#8212; let&apos;s build something that scales.</text><text x="640" y="351" text-anchor="middle" class="label">Subhojeet Ghosh  ·  KIIT University  ·  Bhubaneswar, India</text>'
    finish("12-connect.svg",s,h=390,title="Connect with Subhojeet")

def write_readme():
    names=["01-header.svg","02-about.svg","03-tech-stack.svg","04a-github-stats.svg","04b-languages.svg","05-streak.svg","06-contribution-tetris.svg","07-activity.svg","08-trophy-cabinet.svg","09-achievements.svg","10-coding-platforms.svg","11-projects.svg","12-connect.svg"]
    parts=['<div align="center">']
    for n in names:
        if n=="04b-languages.svg":continue
        width="49%" if n in ("04a-github-stats.svg","04b-languages.svg") else "100%"
        if width=="49%":parts.append(f'<img src="./profile/cards/{n}" width="49%" alt="{n[:-4].replace("-"," ")}">')
        else:parts.append(f'<img src="./profile/cards/{n}" width="100%" alt="{n[:-4].replace("-"," ")}">')
        if n=="04a-github-stats.svg":parts.append('<img src="./profile/cards/04b-languages.svg" width="49%" alt="Most used languages">')
    parts += ['</div>','', '<!-- Regenerate cards with: python profile/render.py -->','']
    (ROOT/"README.md").write_text("\n\n".join(parts),encoding="utf-8")

def main():
    global SAMPLE_MODE
    OUT.mkdir(parents=True,exist_ok=True)
    prepare_assets()
    d=load_data()
    SAMPLE_MODE=d["sample"]
    for f in (header,about,tech,stats,languages,streak,tetris,activity,trophies,achievements,coding,projects,links):f(d)
    write_readme()
    print(f"Rendered 13 SVG cards for @{USER}"+(" (labelled sample profile; GITHUB_TOKEN was not available)" if d["sample"] else ""))
if __name__=="__main__":main()
