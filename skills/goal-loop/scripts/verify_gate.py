"""GoalLoop light stop-check and external receipt gate. No shell, publish or merge."""
import argparse, datetime, hashlib, json, os, pathlib, subprocess, sys, tempfile, time
P=pathlib.Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def env():
 keys={"PATH","SYSTEMROOT","WINDIR","COMSPEC","PATHEXT","TEMP","TMP","HOMEDRIVE","HOMEPATH","USERPROFILE","HOME","LANG","LC_ALL"}
 return {k:v for k,v in os.environ.items() if k.upper() in keys}
def git(root,*args):
 return subprocess.check_output(["git","-C",str(root),*args],env=env(),stderr=subprocess.DEVNULL,timeout=10).decode().strip()
def snapshot(root):
 if P(git(root,"rev-parse","--show-toplevel")).resolve()!=root:raise ValueError("wrong git root")
 if git(root,"status","--porcelain=v1","--untracked-files=normal"):raise ValueError("dirty tree: commit authorized files or use separate scoped verification")
 return {"head":git(root,"rev-parse","HEAD"),"tree":git(root,"rev-parse","HEAD^{tree}")}
def read_recipe(path):
 d=json.loads(path.read_text(encoding="utf-8-sig"))
 if d.get("schema")!=1 or not isinstance(d.get("project"),str) or d.get("lightweight") is not True:raise ValueError("only reviewed lightweight recipes")
 root=P(d["root"]).resolve(strict=True)
 if not root.is_dir():raise ValueError("invalid root")
 checks=d["checks"]
 if not isinstance(checks,list) or not 1<=len(checks)<=4:raise ValueError("invalid check count")
 names=set()
 for c in checks:
  argv=c["argv"]; n=c["name"]; t=c["timeout_s"]
  if not isinstance(n,str) or not n or n in names or not isinstance(argv,list) or not argv or not all(isinstance(a,str) and a and "\x00" not in a for a in argv) or type(t)!=int or not 1<=t<=60:raise ValueError("invalid check")
  if not P(argv[0]).is_absolute() or not P(argv[0]).is_file():raise ValueError("pin executable path")
  names.add(n)
 return d,root,checks
def atomic(path,data):
 if not path.parent.is_dir():raise ValueError("receipt directory missing")
 fd,tmp=tempfile.mkstemp(prefix=path.name+".",dir=path.parent)
 try:
  with os.fdopen(fd,"w",encoding="utf8") as f:json.dump(data,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def available_gib():
 try:
  if os.name=="nt":
   import ctypes
   class M(ctypes.Structure):
    _fields_=[("length",ctypes.c_ulong),("load",ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in ("total","available","page_total","page_available","virtual_total","virtual_available","extended")]
   m=M();m.length=ctypes.sizeof(m)
   if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):return m.available/2**30
  elif P("/proc/meminfo").exists():
   for line in P("/proc/meminfo").read_text().splitlines():
    if line.startswith("MemAvailable:"):return int(line.split()[1])/2**20
 except (OSError,ValueError,AttributeError):pass
 return 0.0
def resource_gate():
 if available_gib()<0.75:raise ValueError("PAUSED_RESOURCE")
def run(recipe,receipt):
 resource_gate()
 d,root,checks=read_recipe(recipe)
 if receipt.is_relative_to(root) or recipe.is_relative_to(root):raise ValueError("recipe and receipt must be outside worktree")
 before=snapshot(root)
 if d.get("expected_head")!=before["head"]:raise ValueError("recipe requires fresh head review")
 rh=sha(recipe);lock=receipt.with_suffix(receipt.suffix+".lock")
 fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
 try:
  os.close(fd);results=[];start=time.time()
  for c in checks:
   try:resource_gate()
   except ValueError:
    results.append({"name":c["name"],"exit":"PAUSED_RESOURCE","elapsed_ms":0});break
   t=time.monotonic()
   try:
    q=subprocess.run(c["argv"],cwd=root,env=env(),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=c["timeout_s"],shell=False)
    rc=q.returncode
   except subprocess.TimeoutExpired:rc="TIMEOUT"
   except OSError:rc="EXEC_ERROR"
   results.append({"name":c["name"],"exit":rc,"elapsed_ms":round((time.monotonic()-t)*1000)})
   if rc!=0:break
  try: stable=snapshot(root)==before and sha(recipe)==rh
  except Exception:stable=False
  ok=stable and len(results)==len(checks) and all(c["exit"]==0 for c in results)
  record={"schema":1,"project":d["project"],"root":str(root),"revision":before,"recipe_sha256":rh,"gate_sha256":sha(P(__file__)),"created_epoch":time.time(),"duration_s":round(time.time()-start,3),"checks":results,"status":"PASS" if ok else "FAIL","scope":"LIGHT_CHECKS_ONLY_NOT_FULL_ACCEPTANCE"}
  atomic(receipt,record);return ok,record
 finally: lock.unlink(missing_ok=True)
def check(recipe,receipt):
 d,root,checks=read_recipe(recipe)
 if receipt.is_relative_to(root) or recipe.is_relative_to(root):raise ValueError("recipe and receipt must be outside worktree")
 if receipt.with_suffix(receipt.suffix+".lock").exists():raise ValueError("check still running or unresolved lock")
 r=json.loads(receipt.read_text(encoding="utf8")); age=time.time()-r["created_epoch"]
 ok=(r.get("schema")==1 and r.get("status")=="PASS" and r.get("scope")=="LIGHT_CHECKS_ONLY_NOT_FULL_ACCEPTANCE" and r.get("root")==str(root) and r.get("project")==d["project"] and r.get("revision")==snapshot(root) and d.get("expected_head")==r["revision"]["head"] and r.get("recipe_sha256")==sha(recipe) and r.get("gate_sha256")==sha(P(__file__)) and 0<=age<=7200 and [(x.get("name"),x.get("exit")) for x in r["checks"]]==[(x["name"],0) for x in checks])
 return ok,r
def hook(recipe,receipt):
 try:
  e=json.load(sys.stdin); _,root,_=read_recipe(recipe)
  if e.get("hook_event_name")!="Stop" or not e.get("cwd") or P(e["cwd"]).resolve()!=root:return {"status":"NOT_APPLICABLE"}
  try:ok,_=check(recipe,receipt)
  except Exception:ok=False
  if ok:return {"status":"LIGHT_PASS"}
  if e.get("stop_hook_active") is True:return {"status":"UNPROVEN","systemMessage":"Light checks not accepted. External GoalLoop gate remains closed; stop and report exact blocker or run verified recipe explicitly."}
  if e.get("stop_hook_active") is not False:return {"status":"INVALID_STOP_INPUT"}
  try: ok,_=run(recipe,receipt)
  except Exception:ok=False
  if ok:return {"status":"LIGHT_PASS"}
  return {"decision":"block","reason":"Registered light verification failed or could not run. Inspect recipe/receipt and fix or record the blocker. Do not bypass or claim completion."}
 except Exception:return {"status":"UNPROVEN","systemMessage":"Invalid hook input/recipe; external acceptance stays closed."}
def main():
 a=argparse.ArgumentParser();a.add_argument("mode",choices=["run","check","hook","pr-ready"]);a.add_argument("--recipe",required=True);a.add_argument("--receipt",required=True);x=a.parse_args();rp=P(x.recipe).resolve();out=P(x.receipt).resolve()
 if x.mode=="hook":
  result=hook(rp,out);print(json.dumps({k:v for k,v in result.items() if k in ("decision","reason","systemMessage")}));return 0
 try:
  ok,r=run(rp,out) if x.mode=="run" else check(rp,out)
  if not ok:print("UNPROVEN",file=sys.stderr);return 1
  if x.mode=="pr-ready":
   print(json.dumps({"project":r["project"],"revision":r["revision"],"checks":r["checks"],"scope":r["scope"],"pr":"LOCAL_DRAFT_ONLY","push":"NOT_AUTHORIZED","merge":"NOT_AUTHORIZED","publish":"NOT_AUTHORIZED","required_next":["full acceptance on exact SHA","independent review when required","secret scan and scope review","explicit authorization for remote PR effects"]},ensure_ascii=False,indent=2))
  else: print(json.dumps({"status":"PASS","revision":r["revision"],"checks":r["checks"],"scope":r["scope"]},ensure_ascii=False))
  return 0
 except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:print("UNPROVEN: "+type(e).__name__,file=sys.stderr);return 1
if __name__=="__main__":raise SystemExit(main())
