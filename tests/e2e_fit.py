"""Vérifie que l’écran principal, l’accueil et la calibration tiennent sans défilement sur des tailles de tablette (paysage et portrait)."""
import subprocess, sys, time, os
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CHROME=sys.argv[1] if len(sys.argv)>1 else '/usr/bin/google-chrome'; PORT=8771
srv=subprocess.Popen([sys.executable,'-m','http.server',str(PORT),'--bind','127.0.0.1'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(.7)
VPS=[(1280,800),(1024,768),(1180,820),(1366,768),(800,1280),(768,1024),(820,1180)]; fails=0
JS='''() => { const out=[]; const de=document.documentElement;
 if (de.scrollHeight>innerHeight+1) out.push('page '+de.scrollHeight);
 for (const el of document.querySelectorAll('#side, #choice, #home, #wizard, #longcal, #side *, #choice *, #home *')) {
   const cs=getComputedStyle(el); if (el.offsetParent===null && cs.position!=='fixed') continue;
   if (el.scrollHeight>el.clientHeight+2 && /auto|scroll/.test(cs.overflowY)) out.push((el.id||el.className||el.tagName)+' '+el.scrollHeight+'>'+el.clientHeight);
   const r=el.getBoundingClientRect(); if (r.height>0 && r.bottom>innerHeight+2 && (el.id||'').length) out.push('dépasse '+el.id+' '+Math.round(r.bottom));
 } return out; }'''
try:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--no-sandbox'])
    for (w,h) in VPS:
      ctx=b.new_context(viewport={'width':w,'height':h},permissions=['camera'])
      ctx.add_init_script("localStorage.setItem('jml.settings.v1', JSON.stringify({detectDelaySec:0, mode:'manual', camOrient:'landscape'}))")
      pg=ctx.new_page(); pg.goto(f'http://localhost:{PORT}/index.html'); pg.wait_for_timeout(1500)
      res={'choice':pg.evaluate(JS)}
      pg.click('[data-choose="vertical"]'); pg.wait_for_timeout(500)
      if pg.evaluate('JML.wizardOpen'):
        res['wizard']=pg.evaluate(JS)
        pg.evaluate("()=>{JML.saveCalForTest && JML.saveCalForTest()}")
      # forcer une séance remplie
      pg.evaluate('''()=>{ for (const id of ['choice','home','wizard','longcal']) { const e=document.getElementById(id); if(e) e.classList.add('hidden'); }
        document.getElementById('seriesNo').classList.remove('hidden'); document.getElementById('seriesNo').innerHTML='⬆ Détente · série n° <b>12</b> · notez ce numéro';
        document.getElementById('resultVal').textContent='48,0'; document.getElementById('resultInfo').textContent='IA · vol ≈ 31 cm (temps de vol, indicatif) · 30 analyses/s';
        const t=document.getElementById('lastPhoto'); t.classList.remove('hidden'); const c=document.createElement('canvas'); c.width=720;c.height=1280; document.getElementById('lastPhotoImg').src=c.toDataURL();
        document.getElementById('jumpList').innerHTML=Array.from({length:8},(_,i)=>`<li><span>Saut ${i+1}</span><b>${40+i},0 cm</b><em>IA</em></li>`).join(''); }''')
      pg.wait_for_timeout(300); res['session']=pg.evaluate(JS)
      pg.click('#btnTools'); pg.wait_for_timeout(200); res['tools']=pg.evaluate(JS)
      bad={k:v for k,v in res.items() if v}; fails+=bool(bad)
      print(('ÉCHEC ' if bad else 'OK    ')+f'{w}x{h}', bad or ''); ctx.close()
    b.close()
finally: srv.terminate()
print(f'\n{len(VPS)-fails}/{len(VPS)} vérifications réussies'); sys.exit(1 if fails else 0)
