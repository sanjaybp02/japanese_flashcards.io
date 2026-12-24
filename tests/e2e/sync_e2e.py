"""Two-device sync end-to-end test against a fake Firestore.

Run: python -m http.server 8000 (in repo root), then BASE=http://localhost:8000 python tests/e2e/sync_e2e.py
Requires: pip install playwright && playwright install chromium
"""
import json, os
BASE = os.environ.get("BASE", "http://localhost:8000")
from playwright.sync_api import sync_playwright

STUB = """
export const initializeApp=()=>({});
export const getAuth=()=>({});
export const onAuthStateChanged=(a,cb)=>{ setTimeout(()=>cb({uid:'u1',email:'t@x.com',displayName:'T',photoURL:null}),0); return ()=>{}; };
export const getRedirectResult=async()=>null;
export class GoogleAuthProvider{}
export const signInWithPopup=async()=>{}; export const signInWithRedirect=async()=>{}; export const signOut=async()=>{};
export const initializeFirestore=()=>({}); export const getFirestore=()=>({});
export const persistentLocalCache=()=>({}); export const persistentMultipleTabManager=()=>({});
export const doc=(...a)=>({});
export const onSnapshot=(ref,cb)=>{ window.__listener=cb; window.__fsGet().then(j=>{const d=JSON.parse(j);cb({exists:()=>d!==null,data:()=>d});}); return ()=>{}; };
export const setDoc=async(ref,data,opts)=>{ await window.__fsSet(JSON.stringify(data), !!(opts&&opts.merge)); };
window.__fsPush=(d)=>{ if(window.__listener) window.__listener({exists:()=>d!==null,data:()=>d}); };
"""
store={"doc":None}
pages=[]
def fs_get(src): return store["doc"]
def fs_set(src, data, merge):
    d=json.loads(data); cur=store["doc"] or {}
    if merge:
        for k,v in d.items():
            if k in("km","srs"):
                cur.setdefault(k,{}).update(v)
            else: cur[k]=v
    else: cur=d
    store["doc"]=cur
    store["dirty"]=True
    return None

def pump(rounds=6):
    for _ in range(rounds):
        if not store.get("dirty"):
            pages[0].wait_for_timeout(250)
            if not store.get("dirty"): continue
        store["dirty"]=False
        snap=json.loads(json.dumps(store["doc"]))
        for pg in pages:
            pg.evaluate("d=>window.__fsPush(d)",snap)
        pages[0].wait_for_timeout(250)

def new_device(b, preload=None):
    ctx=b.new_context(viewport={"width":390,"height":800},service_workers="block")
    ctx.route("**/www.gstatic.com/firebasejs/**", lambda r: r.fulfill(status=200,content_type="application/javascript",body=STUB))
    pg=ctx.new_page()
    errs=[]; pg.on("pageerror",lambda e: errs.append(str(e)))
    pg.expose_binding("__fsGet",lambda s: json.dumps(fs_get(s))); pg.expose_binding("__fsSet",lambda s,d,m: fs_set(s,d,m))
    pg.goto(BASE + "/index.html")
    pg.evaluate("localStorage.setItem('kana-skip-sync','true')")
    if preload: pg.evaluate(f"localStorage.setItem('kana-known-cards',{json.dumps(json.dumps(preload))})")
    pages.append(pg)
    pg.reload(); pg.wait_for_timeout(1500)
    return pg,errs

def known_count(pg): return pg.evaluate("document.getElementById('known-label').textContent")

ok=True
def check(name,cond,detail=""):
    global ok
    print(("PASS " if cond else "FAIL ")+name+(" "+str(detail) if detail else "")); ok = ok and cond

with sync_playwright() as p:
    b=p.chromium.launch()
    A,ea=new_device(b); B,eb=new_device(b); pump()
    check("both devices signed in", A.query_selector(".sync-dot:not(.offline)") is not None)
    # A marks two cards
    A.click("#mark-btn"); A.keyboard.press("ArrowRight"); A.wait_for_timeout(500); A.click("#mark-btn"); A.wait_for_timeout(500); pump()
    check("A marked 2", "2 known" in known_count(A), known_count(A))
    check("B received A's marks", "2 known" in known_count(B), known_count(B))
    check("cloud doc has km entries", len(store["doc"].get("km",{}))==2, list(store["doc"].get("km",{}).keys()))
    # A resets Hiragana
    A.click("#reset-btn"); A.click("#reset-confirm-btn"); A.wait_for_timeout(500); pump()
    check("A reset -> 0 known", "0 known" in known_count(A), known_count(A))
    check("B sees the reset", "0 known" in known_count(B), known_count(B))
    check("cloud cards array empty after reset", store["doc"]["cards"]==[], store["doc"]["cards"])
    # Stale device C: still has the old 2 known cards locally (legacy format, no timestamps)
    C,ec=new_device(b,preload=["あ","い"]); pump()
    check("stale device C did NOT resurrect reset cards in cloud", store["doc"]["cards"]==[], store["doc"]["cards"])
    check("stale device C converged to 0 known", "0 known" in known_count(C), known_count(C))
    check("A still 0 known after C connected", "0 known" in known_count(A), known_count(A))
    # B marks う after the reset; everyone sees it
    B.keyboard.press("ArrowRight"); B.wait_for_timeout(400); B.keyboard.press("ArrowRight"); B.wait_for_timeout(400); B.click("#mark-btn"); B.wait_for_timeout(500); pump()
    check("A and C see B's new mark", "1 known" in known_count(A) and "1 known" in known_count(C), (known_count(A),known_count(C)))
    # Revision answer syncs srs + reset clears due state
    A.click("#mode-revision-btn"); A.click("#card-scene"); A.wait_for_timeout(600)
    A.query_selector_all(".quiz-option-btn")[0].click(); A.wait_for_timeout(500); pump()
    check("srs written to cloud", len(store["doc"].get("srs",{}))>=1, list(store["doc"].get("srs",{}).keys()))
    A.click("#mode-learn-btn")
    for pg,e in ((A,ea),(B,eb),(C,ec)):
        check("no page errors", not e, e)
    # Sign out on a shared device: progress is pushed to the cloud first, then removed from this device
    A.on("dialog", lambda d: d.accept())
    A.click("#mode-learn-btn"); A.click("#mark-btn"); A.wait_for_timeout(300); pump()
    before = len(store["doc"].get("km", {}))
    A.click(".account-btn"); A.wait_for_timeout(500)
    covered = A.evaluate("(()=>{const b=document.querySelector('.menu-signout-btn').getBoundingClientRect();const e=document.elementFromPoint(b.left+b.width/2,b.top+b.height/2);return !e.closest('.menu-signout-btn')})()")
    check("account menu paints above the page (sign-out is tappable)", not covered)
    A.click(".menu-signout-btn"); A.wait_for_timeout(600)
    keys = A.evaluate("['kana-known-cards','kana-known-meta','kana-srs','kana-miss','kana-daily','kana-days'].filter(k=>localStorage.getItem(k)!==null)")
    check("sign-out keeps progress in the cloud", len(store["doc"].get("km", {})) >= before and before >= 1, before)
    check("sign-out clears local progress keys", keys == [], keys)
    check("sign-out resets the on-screen count", "0 known" in known_count(A), known_count(A))
    # Firebase fails to load entirely
    ctx=b.new_context(viewport={"width":390,"height":800},service_workers="block")
    ctx.route("**/www.gstatic.com/firebasejs/**", lambda r: r.abort())
    D=ctx.new_page(); ed=[]; D.on("pageerror",lambda e: ed.append(str(e)))
    D.goto(BASE + "/index.html"); D.evaluate("localStorage.setItem('kana-skip-sync','true')"); D.reload(); D.wait_for_timeout(2500)
    check("app renders cards when Firebase is unavailable", D.inner_text("#front-char")=="あ")
    D.click("#mark-btn"); D.wait_for_timeout(300)
    check("marking works offline/without Firebase", "1 known" in known_count(D), known_count(D))
    D.click("#account-btn") if D.query_selector("#account-btn") else None
    check("auth spinner replaced by account button", D.query_selector(".account-btn") is not None)
    check("no page errors without Firebase", not ed, ed)
    b.close()
print("ALL PASS" if ok else "SOME FAILED")
