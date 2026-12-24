// Rebuilds tools/map/basemap.js and tools/map/places.js. Only needed after editing places_by_hand.txt.
// Run in this folder: npm install --no-save world-atlas@2 us-atlas@3 all-the-cities@3 topojson-client@3 topojson-simplify@3 && node build.js
const fs=require('fs'),D='',OUT=__dirname+'/../map/';
const tc=require(D+'topojson-client'),ts=require(D+'topojson-simplify'),cities=require(D+'all-the-cities');
const nm=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/ł/g,'l').replace(/\bsaint\b/g,'st').replace(/\bmount\b/g,'mt').replace(/\bfort\b/g,'ft').replace(/[.'’]/g,'').trim();
const EUROPE='AD AL AT BA BE BG BY CH CZ CY DE DK EE ES FI FO FR GI GR HR HU IS IT LI LT LU LV MC MD ME MK MT NL NO PL PT RO RS RU SE SI SK SM UA VA XK'.split(' ');
const F={"01":"AL","04":"AZ","05":"AR","06":"CA","08":"CO","09":"CT","10":"DE","11":"DC","12":"FL","13":"GA","16":"ID","17":"IL","18":"IN","19":"IA","20":"KS","21":"KY","22":"LA","23":"ME","24":"MD","25":"MA","26":"MI","27":"MN","28":"MS","29":"MO","30":"MT","31":"NE","32":"NV","33":"NH","34":"NJ","35":"NM","36":"NY","37":"NC","38":"ND","39":"OH","40":"OK","41":"OR","42":"PA","44":"RI","45":"SC","46":"SD","47":"TN","48":"TX","49":"UT","50":"VT","51":"VA","53":"WA","54":"WV","55":"WI","56":"WY"};
const G={};const put=(r,k,n,la,lo,force)=>{const o=(G[r]??={towns:{},areas:{}})[k];if(force||!o[n])o[n]=[+la.toFixed(3),+lo.toFixed(3)]};
const core=new Set('ME NH VT MA RI CT NY NJ PA DE MD DC VA WV NC SC GA OH KY IN IL MI WI MN IA FL'.split(' '));
cities.sort((a,b)=>b.population-a.population);
for(const c of cities){const[lo,la]=c.loc.coordinates;
 if(c.country==='US'){if(c.population>=(core.has(c.adminCode)?1000:12000))put(c.adminCode,'towns',nm(c.name),la,lo)}
 else if(c.country==='GB'&&c.population>=4000)put(c.adminCode==='NIR'?'IE':'GB','towns',nm(c.name),la,lo);
 else if(c.country==='IE'&&c.population>=2000)put('IE','towns',nm(c.name),la,lo);
 else if(EUROPE.includes(c.country)){if(c.population>=20000)put('EU','towns',nm(c.name),la,lo)}
 else if(c.population>=(c.country==='CA'?5000:50000))put(c.country+'_','towns',nm(c.name),la,lo);
}
const ct=require(D+'us-atlas/counties-10m.json');
// area centroid of the largest ring
const cen=g=>{const P=g.type==='Polygon'?[g.coordinates]:g.coordinates;let best=[0,0,0];for(const p of P){let a=0,x=0,y=0;const r=p[0];for(let i=0;i<r.length-1;i++){const k=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];a+=k;x+=(r[i][0]+r[i+1][0])*k;y+=(r[i][1]+r[i+1][1])*k}if(Math.abs(a)>Math.abs(best[2]))best=[x/(3*a),y/(3*a),a]}return best};
for(const f of tc.feature(ct,ct.objects.counties).features){const st=F[f.id.slice(0,2)];if(!st)continue;const[x,y]=cen(f.geometry);put(st,'areas',nm(f.properties.name),y,x)}
// Connecticut's old counties are gone from current census geography
for(const[n,la,lo]of[['fairfield',41.23,-73.37],['new haven',41.41,-72.93],['new london',41.47,-72.10],['hartford',41.81,-72.73],['litchfield',41.79,-73.24],['middlesex',41.46,-72.54],['tolland',41.85,-72.34],['windham',41.83,-71.99]])put('CT','areas',n,la,lo,1);
const us=require(D+'us-atlas/states-10m.json');const SC={};
for(const f of tc.feature(us,us.objects.states).features){const st=F[f.id];if(!st)continue;const[x,y]=cen(f.geometry);SC[st]=[+y.toFixed(2),+x.toFixed(2)]}
// every other country: its name leads to a region of its own, or to EU, with the country's centre as the fallback point
const wa=require(D+'world-atlas/countries-50m.json'),centre={},LANDS={};
for(const f of tc.feature(wa,wa.objects.countries).features)if(f.geometry)centre[nm(f.properties.name)]=cen(f.geometry);
const EXTRA={GR:['greece'],CZ:['czech republic','czechia','czechoslovakia'],NL:['the netherlands','netherlands','holland'],RU:['russia','soviet union'],TR:['turkey','ottoman empire'],CN:['china'],KR:['korea','south korea'],MM:['burma'],LK:['ceylon'],IR:['persia'],BA:['bosnia'],MK:['macedonia'],RS:['yugoslavia']};
const nameOf=new Intl.DisplayNames(['en'],{type:'region'});
for(const cc of new Set([...EUROPE,...cities.map(c=>c.country)])){if(['US','GB','IE'].includes(cc))continue;
 let n;try{n=nm(nameOf.of(cc))}catch{continue}
 const all=[n,...(EXTRA[cc]||[])],r=EUROPE.includes(cc)?'EU':cc+'_',big=cities.find(c=>c.country===cc);
 const c=all.map(x=>centre[x]).find(Boolean)||(big&&big.loc.coordinates);if(!c)continue;
 if(n==='georgia')continue;                       // the US state wins; write "Tbilisi" and add it by hand
 for(const x of all){LANDS[x]=r;put(r,'areas',x,c[1],c[0])}
}
for(const l of fs.readFileSync(__dirname+'/places_by_hand.txt','utf8').split('\n')){if(!l.trim()||l.startsWith('#'))continue;const[r,n,la,lo]=l.split('|');const a=r.endsWith('*');put(r.replace(/[*_]+$/,m=>m.replace('*','')),a?'areas':'towns',nm(n),+la,+lo,1)}
const pack=o=>Object.entries(o).map(([n,[a,b]])=>n+'|'+a+'|'+b).join('\n');
const gz={};for(const r in G)gz[r]=[pack(G[r].towns),pack(G[r].areas)];
fs.writeFileSync(OUT+'places.js','// Coordinates: GeoNames (CC BY 4.0) towns, US Census county centres, plus villages added by hand.\nwindow.FA_PLACES='+JSON.stringify({g:gz,states:SC,lands:LANDS})+';\n');
// base map
function rings(topo,obj,q,filt){let t=ts.presimplify(topo);t=ts.simplify(t,q);const out=[];for(const f of tc.feature(t,t.objects[obj]).features){if(filt&&!filt(f))continue;const P=f.geometry&&(f.geometry.type==='Polygon'?[f.geometry.coordinates]:f.geometry.coordinates)||[];for(const p of P)for(let r of p){if(r.some((c,i)=>i&&Math.abs(c[0]-r[i-1][0])>180))r=r.map(([x,y])=>[x<0?x+360:x,y]);if(r.length<4)continue;const o=[];let px,py;for(const[x,y]of r){const a=Math.round(x*100),b=Math.round(y*100);if(a!==px||b!==py){o.push(a,b);px=a;py=b}}if(o.length>=8)out.push(o)}}return out}
const B={world:rings(wa,'countries',0.002,f=>f.properties.name!=='United States of America'),us:rings(us,'states',0.0006,f=>F[f.id])};
fs.writeFileSync(OUT+'basemap.js','// Outlines: Natural Earth (public domain) and US Census. Rings of lon,lat x100.\nwindow.FA_BASEMAP='+JSON.stringify(B)+';\n');
