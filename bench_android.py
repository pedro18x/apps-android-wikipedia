"""bench_android.py ID TASK JAVA_HOME N : 1 clean build + N cached PR builds (fresh checkout, caches restored). Serial."""
import json,os,re,shutil,subprocess as sp,sys,time
ID,TASK,JH,N=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]); OFF=int(sys.argv[5]) if len(sys.argv)>5 else 0; ARGS=os.environ.get("GRADLE_ARGS","")
R=os.getcwd(); SRC=f"{R}/repos/{ID}"; W=f"{R}/work/{ID}"; GH=f"{R}/work/gh-{ID}"; LOG=f"{R}/logs/{ID}"; os.makedirs(LOG,exist_ok=True); os.makedirs(f"{R}/work",exist_ok=True)
OUT=f"{R}/data/bench-{ID}.jsonl"; env=dict(os.environ,JAVA_HOME=JH,GRADLE_USER_HOME=GH,ANDROID_HOME=os.environ.get("ANDROID_HOME") or os.path.expanduser("~/Library/Android/sdk"))
env.pop("CI",None)
def sh(c,**k): return sp.run(c,shell=True,check=True,capture_output=True,text=True,**k).stdout.strip()
KEEP=(".gradle/configuration-cache","build-cache") # caches a project keeps inside its checkout; CI would restore them (DuckDuckGo sets build-cache/ as its local build cache)
def checkout(sha,keep=True):
    st=f"{R}/work/keep-{ID}"; shutil.rmtree(st,ignore_errors=True); os.makedirs(st)
    for i,k in enumerate(KEEP):
        if keep and os.path.isdir(f"{W}/{k}"): shutil.move(f"{W}/{k}",f"{st}/{i}")
    shutil.rmtree(W,ignore_errors=True); t=time.time(); sh(f"git clone -q --shared --no-checkout {SRC} {W} && git -C {W} checkout -q {sha}"); d=time.time()-t
    for i,k in enumerate(KEEP):
        if os.path.isdir(f"{st}/{i}"): os.makedirs(os.path.dirname(f"{W}/{k}"),exist_ok=True); shutil.move(f"{st}/{i}",f"{W}/{k}")
    prep=f"{R}/prep-{ID}.sh"
    if os.path.exists(prep): sh(f"bash {prep}",cwd=W)
    return d
def bucket(n):
    n=n.split(":")[-1]
    if re.search(r"^(package|assemble)|sign",n,re.I) and not re.search("Resources|Assets",n): return "package_sign"
    if re.search(r"^merge.*Dex|mergeProjectDex|mergeLibDex|mergeExtDex|JavaRes|NativeLibs|link|checkDebugDup",n,re.I): return "link"
    return "compile"
def build(label,sha,extra=""):
    tl=f"{R}/work/current.tasks"; open(tl,"w").close(); e=dict(env,TASKLOG=tl); sp.run("rm -rf "+f"{W}/build",shell=True)
    t=time.time(); p=sp.run(f"./gradlew {TASK} --no-daemon --build-cache --configuration-cache --console=plain {ARGS} -I {R}/timing.init.gradle {extra}",shell=True,cwd=W,env=e,stdout=open(f"{LOG}/{label}.log","w"),stderr=sp.STDOUT); wall=time.time()-t
    shutil.copy(tl,f"{LOG}/{label}.tasks"); rows=sorted({tuple(l.rstrip("\n").split("\t")) for l in open(tl)}); r={}
    spans={}
    for n,o,s,f in rows: r[o]=r.get(o,0)+1; spans.setdefault(bucket(n),[]).append((int(s),int(f)))
    def union(iv):
        tot=0;end=0
        for s,f in sorted(iv): s=max(s,end); tot+=max(0,f-s); end=max(end,f)
        return round(tot/1000,1)
    first=min((int(x[2]) for x in rows),default=0)/1000
    res=dict(app=ID,label=label,sha=sha,rc=p.returncode,wall=round(wall,1),before_first_task=round(first-t,1) if first else None,outcomes=r,busy={k:union(v) for k,v in spans.items()})
    open(OUT,"a").write(json.dumps(res)+"\n"); print(json.dumps(res),flush=True); return p.returncode
prs=[p for p in json.load(open(f"{R}/data/prs-{ID}.json"))][OFF:OFF+N][::-1]
shas=[p["mergeCommit"]["oid"] for p in prs]; base=sh(f"git -C {SRC} rev-parse {shas[0]}^1")
shutil.rmtree(GH,ignore_errors=True); shutil.rmtree(W,ignore_errors=True)
print("checkout",round(checkout(base),1))
if build("clean-cold",base,"--no-build-cache"):
    print("cold build failed, retrying once from empty caches",flush=True); shutil.rmtree(GH,ignore_errors=True); checkout(base,False)
    if build("clean-cold-retry",base,"--no-build-cache"): sys.exit("clean build failed twice, see log")
shutil.rmtree(f"{GH}/caches/build-cache-1",ignore_errors=True); checkout(base,False)
build("clean-depscached",base)
du=lambda d: int(sh(f"du -sk {d}|cut -f1")) if os.path.isdir(d) else None
print(json.dumps(dict(app=ID,label="sizes",build_cache_kb=du(f"{GH}/caches/build-cache-1") or du(f"{W}/build-cache"),deps_kb=du(f"{GH}/caches/modules-2"),cores=os.cpu_count())),flush=True)
for p,s in zip(prs,shas): checkout(s); build(f"pr{p['number']}",s)
