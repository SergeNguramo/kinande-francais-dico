// Version web : demande le mot de passe, puis déchiffre donnees.bin dans le navigateur.
// Format : sel (16 octets), iv (12), puis AES-256-GCM(gzip(JSON)). Voir scripts/construire_web.py.
{
const ITERATIONS=600000;
const b64=o=>btoa(String.fromCharCode(...new Uint8Array(o)));
const octets=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
const lire=()=>{try{return localStorage.getItem('cle')}catch{return null}};
const garder=v=>{try{v?localStorage.setItem('cle',v):localStorage.removeItem('cle')}catch{}};

async function deriver(motDePasse,sel){
 const brut=new TextEncoder().encode(motDePasse.toLowerCase().replace(/[^a-z0-9]/g,''));
 const base=await crypto.subtle.importKey('raw',brut,'PBKDF2',false,['deriveBits']);
 return crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',salt:sel,iterations:ITERATIONS},base,256);
}
async function ouvrir(cle,f){
 const k=await crypto.subtle.importKey('raw',cle,'AES-GCM',false,['decrypt']);
 const gz=await crypto.subtle.decrypt({name:'AES-GCM',iv:f.slice(16,28)},k,f.slice(28));
 return JSON.parse(await new Response(new Blob([gz]).stream().pipeThrough(new DecompressionStream('gzip'))).text());
}
function demander(f){
 return new Promise(fini=>{
  const p=document.createElement('div');
  p.id='porte';
  p.innerHTML=`<style>#porte{position:fixed;inset:0;background:var(--band);color:var(--bandink);display:grid;place-content:center;padding:20px;overflow:auto}
#porte form{display:grid;gap:14px;width:min(360px,calc(100vw - 40px))}#porte h1,#porte p{margin:0}#porte img{width:88px;height:88px}
#porte input[type=password]{width:100%;height:50px;padding:0 14px;border:2px solid var(--bandink);border-radius:8px;background:var(--field);color:var(--ink)}
#porte label.c{display:flex;gap:10px;align-items:center;min-height:44px}#porte label.c input{width:22px;height:22px}
#porte button{min-height:50px;border-radius:8px;background:var(--bandink);color:var(--band);font-weight:700;text-align:center}</style>
<form><img src="icone-192.png" alt=""><h1>Dictionnaire kinande</h1><p>Accès privé</p>
<label for="mdp">Mot de passe</label><input id="mdp" type="password" autocomplete="current-password" autocapitalize="off" required>
<label class="c"><input id="retenir" type="checkbox" checked>Rester connecté sur cet appareil</label>
<button>Ouvrir</button><p id="etat" role="status"></p></form>`;
  document.body.append(p);
  const $=s=>p.querySelector(s);
  $('form').onsubmit=async v=>{
   v.preventDefault();$('button').disabled=true;$('#etat').textContent='Ouverture…';
   try{
    const cle=await deriver($('#mdp').value,f.slice(0,16)),j=await ouvrir(cle,f);
    garder($('#retenir').checked?b64(cle):null);p.remove();fini(j);
   }catch(x){$('#etat').textContent=x.name==='OperationError'?'Mot de passe incorrect.':'Ce navigateur est trop ancien. Mettez-le à jour.';$('button').disabled=false}
  };
  $('#mdp').focus();
 });
}
window.lireDonnees=async()=>{
 if(!window.crypto?.subtle)throw Error('Le site doit être ouvert en https');
 const r=await fetch('donnees.bin');if(!r.ok)throw Error('donnees.bin : '+r.status);
 const f=new Uint8Array(await r.arrayBuffer()),cle=lire();
 if(cle)try{return await ouvrir(octets(cle),f)}catch{garder(null)}
 return demander(f);
};
navigator.serviceWorker?.register('sw.js').catch(()=>{});
}
