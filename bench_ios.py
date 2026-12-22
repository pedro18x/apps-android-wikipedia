"""bench_ios.py ID PROJECT_DIR PROJECT SCHEME CONFIG N : clean build + N cached PR builds (fresh checkout, fresh DerivedData,
SwiftPM checkouts and compilation cache restored). Serial. Same path every run, like a CI runner."""
import json,os,re,shutil,subprocess as sp,sys,time
ID,PD,PROJ,SCHEME,CONF,N=*sys.argv[1:6],int(sys.argv[6]); OFF=int(sys.argv[7]) if len(sys.argv)>7 else 0
R=os.getcwd(); SRC=f"{R}/repos/{ID}"; W=f"{R}/work/{ID}"; DD=f"{R}/work/dd-{ID}"; SPM=f"{R}/work/spm-{ID}"; CAS=f"{R}/work/cas-{ID}"; LOG=f"{R}/logs/{ID}"; OUT=f"{R}/data/bench-{ID}.jsonl"
os.makedirs(LOG,exist_ok=True); os.makedirs(f"{R}/work",exist_ok=True)
def sh(c,**k): return sp.run(c,shell=True,check=True,capture_output=True,text=True,**k).stdout.strip()
def checkout(sha):
    shutil.rmtree(W,ignore_errors=True); t=time.time(); sh(f"git clone -q --shared --no-checkout {SRC} {W} && git -C {W} checkout -q {sha}"); d=time.time()-t
    prep=f"{R}/prep-{ID}.sh"; t=time.time()
    if os.path.exists(prep): sh(f"bash {prep}",cwd=W)
    return round(d,1),round(time.time()-t,1)
def xb(log,extra):
    c=f"xcodebuild -project '{PROJ}' -scheme '{SCHEME}' -configuration {CONF} -destination 'generic/platform=iOS Simulator' -derivedDataPath {DD} -clonedSourcePackagesDirPath {SPM} -onlyUsePackageVersionsFromResolvedFile -skipMacroValidation -skipPackagePluginValidation {extra}"
    t=time.time(); rc=sp.run(c,shell=True,cwd=f"{W}/{PD}",stdout=open(log,"w"),stderr=sp.STDOUT).returncode; return rc,round(time.time()-t,1)
SET="ARCHS=arm64 ONLY_ACTIVE_ARCH=YES COMPILER_INDEX_STORE_ENABLE=NO CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO PROVISIONING_PROFILE_SPECIFIER= DEVELOPMENT_TEAM= -showBuildTimingSummary "+os.environ.get("XC_ARGS","")
def build(label,sha,co,cache):
    shutil.rmtree(DD,ignore_errors=True); lr=f"{LOG}/{label}.resolve.log"; lb=f"{LOG}/{label}.log"
    _,dep=xb(lr,"-resolvePackageDependencies"); C=f"COMPILATION_CACHE_ENABLE_CACHING=YES COMPILATION_CACHE_CAS_PATH={CAS} COMPILATION_CACHE_ENABLE_DIAGNOSTIC_REMARKS=YES" if cache else "COMPILATION_CACHE_ENABLE_CACHING=NO"
    rc,wall=xb(lb,f"{SET} {C} build"); txt=open(lb,errors="replace").read()
    tim={m[1].strip():(int(m[2]),float(m[3])) for m in re.finditer(r"^(\w[\w ]*?) \((\d+) tasks?\) \| ([\d.]+) seconds",txt,re.M)}
    m=re.search(r"(\d+) hits? / (\d+) cacheable",txt)
    r=dict(app=ID,label=label,sha=sha,rc=rc,checkout=co[0],prep=co[1],deps=dep,build=wall,cache_hits=m and [int(m[1]),int(m[2])],cpu_seconds_by_phase=tim)
    open(OUT,"a").write(json.dumps(r)+"\n"); print(json.dumps(r),flush=True); return rc
prs=json.load(open(f"{R}/data/prs-{ID}.json"))[OFF:OFF+N][::-1]; shas=[p["mergeCommit"]["oid"] for p in prs]; base=sh(f"git -C {SRC} rev-parse {shas[0]}^1") if shas else sh(f"git -C {SRC} rev-parse HEAD")
for d in(SPM,CAS): shutil.rmtree(d,ignore_errors=True)
if build("clean-cold",base,checkout(base),False): sys.exit("clean build failed")
build("populate",base,checkout(base),True)
print(json.dumps(dict(app=ID,label="sizes",cas_kb=int(sh(f"du -sk {CAS}|cut -f1")),spm_kb=int(sh(f"du -sk {SPM}|cut -f1")),cores=os.cpu_count())),flush=True)
for p,s in zip(prs,shas): build(f"pr{p['number']}",s,checkout(s),True)
