"""Synthetic disconnected SongBridge browser visual development only."""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[1]
BASE_MODULE="e034e1c51aa02ec9dc173ad44e84a3915710d6a1e938fd57f3242cf224c37b9f"
def need(ok,why):
 if not ok:raise RuntimeError(why)
def main():
 out=Path(sys.argv[1]);out.mkdir()
 html=(ROOT/"index.html").read_text(encoding="utf-8")
 m=re.search(r'<script type="module">([\s\S]*?)</script>',html);need(m and hashlib.sha256(m[1].encode()).hexdigest()==BASE_MODULE,"operation module changed")
 chrome=shutil.which("google-chrome") or shutil.which("chromium")
 need(chrome is not None,"Chrome unavailable, do not fake screenshot")
 dims=[("obsidian-desktop",1440,900,"obsidian","dots"),("biolum-tablet",768,900,"biolum","ascii"),("solar-mobile",390,844,"solar","dots")]
 reports=[]
 for name,w,h,theme,motif in dims:
  with tempfile.TemporaryDirectory(prefix="songbridge-visual-") as temp:
   p=Path(temp);fixture=p/"index.html"
   # Only local appearance controls; never click a provider or set account data.
   harness="""<script>
addEventListener('DOMContentLoaded', () => {
  const theme=document.getElementById('sb-theme'), motif=document.getElementById('sb-motif');
  theme.value=THEME; theme.dispatchEvent(new Event('change'));
  motif.value=MOTIF; motif.dispatchEvent(new Event('change'));
  requestAnimationFrame(() => {
    const root=document.documentElement;
    root.dataset.visualQa=JSON.stringify({theme:root.dataset.sbTheme,motif:root.dataset.sbMotif,width:innerWidth,scroll:root.scrollWidth,html:document.body.scrollWidth,themeVisible:theme.getBoundingClientRect().width>0,motifVisible:motif.getBoundingClientRect().width>0})
  });
});
</script>""".replace("THEME",json.dumps(theme)).replace("MOTIF",json.dumps(motif))
   need(html.count("</body>")==1,"fixture anchor")
   # External fonts/confetti and API calls are not used. Browser DNS rules intentionally deny network.
   fixture.write_text(html.replace("</body>",harness+"</body>"),encoding="utf-8")
   args=[chrome,"--headless=new","--disable-gpu","--disable-extensions","--disable-background-networking","--no-first-run","--no-default-browser-check","--host-resolver-rules=MAP * ~NOTFOUND",f"--user-data-dir={p/'profile'}",f"--window-size={w},{h}","--virtual-time-budget=2500"]
   r=subprocess.run(args+["--dump-dom",fixture.as_uri()],capture_output=True,text=True,timeout=45)
   need(r.returncode==0,"actual headless Chrome DOM failed")
   import html as htmlmod
   a=re.search(r'data-visual-qa="([^"]+)"',r.stdout)
   need(a is not None,"appearance browser fixture not executed")
   data=json.loads(htmlmod.unescape(a.group(1)));need(data["theme"]==theme and data["motif"]==motif and data["themeVisible"] and data["motifVisible"] and data["scroll"]<=data["width"]+1,"actual appearance or horizontal overflow")
   shot=out/(name+".png")
   r=subprocess.run(args+[f"--screenshot={shot}",fixture.as_uri()],capture_output=True,timeout=45)
   need(r.returncode==0 and shot.is_file(),"actual screenshot unavailable")
   raw=shot.read_bytes();need(raw[:8]==b"\x89PNG\r\n\x1a\n" and len(raw)>10000,"wrong screenshot payload")
   import struct
   sw,sh=struct.unpack_from(">II",raw,16);need((sw,sh)==(w,h),"screenshot dimensions")
   reports.append({"name":name,"width":sw,"height":sh,"sha256":hashlib.sha256(raw).hexdigest(),"dom":data})
 print(json.dumps({"scope":"real browser synthetic disconnected appearance only; no account or transfer","screenshots":reports},sort_keys=True))
if __name__=="__main__":main()
