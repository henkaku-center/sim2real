// Camera projection paired with worldUp() for screen-relative phone gravity.
import {viewPitch as pitch} from './gravity.mjs';
export function cupView(canvas, d, path) {
  const ctx = canvas.getContext('2d');
  const tau = 2 * Math.PI, facets = 48;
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

  let renderMs=6,compact=false;
  return function draw(degrees,result,drops,yaw) {
    const started=performance.now();
    if(renderMs>10)compact=true;
    else if(renderMs<4)compact=false;
    const w=canvas.clientWidth, h=canvas.clientHeight, dpi=Math.min(devicePixelRatio,compact?1.25:2);
    if (canvas.width!==Math.round(w*dpi) || canvas.height!==Math.round(h*dpi)) {
      canvas.width=Math.round(w*dpi); canvas.height=Math.round(h*dpi);
    }
    ctx.setTransform(dpi,0,0,dpi,0,0);ctx.clearRect(0,0,w,h);
    const scale=Math.min(w/146,h/150), theta=degrees*Math.PI/180;
    const s=Math.sin(theta), c=Math.cos(theta), cy=Math.cos(yaw), sy=Math.sin(yaw);
    const cp=Math.cos(pitch), sp=Math.sin(pitch), faces=[];
    const [nx,ny,nz]=result.normal;
    const height=([x,y,z])=>nx*x+ny*y+nz*z-result.waves.at(x,y,z);
    function world(wx,y,wz) {
      const depth=wx*sy+y*cy;
      return [w*.5+scale*(wx*cy-y*sy),h*.53-scale*(wz*cp-depth*sp),depth*cp+wz*sp];
    }
    function project([x,y,z]) {
      const centered=z-d.height/2;
      return world(x*c+centered*s,y,centered*c-x*s);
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
          // Side edges can span the whole cup; interpolate the actual
          // wave intersection rather than interpolating two distant samples.
          let lo=0,hi=1;
          for(let n=0;n<8;n++){
            const t=(lo+hi)/2;
            if((height(mix(a,b,t))<result.level)===(da<0))lo=t;else hi=t;
          }
          const pt=mix(a,b,(lo+hi)/2);clipped.push(pt);intersections.push(pt);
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
    if (intersections.length) {
      const horizontal=Math.hypot(nx,ny);
      const ax=horizontal?nx/horizontal:1,ay=horizontal?ny/horizontal:0;
      const u=([x,y,z])=>(ax*x+ay*y)*nz-z*horizontal;
      const v=([x,y])=>ay*x-ax*y;
      const midU=intersections.reduce((a,p)=>a+u(p),0)/intersections.length;
      const midY=intersections.reduce((a,p)=>a+v(p),0)/intersections.length;
      const phase=p=>Math.atan2(v(p)-midY,u(p)-midU);
      intersections.sort((a,b)=>phase(a)-phase(b));
      // Duplicate vertices occur at shared walls. Build a continuous warped
      // disc with shared vertices and light it from the local wave slope.
      const contour=intersections.filter((p,i)=>!i||Math.hypot(...p.map((e,j)=>e-intersections[i-1][j]))>.4);
      const edge=compact && contour.length>24?contour.filter((_,i)=>i%2===0):contour;
      const middle=[0,0,0];
      for(const p of edge)for(let j=0;j<3;j++)middle[j]+=p[j]/edge.length;
      function point(p,t){
        const q=mix(middle,p,t);
        const delta=result.level-height(q);
        return [q[0]+nx*delta,q[1]+ny*delta,q[2]+nz*delta];
      }
      const center=point(middle,0);
      let prev=edge.map(()=>center);
      const bands=compact?4:7;
      for(let band=1;band<=bands;band++){
        const ring=edge.map(p=>point(p,band/bands));
        for(let i=0;i<edge.length;i++){
          const j=(i+1)%edge.length,a=ring[i],b=ring[j],p=prev[i];
          const ex=b[0]-a[0],ey=b[1]-a[1],ez=b[2]-a[2];
          const fx=p[0]-a[0],fy=p[1]-a[1],fz=p[2]-a[2];
          const lx=ey*fz-ez*fy,ly=ez*fx-ex*fz,lz=ex*fy-ey*fx;
          const inv=1/(Math.hypot(lx,ly,lz)||1);
          const glint=Math.abs((lx*.42+ly*.45+lz*.79)*inv)**12;
          const color=`rgb(${Math.round(182+64*glint)},${Math.round(106+86*glint)},${Math.round(58+82*glint)})`;
          // The meniscus is continuous. Seal antialiased seams between canvas
          // patches so the sampling grid never reads as a wireframe.
          polygon([a,b,prev[j],p],color,color);
        }
        prev=ring;
      }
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
      const stride=compact?2:1;
      for(let j=0;j<a.length;j+=stride){
        const k=(j+stride)%a.length;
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
      ctx.beginPath();ctx.moveTo(f.pts[0][0],f.pts[0][1]);
      for(let j=1;j<f.pts.length;j++)ctx.lineTo(f.pts[j][0],f.pts[j][1]);
      ctx.closePath();ctx.fillStyle=f.color;ctx.fill();
      if(f.outline){ctx.strokeStyle=f.outline;ctx.lineWidth=.65;ctx.stroke();}
    }
    ctx.fillStyle='#168884';
    for(const drop of drops) {
      const [x,y]=world(drop.x,drop.y,drop.z);
      ctx.beginPath();ctx.arc(x,y,scale*drop.radius,0,tau);ctx.fill();
    }
    renderMs+=.04*(performance.now()-started-renderMs);
  };
}
