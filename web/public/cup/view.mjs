// Orthographic 3D renderer. Rotate the cup in world space first; orbit the
// observer afterwards so inspection cannot change gravity or the solver.
export function cupView(canvas, d, path) {
  const ctx = canvas.getContext('2d');
  const tau = 2 * Math.PI, facets = 48;
  let yaw = -.24, pitch = .23, drag;
  function orbit(dx, dy) {
    yaw += dx * .012;
    pitch = Math.max(-1.45, Math.min(1.45, pitch + dy * .01));
  }
  canvas.onpointerdown = e => {
    drag = [e.clientX,e.clientY]; canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove = e => {
    if (!drag) return;
    orbit(e.clientX-drag[0], e.clientY-drag[1]); drag = [e.clientX,e.clientY];
  };
  canvas.onpointerup = canvas.onpointercancel = () => { drag = null; };
  canvas.onkeydown = e => {
    const delta = {ArrowLeft:[-8,0],ArrowRight:[8,0],ArrowUp:[0,8],ArrowDown:[0,-8]}[e.key];
    if (delta) { e.preventDefault(); orbit(...delta); }
  };
  const ring = (radius,z) => Array.from({length:facets},(_,i) =>
    [radius*Math.cos(tau*i/facets), radius*Math.sin(tau*i/facets), z]);
  const base = ring(d.baseRadius,0), rim = ring(d.rimRadius,d.height);
  const inner = ring(d.baseRadius-d.wall+(d.rimRadius-d.baseRadius)*d.wall/d.height,d.wall);
  const brim = ring(d.rimRadius-d.wall,d.height);
  const lengths = [0];
  for (let i=1;i<path.length;i++)
    lengths.push(lengths[i-1]+Math.hypot(path[i][0]-path[i-1][0],path[i][1]-path[i-1][1]));
  const mix = (a,b,t) => a.map((v,i)=>v+(b[i]-v)*t);
  const stations=[];
  for(let i=0;i<path.length;i+=1) {
    if(i%3 && i!==path.length-1)continue;
    const a=path[Math.max(0,i-1)],b=path[Math.min(path.length-1,i+1)];
    const direction=Math.atan2(b[1]-a[1],b[0]-a[0]);
    const hoop=Array.from({length:12},(_,j)=>{
      const phi=tau*j/12,k=d.tubeRadius*Math.cos(phi);
      return [path[i][0]-k*Math.sin(direction),d.tubeRadius*Math.sin(phi),path[i][1]+k*Math.cos(direction)];
    });
    stations.push({at:lengths[i],hoop});
  }

  return function draw(degrees,result,stream) {
    const w=canvas.clientWidth, h=canvas.clientHeight, dpi=Math.min(devicePixelRatio,2);
    if (canvas.width!==Math.round(w*dpi) || canvas.height!==Math.round(h*dpi)) {
      canvas.width=Math.round(w*dpi); canvas.height=Math.round(h*dpi);
    }
    ctx.setTransform(dpi,0,0,dpi,0,0);ctx.clearRect(0,0,w,h);
    const scale=Math.min(w/158,h/154), theta=degrees*Math.PI/180;
    const s=Math.sin(theta), c=Math.cos(theta), cy=Math.cos(yaw), sy=Math.sin(yaw);
    const cp=Math.cos(pitch), sp=Math.sin(pitch), faces=[];
    const height=([x,y,z])=>c*z-s*x;
    function project([x,y,z]) {
      const centered=z-d.height/2, wx=x*c+centered*s, wz=centered*c-x*s;
      const depth=wx*sy+y*cy;
      return [w*.5+scale*(wx*cy-y*sy),h*.53-scale*(wz*cp-depth*sp),depth*cp+wz*sp];
    }
    function polygon(vertices,color,outline) {
      if (vertices.length<3) return;
      const pts=vertices.map(project);
      faces.push({pts,color,outline,depth:pts.reduce((a,p)=>a+p[2],0)/pts.length});
    }
    const intersections=[];
    function liquid(poly) {
      const clipped=[];
      for(let i=0;i<poly.length;i++) {
        const a=poly[i],b=poly[(i+1)%poly.length];
        const da=height(a)-result.level,db=height(b)-result.level;
        if (da<=0) clipped.push(a);
        if ((da<0)!==(db<0)) {
          const pt=mix(a,b,da/(da-db));clipped.push(pt);intersections.push(pt);
        }
      }
      polygon(clipped,'rgba(163,79,31,.29)');
    }
    liquid(inner);liquid(brim);
    for(let i=0;i<facets;i++) {
      const j=(i+1)%facets;
      liquid([inner[i],inner[j],brim[j],brim[i]]);
      polygon([base[i],base[j],rim[j],rim[i]],'rgba(160,187,173,.085)');
    }
    // Looking along the surface normal, its in-plane axes are y and (c,0,s).
    if (intersections.length) {
      const u=p=>p[0]*c+p[2]*s;
      const midU=intersections.reduce((a,p)=>a+u(p),0)/intersections.length;
      const midY=intersections.reduce((a,p)=>a+p[1],0)/intersections.length;
      const phase=p=>Math.atan2(p[1]-midY,u(p)-midU);
      intersections.sort((a,b)=>phase(a)-phase(b));
      polygon(intersections,'rgba(199,110,45,.49)','rgba(128,67,26,.6)');
    }
    polygon(base,'rgba(152,170,160,.19)','#768e82');
    const mouthX=path.at(-1)[0], lidZ=d.height+d.lidThickness;
    const lid=ring(d.rimRadius,lidZ), hole=ring(d.tubeRadius,lidZ).map(([x,y,z])=>[x+mouthX,y,z]);
    for(let i=0;i<facets;i++){
      const j=(i+1)%facets;
      polygon([rim[i],rim[j],lid[j],lid[i]],'rgba(83,112,96,.55)');
      polygon([lid[i],lid[j],hole[j],hole[i]],'rgba(163,188,171,.24)');
    }
    // Tube wall and bore share the CAD centreline. Split segments at the live
    // meniscus so the colored column ends at the solver's actual front.
    function tube(a,b,wet) {
      for(let j=0;j<a.length;j++){
        const k=(j+1)%a.length;
        const light=(1+Math.cos(tau*(j+.5)/a.length-.9))/2;
        const color=wet?`hsl(174 58% ${23+light*20}%)`:`hsl(42 28% ${64+light*25}%)`;
        polygon([a[j],a[k],b[k],b[j]],color,color);
      }
    }
    for(let i=1;i<stations.length;i++) {
      const a=stations[i-1],b=stations[i];
      if(result.front>a.at && result.front<b.at) {
        const t=(result.front-a.at)/(b.at-a.at);
        const tip=a.hoop.map((p,j)=>mix(p,b.hoop[j],t));
        tube(a.hoop,tip,true);tube(tip,b.hoop,false);
      } else tube(a.hoop,b.hoop,b.at<=result.front);
    }
    for(const f of faces.sort((a,b)=>a.depth-b.depth)) {
      ctx.beginPath();ctx.moveTo(...f.pts[0].slice(0,2));
      for(const p of f.pts.slice(1))ctx.lineTo(p[0],p[1]);
      ctx.closePath();ctx.fillStyle=f.color;ctx.fill();
      if(f.outline){ctx.strokeStyle=f.outline;ctx.lineWidth=.65;ctx.stroke();}
    }
    if(stream>0) {
      // Visual indicator at the exit; spill volume is integrated by flow.mjs.
      const [x,z]=path.at(-1),[px,py]=project([x,0,z]);
      ctx.strokeStyle='#168884';ctx.lineWidth=3*scale;ctx.beginPath();ctx.moveTo(px,py);
      ctx.bezierCurveTo(px+s*7*scale,py-c*7*scale,px+s*12*scale,py+14*scale,px+s*12*scale,h+10);ctx.stroke();
    }
  };
}
