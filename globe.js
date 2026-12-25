export default function({parentElement, data, setStateValue}) {
  const canvas = parentElement.querySelector("canvas");
  const ctx = canvas.getContext("2d");
  const rad = Math.PI/180;
  const initial = data.map[data.center] || [70,22];
  let lon=initial[0], lat=initial[1], zoom=1, start, points=[], paths=[];
  const size=800, mid=size/2;
  function project(x,y){
    const a=(x-lon)*rad,b=y*rad,c=lat*rad,r=364*zoom;
    return [mid+r*Math.cos(b)*Math.sin(a),
      mid-r*(Math.sin(b)*Math.cos(c)-Math.cos(b)*Math.cos(a)*Math.sin(c)),
      Math.sin(b)*Math.sin(c)+Math.cos(b)*Math.cos(a)*Math.cos(c)];
  }
  function draw(){
    ctx.clearRect(0,0,size,size);
    points=[];paths=[];
    ctx.save();
    ctx.beginPath();ctx.arc(mid,mid,364*zoom,0,Math.PI*2);
    ctx.shadowBlur=28;ctx.shadowColor="#31a9bb";
    const ocean=ctx.createRadialGradient(220,185,0,390,420,440);
    ocean.addColorStop(0,"#246e8e");ocean.addColorStop(1,"#06192e");
    ctx.fillStyle=ocean;ctx.fill();ctx.shadowBlur=0;ctx.clip();
    ctx.strokeStyle="#ffffff26";ctx.lineWidth=1;
    for(let y=-80;y<=80;y+=20){
      ctx.beginPath();
      for(let x=-180;x<=180;x+=2){
        const [u,v,z]=project(lon+x,y);
        if(z>0)ctx.lineTo(u,v);else ctx.moveTo(u,v);
      }
      ctx.stroke();
    }
    for(const [name,[x,y,polys]] of Object.entries(data.map)){
      for(const poly of polys){
        const path=new Path2D();
        let count=0;
        for(const [a,b] of poly){
          const [u,v,z]=project(a,b);
          if(z>=0){path.lineTo(u,v);count++}
        }
        if(count<3)continue;
        path.closePath();
        ctx.fillStyle=name===data.center?"#f6a470":data.counts[name]?"#62c5b5":"#38677b";
        ctx.fill(path);ctx.strokeStyle="#0c3a50";ctx.stroke(path);
        if(data.counts[name])paths.push([name,path]);
      }
      const [u,v,z]=project(x,y);
      if(z>.03 && data.counts[name])points.push([name,u,v,data.counts[name]]);
    }
    points.sort((a,b)=>a[3]-b[3]);
    for(const [name,u,v,n] of points){
      ctx.beginPath();ctx.arc(u,v,Math.min(24,13+Math.sqrt(n)),0,Math.PI*2);
      ctx.shadowColor="#ff9453";ctx.shadowBlur=15;ctx.fillStyle="#ff965e";ctx.fill();
      ctx.shadowBlur=0;ctx.fillStyle="#102337";ctx.font="bold 18px sans-serif";ctx.textAlign="center";ctx.fillText(n,u,v+6);
    }
    ctx.restore();
  }
  const pos=e=>[e.offsetX*size/canvas.clientWidth,e.offsetY*size/canvas.clientHeight];
  function hit(e){
    const [x,y]=pos(e);
    const nearest=points.map(([name,u,v])=>[name,Math.hypot(u-x,v-y)]).sort((a,b)=>a[1]-b[1])[0];
    if(nearest && nearest[1]<22)return nearest[0];
    return paths.find(([name,path])=>ctx.isPointInPath(path,x,y))?.[0];
  }
  canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);start=[...pos(e),lon,lat]};
  canvas.onpointermove=e=>{
    if(start){
      const [x,y]=pos(e);
      lon=start[2]-(x-start[0])*.18/zoom;
      lat=Math.max(-85,Math.min(85,start[3]+(y-start[1])*.18/zoom));draw();
    }else{
      const name=hit(e);
      canvas.title=name?name+" · "+data.counts[name]+" stories":"Drag to rotate";
    }
  };
  canvas.onpointercancel=()=>{start=null};
  canvas.onpointerup=e=>{
    if(!start)return;
    const [x,y]=pos(e),click=Math.hypot(x-start[0],y-start[1])<8;
    start=null;
    const country=hit(e);
    if(click && country)setStateValue("country",country);
  };
  parentElement.querySelectorAll("button").forEach(b=>b.onclick=()=>{
    zoom=Math.min(4,Math.max(1,zoom+Number(b.value)));draw();
  });
  draw();
}
