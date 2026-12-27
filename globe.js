const RAD = Math.PI / 180, STILL = matchMedia("(prefers-reduced-motion: reduce)").matches;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const ease = t => t < .5 ? 4*t*t*t : 1 - Math.pow(-2*t + 2, 3) / 2;

export default function({ parentElement, data, setTriggerValue }) {
  const canvas = parentElement.querySelector("canvas"), tip = parentElement.querySelector("output");
  const ctx = canvas.getContext("2d");
  const place = name => data.map[name] || data.map.India;
  const max = Math.max(1, ...Object.values(data.counts));

  // Streamlit calls this function again on every rerun with the same canvas,
  // so the camera lives on the canvas and survives refreshes.
  const [x0, y0] = place(data.center);
  const cam = canvas.cam ??= { lon: x0, lat: y0, zoom: 1, fly: null, center: data.center, wait: performance.now() + 8000, paused: STILL };
  cancelAnimationFrame(canvas.frame);
  let size = 0, dots = [], shapes = [], drag = null, over = null, inside = false, last = 0;

  function fly(name, zoom = cam.zoom) {
    const [lon, lat] = place(name);
    const turn = ((lon - cam.lon + 540) % 360 + 360) % 360 - 180;   // shortest way round
    if (STILL) { Object.assign(cam, { lon, lat, zoom }); return; }
    cam.fly = { t: performance.now(), lon: cam.lon, lat: cam.lat, zoom: cam.zoom, turn, tilt: lat - cam.lat, grow: zoom - cam.zoom };
  }
  if (cam.center !== data.center) { cam.center = data.center; fly(data.center, Math.max(cam.zoom, 1.25)); }

  function project(lon, lat, r) {
    const a = (lon - cam.lon) * RAD, b = lat * RAD, c = cam.lat * RAD;
    const u = Math.cos(b) * Math.sin(a), v = Math.sin(b) * Math.cos(c) - Math.cos(b) * Math.cos(a) * Math.sin(c);
    const z = Math.sin(b) * Math.sin(c) + Math.cos(b) * Math.cos(a) * Math.cos(c);
    const k = z < 0 ? r / (Math.hypot(u, v) || 1) : r;               // hidden points slide to the edge
    return [size/2 + u*k, size/2 - v*k, z];
  }

  function draw(now) {
    const r = size * .4 * cam.zoom, m = size / 2;
    ctx.clearRect(0, 0, size, size);
    for (let i = 0; i < 160; i++) {                                    // fixed star positions
      ctx.globalAlpha = .15 + (i * 37 % 60) / 100;
      ctx.fillStyle = "#cfe6ff"; ctx.fillRect(i * 7919 % 997 / 997 * size, i * 6101 % 991 / 991 * size, 1.2, 1.2);
    }
    ctx.globalAlpha = 1;
    const air = ctx.createRadialGradient(m, m, r * .97, m, m, r * 1.2);
    air.addColorStop(0, "#00e5b080"); air.addColorStop(.35, "#00e5b026"); air.addColorStop(1, "#00e5b000");
    ctx.fillStyle = air; ctx.beginPath(); ctx.arc(m, m, r * 1.2, 0, 7); ctx.fill();
    ctx.save(); ctx.beginPath(); ctx.arc(m, m, r, 0, 7); ctx.clip();
    const sea = ctx.createRadialGradient(m - r*.4, m - r*.45, 0, m, m, r);
    sea.addColorStop(0, "#12304a"); sea.addColorStop(1, "#050a14");
    ctx.fillStyle = sea; ctx.fillRect(0, 0, size, size);

    dots = []; shapes = [];
    for (const [name, [x, y, polygons]] of Object.entries(data.map)) {
      const n = data.counts[name] || 0, picked = name === data.center;
      const path = new Path2D(); let seen = false;
      for (const ring of polygons) {
        const pts = ring.map(p => project(p[0], p[1], r));
        if (!pts.some(p => p[2] > 0)) continue;
        seen = true; pts.forEach((p, i) => i ? path.lineTo(p[0], p[1]) : path.moveTo(p[0], p[1])); path.closePath();
      }
      if (!seen) continue;
      ctx.fillStyle = picked ? "#c65f2c" : name === over ? "#2c6b74" : n ? "#17505a" : "#16293d";
      ctx.fill(path); ctx.lineWidth = picked ? 1.6 : .7;
      ctx.strokeStyle = picked ? "#ffb48a" : n ? "#00e5b0b0" : "#4f7f9060"; ctx.stroke(path);
      shapes.push([name, path]);
      const p = project(x, y, r); if (n && p[2] > .05) dots.push([name, p[0], p[1], n]);
    }
    const shade = ctx.createRadialGradient(m - r*.45, m - r*.5, r*.3, m, m, r*1.05);
    shade.addColorStop(0, "#0000"); shade.addColorStop(1, "#02060ecc");
    ctx.fillStyle = shade; ctx.fillRect(0, 0, size, size); ctx.restore();

    dots.sort((a, b) => a[3] - b[3]);
    dots.forEach(([name, x, y, n], i) => {
      const s = 3 + 7 * Math.sqrt(n / max), beat = STILL ? .4 : (now / 2200 + i * .17) % 1;
      ctx.strokeStyle = `rgba(255,138,76,${.7 * (1 - beat)})`; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.arc(x, y, s + 12 * beat, 0, 7); ctx.stroke();
      ctx.fillStyle = "#ff8a4c"; ctx.beginPath(); ctx.arc(x, y, s, 0, 7); ctx.fill();
    });
  }

  function tick(now) {
    if (!canvas.isConnected) return;
    canvas.frame = requestAnimationFrame(tick);
    if (now - last < 32) return;                                       // about 30 frames a second
    const dt = Math.min(.1, (now - last) / 1000); last = now;
    if (cam.fly) {
      const f = cam.fly, k = ease(clamp((now - f.t) / 1100, 0, 1));
      cam.lon = f.lon + f.turn*k; cam.lat = f.lat + f.tilt*k; cam.zoom = f.zoom + f.grow*k;
      if (k === 1) { cam.fly = null; cam.wait = now + 8000; }
    } else if (!cam.paused && !drag && !inside && now > cam.wait) cam.lon += 3 * dt;
    draw(now);
  }

  const at = e => { const b = canvas.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
  function hit([x, y]) {
    const near = dots.map(d => [d[0], Math.hypot(d[1] - x, d[2] - y)]).sort((a, b) => a[1] - b[1])[0];
    if (near && near[1] < 14) return near[0];
    const d = devicePixelRatio > 1 ? Math.min(devicePixelRatio, 2) : 1;
    return shapes.find(s => ctx.isPointInPath(s[1], x * d, y * d))?.[0];
  }
  canvas.onpointerenter = () => inside = true;
  canvas.onpointerleave = () => { inside = false; over = null; tip.hidden = true; };
  canvas.onpointerdown = e => { canvas.setPointerCapture(e.pointerId); cam.fly = null; drag = { p: at(e), lon: cam.lon, lat: cam.lat }; };
  canvas.onpointermove = e => {
    const [x, y] = at(e);
    if (drag) {
      cam.lon = drag.lon - (x - drag.p[0]) * .3 / cam.zoom;
      cam.lat = clamp(drag.lat + (y - drag.p[1]) * .3 / cam.zoom, -80, 80); tip.hidden = true; return;
    }
    over = hit([x, y]); tip.hidden = !over; canvas.style.cursor = over ? "pointer" : "grab";
    if (over) {
      const n = data.counts[over] || 0; tip.textContent = `${over} · ${n} ${n === 1 ? "article" : "articles"}`;
      tip.style.left = clamp(x, 70, size - 70) + "px"; tip.style.top = y - 14 + "px";
    }
  };
  canvas.onpointercancel = () => drag = null;
  canvas.onpointerup = e => {
    if (!drag) return;
    const p = at(e), still = Math.hypot(p[0] - drag.p[0], p[1] - drag.p[1]) < 6; drag = null; cam.wait = performance.now() + 8000;
    const name = still && hit(p); if (name) setTriggerValue("country", name);
  };
  // The wheel zooms only after the globe has focus, so normal page scrolling still works.
  canvas.onwheel = e => {
    if (!e.ctrlKey && parentElement.activeElement !== canvas && document.activeElement !== canvas) return;
    e.preventDefault(); cam.fly = null;
    const dy = e.deltaY * (e.deltaMode === 1 ? 16 : 1); cam.zoom = clamp(cam.zoom * Math.exp(-dy * .0015), 1, 4);
  };
  canvas.onkeydown = e => {
    const step = { ArrowLeft: [-8, 0], ArrowRight: [8, 0], ArrowUp: [0, 8], ArrowDown: [0, -8] }[e.key]; if (!step) return;
    e.preventDefault(); cam.fly = null; cam.wait = performance.now() + 8000; cam.lon += step[0]; cam.lat = clamp(cam.lat + step[1], -80, 80);
  };
  const button = name => parentElement.querySelector(`[data-do=${name}]`);
  button("in").onclick = () => cam.zoom = clamp(cam.zoom * 1.3, 1, 4);
  button("out").onclick = () => cam.zoom = clamp(cam.zoom / 1.3, 1, 4);
  button("reset").onclick = () => fly(data.center, 1);
  const pause = button("pause"), label = () => pause.textContent = cam.paused ? "Play" : "Pause";
  pause.onclick = () => { cam.paused = !cam.paused; cam.wait = 0; label(); }; label();

  const fit = () => {
    const d = Math.min(devicePixelRatio || 1, 2); size = canvas.clientWidth;
    canvas.width = canvas.height = size * d; ctx.setTransform(d, 0, 0, d, 0, 0); draw(performance.now());
  };
  canvas.watch?.disconnect(); canvas.watch = new ResizeObserver(fit); canvas.watch.observe(canvas); fit();
  canvas.frame = requestAnimationFrame(tick);
  return () => { cancelAnimationFrame(canvas.frame); canvas.watch.disconnect(); };
}
