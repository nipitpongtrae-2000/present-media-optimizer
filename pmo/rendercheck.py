"""Measure the real text in a browser: overflow and words split across lines.

The estimates in fit.py choose font sizes without any font files. This check builds the HTML
preview (same boxes, same fonts as the .pptx: Leelawadee UI on Windows, Noto Sans Thai elsewhere),
opens it in headless Chrome / Edge / Chromium, and asks the browser where each line really breaks.
Thai words come from the browser's own word segmenter (Intl.Segmenter), the same kind of dictionary
PowerPoint uses, so "ต้อง|การ" across two lines is caught.

No browser found -> returns None and `pmo check` keeps its estimate-only result.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

CANDIDATES = [
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge", "microsoft-edge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
]

# Runs in the page after fonts load; writes JSON into <pre id="pmo-qa">.
PROBE = r"""
<script>
(async()=>{
 try{await document.fonts.ready}catch(e){}
 await new Promise(r=>setTimeout(r,300));
 const seg=(typeof Intl!=='undefined'&&Intl.Segmenter)?new Intl.Segmenter('th',{granularity:'word'}):null;
 const out=[];
 for(const el of document.querySelectorAll('.slide [data-addr]')){
  if(el.tagName==='svg'||el.tagName==='TABLE'||el.classList.contains('r'))continue;
  const addr=el.dataset.addr; if(/\.(page|no|arrow|vs)$/.test(addr)||/\.(step|tl|ag)\d+\./.test(addr))continue;
  const box=el.getBoundingClientRect(), slide=el.closest('.slide').getBoundingClientRect();
  const rg=document.createRange(); rg.selectNodeContents(el); const c=rg.getBoundingClientRect();
  if(!c.height)continue;
  const fs=parseFloat(getComputedStyle(el.querySelector('p,span,li')||el).fontSize)||16;
  const tol=Math.max(2,fs*0.15);
  const over=Math.max(c.bottom-box.bottom-fs*0.1,box.top-c.top-fs*0.4,0), side=Math.max(c.right-box.right,box.left-c.left,0);
  const off=c.bottom>slide.bottom+1||c.right>slide.right+1;
  if(over>tol||side>tol||off) out.push({addr,kind:'overflow',ratio:+(c.height/Math.max(1,box.height)).toFixed(2),off});
  // words split across two lines
  const walker=document.createTreeWalker(el,NodeFilter.SHOW_TEXT); let n;
  while(n=walker.nextNode()){
   const t=n.data; if(!seg||t.trim().length<2)continue;
   let prevTop=null; const breaks=[]; const r=document.createRange();
   for(let i=0;i<t.length;i++){
    const code=t.charCodeAt(i); if(code>=0xE31&&code<=0xE4E&&code!==0xE32&&code!==0xE33&&code!==0xE40&&code!==0xE41&&code!==0xE42&&code!==0xE43&&code!==0xE44&&code!==0xE45&&code!==0xE46)continue;
    r.setStart(n,i); r.setEnd(n,i+1); const rs=r.getClientRects(); if(!rs.length)continue;
    const top=rs[0].top; if(prevTop!==null&&top>prevTop+fs*0.5)breaks.push(i); prevTop=top;
   }
   if(!breaks.length)continue;
   const bounds=new Set([0,t.length]); for(const s of seg.segment(t)){bounds.add(s.index);bounds.add(s.index+s.segment.length)}
   for(const b of breaks){
    let j=b; while(j>0&&t[j-1]===' ')j--;
    if(!bounds.has(b)&&!bounds.has(j)){
     let s0=b,s1=b; for(const s of seg.segment(t)){if(s.index<b&&s.index+s.segment.length>b){s0=s.index;s1=s.index+s.segment.length}}
     out.push({addr,kind:'split',word:t.slice(s0,s1)});
    }
   }
   // a line holding only a tiny piece ("ได้", "วัด", "ขึ้น") reads as a broken word
   const cuts=[0,...breaks,t.length];
   for(let k=0;k<cuts.length-1;k++){
    const line=t.slice(cuts[k],cuts[k+1]).trim();
    const vis=[...line].filter(ch=>!/[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]/.test(ch)).length;
    if(line&&vis<=3&&cuts.length>2&&!/^[A-Za-z0-9%.,]+$/.test(line)){
     const join=k>0?t.slice(cuts[k-1],cuts[k+1]).trim():t.slice(cuts[k],cuts[k+2]).trim();
     const words=join.split(/\s+/), last=words[k>0?words.length-1:0];
     out.push({addr,kind:'orphan',word:line,ctx:last.length<=14?last:line});
    }
   }
  }
 }
 const pre=document.createElement('pre'); pre.id='pmo-qa'; pre.textContent=JSON.stringify(out); document.body.appendChild(pre);
})();
</script>
"""


def find_browser():
    env = os.environ.get("PMO_BROWSER")
    if env:
        return env if (shutil.which(env) or Path(env).exists()) else None
    for c in CANDIDATES:
        p = shutil.which(c) if os.sep not in c and "\\" not in c else (c if Path(c).exists() else None)
        if p:
            return p
    return None


def measure(deck, only=None, timeout=90):
    """List of issue strings from real rendering, or None when no browser is available."""
    browser = find_browser()
    if not browser:
        return None
    from . import html as H
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "qa.html"
        H.build_html(deck, page)
        doc = page.read_text(encoding="utf-8")
        # no web fonts in the check: the browser uses the installed font the .pptx will use
        doc = re.sub(r'<link href="https://fonts.googleapis.com[^>]*>', "", doc)
        doc = doc.replace("</body>", PROBE + "</body>")
        page.write_text(doc, encoding="utf-8")
        cmd = [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
               f"--user-data-dir={Path(tmp) / 'prof'}", "--window-size=1400,1000",
               "--virtual-time-budget=15000", "--dump-dom", page.as_uri()]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            cmd.insert(1, "--no-sandbox")
        try:
            res = subprocess.run(cmd, capture_output=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired):
            return None
        m = re.search(r'<pre id="pmo-qa">(.*?)</pre>', res.stdout.decode("utf-8", "replace"), re.S)
        if not m:
            return None
        import html as _h
        found = json.loads(_h.unescape(m.group(1)))
    issues, seen = [], set()
    for f in found:
        sid = f["addr"].split(".")[0]
        if only and sid not in only:
            continue
        if f["kind"] == "overflow":
            key = (f["addr"], "o")
            msg = (f"{f['addr']} – text runs outside its box in real rendering (~{f['ratio']:.0%} of the box"
                   f"{', off the slide' if f['off'] else ''}) – shorten, split the slide, or use another layout")
        elif f["kind"] == "orphan":
            key = (f["addr"], "s", f["word"])
            msg = (f"{f['addr']} – '{f['word']}' sits alone on its own line (looks like a broken word) – "
                   f"shorten the text a little, or use a wider layout")
        else:
            key = (f["addr"], "s", f["word"])
            msg = (f"{f['addr']} – word '{f['word']}' is split across two lines – shorten the line, "
                   f"or put a space/new line before it")
        if key not in seen:
            seen.add(key)
            issues.append(msg)
    return issues
