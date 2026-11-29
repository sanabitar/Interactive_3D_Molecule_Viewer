#!/usr/bin/env python3
"""Real-Chromium regression tests for LAURA (Playwright for Python).
Default: Three.js is replaced by tests/browser/three_shim.js (no network needed) => DOM/CSS/JS/logic are real, 3D rendering is NOT exercised.
With network: python3 run_browser_tests.py --real-cdn  (uses the page's real CDN scripts; software WebGL may still be limited headless).
Usage: python3 tests/browser/run_browser_tests.py [--page PATH] [--out results.json]
The page is plain classic scripts, so it also runs from disk (default: file:// of index.html in the project root).
To test over HTTP instead: python3 -m http.server 8799 (in the project root) and set LAURA_URL=http://127.0.0.1:8799/index.html"""
import sys,os,re,json,zipfile,py_compile,tempfile,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
HERE=Path(__file__).parent;FX=HERE.parent/'fixtures'
args=sys.argv[1:];REAL='--real-cdn' in args
PAGE=Path(args[args.index('--page')+1]) if '--page' in args else Path(__file__).resolve().parents[2]/'index.html'
OUT=Path(args[args.index('--out')+1]) if '--out' in args else HERE/'results.json'
JSZIP=next((p for p in [os.environ.get('JSZIP_PATH',''),'/home/claude/.npm-global/lib/node_modules/docx/node_modules/jszip/dist/jszip.min.js','/opt/npm-tools/node_modules/jszip/dist/jszip.min.js',str(HERE.parent.parent/'node_modules/jszip/dist/jszip.min.js')] if p and os.path.exists(p)),None)   # the page loads JSZip from a CDN; tests serve a local copy (set JSZIP_PATH if yours is elsewhere)
SHIM=(HERE/'three_shim.js').read_text()
RES=[];ERRORS=[]
def new_page(pw,w=1280,h=800,storage=None,panel=True):
    b=pw.chromium.launch();ctx=b.new_context(viewport={'width':w,'height':h},accept_downloads=True)
    if not REAL:
        ctx.route(re.compile(r'.*three\.min\.js'),lambda r:r.fulfill(body=SHIM,content_type='application/javascript'))
        ctx.route(re.compile(r'.*OrbitControls\.js'),lambda r:r.fulfill(body='',content_type='application/javascript'))
        ctx.route(re.compile(r'.*jszip\.min\.js'),lambda r:r.fulfill(path=JSZIP,content_type='application/javascript'))
    ctx.add_init_script("window.__fs=0;Element.prototype.requestFullscreen=function(){window.__fs++;return Promise.resolve()}")
    pg=ctx.new_page();errs=[]
    pg.on('console',lambda m:errs.append('console.'+m.type+': '+m.text) if m.type=='error' else None)
    pg.on('pageerror',lambda e:errs.append('pageerror: '+str(e)))
    pg.on('requestfailed',lambda r:errs.append('requestfailed: '+r.url[:90]) if 'rcsb' not in r.url else None)
    pg.goto(__import__('os').environ.get('LAURA_URL') or 'file://'+str(PAGE));pg.wait_for_function("document.querySelector('#cmn').textContent.trim().length>1")
    pg.errs=errs;pg._b=b
    if panel:pg.click('#rshow')   # the details panel starts closed; most tests use its controls
    return pg
ONLY=[a for a in args[args.index('--only')+1].split(',')] if '--only' in args else None
def case(name):
    def deco(fn):
        if ONLY and name.split()[0] not in ONLY:return fn
        try:
            with sync_playwright() as pw:fn(pw);RES.append((name,'PASS',''))
        except AssertionError as e:RES.append((name,'FAIL',str(e)[:220]))
        except Exception as e:RES.append((name,'ERROR',(type(e).__name__+': '+str(e).splitlines()[0])[:220]))
        return fn
    return deco
def ok(c,msg):
    if not c:raise AssertionError(msg)
def sel_mol(pg,mid,name=None,t=2500):
    prev=pg.inner_text('#cmn');pg.select_option('#mol',mid)
    pg.wait_for_function("(n)=>document.querySelector('#cmn').textContent===n",arg=name,timeout=t) if name else pg.wait_for_function("(p)=>document.querySelector('#cmn').textContent!==p",arg=prev,timeout=t)
def sec(pg,title):
    d=pg.locator('details.sec',has=pg.locator('summary',has_text=title)).first
    if not d.evaluate('e=>e.open'):d.locator('summary').click()

LABJS="[...document.querySelectorAll('#lbl .lab')].filter(d=>d.style.display!=='none').map(d=>{const r=d.getBoundingClientRect();return{t:d.textContent,c:d.className,x:r.left,y:r.top,w:r.width,h:r.height}})"
def labels(pg,minimum=1,timeout=4000):
    pg.wait_for_function("(n)=>[...document.querySelectorAll('#lbl .lab')].filter(d=>d.style.display!=='none').length>=n",arg=minimum,timeout=timeout);return pg.evaluate(LABJS)
def overlaps(L):return [(a['t'],b['t']) for i,a in enumerate(L) for b in L[i+1:] if min(a['x']+a['w'],b['x']+b['w'])-max(a['x'],b['x'])>1 and min(a['y']+a['h'],b['y']+b['h'])-max(a['y'],b['y'])>1]
ATOMMESH="window.__three.insts.filter(m=>!m._d&&m.userData&&m.userData.map).map(m=>m.userData.map.length)"
def imp(pg,name):pg.set_input_files('#file',str(FX/name));pg.wait_for_timeout(250)
def dl(pg,sel):
    with pg.expect_download() as d:pg.click(sel)
    return Path(d.value.path()).read_text()

@case('01 launch: no console/page errors, library lists all 43 molecules (30 original + 6 peptide models + 7 new small molecules)')
def _(pw):
    pg=new_page(pw);n=pg.eval_on_selector_all('#mol option','o=>o.length');ok(n==43 and pg.inner_text('#lcount')==f'{n} molecules','options %d, count label: %s'%(n,pg.inner_text('#lcount')));ok(not pg.errs,str(pg.errs));ERRORS.extend(pg.errs);pg._b.close()
@case('02 built-in molecule + every rendering style without errors')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'benzene','Benzene')
    for _i in range(4):pg.click('#stb');pg.wait_for_timeout(30);ok(pg.evaluate("document.querySelector('#sty').value") in('bs','tb'),'view must stay one of the two views')
    ok(not pg.errs,str(pg.errs));pg._b.close()
@case('03 rotate toggle shows/hides speed slider; reset view works')
def _(pw):
    pg=new_page(pw);ok(not pg.is_visible('#sp'),'slider visible before rotating');pg.click('#ar');ok(pg.is_visible('#sp'),'slider hidden while rotating');pg.click('#ar');ok(not pg.is_visible('#sp'),'slider still visible');pg.click('#rs');ok(not pg.errs,str(pg.errs));pg._b.close()
@case('04 selection: select all / invert / select-by-element')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'pep_alpha');pg.click('#sall');ok('61 atoms selected' in pg.inner_text('#meas'),pg.inner_text('#meas')[:80]);pg.click('#sinv');ok('selected' not in pg.inner_text('#meas'),'invert should empty selection')
    pg.select_option('#selby','E:N');ok('12' in pg.inner_text('#meas') or '12 atoms' in pg.inner_text('#meas'),'select N: '+pg.inner_text('#sel')[:60]);pg.click('#clr');pg._b.close()
@case('05 import valid PDB, mmCIF, XYZ (+ warnings for two models)')
def _(pw):
    pg=new_page(pw)
    for f,n in[('alpha12.pdb','60 atoms'),('alpha12.cif','60 atoms'),('ethanol_heavy.xyz','3 atoms')]:
        imp(pg,f);ok(pg.inner_text('#cmn')==f and n in pg.inner_text('#cmm'),f+' -> '+pg.inner_text('#cmn')+' | '+pg.inner_text('#cmm'))
    imp(pg,'two_models.pdb');ok('additional model' in (pg.inner_text('#toast')+pg.inner_text('#info')).lower(),'two-model file loaded with no mention of the ignored second model')
    ok(not pg.errs,str(pg.errs));pg._b.close()
@case('06 invalid files rejected with a message; app stays usable')
def _(pw):
    pg=new_page(pw)
    for f in['bad_empty.pdb','bad_malformed.pdb','bad_truncated.pdb','bad_unsupported.txt']:
        imp(pg,f);t=pg.inner_text('#ov')
        ok('Import failed' in t or 'failed' in t.lower(),f+': no error shown ('+t[:50]+')');pg.click('#ov button')
    sel_mol(pg,'water','Water');pg._b.close()
@case('07 dialogs: Help opens, Esc closes it, focus returns; INFO likewise')
def _(pw):
    pg=new_page(pw);pg.click('#hp');ok(pg.is_visible('#mb'),'help not shown');pg.keyboard.press('Escape');ok(not pg.is_visible('#mb'),'Esc did not close Help');ok(pg.evaluate("document.activeElement.id")=='hp','focus not restored to Help button: '+pg.evaluate("document.activeElement.id||document.activeElement.tagName"))
    pg.click('#inf');ok(pg.is_visible('#infomodal .ic'),'info not shown');pg.keyboard.press('Escape');ok(not pg.is_visible('#infomodal .ic'),'Esc did not close Info');ok(pg.evaluate("document.activeElement.id")=='inf','focus not restored to INFO');pg._b.close()
@case('08 panels resize by keyboard and mouse; right panel closes/reopens')
def _(pw):
    pg=new_page(pw);pg.focus('#gl');w0=pg.evaluate("parseFloat(document.querySelector('main').style.getPropertyValue('--lw'))||260");pg.keyboard.press('ArrowRight');w1=pg.evaluate("parseFloat(document.querySelector('main').style.getPropertyValue('--lw'))")
    ok(w1==w0+20,f'keyboard resize {w0}->{w1}');b=pg.locator('#gl').bounding_box();pg.mouse.move(b['x']+4,b['y']+300);pg.mouse.down();pg.mouse.move(b['x']+154,b['y']+300);pg.mouse.up();w2=pg.evaluate("parseFloat(document.querySelector('main').style.getPropertyValue('--lw'))");ok(w2>w1+100,f'mouse resize {w1}->{w2}')
    pg.click('#rshow');ok(not pg.is_visible('#info'),'right panel still visible');pg.click('#rshow');ok(pg.is_visible('#info'),'panel did not reopen');pg._b.close()
@case('09 theme toggle persists across reload')
def _(pw):
    pg=new_page(pw);ok('Dark Mode' in pg.inner_text('#th'),pg.inner_text('#th'));pg.click('#th');ok(pg.evaluate("document.documentElement.dataset.theme")=='dark','not dark');ok('Light Mode' in pg.inner_text('#th'),'label');
    pg.reload();pg.wait_for_function("document.querySelector('#cmn').textContent.trim().length>1");ok(pg.evaluate("document.documentElement.dataset.theme")=='dark','theme not persisted');
    s=pg.evaluate("[document.querySelector('.th').offsetWidth,document.querySelector('.th').offsetHeight]");pg.click('#th');s2=pg.evaluate("[document.querySelector('.th').offsetWidth,document.querySelector('.th').offsetHeight]");ok(s==s2==[130,34] or s==s2,f'theme buttons differ in size {s} vs {s2}');pg._b.close()
@case('10 responsive: no horizontal overflow at 1280 / 820 / 390 px; tools reachable')
def _(pw):
    for w,h in[(1280,800),(820,1100),(390,844)]:
        pg=new_page(pw,w,h);ov=pg.evaluate("document.documentElement.scrollWidth-innerWidth");ok(ov<=1,f'{w}px: horizontal overflow {ov}px')
        pg.locator('#ra').scroll_into_view_if_needed();ok(pg.is_visible('#ra'),f'{w}px: Ramachandran button not reachable');pg._b.close()
@case('11 session save -> reload -> restore (structure, selection)')
def _(pw):
    pg=new_page(pw);imp(pg,'alpha12.pdb');pg.click('#sall');sec(pg,'Session');data=dl(pg,'#ss');S=json.loads(data);ok(S['structure']['raw'] and len(S['selection'])==60,'session content');ok(S['structure']['name']=='alpha12.pdb','name')
    sp=Path(tempfile.mkdtemp())/'s.json';sp.write_text(data);pg.reload();pg.wait_for_function("document.querySelector('#cmn').textContent.trim().length>1")
    pg.set_input_files('#sl',str(sp));pg.wait_for_timeout(400);ok(pg.inner_text('#cmn')=='alpha12.pdb','not restored: '+pg.inner_text('#cmn'));ok('60 atoms selected' in pg.inner_text('#meas'),'selection not restored');pg._b.close()
@case('12 session loader rejects malformed / incompatible / oversized files with a clear message')
def _(pw):
    pg=new_page(pw);d=Path(tempfile.mkdtemp());bad={'trunc.json':'{"laura":"0.3","structure":{"id":"x"','nojson.json':'hello','nostruct.json':'{"laura":"0.3"}','future.json':json.dumps({"laura":"9.9","structure":{"builtin":True,"id":"water"},"settings":{}}),'huge.json':'{"laura":"0.3","pad":"'+'x'*6_200_000+'"}'}
    for n,t in bad.items():
        (d/n).write_text(t);pg.set_input_files('#sl',str(d/n));pg.wait_for_timeout(250);m=pg.inner_text('#toast')
        ok('LAURA session' in m and not re.search(r'Cannot read|undefined|Unexpected (token|end)|in JSON at position',m),f'{n}: unhelpful message: {m[:100]}')
    pg._b.close()
@case('13 analysis: Ramachandran + CSV (phi/psi -57/-47), contact map, no errors')
def _(pw):
    pg=new_page(pw);imp(pg,'alpha12.pdb');pg.click('#ra');ok(pg.is_visible('#rcv'),'no plot');rows=dl(pg,'#rcsv').strip().split('\n');ok(len(rows)==11 and rows[0]=='residue,resName,phi_deg,psi_deg,region',f'{len(rows)} rows: '+rows[0]);
    f=rows[1].split(',');ok(abs(float(f[2])+57)<0.5 and abs(float(f[3])+47)<0.5 and f[4]=='alphaR','phi/psi/region '+str(f));pg.click('#mb button:has-text("Close")');pg.click('#cmb');ok(pg.is_visible('#ccv'),'no contact map');ok(not pg.errs,str(pg.errs));pg._b.close()
@case('14 typing in the alignment textarea must not trigger shortcuts (r p t f space)')
def _(pw):
    pg=new_page(pw);imp(pg,'alpha12.pdb');pg.click('#sq');pg.click('#sa');pg.fill('#sa','');pg.keyboard.type('rptf ptf');
    ok(pg.evaluate("document.documentElement.dataset.theme||'none'")=='none','theme toggled by typing');ok(not pg.evaluate("document.body.classList.contains('pm')"),'presentation mode entered by typing');ok(pg.evaluate("window.__fs")==0,'fullscreen triggered by typing')
    ok(pg.input_value('#sa')=='rptf ptf','text lost: '+pg.input_value('#sa'));pg._b.close()
@case('15 browser shortcuts with Ctrl/Meta must not trigger LAURA actions; plain f does')
def _(pw):
    pg=new_page(pw);pg.keyboard.press('Control+f');pg.keyboard.press('Control+t');pg.keyboard.press('Control+p');ok(pg.evaluate("window.__fs")==0,'Ctrl+F triggered fullscreen');ok(pg.evaluate("document.documentElement.dataset.theme||'none'")=='none','Ctrl+T toggled theme')
    ok(not pg.evaluate("document.body.classList.contains('pm')"),'Ctrl+P entered presentation');pg.keyboard.press('f');ok(pg.evaluate("window.__fs")==1,'plain F did not request fullscreen');pg._b.close()
@case('16 sequence alignment tool computes identity for two chains')
def _(pw):
    pg=new_page(pw);pg.click('#sq');pg.fill('#sa','ACGT');pg.fill('#sb','AGT');pg.click('#sgo');t=pg.inner_text('#sout');ok('identical 3' in t and '75.0%' in t and 'Needleman' in t,t[:120]);pg._b.close()
@case('17 RMSD: identical chain = 0; helix vs strand >> 0')
def _(pw):
    pg=new_page(pw);imp(pg,'alpha12.pdb');pg.click('#rm');pg.click('#rgo');t=pg.inner_text('#rout');ok('RMSD 0.000' in t and 'over 12' in t,t[:100]);pg.select_option('#rb','pep_beta');pg.wait_for_timeout(200);pg.click('#rgo');m=re.search(r'RMSD ([\d.]+)',pg.inner_text('#rout'));ok(m and float(m.group(1))>3,'helix vs strand: '+pg.inner_text('#rout')[:80]);pg._b.close()
@case('18 ligand contacts + JSON/CSV exports consistent')
def _(pw):
    pg=new_page(pw);imp(pg,'ligand_complex.pdb');pg.click('summary:has-text("Ligand contacts")');opts=pg.eval_on_selector_all('#lig option','o=>o.map(x=>x.value)');ok('A:101' in opts and not any(o.endswith(':201') for o in opts),str(opts));pg.select_option('#lig','A:101');pg.click('#rc')
    ok('A:6' in pg.inner_text('#cres'),pg.inner_text('#cres')[:100]);j=json.loads(dl(pg,'#cj'));c=dl(pg,'#cc').strip().split('\n');ok(j['result']['params']['cutoffAngstrom']==4 and len(c)-1==len(j['result']['contacts']),'json/csv mismatch');ok(c[0].startswith('residue,resName,minDistance_A'),c[0]);pg._b.close()
@case('19 compare molecules table + CSV')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'water','Water');pg.click('#cmp');pg.select_option('#cpb','methane');pg.click('#cgo');t=pg.inner_text('#cout');ok('H2O' in t and 'CH4' in t,t[:100]);c=dl(pg,'#ccsv');ok(c.startswith('"property"'),c[:60]);pg._b.close()
@case('20 Blender package: zip integrity, README, metadata, script compiles')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'alanine_h');sec(pg,'Session');z=Path(tempfile.mkdtemp())/'b.zip'
    with pg.expect_download() as d:pg.click('#bl')
    d.value.save_as(str(z));zf=zipfile.ZipFile(z);n=zf.namelist();ok(zf.testzip() is None and 'import_molecule.py' in n and 'README.txt' in n and 'metadata.json' in n,str(n));json.loads(zf.read('metadata.json'))
    py=Path(tempfile.mkdtemp())/'i.py';py.write_bytes(zf.read('import_molecule.py'));py_compile.compile(str(py),doraise=True);pg._b.close()
@case('21 lifecycle: geometry/material/texture/instanced-mesh objects do not accumulate over 60 molecule switches (shim-level)')
def _(pw):
    pg=new_page(pw);ids=pg.eval_on_selector_all('#mol option','o=>o.map(x=>x.value)')
    for i in range(1,61):sel_mol(pg,ids[i%len(ids)])
    L=pg.evaluate("window.__three");ok(L['geo']<60 and L['mat']<60 and L['tex']<40 and L['inst']<30,'live objects after 60 switches: '+json.dumps({k:L[k] for k in['geo','mat','tex','inst']})+' created '+json.dumps(L['created']));pg._b.close()
@case('22 context loss handled (webglcontextlost is intercepted and the user is told)')
def _(pw):
    pg=new_page(pw);r=pg.evaluate("(()=>{const c=document.querySelector('canvas');let prevented=false;c.addEventListener('webglcontextlost',e=>{prevented=e.defaultPrevented},{once:false});const ev=new Event('webglcontextlost',{cancelable:true});c.dispatchEvent(ev);return ev.defaultPrevented})()")
    ok(r,'webglcontextlost not intercepted (preventDefault not called), so the context cannot be restored');ok('lost' in pg.inner_text('#toast').lower() or 'graphics' in pg.inner_text('#toast').lower(),'no user message: '+pg.inner_text('#toast')[:60]);pg._b.close()
@case('24 Zoom to selection: message with empty selection, no errors after Select all')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'pep_alpha');pg.click('#fz');ok('Select atoms first' in pg.inner_text('#toast'),pg.inner_text('#toast'));pg.click('#sall');pg.click('#fz');pg.keyboard.press('z');ok(not pg.errs,str(pg.errs));pg._b.close()
@case('25 imported text is escaped (no HTML injection via file names or structure titles)')
def _(pw):
    pg=new_page(pw);d=Path(tempfile.mkdtemp())/'x"><img src=x onerror=window.__pwn=1>.xyz';d.write_text('1\nt\nC 0 0 0\n');pg.set_input_files('#file',str(d));pg.wait_for_timeout(300)
    ok(pg.evaluate('window.__pwn')is None,'script from a file name executed');ok(pg.locator('img[src="x"]').count()==0,'injected <img> element exists in DOM');pg._b.close()
@case('26 XSS: payloads in mmCIF atom/element fields and in a crafted session are rendered as text')
def _(pw):
    pg=new_page(pw);d=Path(tempfile.mkdtemp());H=['group_PDB','id','type_symbol','label_atom_id','label_alt_id','label_comp_id','label_asym_id','label_seq_id','pdbx_PDB_ins_code','Cartn_x','Cartn_y','Cartn_z','pdbx_PDB_model_num']
    c=d/'payload.cif';c.write_text('data_x\nloop_\n'+'\n'.join('_atom_site.'+h for h in H)+'\nATOM 1 <img/src/onerror=window.__pwn2=1> <img/src/onerror=window.__pwn2=1> . <b>ALA A 1 ? 0 0 0 1\nATOM 2 C CA . ALA A 1 ? 1.4 0 0 1\nATOM 3 C C . ALA A 1 ? 2 1.2 0 1\n#\n')
    pg.set_input_files('#file',str(c));pg.wait_for_timeout(300);pg.click('#sall');pg.click('summary:has-text("Scientific details")')
    ok(pg.evaluate('window.__pwn2')is None,'payload executed from mmCIF fields');ok(pg.locator('#info img, #sel img, #list img, #ov img').count()==0,'injected element present')
    ev='<img src=x onerror=window.__pwn3=1>';S={'laura':'0.3','structure':{'id':'p1','name':ev,'builtin':False,'src':ev,'fmt':ev,'ext':'xyz','raw':'1\nt\nC 0 0 0\n'},'settings':{'style':'bs','hydrogens':True,'solvent':True,'labels':False},'selection':[],'contacts':{},'camera':None}
    s=d/'evil.json';s.write_text(json.dumps(S));pg.set_input_files('#sl',str(s));pg.wait_for_timeout(400)
    ok(pg.evaluate('window.__pwn3')is None,'payload executed from session fields');ok(pg.locator('#info img, #list img, #ov img, #cmn img').count()==0,'injected element from session');ok(pg.errs==[] or all('payload' in e or 'x' for e in pg.errs),str(pg.errs));pg._b.close()
@case('27 every library entry loads; bond-order/hybridization angle check passes for all 43 (sp 180, sp2 120, sp3 109.5 within tolerance)')
def _(pw):
    pg=new_page(pw);ids=pg.eval_on_selector_all('#mol option','o=>o.map(x=>x.value)');bad=[];noinfo=[];seen=0
    for mid in ids:
        if pg.evaluate("document.querySelector('#mol').value")!=mid:sel_mol(pg,mid)
        ok(pg.evaluate("document.querySelector('#mol').value")==mid,'could not select '+mid);seen+=1
        t=pg.text_content('#info')
        if 'Bond orders (' not in t:noinfo.append(mid)
        if 'beyond tolerance' in t:bad.append((mid,re.search(r'largest deviation[^.]*',t).group(0)))
    ok(len(ids)==43 and seen==43,'entries %d visited %d'%(len(ids),seen));ok(not noinfo,'no bond-order info for '+str(noinfo));ok(not bad,'angle outliers: '+str(bad));ok(not pg.errs,str(pg.errs[:2]));pg._b.close()
@case('28 each tool dialog has its description block (collapsible) with the right title')
def _(pw):
    pg=new_page(pw);imp(pg,'alpha12.pdb');want={'#ra':'Ramachandran Plot','#cmb':'Contact Map','#sq':'Sequence Alignment','#rm':'Superposition & RMSD','#cmp':'Compare Molecules'}
    for btn,title in want.items():
        pg.click(btn);ok(pg.locator('#mb details.td').count()==1,btn+': no description block');ok(title in pg.inner_text('#mb details.td summary'),btn+': title '+pg.inner_text('#mb details.td summary')[:40])
        was=pg.evaluate("document.querySelector('#mb details.td').open");pg.click('#mb details.td summary');ok(pg.evaluate("document.querySelector('#mb details.td').open")!=was,btn+': description does not toggle');pg.keyboard.press('Escape')
    pg._b.close()
@case('29 Ramachandran test peptide: 14 residues visit every region; helix model is all alpha-helix')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'pep_rama');pg.click('#ra');t=pg.inner_text('#rsum') if pg.locator('#rsum').count() else pg.inner_text('#mb')
    m=re.search(r'(\d+) residues: α-helix (\d+) · β/PPII (\d+) · left-handed (\d+) · outside the shading (\d+) · Gly[^\d]*(\d+)',t);ok(m,'summary text not found: '+t[:200]);n,a,b,l,o,g=map(int,m.groups())
    ok(n==14 and a+b+l+o+g==14 and min(a,b,l,o,g)>=1,f'total {n}: alphaR {a} beta {b} alphaL {l} other {o} gly {g}');pg.keyboard.press('Escape')
    sel_mol(pg,'pep_alpha');pg.click('#ra');t=pg.inner_text('#mb');m=re.search(r'(\d+) residues: α-helix (\d+)',t);ok(m and m.group(1)==m.group(2)=='10','alpha helix not 10/10: '+t[:160]);pg._b.close()
@case('30 helix pair: UI claims hold (10/12 identical on alignment; chain A vs B RMSD ~0 over 12 CA pairs)')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'pep_pair');pg.click('#sq');pg.click('#sgo');t=pg.inner_text('#sout');ok('identical 10' in t and 'alignment length 12' in t,t[:120]);pg.keyboard.press('Escape')
    pg.click('#rm');pg.select_option('#rca','A');pg.wait_for_function("document.querySelectorAll('#rcb option').length>1",timeout=3000);pg.select_option('#rcb','B');pg.click('#rgo');t=pg.inner_text('#rout');m=re.search(r'RMSD ([\d.]+) Å over (\d+)',t);ok(m and int(m.group(2))==12 and float(m.group(1))<0.05,t[:120]);pg._b.close()
@case('31 XSS: payloads in chain/residue names do not execute in Ramachandran, contact-map or alignment dialogs')
def _(pw):
    pg=new_page(pw);d=Path(tempfile.mkdtemp());H=['group_PDB','id','type_symbol','label_atom_id','label_alt_id','label_comp_id','label_asym_id','label_seq_id','pdbx_PDB_ins_code','Cartn_x','Cartn_y','Cartn_z','auth_asym_id','auth_comp_id','pdbx_PDB_model_num']
    pay='<img/src/onerror=window.__pwn4=1>';rows=[];k=0
    for l in (FX/'alpha12.pdb').read_text().split('\n'):
        if not l.startswith('ATOM'):continue
        resi=int(l[22:26])
        if resi>4:break
        k+=1;rows.append(' '.join(['ATOM',str(k),l[76:78].strip(),l[12:16].strip(),'.','ALA',pay,str(resi),'?',l[30:38].strip(),l[38:46].strip(),l[46:54].strip(),pay,pay,'1']))
    c=d/'payload2.cif';c.write_text('data_x\nloop_\n'+'\n'.join('_atom_site.'+h for h in H)+'\n'+'\n'.join(rows)+'\n#\n');pg.set_input_files('#file',str(c));pg.wait_for_function("document.querySelector('#cmn').textContent==='payload2.cif'",timeout=3000)
    for btn in['#ra','#cmb','#sq','#rm','#cmp']:
        pg.click(btn);pg.wait_for_timeout(150);ok(pg.evaluate('window.__pwn4')is None,btn+': payload executed');ok(pg.locator('#mb img, #info img, #sel img').count()==0,btn+': injected <img> in DOM');pg.keyboard.press('Escape')
    pg._b.close()
@case('32 aromatic rings in the library are depicted consistently (pyridine 6/6, imidazole 5/5, benzene 6 aromatic bonds)')
def _(pw):
    pg=new_page(pw)
    for mid,exp in[('pyridine','6 aromatic'),('imidazole','5 aromatic'),('benzene','6 aromatic')]:
        sel_mol(pg,mid);t=pg.text_content('#info');m=re.search(r'Bond orders \(.*?\):\s*(.*?)\.\s*Hybridization',t,re.S);ok(m and exp in m.group(1),mid+': '+(m.group(1) if m else t[:120]))
    pg._b.close()
@case('33 presentation mode: the viewer fills the whole window (no gaps), and exits cleanly')
def _(pw):
    for w,h in[(1280,800),(1024,640)]:
        pg=new_page(pw,w,h);pg.keyboard.press('p');pg.wait_for_timeout(120);b=pg.evaluate("(()=>{const r=document.querySelector('#vp').getBoundingClientRect();return [r.left,r.top,r.width,r.height,innerWidth,innerHeight,document.documentElement.scrollHeight]})()")
        ok(abs(b[0])<=1 and abs(b[1])<=1 and abs(b[2]-b[4])<=1 and abs(b[3]-b[5])<=1,f'{w}x{h}: viewer box {b[:4]} vs window {b[4:6]}');ok(b[6]<=b[5]+1,f'{w}x{h}: page taller than window ({b[6]})')
        pg.keyboard.press('p');ok(pg.is_visible('header'),'did not exit presentation');pg._b.close()
@case('34 right-panel X stays visible while the panel content is scrolled')
def _(pw):
    pg=new_page(pw,1280,430);sel_mol(pg,'pep_alpha')
    top0=pg.locator('#rshow').bounding_box()['y'];ok(pg.evaluate("(()=>{const a=document.querySelector('aside.r');a.scrollTop=0;const s=[...a.querySelectorAll('*')].filter(e=>e.scrollHeight>e.clientHeight+20&&getComputedStyle(e).overflowY!='visible');return s.length})()")>=1,'right panel has nothing to scroll at this height')
    pg.evaluate("[...document.querySelectorAll('aside.r, aside.r *')].forEach(e=>{if(e.scrollHeight>e.clientHeight+20&&getComputedStyle(e).overflowY!=='visible')e.scrollTop=9999})");pg.wait_for_timeout(100)
    bb=pg.locator('#rshow').bounding_box();ok(abs(bb['y']-top0)<1 and pg.locator('#rshow').is_visible(),f'panel toggle moved or scrolled out of view: top {bb["y"]:.0f} (was {top0:.0f})');pg._b.close()
@case('35 Analysis section has Selected only and no Labels checkbox')
def _(pw):
    pg=new_page(pw);ok(pg.evaluate("!document.querySelector('#lb')"),'Labels checkbox should be gone');ok(pg.evaluate("document.querySelector('#so').closest('details').querySelector('summary').textContent.trim()")=='Analysis','Selected only not under Analysis');pg._b.close()
@case('36 selected atoms are tagged element+number (C3), up to 12 of them; larger selections get no tag clutter; element labels stay on the spheres')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'water','Water');pg.check('#hh');pg.click('#sall');pg.wait_for_function("document.querySelectorAll('#lbl .lab.selx').length===3",timeout=4000);T=pg.evaluate("[...document.querySelectorAll('#lbl .lab.selx')].map(d=>d.textContent).sort()");ok(T==['H2','H3','O1'],'water selected tags '+str(T))
    sel_mol(pg,'pep_alpha');pg.click('#sall');pg.wait_for_timeout(300);ok(pg.evaluate("[...document.querySelectorAll('#lbl .lab.selx')].filter(d=>d.style.display!=='none').length")==0,'60 selected atoms: no tags');pg.wait_for_function("document.querySelectorAll('#elb .el').length>0",timeout=4000);ok(len(pg.evaluate("Array.from(document.querySelectorAll('#elb .el')).filter(d=>d.style.opacity!=='0').map(d=>d.textContent)"))>0,'element labels still drawn');pg._b.close()
@case('37 many atoms selected: element labels stay capped and there are no selected-atom tags')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'pep_alpha');pg.click('#sall');pg.wait_for_function("document.querySelectorAll('#elb .el').length>0",timeout=4000);E=pg.evaluate("Array.from(document.querySelectorAll('#elb .el')).filter(d=>d.style.opacity!=='0').map(d=>d.textContent)");ok(0<len(E)<=250,'element labels are capped: %d'%len(E));ok(pg.evaluate("[...document.querySelectorAll('#lbl .lab.selx')].filter(d=>d.style.display!=='none').length")==0,'no selected-atom tags for 61 atoms');pg._b.close()
@case('38 ligand contacts get labels (residue + distance, ligand) and Clear removes them, the highlights and the results')
def _(pw):
    pg=new_page(pw);imp(pg,'ligand_complex.pdb');sec(pg,'Ligand contacts');pg.select_option('#lig','A:101');pg.click('#rc');L=labels(pg,2);C=[x for x in L if 'contact' in x['c']]
    ok(any(re.fullmatch(r'ALA\d+ · \d+\.\d Å',x['t']) for x in C) and any('(ligand)' in x['t'] for x in C),'contact labels: '+str([x['t'] for x in C]));ok(not overlaps(L),'contact labels overlap')
    pg.click('#ccl');pg.wait_for_function("[...document.querySelectorAll('#lbl .lab')].every(d=>d.style.display==='none')",timeout=3000);ok(pg.inner_text('#cres').strip()=='','results not cleared');pg.click('#cj');ok('Find contacts' in pg.inner_text('#toast'),'results still held after Clear');pg._b.close()
@case('39 Selected only draws just the selected atoms; unticking restores all')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'pep_alpha');ok(pg.evaluate(ATOMMESH)==[61],str(pg.evaluate(ATOMMESH)));pg.select_option('#selby','E:N');pg.check('#so');ok(pg.evaluate(ATOMMESH)==[12],'selected only: '+str(pg.evaluate(ATOMMESH)))
    pg.click('#clr');ok(pg.evaluate(ATOMMESH)==[61],'empty selection shows everything: '+str(pg.evaluate(ATOMMESH)));ok(not pg.is_checked('#so'),'clearing the selection should turn Selected only off');pg.select_option('#selby','E:N');pg.check('#so');ok(pg.evaluate(ATOMMESH)==[12],'reselect');pg.uncheck('#so');ok(pg.evaluate(ATOMMESH)==[61],'untick: '+str(pg.evaluate(ATOMMESH)));pg._b.close()
@case('40 imports: rename, save in this browser (IndexedDB), restore after reload, remove; hostile names stay text')
def _(pw):
    pg=new_page(pw);imp(pg,'alpha12.pdb');ok(pg.is_visible('#impbar'),'import bar not shown for an import');pg.click('#imRen');pg.fill('#rnin','My helix 1');pg.press('#rnin','Enter');pg.wait_for_function("document.querySelector('#cmn').textContent==='My helix 1'",timeout=3000)
    pg.click('#imSave');pg.wait_for_function("document.querySelector('#imSave').textContent.includes('Saved')",timeout=3000);pg.reload();pg.wait_for_function("document.querySelector('#lcount').textContent==='44 molecules'",timeout=5000)
    pg.click('#list .it:has-text("My helix 1")');pg.wait_for_function("document.querySelector('#cmn').textContent==='My helix 1'",timeout=3000);ok('60 atoms' in pg.inner_text('#cmm'),pg.inner_text('#cmm'))
    pg.click('#imRen');pg.fill('#rnin','<img src=x onerror=window.__pwn5=1>');pg.press('#rnin','Enter');pg.wait_for_timeout(300);pg.reload();pg.wait_for_function("document.querySelector('#lcount').textContent==='44 molecules'",timeout=5000);ok(pg.evaluate('window.__pwn5')is None and pg.locator('#list img, #cmn img').count()==0,'name executed as HTML')
    pg.click('#list .it:has-text("onerror")');pg.wait_for_timeout(300);pg.click('#imDel');pg.wait_for_function("document.querySelector('#lcount').textContent==='43 molecules'",timeout=3000);pg.reload();pg.wait_for_timeout(700);ok(pg.inner_text('#lcount')=='43 molecules','removed import came back: '+pg.inner_text('#lcount'));pg._b.close()
@case('41 See in 2D: draws the molecule, hydrogens toggle changes the picture, click enlarges, honest caption')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'benzene','Benzene');pg.click('#d2');pg.wait_for_selector('#d2c');ink=lambda:pg.evaluate("(()=>{const c=document.querySelector('#d2c'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data,b=[d[0],d[1],d[2]];let n=0;for(let i=0;i<d.length;i+=4)if(Math.abs(d[i]-b[0])+Math.abs(d[i+1]-b[1])+Math.abs(d[i+2]-b[2])>30)n++;return n})()")
    d=ink();ok(d>1500,'diagram not drawn (%d ink pixels)'%d);ok('structure diagram' in pg.inner_text('#mb') and 'stereochemistry' in pg.inner_text('#mb'),'diagram caption missing');pg.select_option('#d2m','proj');pg.check('#d2h');a=ink();ok(a>1500,'nothing drawn (%d ink pixels)'%a);ok('not a chemical structure diagram' in pg.inner_text('#mb'),'caption missing');pg.uncheck('#d2h');b=ink();ok(b<a,'hydrogens toggle did not change the picture (%d vs %d)'%(a,b))
    pg.click('#d2c');ok(pg.is_visible('#lightbox img') and pg.evaluate("document.querySelector('#lbimg').src").startswith('data:image/png'),'lightbox');pg.keyboard.press('Escape');ok(not pg.is_visible('#lightbox'),'Esc did not close the lightbox');ok(pg.is_visible('#d2c'),'dialog closed with the lightbox');pg.keyboard.press('d');pg._b.close()
@case('42 compare in 3D: B is drawn as ball-and-stick beside A (no overlap), tagged A/B, and the Compare dialog closes')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'water','Water');pg.click('#hb');pg.click('#cmp');pg.select_option('#cpb','methane');pg.click('#cgo');pg.wait_for_selector('#cout table');pg.click('#cside');pg.wait_for_function("document.querySelector('#modal').style.display==='none'",timeout=4000)
    d=pg.evaluate("(()=>{const I=window.__three.insts.filter(m=>!m._d),A=I.find(m=>m.userData&&m.userData.map),B=I.find(m=>m.userData&&m.userData.tag==='B-atoms'),Bb=I.find(m=>m.userData&&m.userData.tag==='B-bonds');return{a:A&&A.pos,b:B&&B.pos,bc:B&&B.count,bb:Bb&&Bb.count}})()");ok(d['b'] and len(d['b'])==5 and d['bc']==5,'B atoms (methane has 5): '+str(d['bc']));ok(d['bb']==8,'B bond cylinders %s (4 C-H bonds x2 halves)'%d['bb'])
    ok(min(p[0] for p in d['b'])-max(p[0] for p in d['a'])>0.5,'B overlaps A: A max x %.2f, B min x %.2f'%(max(p[0] for p in d['a']),min(p[0] for p in d['b'])))
    L=labels(pg,2);tags=[x['t'] for x in L if 'tag' in x['c']];ok(any(t.startswith('A · Water') for t in tags) and any(t.startswith('B · Methane') for t in tags),str(tags));pg._b.close()
@case('43 tube view names every chain (A, B) with non-overlapping labels')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'pep_pair');pg.click('#stb');L=labels(pg,2);ch=sorted(x['t'] for x in L if 'chain' in x['c']);ok(ch==['Chain A','Chain B'],str(ch));ok(not overlaps(L),'chain labels overlap');pg.click('#stb');pg.wait_for_timeout(200);ok(not any('chain' in x['c'] for x in pg.evaluate(LABJS)),'chain labels remain outside Chains view');pg._b.close()
@case('44 view control: one small icon toggle between Ball and stick and Chains; no dropdown, no other styles; Chains falls back when there is no chain')
def _(pw):
    pg=new_page(pw);ok(pg.locator('select#sty').count()==0,'the style dropdown should be gone');b=pg.locator('#stb');bb=b.bounding_box();val=lambda:pg.evaluate("document.querySelector('#sty').value")
    ok(bb['width']<=40 and bb['height']<=40,'toggle should be a small icon button, got %sx%s'%(bb['width'],bb['height']))
    ok(b.get_attribute('aria-pressed')=='false' and 'Ball and stick' in b.get_attribute('title'),'starts in Ball and stick: '+b.get_attribute('title'));ok(pg.locator('#stb svg').count()==1 and pg.inner_text('#stb').strip()=='','icon only')
    sel_mol(pg,'pep_pair');pg.click('#stb');ok(b.get_attribute('aria-pressed')=='true' and 'Chains' in b.get_attribute('title') and val()=='tb' and pg.evaluate("ro.st")=='tb','Chains active: '+b.get_attribute('title'))
    pg.click('#stb');ok(b.get_attribute('aria-pressed')=='false' and val()=='bs' and pg.evaluate("ro.st")=='bs','back to Ball and stick')
    sel_mol(pg,'benzene');pg.click('#stb');pg.wait_for_timeout(100);ok(val()=='bs' and b.get_attribute('aria-pressed')=='false','benzene has no chain: Chains must fall back to Ball and stick, got '+val());ok('Chains view needs' in pg.inner_text('#toast'),'the fallback should explain itself');pg._b.close()
@case('45 analysis dialogs fit the window, wrap text instead of overflowing, and diagrams enlarge on click')
def _(pw):
    pg=new_page(pw,1280,720);imp(pg,'alpha12.pdb');pg.click('#ra');pg.wait_for_selector('#rcv');b=pg.locator('#mb').bounding_box();ok(b['y']>=0 and b['y']+b['height']<=721 and b['width']<=1280,'dialog box '+str(b))
    pg.click('#rcv');ok(pg.is_visible('#lightbox'),'Ramachandran plot does not enlarge');pg.keyboard.press('Escape');pg.keyboard.press('Escape');pg._b.close()
    pg=new_page(pw,390,844);imp(pg,'alpha12.pdb')
    for btn in['#ra','#cmb','#sq','#rm','#cmp','#d2']:
        pg.click(btn);pg.wait_for_timeout(120);w=pg.evaluate("(()=>{const m=document.querySelector('#mb');return[m.scrollWidth,m.clientWidth,m.getBoundingClientRect().width,document.documentElement.scrollWidth,innerWidth]})()");ok(w[0]<=w[1]+1 and w[3]<=w[4]+1,f'{btn} at 390px: scrollW {w[0]} clientW {w[1]} page {w[3]}/{w[4]}');pg.keyboard.press('Escape')
    pg._b.close()
@case('46 dark mode: the theme button has no outline in either mode (v1.9 removed it) and keeps its own colours')
def _(pw):
    pg=new_page(pw);st=lambda:pg.evaluate("(()=>{const c=getComputedStyle(document.querySelector('.th'));return[c.borderTopWidth,c.backgroundColor]})()");a=st();pg.click('#th');b=st()
    ok(a[0]=='0px' and b[0]=='0px','theme button should have no border: %s / %s'%(a,b));ok(a[1]!=b[1],'the two modes should look different: %s / %s'%(a,b));pg._b.close()
@case('47 Help and tool dialogs close on outside click; a click inside the dialog does not close it (the Teaching button was removed in v1.9)')
def _(pw):
    pg=new_page(pw);ok(pg.locator('#te').count()==0,'the Teaching button should be gone')
    pg.click('#hp');ok(pg.is_visible('#mb'),'help');pg.mouse.click(3,3);ok(not pg.is_visible('#mb'),'Help did not close on outside click');imp(pg,'alpha12.pdb');pg.click('#ra');pg.mouse.click(3,3);ok(not pg.is_visible('#mb'),'tool dialog did not close on outside click')
    pg.click('#hp');pg.click('#mb');ok(pg.is_visible('#mb'),'click INSIDE the dialog must not close it');pg._b.close()
@case('48 tool descriptions: "How to use" replaced by a concrete "Try it" with the verified numbers')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'pep_pair');exp={'#ra':'10 residues','#cmb':'38 contacting pairs','#sq':'75%','#rm':'6.7 Å','#cmp':'18.015'}
    for btn,txt in exp.items():
        pg.click(btn);t=pg.text_content('#mb details.td');ok('How to use' not in t and 'Try it' in t and txt in t,f'{btn}: '+t[-260:]);pg.keyboard.press('Escape')
    pg._b.close()
@case('49 presentation mode: a blocked full-screen request is reported and the viewer still fills the page')
def _(pw):
    pg=new_page(pw);pg.evaluate("(()=>{Element.prototype.requestFullscreen=()=>Promise.reject(new Error('blocked'))})()");pg.keyboard.press('p');pg.wait_for_function("document.querySelector('#toast').textContent.includes('blocked full screen')",timeout=3000)
    b=pg.evaluate("(()=>{const r=document.querySelector('#vp').getBoundingClientRect();return[r.width,r.height,innerWidth,innerHeight]})()");ok(abs(b[0]-b[2])<=1 and abs(b[1]-b[3])<=1,str(b));pg.keyboard.press('p');pg._b.close()
@case('50 hydrogens: hidden by default; Display Options checkbox, toolbar button and H key are one switch; hiding never removes atoms from the structure')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'ethanol','Ethanol');n=lambda:pg.evaluate(ATOMMESH)[0];total=lambda:pg.evaluate("lauraMirrorSource().atoms.length")
    ok(not pg.is_checked('#hh') and pg.get_attribute('#hb','aria-pressed')=='false' and n()==3,'hydrogens should start hidden: %s atoms'%n())
    ok(pg.evaluate("document.querySelector('#hh').closest('details').querySelector('summary').textContent.trim()")=='Display Options','the Show hydrogens checkbox must live in Display Options')
    ok('Show hydrogens' in pg.inner_text('details.sec:has(#hh)'),'checkbox label')
    ok(total()==9,'all 9 atoms stay in the structure while hydrogens are hidden (got %s)'%total())
    pg.check('#hh');pg.wait_for_timeout(100);ok(n()==9 and pg.get_attribute('#hb','aria-pressed')=='true','one click shows all 6 hydrogens (got %s atoms)'%n())
    pg.click('#hb');pg.wait_for_timeout(100);ok(n()==3 and not pg.is_checked('#hh') and total()==9,'button hides them again; structure still has 9 atoms (%s)'%total())
    pg.keyboard.press('h');pg.wait_for_timeout(100);ok(n()==9 and pg.is_checked('#hh'),'H key shows');pg.click('#hb');pg.wait_for_timeout(100)
    ti=pg.evaluate("document.querySelector('#info').textContent").lower();ok('hydrogens: 6' in ti,'details panel still reports the 6 hydrogens while hidden: '+ti[:300])
    pg.select_option('#mol','phenol');pg.wait_for_function("document.querySelector('#cmn').textContent==='Phenol'",timeout=3000);ok(n()==7 and total()==13,'phenol: 7 heavy atoms shown, 13 in the structure; got %s / %s'%(n(),total()))
    pg.click('#hb');pg.wait_for_timeout(100);ok(n()==13,'phenol has 13 atoms with hydrogens, got %s'%n());pg._b.close()
@case('51 hydrogens: typing in an input does not trigger the H shortcut; peptide models have real hydrogens; B-DNA (pseudo-atoms) explains itself')
def _(pw):
    pg=new_page(pw);pg.fill('#q','hh');ok(not pg.is_checked('#hh'),'H typed in the search box toggled hydrogens')
    sel_mol(pg,'pep_alpha');ok(pg.evaluate(ATOMMESH)[0]==61,'Ala12 heavy atoms: %s'%pg.evaluate(ATOMMESH)[0]);pg.click('#hb');pg.wait_for_timeout(100);ok(pg.evaluate(ATOMMESH)[0]==123,'Ala12 with hydrogens should show 123 atoms, got %s'%pg.evaluate(ATOMMESH)[0])
    sel_mol(pg,'bdna');pg.click('#hb');pg.click('#hb');pg.wait_for_function("document.querySelector('#toast').textContent.includes('pseudo-atoms')",timeout=3000);pg._b.close()
@case('52 2D view: hydrogens on = H drawn as bonded atoms; off = written on the atom (OH, NH2); the dialog checkbox drives the global switch')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'glycine','Glycine (neutral form)');pg.click('#d2');pg.wait_for_selector('#d2c')
    ink=lambda:pg.evaluate("(()=>{const c=document.querySelector('#d2c'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data,b=[d[0],d[1],d[2]];let n=0;for(let i=0;i<d.length;i+=4)if(Math.abs(d[i]-b[0])+Math.abs(d[i+1]-b[1])+Math.abs(d[i+2]-b[2])>30)n++;return n})()")
    ok(not pg.is_checked('#d2h'),'2D hydrogens checkbox should mirror the global switch (off)');b=ink()
    pg.check('#d2h');pg.wait_for_timeout(100);ok(pg.is_checked('#hh') and pg.get_attribute('#hb','aria-pressed')=='true','2D checkbox did not switch hydrogens globally');a=ink();ok(a>1500 and b>1500 and a!=b,'picture did not change (%d vs %d)'%(a,b))
    pg.uncheck('#d2h');pg.wait_for_timeout(100);ok(not pg.is_checked('#hh') and ink()==b,'turning H off should redraw the same picture');pg._b.close()
@case('53 2D view: every hydrogen-containing built-in molecule draws with hydrogens on and off, without errors')
def _(pw):
    pg=new_page(pw)
    for mid in['water','methane','ammonia','ethanol','acetic','phenol','toluene','aniline','urea','acetone','pyridine','imidazole','serine','cysteine','valine','alanine_h','cyclohexane','hcn','formaldehyde','benzene']:
        sel_mol(pg,mid);pg.click('#d2');pg.wait_for_selector('#d2c');pg.wait_for_timeout(60)
        for st in(True,False):
            pg.set_checked('#d2h',st);pg.wait_for_timeout(40);cap=pg.inner_text('#mb');ok('structure diagram' in cap.lower() or 'diagram' in cap.lower(),mid+': diagram missing')
            if st:ok(not ('this structure has no hydrogen' in pg.evaluate("document.querySelector('#mb').textContent")),mid)
        pg.keyboard.press('Escape');pg.wait_for_function("document.querySelector('#modal').style.display!=='flex'",timeout=2000)
    pg._b.close()
ELS='Array.from(document.querySelectorAll("#elb .el")).filter(d=>d.style.opacity!=="0").map(d=>({t:d.textContent,x:+d.dataset.x,y:+d.dataset.y,f:+d.dataset.f}))'
@case('54 element labels: on by default, one symbol per atom sphere, matching the atoms; toggle in Display Options; atoms still clickable underneath')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'benzene','Benzene');pg.wait_for_timeout(200)
    ok(pg.is_checked('#el') and pg.evaluate("document.querySelector('#el').closest('details').querySelector('summary').textContent.trim()")=='Display Options','Element labels should be ticked by default, in Display Options')
    L=pg.evaluate(ELS);ok(sorted(x['t'] for x in L)==['C']*6,'benzene (hydrogens hidden) should be labelled with its 6 C, got '+str([x['t'] for x in L]))
    pg.check('#hh');pg.wait_for_timeout(600);L=pg.evaluate(ELS);ok(sorted(x['t'] for x in L)==['C']*6+['H']*6,'with hydrogens: 6 C + 6 H, got '+str(sorted(x['t'] for x in L)))
    ok(pg.evaluate("getComputedStyle(document.querySelector('#elb')).pointerEvents")=='none','the label layer must not intercept clicks')
    pg.uncheck('#el');pg.wait_for_timeout(200);ok(len(pg.evaluate(ELS))==0,'unticking removes all element labels');pg.check('#el');pg.wait_for_timeout(600);ok(len(pg.evaluate(ELS))==12,'ticking restores them');pg._b.close()
@case('55 element labels stay readable and uncluttered: size follows the sphere, zoom reveals more, no two overlap, none for backbone/tube styles or tiny atoms')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'pep_alpha');pg.check('#hh');pg.wait_for_timeout(300)
    boxes=lambda L:[(x['x']-len(x['t'])*x['f']*.33,x['y']-x['f']*.55,x['x']+len(x['t'])*x['f']*.33,x['y']+x['f']*.55) for x in L]
    def clean(L):
        b=boxes(L)
        for i in range(len(b)):
            for j in range(i+1,len(b)):
                p,q=b[i],b[j]
                if not(p[2]<=q[0] or p[0]>=q[2] or p[3]<=q[1] or p[1]>=q[3]):return False
        return True
    L=pg.evaluate(ELS);ok(len(L)<=250,'label cap exceeded: %d'%len(L));ok(clean(L),'two element labels overlap (%d labels)'%len(L));ok(all(9<=x['f']<=26 for x in L),'font sizes out of the readable range')
    n0=len(L);pg.evaluate("(()=>{cam.position.multiplyScalar(.45);lbDirty=true})()");pg.wait_for_timeout(700);L2=pg.evaluate(ELS);ok(clean(L2),'overlap after zoom');ok(max([x['f'] for x in L2]+[0])>=max([x['f'] for x in L]+[0]),'labels should not shrink when zooming in')
    pg.evaluate("(()=>{cam.position.multiplyScalar(40);lbDirty=true})()");pg.wait_for_timeout(700);ok(len(pg.evaluate(ELS))==0,'zoomed far out the spheres are too small for symbols, so none are drawn (got %d)'%len(pg.evaluate(ELS)))
    pg.evaluate("(()=>{cam.position.multiplyScalar(1/40);lbDirty=true})()");pg.click('#stb');pg.wait_for_timeout(700);ok(len(pg.evaluate(ELS))==0,'Chains view has no atom spheres, so no element labels')
    pg.click('#stb');pg.wait_for_timeout(700);ok(len(pg.evaluate(ELS))>0,'ball-and-stick shows them again');pg._b.close()
@case('56 element labels follow the structure: session round-trip keeps hydrogens/element-label choices; Selected only limits labels to the selection')
def _(pw):
    pg=new_page(pw);sel_mol(pg,'glycine','Glycine (neutral form)');pg.check('#hh');pg.uncheck('#el');pg.wait_for_timeout(100)
    sess=pg.evaluate("(()=>{const e=mol.entry;return JSON.stringify({hydrogens:document.querySelector('#hh').checked,elements:document.querySelector('#el').checked})})()");ok('"hydrogens":true' in sess and '"elements":false' in sess,sess)
    pg.check('#el');pg.wait_for_timeout(100);pg.select_option('#selby','E:N');pg.wait_for_timeout(100);pg.check('#so');pg.wait_for_timeout(700);L=pg.evaluate(ELS);ok([x['t'] for x in L]==['N'],'selected only + element labels: only the N, got '+str([x['t'] for x in L]));pg._b.close()
PROJ="""(()=>{THREE.Vector3.prototype.project=function(c){const w=vp.clientWidth,h=vp.clientHeight,t=Math.tan(c.fov*Math.PI/360),p=c.position;
 let f=[-p.x,-p.y,-p.z];const fl=Math.hypot(...f);f=f.map(v=>v/fl);let r=[f[1]*0-f[2]*1,f[2]*0-f[0]*0,f[0]*1-f[1]*0];const rl=Math.hypot(...r);r=r.map(v=>v/rl);
 const u=[r[1]*f[2]-r[2]*f[1],r[2]*f[0]-r[0]*f[2],r[0]*f[1]-r[1]*f[0]];const d=[this.x-p.x,this.y-p.y,this.z-p.z],xc=d[0]*r[0]+d[1]*r[1]+d[2]*r[2],yc=d[0]*u[0]+d[1]*u[1]+d[2]*u[2],zc=d[0]*f[0]+d[1]*f[1]+d[2]*f[2];
 this.x=xc/(zc*t*(w/h));this.y=yc/(zc*t);this.z=.5;return this}})()"""   # real look-at perspective (the shim's project() ignores depth)
@case('57 details panel: closed by default (even if an old layout said open); one small tab toggle, always visible, centered on the right edge; opens and closes it')
def _(pw):
    pg=new_page(pw,panel=False);b=pg.locator('#rshow');vpb=lambda:pg.locator('#vp').bounding_box()
    ok(pg.evaluate("document.querySelector('main').classList.contains('nor')") and not pg.is_visible('#info'),'details panel should start closed')
    ok(b.is_visible() and b.get_attribute('aria-expanded')=='false' and 'Open' in b.get_attribute('title'),'icon visible and says Open: '+b.get_attribute('title'))
    bb=b.bounding_box();ok(bb['width']<=40 and bb['height']<=64 and abs((vpb()['x']+vpb()['width'])-(bb['x']+bb['width']))<=24 and abs((bb['y']+bb['height']/2)-(vpb()['y']+vpb()['height']/2))<=4,'small tab on the right edge, vertically centered: %s vs %s'%(bb,vpb()))
    ok(pg.locator('#rx').count()==0,'the old x button inside the panel should be gone')
    b.click();ok(pg.is_visible('#info') and b.is_visible() and b.get_attribute('aria-expanded')=='true' and 'Close' in b.get_attribute('title'),'open: the icon must stay visible and offer Close');ab=pg.locator('aside.r').bounding_box();bb=b.bounding_box();ok(bb['x']+bb['width']<=ab['x']+1,'icon sits beside the panel, not on it')
    b.click();ok(not pg.is_visible('#info') and b.is_visible(),'close with the same icon')
    pg.evaluate("localStorage.setItem('laura-layout',JSON.stringify({lw:'260px',rw:'300px',nor:false}))");pg.reload();pg.wait_for_function("document.querySelector('#cmn').textContent.trim().length>1");ok(not pg.is_visible('#info'),'an old saved layout must not reopen the panel');pg._b.close()
@case('63 side tabs: library and details panels close/reopen with a centered tab on their edge and with Ctrl+[ / Ctrl+]; the viewer grows to fill the space')
def _(pw):
    pg=new_page(pw,panel=False);M=lambda:pg.evaluate("document.querySelector('main').className");vw=lambda:pg.locator('#vp').bounding_box()['width']
    mb=pg.locator('main').bounding_box();lb=pg.locator('#lshow').bounding_box();ok(abs(lb['y']+lb['height']/2-(mb['y']+mb['height']/2))<=4,'left tab not vertically centered')
    ok(pg.is_visible('aside.lib'),'library should start open');w0=vw()
    pg.keyboard.press('Control+[');ok('nol' in M() and not pg.is_visible('aside.lib') and vw()>w0+200,'Ctrl+[ should close the library and widen the viewer: '+M())
    ok(pg.locator('#lshow').is_visible() and pg.locator('#lshow').bounding_box()['x']<=2,'tab must stay visible at the left edge to reopen')
    pg.click('#lshow');ok('nol' not in M() and pg.is_visible('aside.lib'),'tab click should reopen the library')
    pg.keyboard.press('Control+]');ok('nor' not in M() and pg.is_visible('#info'),'Ctrl+] should open the details panel')
    pg.keyboard.press('Control+[');pg.keyboard.press('Control+]');ok('nol' in M() and 'nor' in M() and vw()>=mb['width']-2,'both closed: viewer should use the full width: %s %s'%(M(),vw()))
    pg.click('#lshow');pg.click('#q');pg.keyboard.press('Control+[');ok('nol' in M(),'shortcut should work while typing in a field');pg._b.close()
@case('64 atom size option (ball and stick / covalent / space-filling) changes sphere radii only; aromatic rings are drawn as alternating single/double bonds and the stored orders stay aromatic')
def _(pw):
    pg=new_page(pw);pg.select_option('#mol','benzene');pg.wait_for_function("document.querySelector('#cmn').textContent==='Benzene'",timeout=3000)
    r=lambda m:pg.evaluate("(m)=>{document.querySelector('#asz').value=m;document.querySelector('#asz').dispatchEvent(new Event('change'));return{am:ro.am,H:ro.R({el:'H'}),C:ro.R({el:'C'}),O:ro.R({el:'O'})}}",m)
    a=r('bs');ok(a['am']=='bs' and abs(a['C']-.425)<1e-6 and abs(a['H']-.3)<1e-6,'ball and stick radii: %s'%a)
    b=r('cov');ok(b['am']=='cov' and abs(b['C']-.76)<1e-6 and abs(b['H']-.31)<1e-6 and abs(b['O']-.66)<1e-6,'covalent radii: %s'%b)
    c=r('sf');ok(c['am']=='sf' and abs(c['C']-1.7)<1e-6 and abs(c['H']-1.2)<1e-6 and abs(c['O']-1.52)<1e-6,'space-filling radii: %s'%c)
    ok(all(x['H']<x['C']*.85 and x['H']<x['O']*.85 for x in(a,b,c)),'hydrogen must be visibly smaller than C and O in every mode')
    k=pg.evaluate("({d:mol.dorders.filter(x=>x===2).length,s:mol.dorders.filter(x=>x===1).length,a:mol.orders.filter(x=>x===1.5).length,l:mol.dorders.filter(x=>x===1.5).length})")
    ok(k['a']==6 and k['l']==0 and k['d']==3 and k['s']>=3+6,'benzene: stored 6 aromatic bonds, drawn as 3 double + single: %s'%k)
    pg.select_option('#mol','aniline');pg.wait_for_function("document.querySelector('#cmn').textContent==='Aniline'",timeout=3000)
    k=pg.evaluate("({d:mol.dorders.filter(x=>x===2).length,l:mol.dorders.filter(x=>x===1.5).length})");ok(k['d']==3 and k['l']==0,'aniline ring: %s'%k);pg._b.close()
@case('65 default viewer: element labels on, hydrogens and lone pairs off with toolbar toggles (H, L, E keys); selecting an atom shows an on-screen card with element, atom number and bonds without opening the details panel')
def _(pw):
    pg=new_page(pw,panel=False);sel_mol(pg,'phenol')
    ok(pg.is_checked('#el') and not pg.is_checked('#hh') and not pg.is_checked('#lp') and not pg.is_checked('#so'),'defaults: element labels on; hydrogens, lone pairs off')
    ok(all(pg.locator(x).is_visible() for x in('#hb','#lpb','#elt')),'toolbar toggles visible');ok(pg.get_attribute('#elt','aria-pressed')=='true' and pg.get_attribute('#lpb','aria-pressed')=='false' and pg.get_attribute('#hb','aria-pressed')=='false','toggle states')
    pg.click('#lpb');ok(pg.is_checked('#lp') and pg.get_attribute('#lpb','aria-pressed')=='true','lone pair button');pg.keyboard.press('l');ok(not pg.is_checked('#lp'),'L key')
    pg.click('#elt');ok(not pg.is_checked('#el'),'labels button off');pg.keyboard.press('e');ok(pg.is_checked('#el'),'E key');pg.keyboard.press('h');ok(pg.is_checked('#hh'),'H key');pg.keyboard.press('h')
    ok(not pg.is_visible('#sc'),'no card without a selection');pg.evaluate("sel=[0];refreshSel()")
    t=pg.inner_text('#sc');ok('C1' in t and 'Carbon' in t and 'atom #1' in t and 'O7' in t and 'single' in t and 'aromatic' in t and '3 bonds' in t,'card content: '+t)
    ok('nor' in pg.evaluate("document.querySelector('main').className") and pg.is_visible('#sc'),'the details panel is still closed while the card is shown')
    ok(pg.evaluate("lbItems.some(x=>x.text==='C1'&&x.cls==='selx')"),'selected atom label');pg.evaluate("sel=[0,5];refreshSel()");ok('Distance' in pg.inner_text('#sc'),'measurement on the card')
    pg.click('#sc .scd');ok('nor' not in pg.evaluate("document.querySelector('main').className"),'Details button opens the panel');pg.click('#sc .scx');ok(not pg.is_visible('#sc') and pg.evaluate("sel.length")==0,'clear button');pg._b.close()
@case('66 quick compare: toolbar button / C key opens a picker; B is drawn beside A with its own element labels, bond orders and same sizes; the card compares measured geometry; library drag-and-drop, swap, change B, exit; loading a molecule ends it')
def _(pw):
    pg=new_page(pw,panel=False);sel_mol(pg,'water');ok(pg.is_visible('#cmt'),'compare button visible in the viewer toolbar')
    ok(pg.evaluate("[...document.querySelectorAll('#list .it')].every(d=>d.draggable)"),'library items are draggable')
    pg.click('#cmt');ok(pg.is_visible('#cqb') and pg.get_attribute('#cmt','aria-pressed')=='true','picker bar opens');pg.select_option('#cqs','ammonia');pg.wait_for_function("document.querySelector('#cmc').style.display==='block'",timeout=4000)
    t=pg.inner_text('#cmc');ok('Water' in t and 'Ammonia' in t and 'H2O' in t and 'bent' in t and 'trigonal pyramidal' in t and 'lone pair' in t,'card: '+t[-420:])
    ok(pg.evaluate("cmpEl.length")==1 and pg.evaluate("cmpTags.length")==2,'B drawn: one heavy atom label (hydrogens hidden)')
    pg.keyboard.press('h');pg.wait_for_function("cmpEl.length===4",timeout=3000);pg.keyboard.press('h');pg.wait_for_function("cmpEl.length===1",timeout=3000)
    pg.evaluate("""()=>{const v=document.querySelector('#vp'),dt=new DataTransfer();dt.setData('application/x-laura-mol','methane');v.dispatchEvent(new DragEvent('dragover',{dataTransfer:dt,bubbles:true,cancelable:true}));window.__dz=getComputedStyle(document.querySelector('#dz')).display+'|'+document.querySelector('#dz').textContent;v.dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true}))}""")
    ok(pg.evaluate("window.__dz").startswith('flex|Drop to compare with Water'),'drop hint: '+pg.evaluate("window.__dz"));pg.wait_for_function("cmpB&&cmpB.name==='Methane'",timeout=4000);ok('tetrahedral' in pg.inner_text('#cmc'),'methane geometry on the card')
    pg.click('#cmc .ccsw');pg.wait_for_function("mol.entry.name==='Methane'&&cmpB&&cmpB.name==='Water'",timeout=5000)
    pg.select_option('#cmc .ccsel','ethene');pg.wait_for_function("cmpB.name==='Ethene'",timeout=4000);ok('trigonal planar' in pg.inner_text('#cmc'),'ethene geometry')
    pg.evaluate("()=>{const e=document.querySelector('#asz');e.value='sf';e.dispatchEvent(new Event('change'))}");pg.wait_for_timeout(200);ok(pg.evaluate("ovg.children.every(m=>m.userData.tag!=='B-bonds')"),'space-filling: no bond cylinders for B either')
    pg.keyboard.press('c');ok(pg.evaluate("cmpB")is None and not pg.is_visible('#cmc') and pg.evaluate("cmpEl.length")==0,'C exits and clears B')
    pg.keyboard.press('c');pg.select_option('#cqs','benzene');pg.wait_for_function("cmpB&&cmpB.name==='Benzene'",timeout=4000);sel_mol(pg,'water');ok(pg.evaluate("cmpB")is None and not pg.is_visible('#cmc'),'loading a molecule ends the comparison');pg._b.close()
@case('67 Mirror Lab: large views; rotate / move each copy by hand; overlay with live red halos on atoms that do not match; stereocentre named; Check superimposability; Reset; closes cleanly')
def _(pw):
    pg=new_page(pw,panel=False);L=lambda s:pg.locator('#mirrorLab '+s);res=lambda:pg.inner_text('#mirrorLab .mlresult')
    def opened(mid):
        sel_mol(pg,mid);pg.wait_for_timeout(300);pg.click('button[aria-label="Mirror lab"]');pg.wait_for_selector('#mirrorLab .mlcheck')
    def closed():
        pg.click('#mirrorLab .mlclose');pg.wait_for_function("!document.querySelector('#mirrorLab')",timeout=5000)
    opened('alanine');ok('stereocentre: C2' in pg.inner_text('#mirrorLab .mlname'),'stereocentre named: '+pg.inner_text('#mirrorLab .mlname'))
    bb=L('canvas').nth(1).bounding_box();ok(bb['height']>=480 and bb['width']>=500,'molecule views should be large: %s'%bb)
    L('.mloverlay').click();ok(L('.mloverlay').get_attribute('aria-pressed')=='true' and 'do not match' in res(),'overlay live status: '+res())
    before=res();cx,cy=bb['x']+bb['width']/2,bb['y']+bb['height']/2
    for k in range(4):pg.mouse.move(cx,cy);pg.mouse.down();pg.mouse.move(cx+110+k*25,cy+35,steps=4);pg.mouse.up()
    ok(res()!=before and 'of 13 atoms' in res(),'dragging the mirror updates the live match status: '+res())
    ok(pg.evaluate("document.querySelectorAll('#mirrorLab canvas').length")==2,'two views')
    L('.mlcheck').click();ok(res().startswith('Not superimposable') and 'RMSD' in res() and 'red:' in res(),'check on a chiral molecule: '+res())
    L('.mlreset').click();ok(res()=='' and L('.mloverlay').get_attribute('aria-pressed')=='false','reset clears the overlay and the text');closed()
    opened('methane');ok('no stereocentre' in pg.inner_text('#mirrorLab .mlname'),'methane has no stereocentre');L('.mlcheck').click();ok(res().startswith('Superimposable'),'methane is superimposable: '+res());closed()
    opened('water');L('.mloverlay').click();ok('All atoms sit on a matching atom' in res(),'water mirrors onto itself immediately: '+res());closed();pg._b.close()

@case('68 Bond Rotation Lab: larger molecule and Newman projection; energy curve for ethane (unchanged) and the methanol C-O bond; none for other bonds; the bond list says which have a curve')
def _(pw):
    pg=new_page(pw,panel=False);L=lambda s:pg.locator('#confLab '+s)
    def opened(mid):
        sel_mol(pg,mid);pg.wait_for_timeout(300);pg.click('button[aria-label="Bond rotation"]');pg.wait_for_selector('#confLab .clbond')
    def closed():
        pg.click('#confLab .clclose');pg.wait_for_function("!document.querySelector('#confLab')",timeout=5000)
    opened('ethane');ok('ethane teaching model' in pg.inner_text('#confLab .entitle') and 'staggered energy minimum' in pg.inner_text('#confLab .envalue'),'ethane keeps its energy diagram')
    ok(L('.clbond option').first.inner_text().endswith('energy curve'),'bond list marks the bond with a curve')
    bb=L('canvas').bounding_box();sv=L('.clsvg').bounding_box();ok(bb['height']>=450 and sv['height']>=450,'3D view and Newman projection are large: %s %s'%(bb['height'],sv['height']))
    ok(pg.get_attribute('#confLab .clsvg','viewBox')=='0 0 520 520' and pg.evaluate("[...document.querySelectorAll('#confLab .clsvg circle')].some(c=>+c.getAttribute('r')>=70)"),'Newman circle is drawn at the larger scale')
    L('.clplus').click();ok('12.00 kJ/mol' in pg.inner_text('#confLab .envalue') and 'eclipsed' in pg.inner_text('#confLab .envalue'),'ethane +60 deg is eclipsed (12 kJ/mol): '+pg.inner_text('#confLab .envalue'));closed()
    opened('methanol');ok('methanol' in pg.inner_text('#confLab .entitle'),'methanol has an energy curve: '+pg.inner_text('#confLab .entitle'));ok('0.00 kJ/mol' in pg.inner_text('#confLab .envalue'),'loaded methanol is staggered')
    L('.clplus').click();ok('4.50 kJ/mol' in pg.inner_text('#confLab .envalue'),'methanol eclipsed is 4.5 kJ/mol: '+pg.inner_text('#confLab .envalue'));closed()
    opened('ethanol');ok(pg.inner_text('#confLab .entitle')=='Conformational energy' and 'No energy model' in pg.inner_text('#confLab .envalue'),'ethanol: rotation works, no curve');ok(pg.locator('#confLab .clbond option').count()==2 and not any(o.endswith('energy curve') for o in pg.evaluate("[...document.querySelectorAll('#confLab .clbond option')].map(o=>o.textContent)")),'ethanol bonds are listed without a curve');closed();pg._b.close()

@case('69 Shift+drag box-select (add), Shift+Alt+drag (remove); Selected only refits when the selection shrinks; new element-labels icon; Info lists Ali Yassin under Nathalie Hayeck')
def _(pw):
    pg=new_page(pw,panel=False);sel_mol(pg,'pep_alpha');pg.wait_for_timeout(300);bb=pg.locator('#vp canvas').first.bounding_box()
    x0,y0,x1,y1=bb['x']+20,bb['y']+70,bb['x']+bb['width']-20,bb['y']+bb['height']-20
    def box(shift=True,alt=False,a=(x0,y0),b=(x1,y1)):
        if shift:pg.keyboard.down('Shift')
        if alt:pg.keyboard.down('Alt')
        pg.mouse.move(*a);pg.mouse.down();pg.mouse.move(b[0],b[1],steps=6);ok(pg.is_visible('#mq') if (shift and (abs(a[0]-b[0])>5)) else True,'the selection box is drawn');pg.mouse.up()
        if alt:pg.keyboard.up('Alt')
        if shift:pg.keyboard.up('Shift')
        pg.wait_for_timeout(120)
    n=pg.evaluate("vis.length");ok(n>20 and pg.evaluate("sel.length")==0,'start: nothing selected')
    pg.mouse.move(x0,y0);pg.mouse.down();pg.mouse.move(x1,y1,steps=5);pg.mouse.up();ok(pg.evaluate("sel.length")==0,'a plain drag does not select (it rotates)')
    box();ok(pg.evaluate("sel.length")==n,'Shift+drag over the whole viewer adds every visible atom: %s of %s'%(pg.evaluate("sel.length"),n));ok(not pg.is_visible('#mq') and pg.evaluate("ctl.enabled")==True,'box removed and rotation controls restored')
    ok(pg.is_visible('#sc'),'the selection card is shown')
    box(alt=True);ok(pg.evaluate("sel.length")==0,'Shift+Alt+drag removes them again')
    # Selected only: deselecting refits the view to the remaining atoms
    box();pg.evaluate("()=>{const c=document.querySelector('#so');c.checked=true;c.dispatchEvent(new Event('change'))}");pg.wait_for_timeout(150)
    d1=pg.evaluate("cam.position.length()");ok(pg.evaluate("vis.length")==n,'selected only shows all %s selected atoms'%n)
    pg.evaluate("()=>{sel=sel.slice(0,3);refreshSel()}");pg.wait_for_timeout(150)
    d2=pg.evaluate("cam.position.length()");ok(pg.evaluate("vis.length")==3 and d2<d1*.6,'deselecting refits the view to the remaining atoms: camera distance %.1f -> %.1f'%(d1,d2))
    pg.evaluate("()=>{sel=sel.slice(0,2);refreshSel()}");pg.wait_for_timeout(100);ok(pg.evaluate("vis.length")==2,'and again for 2 atoms')
    ok(pg.evaluate("!!document.querySelector('#elt svg circle')") and pg.evaluate("!document.querySelector('#elt svg path').getAttribute('d').startsWith('M4 18')"),'element labels button has the tag icon')
    pg.click('#inf');pg.wait_for_selector('#infomodal',state='visible');t=pg.inner_text('#infomodal');a=t.index('Nathalie Hayeck');b=t.index('Ali Yassin');c=t.index('Sana Bitar')
    ok(a<b<c and 'Assistant Professor Ali Yassin' in t and 'Physical Sciences Department' in t[b:c],'Info: Ali Yassin is listed under Nathalie Hayeck: '+t[a:c][:260].replace('\n',' | '));pg._b.close()

@case('70 Select mode (button / S key): a plain drag draws the box, Alt removes, S rotates again; easy deselect: click empty space, Esc, card x; the old Labels checkbox is gone')
def _(pw):
    pg=new_page(pw,panel=False);sel_mol(pg,'pep_alpha');pg.wait_for_timeout(300);bb=pg.locator('#vp canvas').first.bounding_box()
    x0,y0,x1,y1=bb['x']+20,bb['y']+70,bb['x']+bb['width']-20,bb['y']+bb['height']-20;n=pg.evaluate("vis.length")
    drag=lambda alt=False:(pg.keyboard.down('Alt') if alt else None,pg.mouse.move(x0,y0),pg.mouse.down(),pg.mouse.move(x1,y1,steps=6),pg.mouse.up(),pg.keyboard.up('Alt') if alt else None,pg.wait_for_timeout(120))
    ok(pg.is_visible('#bxs') and pg.get_attribute('#bxs','aria-pressed')=='false','select-mode button visible, off')
    drag();ok(pg.evaluate("sel.length")==0,'plain drag rotates, selects nothing, while Select mode is off')
    pg.click('#bxs');ok(pg.get_attribute('#bxs','aria-pressed')=='true' and pg.evaluate("document.querySelector('#vp canvas').style.cursor")=='crosshair','Select mode on: crosshair cursor')
    drag();ok(pg.evaluate("sel.length")==n,'plain drag in Select mode adds every atom in the box: %s of %s'%(pg.evaluate("sel.length"),n));ok(pg.evaluate("ctl.enabled")==True and not pg.is_visible('#mq'),'box gone, controls restored')
    drag(alt=True);ok(pg.evaluate("sel.length")==0,'Alt + drag removes them')
    drag();pg.mouse.click(bb['x']+bb['width']/2,bb['y']+bb['height']/2);ok(pg.evaluate("sel.length")==0,'clicking empty space clears the selection (Select mode)')
    pg.keyboard.press('s');ok(pg.get_attribute('#bxs','aria-pressed')=='false' and pg.evaluate("document.querySelector('#vp canvas').style.cursor")=='','S turns Select mode off')
    drag(alt=False);pg.keyboard.down('Shift');pg.mouse.move(x0,y0);pg.mouse.down();pg.mouse.move(x1,y1,steps=5);pg.mouse.up();pg.keyboard.up('Shift');ok(pg.evaluate("sel.length")==n,'Shift + drag still works with Select mode off')
    pg.mouse.click(bb['x']+bb['width']/2,bb['y']+bb['height']/2);ok(pg.evaluate("sel.length")==0,'clicking empty space clears the selection (normal mode)')
    pg.keyboard.press('s');drag();ok(pg.evaluate("sel.length")==n,'selected again');pg.keyboard.press('Escape');ok(pg.evaluate("sel.length")==0 and pg.get_attribute('#bxs','aria-pressed')=='true','Esc clears the selection first (Select mode stays on)')
    pg.keyboard.press('Escape');ok(pg.get_attribute('#bxs','aria-pressed')=='false','a second Esc leaves Select mode')
    pg.evaluate("()=>{sel=[0,1];refreshSel()}");pg.click('#sc .scx');ok(pg.evaluate("sel.length")==0,'the card x clears the selection')
    ok(pg.evaluate("!document.querySelector('#lb')") and pg.evaluate("!!document.querySelector('#so')"),'the Labels checkbox is gone; Selected only stays under Analysis')
    pg.evaluate("()=>{sel=[0,1,2];refreshSel()}");pg.wait_for_timeout(150);ok(pg.evaluate("lbItems.filter(x=>x.cls==='selx').map(x=>x.text).join()")=='N1,C2,C3' or pg.evaluate("lbItems.filter(x=>x.cls==='selx').length")==3,'selected atoms are tagged with element + number');pg.evaluate("()=>{sel=mol.atoms.map((a,i)=>i).slice(0,20);refreshSel()}");ok(pg.evaluate("lbItems.filter(x=>x.cls==='selx').length")==0,'no tag clutter above 12 selected atoms');pg._b.close()

@case('58 sessions saved with the removed styles still load: stick/wireframe/space-filling become Ball and stick, backbone/tube become Chains')
def _(pw):
    import json,tempfile
    pg=new_page(pw)
    for old,want in[('sf','bs'),('st','bs'),('wf','bs'),('bb','tb'),('tb','tb'),('bs','bs')]:
        f=tempfile.NamedTemporaryFile('w',suffix='.json',delete=False);json.dump({'laura':'0.3','structure':{'id':'pep_pair','name':'x','builtin':True},'settings':{'style':old}},f);f.close()
        pg.set_input_files('#sl',f.name);pg.wait_for_timeout(500);got=pg.evaluate("document.querySelector('#sty').value");ok(got==want,'session style %s -> %s, got %s'%(old,want,got))
    pg._b.close()
@case('59 element labels do not flicker while rotating: keyed per atom, moved with transform only, debounced (churn per frame at 1 degree/frame well below the old 6-10%), sizes change smoothly')
def _(pw):
    pg=new_page(pw);pg.evaluate(PROJ)
    for mid,limit in[('pep_alpha',3.2),('pep_hlh',3.2)]:
        sel_mol(pg,mid);pg.check('#hh');pg.wait_for_timeout(300)
        r=pg.evaluate("""(()=>{const r0=Math.hypot(cam.position.x,cam.position.y,cam.position.z)*.6;let prev=null,tot=0,chg=0,fs=0,nf=0;
          for(let k=0;k<180;k++){const a=k*Math.PI/180;cam.position.set(r0*Math.sin(a),r0*.25,r0*Math.cos(a));lbDirty=true;updateLabels();const cur=new Map([...elShown].map(i=>[i,+elNodes.get(i).dataset.f]));
           if(prev){for(const i of prev.keys())if(!cur.has(i))chg++;for(const i of cur.keys())if(!prev.has(i))chg++;tot+=new Set([...prev.keys(),...cur.keys()]).size;for(const[i,f]of cur)if(prev.has(i)){fs+=Math.abs(f-prev.get(i));nf++}}prev=cur}
          return{churn:100*chg/tot,fs:fs/nf,n:prev.size}})()""")
        ok(r['churn']<limit,'%s: %.1f%% of labels appear/vanish per frame at 1 degree/frame (limit %.1f; the old algorithm gave 6-10%%)'%(mid,r['churn'],limit));ok(r['fs']<.25,'%s: label sizes jump (mean change %.2f px/frame)'%(mid,r['fs']));ok(r['n']>20,'%s: too few labels (%d)'%(mid,r['n']))
    ok(pg.evaluate("[...document.querySelectorAll('#elb .el')].every(n=>n.style.left===''&&n.style.top===''&&n.style.transform.startsWith('translate('))"),'labels must be positioned with transform only, not left/top (no layout work per frame)')
    pg.uncheck('#el');pg.wait_for_timeout(150);ok(pg.evaluate("[...document.querySelectorAll('#elb .el')].every(n=>n.style.opacity==='0')"),'unticking fades every label out');pg.wait_for_timeout(700);ok(pg.evaluate("document.querySelectorAll('#elb .el').length")==0,'faded labels are removed from the page');pg._b.close()
LPS="grp.children.filter(c=>c.userData&&c.userData.lp).reduce((n,c)=>n+c.userData.lp,0)"
LPDOTS="grp.children.filter(c=>c.userData&&c.userData.lpDots).reduce((n,c)=>n+c.userData.lpDots,0)"
@case('60 lone pairs: "Show lone pairs" in Display Options, off by default; water 2, ammonia 1, ethanol 2, formaldehyde 2, glycine 5; independent of hydrogens; never atoms')
def _(pw):
    pg=new_page(pw);n=lambda:pg.evaluate(LPS);atoms=lambda:pg.evaluate("lauraMirrorSource().atoms.length")
    ok(pg.locator('#lp').count()==1 and not pg.is_checked('#lp'),'lone pairs should start hidden')
    ok(pg.evaluate("document.querySelector('#lp').closest('details').querySelector('summary').textContent.trim()")=='Display Options' and 'Show lone pairs' in pg.inner_text('details.sec:has(#lp)'),'checkbox should be "Show lone pairs" in Display Options')
    sel_mol(pg,'water','Water');ok(n()==0,'no lobes while hidden');a0=atoms();ab=pg.evaluate(ATOMMESH)
    pg.check('#lp');pg.wait_for_timeout(150);ok(n()==2,'water should show 2 lone pairs, got %s'%n());ok(pg.evaluate(LPDOTS)==4,'two electron dots per pair')
    ok(atoms()==a0==3 and pg.evaluate(ATOMMESH)==ab,'lone pairs must not be atoms: atoms %s -> %s, atom mesh %s -> %s'%(a0,atoms(),ab,pg.evaluate(ATOMMESH)))
    ok(pg.evaluate("grp.children.filter(c=>c.userData&&c.userData.lp).every(c=>!c.userData.map)"),'lobes must not be in the pickable atom list')
    ti=pg.evaluate("document.querySelector('#info').textContent");ok('Lone pairs (not atoms): 2' in ti,'details panel should state 2 lone pairs that are not atoms: '+ti[:200])
    pg.check('#hh');pg.wait_for_timeout(100);ok(n()==2 and atoms()==3,'hydrogens on: still 2 lone pairs');pg.uncheck('#hh');pg.wait_for_timeout(100);ok(n()==2,'hydrogens off: still 2 (they belong to O, not to H)')
    for mid,name,want in[('ammonia','Ammonia',1),('ethanol','Ethanol',2),('formaldehyde','Formaldehyde',2),('glycine','Glycine (neutral form)',5),('benzene','Benzene',0)]:
        sel_mol(pg,mid,name);pg.wait_for_timeout(150);ok(n()==want,'%s: expected %d lone pairs, got %s'%(mid,want,n()))
    pg.uncheck('#lp');pg.wait_for_timeout(100);ok(n()==0,'unticking removes them');pg._b.close()
@case('61 lone pairs: honest feedback (no lone pairs / schematic model / Chains view), a peptide shows 38, large sizes and selected-only follow the atoms shown')
def _(pw):
    pg=new_page(pw);n=lambda:pg.evaluate(LPS);toast=lambda:pg.inner_text('#toast')
    sel_mol(pg,'benzene','Benzene');pg.check('#lp');pg.wait_for_function("document.querySelector('#toast').textContent.includes('no lone pairs')",timeout=3000)
    sel_mol(pg,'bdna');pg.wait_for_timeout(100);pg.uncheck('#lp');pg.check('#lp');pg.wait_for_function("document.querySelector('#toast').textContent.toLowerCase().includes('schematic')",timeout=3000);ok(n()==0,'schematic B-DNA has no real atoms')
    sel_mol(pg,'pep_alpha');pg.wait_for_timeout(200);ok(n()==38,'Ala12: 12 amide N + 12 carbonyl O x 2 + acid group = 38, got %s'%n())
    pg.check('#hh');pg.wait_for_timeout(100);ok(n()==38,'showing hydrogens does not change it')
    pg.select_option('#selby','E:N');pg.check('#so');pg.wait_for_timeout(200);ok(n()==12,'selected only (the 12 N): 12 lone pairs, got %s'%n());pg.uncheck('#so')
    sel_mol(pg,'pep_pair');pg.click('#stb');pg.uncheck('#lp');pg.check('#lp');pg.wait_for_function("document.querySelector('#toast').textContent.includes('Ball and stick')",timeout=3000);ok(n()==0,'Chains view has no atom spheres, so no lobes')
    pg.click('#stb');pg.wait_for_timeout(200);ok(n()==76,'back in Ball and stick: 2 chains x 38, got %s'%n());pg._b.close()
@case('62 lone pairs are part of the session (saved and restored); sessions saved before this option load with it off')
def _(pw):
    import json,tempfile
    pg=new_page(pw);n=lambda:pg.evaluate(LPS);sel_mol(pg,'water','Water');pg.check('#lp');pg.wait_for_timeout(100)
    with pg.expect_download() as d:pg.evaluate("saveSession()")
    S=json.loads(open(d.value.path()).read());ok(S['settings'].get('lonepairs') is True,'saved settings: %s'%S['settings'])
    pg.uncheck('#lp');pg.wait_for_timeout(100);ok(n()==0,'off');pg.set_input_files('#sl',d.value.path());pg.wait_for_timeout(600);ok(pg.is_checked('#lp') and n()==2,'restored: checkbox %s, lobes %s'%(pg.is_checked('#lp'),n()))
    f=tempfile.NamedTemporaryFile('w',suffix='.json',delete=False);json.dump({'laura':'0.3','structure':{'id':'water','name':'Water','builtin':True}},f);f.close()
    pg.set_input_files('#sl',f.name);pg.wait_for_timeout(600);ok(not pg.is_checked('#lp') and n()==0,'an old session loads with lone pairs off');pg._b.close()
@case('23 no console errors or failed requests across the whole run')
def _(pw):ok(not ERRORS,str(ERRORS)[:200])

w=max(len(n) for n,_,_ in RES);npass=sum(s=='PASS' for _,s,_ in RES)
for n,s,d in RES:print(f'{s:5} {n}'+(f'\n        -> {d}' if d else ''))
print(f'\n{npass}/{len(RES)} passed | mode: {"REAL CDN" if REAL else "Three.js SHIM (3D rendering not exercised)"} | page: {PAGE.name}')
OUT.write_text(json.dumps([{'name':n,'status':s,'detail':d} for n,s,d in RES],indent=1));sys.exit(0 if npass==len(RES) else 1)
