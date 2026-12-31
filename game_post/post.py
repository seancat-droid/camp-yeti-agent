"""One off: posts the Camp Yeti game trailer to Instagram and the Facebook Page.
python post.py check   -> asks Instagram to process the video, publishes nothing
python post.py publish -> publishes once; refuses if it is already up"""
import json,os,sys,time,requests
B="https://graph.facebook.com/v20.0";T=os.environ["META_PAGE_ACCESS_TOKEN"];IG=os.environ["META_IG_BUSINESS_ID"];PG=os.environ["META_PAGE_ID"]
VIDEO="https://camp-yeti-game.onrender.com/trailer.mp4"
MARK="My New Year gift to you, darling. I made a game."
BODY=MARK+"\n\nMy exes want my martini. They cannot have it. Hire a gnome, a dog and a tuba. Beat every ex. Bring back the colour. Then fight your friends for an island.\n\nIt is free and there is nothing to download. "
ASK="\n\nWhich ex are you leaving in 2026?"
TAGS="\n\n#campyeti #martinihour #mobilegames #towerdefence #abominableexes #newyeardarling"
def call(m,path,**p):
    r=requests.request(m,f"{B}/{path}",params={**p,"access_token":T},timeout=90);j=r.json()
    if r.status_code>=400 or "error" in j:raise RuntimeError(json.dumps(j.get("error",{}).get("message",j))[:400])
    return j
def ig_caption():
    site=(call("GET",IG,fields="website").get("website") or "")
    return BODY+("Link in bio, or type camp-yeti-game.onrender.com" if "camp-yeti-game" in site else "Type camp-yeti-game.onrender.com to play.")+ASK+TAGS
FB=BODY+"Play here: https://camp-yeti-game.onrender.com/"+ASK
def container():
    c=call("POST",f"{IG}/media",media_type="REELS",video_url=VIDEO,caption=ig_caption(),share_to_feed="true",thumb_offset=1600)["id"]
    for _ in range(60):
        s=call("GET",c,fields="status_code,status")
        if s.get("status_code")=="FINISHED":return c
        if s.get("status_code")=="ERROR":raise RuntimeError(str(s))
        time.sleep(8)
    raise RuntimeError("Instagram took too long to process the video")
def insta():
    for m in call("GET",f"{IG}/media",fields="caption,permalink",limit=10)["data"]:
        if MARK in (m.get("caption") or ""):return "already up "+m["permalink"]
    i=call("POST",f"{IG}/media_publish",creation_id=container())["id"];return call("GET",i,fields="permalink")["permalink"]
def face():
    for m in call("GET",f"{PG}/videos",fields="description,permalink_url",limit=10)["data"]:
        if MARK in (m.get("description") or ""):return "already up https://www.facebook.com"+m["permalink_url"]
    i=call("POST",f"{PG}/videos",file_url=VIDEO,description=FB)["id"]
    for _ in range(20):
        time.sleep(6)
        try:return "https://www.facebook.com"+call("GET",i,fields="permalink_url")["permalink_url"]
        except Exception:pass
    return "posted, id "+i
def link():
    for m in call("GET",f"{PG}/posts",fields="message,permalink_url",limit=10)["data"]:
        if MARK in (m.get("message") or ""):return "already up "+m["permalink_url"]
    i=call("POST",f"{PG}/feed",message=FB,link="https://camp-yeti-game.onrender.com/")["id"];return call("GET",i,fields="permalink_url")["permalink_url"]
if sys.argv[1]=="facebook":
    try:print("FACEBOOK",link())
    except Exception as e:print("FACEBOOK problem:",str(e)[:400]);sys.exit(1)
elif sys.argv[1]=="check":
    print("caption:\n"+ig_caption());container();print("REHEARSAL OK: Instagram accepted the video. Nothing was published.");call("GET",f"{PG}/videos",limit=1);print("Facebook page reachable.")
else:
    bad=0
    for n,f in(("INSTAGRAM",insta),("FACEBOOK",face)):
        for go in range(3):
            try:print(n,f(),flush=True);break
            except Exception as e:
                print(n,"problem:",str(e)[:400],flush=True);time.sleep(45)
        else:bad=1
    sys.exit(bad)
