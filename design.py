"""Decorative CSS globe. Each meridian rotates around the same vertical axis."""
from math import cos, radians, sin
from pathlib import Path


def masthead():
    # Approximate land silhouettes for the decorative dot pattern.
    regions = [
        (-106, 51, 47, 20), (-89, 30, 14, 16), (-147, 64, 20, 8),
        (-43, 72, 19, 13), (-62, -7, 19, 18), (-68, -29, 8, 24),
        (12, 48, 24, 13), (21, 62, 10, 13), (65, 57, 55, 17),
        (103, 45, 35, 22), (138, 62, 35, 9), (78, 24, 10, 15),
        (47, 25, 13, 10), (8, 19, 24, 17), (28, 10, 19, 16),
        (23, -10, 14, 24), (134, -25, 20, 13), (110, -3, 17, 5),
        (139, 37, 3, 8), (48, -19, 3, 6), (172, -41, 3, 6)]
    strips = []
    for lon in range(-180, 180, 4):
        dots = []
        for lat in range(-76, 81, 4):
            if any(((lon-x)/w)**2 + ((lat-y)/h)**2 < 1 for x,y,w,h in regions):
                y = -100*sin(radians(lat))
                z = 100*cos(radians(lat))
                dots.append(f'<i style="transform:translate3d(0,{y:.1f}px,{z:.1f}px)"></i>')
        strips.append(f'<div class="strip" style="transform:rotateY({lon}deg)">{"".join(dots)}</div>')
    grid = ''.join(f'<span style="transform:rotateY({a}deg)"></span>' for a in range(0,180,15))
    css = Path(__file__).with_name("dispatch.css").read_text(encoding="utf8")
    return f"""<style>{css}</style>
    <div class="dispatch-mast">
      <div class="wordmark">Dispatch<b>.</b></div>
      <div class="planet" aria-hidden="true">
        <div class="axis"><div class="turn">{grid}{''.join(strips)}</div></div>
        <div class="orbit"></div>
      </div>
    </div>"""
