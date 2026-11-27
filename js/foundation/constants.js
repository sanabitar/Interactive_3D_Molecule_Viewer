// js/foundation/constants.js: Shared constants and helpers: $ (querySelector), element colours and radii (CPK, VDW, COV), toast(), esc(). Loaded first.
const $=s=>document.querySelector(s);
function maxOf(arr,f,floor=-Infinity){let m=floor;for(const x of arr){const v=f(x);if(v>m)m=v}return m} // no spread: Math.max(...bigArray) overflows the call stack above ~125k items
const CPK={H:0xffffff,C:0x8a8f98,N:0x3050f8,O:0xff2a2a,P:0xff8000,S:0xffd62a,X:0x1fa36b,B:0xffb5b5,F:0x90e050,Cl:0x1ff01f,Br:0xa62929,I:0x940094,Si:0xf0c8a0,Se:0xffa100,Na:0xab5cf2,Mg:0x8aff00,K:0x8f40d4,Ca:0x3dff00,Mn:0x9c7ac7,Fe:0xe06633,Cu:0xc88033,Zn:0x7d80b0};
// Same numbers as src/core/radii.mjs (a test checks they match). vdW: Bondi/Mantina/Alvarez; covalent: Cordero 2008.
const VDW={H:1.2,He:1.4,Li:1.82,Be:1.53,B:1.92,C:1.7,N:1.55,O:1.52,F:1.47,Ne:1.54,Na:2.27,Mg:1.73,Al:1.84,Si:2.1,P:1.8,S:1.8,Cl:1.75,Ar:1.88,K:2.75,Ca:2.31,Mn:2.05,Fe:2.04,Co:2,Ni:1.97,Cu:1.96,Zn:1.39,Se:1.9,Br:1.85,I:1.98,X:1.5},COV={H:.31,He:.28,Li:1.28,Be:.96,B:.84,C:.76,N:.71,O:.66,F:.57,Ne:.58,Na:1.66,Mg:1.41,Al:1.21,Si:1.11,P:1.07,S:1.05,Cl:1.02,Ar:1.06,K:2.03,Ca:1.76,Mn:1.39,Fe:1.32,Co:1.26,Ni:1.24,Cu:1.32,Zn:1.22,Se:1.2,Br:1.2,I:1.39,X:.7};
// Atom size modes: bs = vdW x 0.25 (ball and stick), cov = covalent radii, sf = space-filling (vdW, true scale).
const SIZE_MODES={bs:{k:.25,t:VDW},cov:{k:1,t:COV},sf:{k:1,t:VDW}};
const atomRadiusFn=m=>{const z=SIZE_MODES[m]||SIZE_MODES.bs;return a=>(z.t[a.el]||(z.t===COV?.8:1.7))*z.k};
const vdw=e=>VDW[e]||1.7,cov=e=>COV[e]||.8,cpk=e=>CPK[e]??0xcc66cc;
function toast(m,ms=4500){const t=$('#toast');t.textContent=m;t.style.display='block';clearTimeout(toast.t);toast.t=setTimeout(()=>t.style.display='none',ms)}
const esc=t=>String(t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
