import json,re,sys,time,base64,subprocess,math,urllib.parse
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
def get(url):
    r=subprocess.run(["curl","-sL","--max-time","40","-A",UA,"-H","Accept-Language: en-US,en;q=0.9",url],capture_output=True)
    return r.stdout.decode("utf-8","replace")
def find(o,key,out):
    if isinstance(o,dict):
        if key in o: out.append(o[key])
        for v in o.values(): find(v,key,out)
    elif isinstance(o,list):
        for v in o: find(v,key,out)
def parse(html):
    m=re.search(r'<script[^>]*data-deferred-state-0[^>]*>(.*?)</script>',html,re.S)
    if not m: return None,[]
    d=json.loads(m.group(1))
    out=[];find(d,'searchResults',out)
    res=[x for x in out if isinstance(x,list)]
    res=res[0] if res else []
    cur=[];find(d,'pageCursors',cur)
    return res,(cur[0] if cur else [])
LOCS=["Leavenworth--WA","Plain--WA","Lake-Wenatchee--WA","Peshastin--WA","Cashmere--WA","Stevens-Pass--WA","Skykomish--WA","Cle-Elum--WA","Roslyn--WA","Snoqualmie-Pass--WA","Winthrop--WA"]
DATES=[("2027-01-29","2027-01-31"),("2027-02-05","2027-02-07"),("2027-02-19","2027-02-21"),("2027-02-26","2027-02-28"),("2027-03-05","2027-03-07")]
rows={}
log=[]
for ci,co in DATES:
    for loc in LOCS:
        if loc not in LOCS[:5]: continue
        base=f"https://www.airbnb.com/s/{loc}/homes?checkin={ci}&checkout={co}&adults=2&price_max=350"
        res,cursors=parse(get(base))
        if res is None: log.append(f"FAIL {loc} {ci}");continue
        pages=[res]
        for c in cursors[1:15]:
            time.sleep(0.7)
            r,_=parse(get(base+"&cursor="+urllib.parse.quote(c)))
            if not r: break
            pages.append(r)
        n=0
        for res in pages:
            for x in res:
                try:
                    lid=base64.b64decode(x["demandStayListing"]["id"]).decode().split(":")[1]
                except Exception: continue
                n+=1
                e=rows.setdefault(lid,{"id":lid,"prices":{},"found_in":[]})
                if loc not in e["found_in"]: e["found_in"].append(loc)
                e["name"]=(x.get("nameLocalized") or {}).get("localizedStringWithTranslationPreference") or x["demandStayListing"]["description"]["name"]["localizedStringWithTranslationPreference"]
                e["type_loc"]=x.get("title"); e["subtitle"]=x.get("subtitle")
                e["rating"]=x.get("avgRatingLocalized")
                c=x["demandStayListing"]["location"]["coordinate"]; e["lat"]=c["latitude"]; e["lon"]=c["longitude"]
                e["badges"]=[b.get("text") for b in (x.get("badges") or [])]
                e["beds"]=[m.get("body") for m in ((x.get("structuredContent") or {}).get("primaryLine") or [])]
                sp=x.get("structuredDisplayPrice") or {}
                pl=sp.get("primaryLine") or {}
                items=[]
                for g in ((sp.get("explanationData") or {}).get("priceDetails") or []):
                    for it in g.get("items") or []: items.append([it.get("description"),it.get("priceString")])
                e["prices"][ci+"_"+co]={"label":pl.get("accessibilityLabel"),"price":pl.get("price") or pl.get("discountedPrice"),"orig":pl.get("originalPrice"),"qual":pl.get("qualifier"),"items":items,"secondary":(sp.get("secondaryLine") or {}).get("accessibilityLabel") if sp.get("secondaryLine") else None}
                s=json.dumps(x)
                if "ancellation" in s: e["cancel_hint"]=re.findall(r'[^"]*ancellation[^"]*',s)[:2]
        log.append(f"{loc} {ci}..{co}: pages={len(pages)} results={n} total_unique={len(rows)}")
        print(log[-1],flush=True)
        time.sleep(0.7)
json.dump(list(rows.values()),open("listings_other.json","w"),indent=1)
print("\n".join(l for l in log if l.startswith("FAIL")))
