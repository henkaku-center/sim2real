const scope=self.registration.scope;
const prefix=`cup:${scope}:`;
const version=prefix+'5';
const files=['./','./cup.json','./gravity.mjs','./flow.mjs','./view.mjs','./waves.mjs',
  './cup.webmanifest','./icon-192.png','./icon-512.png',
  './particles/','./particles/app.mjs','./particles/liquid.wgsl','./particles/draw.wgsl'];
const urls=new Set(files.map(file=>new URL(file,scope).href));
self.addEventListener('install',event=>{
  event.waitUntil(caches.open(version).then(cache=>cache.addAll(
    [...urls].map(url=>new Request(url,{cache:'reload'})))));
});
self.addEventListener('activate',event=>{
  event.waitUntil((async()=>{
    const keys=await caches.keys();
    await Promise.all(keys.filter(key=>key.startsWith(prefix)&&key!==version).map(key=>caches.delete(key)));
    await self.clients.claim();
  })());
});
self.addEventListener('fetch',event=>{
  if(event.request.method!=='GET')return;
  const key=event.request.mode==='navigate' && new URL(event.request.url).pathname===new URL(scope).pathname
    ?scope:event.request.url;
  if(urls.has(key))event.respondWith(caches.open(version).then(async cache=>
    (await cache.match(key))??fetch(event.request)));
});
