"""Build the cup, pierced lid and open-ended folded tube from the shared section."""
import json
from pathlib import Path

import build123d as bd
from cadgen import model


@model
def folded_cup():
    d = json.loads((Path(__file__).resolve().parents[1] / "web/public/cup/cup.json").read_text())
    bottom, rim, h, wall = (d[k] for k in ("baseRadius", "rimRadius", "height", "wall"))
    align = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    inner_base = bottom + (rim - bottom) * wall / h - wall
    shell = bd.Cone(bottom, rim, h, align=align) - bd.Pos(Z=wall) * bd.Cone(
        inner_base, rim - wall, h - wall, align=align)
    shell.label, shell.color = "Cup", "#e6d6b8"
    p = d["start"]
    edges = []
    for segment in d["segments"]:
        pts = [(x, 0, z) for x, z in [p, *segment]]
        edges.append(bd.Line(*pts) if len(pts) == 2 else bd.ThreePointArc(*pts))
        p = segment[-1]
    face = bd.Circle(d["tubeRadius"]) - bd.Circle(d["boreRadius"])
    x, z = d["start"]
    tube = bd.sweep(bd.Pos(x, 0, z) * face, path=bd.Wire(edges))
    tube.label, tube.color = "Folded tube", "#cf633e"
    lid = bd.Pos(Z=h) * (bd.Cylinder(rim, d["lidThickness"], align=align)
                          - bd.Pos(X=p[0]) * bd.Cylinder(d["tubeRadius"], d["lidThickness"], align=align))
    lid.label, lid.color = "Lid", "#718c88"
    assert all(s.is_valid and len(s.solids()) == 1 for s in (shell, tube, lid))
    return bd.Compound(children=[shell, tube, lid])


if __name__ == "__main__":
    folded_cup()
