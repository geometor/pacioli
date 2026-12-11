"""Precision final fix for 0036.g1 without distorting l/m/o nodes."""

from __future__ import annotations

from pathlib import Path

from fix_last12_svgs import _rewrite_svg, _seg

FOLIOS_DIR = Path("/home/phi/PROJECTS/geometor/pacioli/resources/de_divina_proportione/folios")


def fix_0036_g1() -> None:
    tl, tr = (14.0, 19.0), (278.0, 22.0)
    a, d = (69.0, 276.0), (326.0, 283.0)
    e, f = (64.0, 405.0), (325.0, 417.0)
    bl, br = (59.0, 529.0), (324.0, 542.0)
    r_pt = (198.0, 152.0)
    q_pt = (176.0, 226.0)
    o_pt = (178.0, 480.0)
    l_pt = (111.0, 407.0)
    m_pt = (255.0, 414.0)
    n_pt = (146.0, 336.0)
    s_pt = (232.0, 342.0)
    p_pt = (302.0, 355.0)
    top_spine = (150.0, 20.0)
    bot_spine = (204.0, 413.0)
    g_wing = (158.0, 148.0)

    segs = [
        ("el-TLTR", "/ TLTR /", tl, tr, "geom-bold"),
        ("el-TLA", "/ TLA /", tl, a, "geom-bold"),
        ("el-TRD", "/ TRD /", tr, d, "geom-bold"),
        ("el-AD", "/ AD /", a, d, "geom-line"),
        ("el-DB", "/ DB /", d, br, "geom-bold"),
        ("el-BBL", "/ BBL /", br, bl, "geom-bold"),
        ("el-BLA", "/ BLA /", bl, a, "geom-bold"),
        ("el-EF", "/ EF /", e, f, "geom-line"),
        ("el-SPINE", "/ TS K /", top_spine, bot_spine, "geom-line"),
        ("el-AG", "/ A G /", a, g_wing, "geom-line"),
        ("el-AR", "/ A R /", a, r_pt, "geom-line"),
        ("el-DR", "/ D R /", d, r_pt, "geom-line"),
        ("el-AQ", "/ A Q /", a, q_pt, "geom-line"),
        ("el-DQ", "/ D Q /", d, q_pt, "geom-line"),
        ("el-RO", "/ R O /", r_pt, o_pt, "geom-line"),
        ("el-QR", "/ Q R /", q_pt, r_pt, "geom-line"),
        ("el-AL", "/ A L /", a, l_pt, "geom-line"),
        ("el-DM", "/ D M /", d, m_pt, "geom-line"),
        ("el-AN", "/ A N /", a, n_pt, "geom-line"),
        ("el-AS", "/ A S /", a, s_pt, "geom-line"),
        ("el-DS", "/ D S /", d, s_pt, "geom-line"),
        ("el-DN", "/ D N /", d, n_pt, "geom-line"),
        ("el-DP", "/ D P /", d, p_pt, "geom-line"),
        ("el-NS", "/ N S /", n_pt, s_pt, "geom-line"),
        ("el-SP", "/ S P /", s_pt, p_pt, "geom-line"),
        ("el-NL", "/ N L /", n_pt, l_pt, "geom-line"),
        ("el-MP", "/ M P /", m_pt, p_pt, "geom-line"),
        ("el-RL", "/ R L /", r_pt, l_pt, "geom-line"),
        ("el-RP", "/ R P /", r_pt, p_pt, "geom-line"),
        ("el-AM", "/ A M /", a, m_pt, "geom-line"),
        ("el-DL", "/ D L /", d, l_pt, "geom-line"),
        ("el-OL", "/ O L /", o_pt, l_pt, "geom-line"),
        ("el-OM", "/ O M /", o_pt, m_pt, "geom-line"),
        ("el-AP", "/ A P /", a, p_pt, "geom-line"),
        ("el-NO", "/ N O /", n_pt, o_pt, "geom-line"),
        ("el-SO", "/ S O /", s_pt, o_pt, "geom-line"),
    ]
    gfx = [
        ("polygon", {"id": "el-pent", "data-ref": "< A R D M L >", "data-type": "polygon", "points": f"{a[0]},{a[1]} {r_pt[0]},{r_pt[1]} {d[0]},{d[1]} {m_pt[0]},{m_pt[1]} {l_pt[0]},{l_pt[1]}", "class": "geom-polygon"}),
    ] + [("path", {"id": eid, "data-ref": ref, "data-type": "segment", "class": cls, "d": _seg(*p0, *p1)}) for eid, ref, p0, p1, cls in segs]
    pts = [
        ("el-pt-A", *a, "A"),
        ("el-pt-D", *d, "D"),
        ("el-pt-R", *r_pt, "R"),
        ("el-pt-Q", *q_pt, "Q"),
        ("el-pt-O", *o_pt, "O"),
        ("el-pt-L", *l_pt, "L"),
        ("el-pt-M", *m_pt, "M"),
        ("el-pt-N", *n_pt, "N"),
        ("el-pt-S", *s_pt, "S"),
        ("el-pt-P", *p_pt, "P"),
    ]
    labels = [
        ("lbl-a", "A", 54, 282, "a", 16.0),
        ("lbl-d", "D", 336, 282, "d", 16.0),
        ("lbl-c", "C", 290, 29, "c", 16.0),
        ("lbl-b", "B", 335, 548, "b", 16.0),
        ("lbl-e", "E", 44, 398, "e", 16.0),
        ("lbl-f", "F", 335, 422, "f", 16.0),
        ("lbl-r", "R", 200, 134, "r", 15.0),
        ("lbl-q", "Q", 164, 212, "q", 15.0),
        ("lbl-h", "H", 206, 266, "h", 16.0),
        ("lbl-o", "O", 178, 505, "o", 16.0),
        ("lbl-l", "L", 110, 428, "l", 15.0),
        ("lbl-m", "M", 274, 434, "m", 18.0),
        ("lbl-n", "N", 122, 344, "n", 15.0),
        ("lbl-s", "S", 232, 360, "s", 16.0),
        ("lbl-p", "P", 308, 370, "p", 16.0),
        ("lbl-g", "G", 142, 128, "g", 15.0),
        ("lbl-k", "K", 214, 398, "k", 15.0),
    ]
    _rewrite_svg(FOLIOS_DIR / "0036.g1.svg", graphics_els=gfx, element_els=[], point_els=pts, label_els=labels)
    from refine_42_svgs import _refine_svg
    import xml.etree.ElementTree as ET
    p36 = FOLIOS_DIR / "0036.g1.svg"
    _refine_svg(p36)
    # Restore pinned outer endpoints l=(111, 407), o=(178, 480), top_spine=(150, 20)
    t36 = ET.parse(p36)
    r36 = t36.getroot()
    for g in r36:
        if g.get("id") in ("graphics", "highlights"):
            for el in g:
                eid = el.get("id", "")
                if eid.endswith("SPINE"):
                    el.set("d", _seg(150.0, 20.0, 204.0, 413.0))
                elif eid.endswith("AL"):
                    el.set("d", _seg(69.0, 276.0, 111.0, 407.0))
                elif eid.endswith("DL"):
                    el.set("d", _seg(326.0, 283.0, 111.0, 407.0))
                elif eid.endswith("RL"):
                    el.set("d", _seg(198.0, 152.0, 111.0, 407.0))
                elif eid.endswith("NL"):
                    el.set("d", _seg(146.0, 336.0, 111.0, 407.0))
                elif eid.endswith("OL"):
                    el.set("d", _seg(178.0, 480.0, 111.0, 407.0))
                elif eid.endswith("OM"):
                    el.set("d", _seg(178.0, 480.0, 255.0, 414.0))
                elif eid.endswith("NO"):
                    el.set("d", _seg(146.0, 336.0, 178.0, 480.0))
                elif eid.endswith("SO"):
                    el.set("d", _seg(232.0, 342.0, 178.0, 480.0))
                elif eid.endswith("RO"):
                    el.set("d", _seg(198.0, 152.0, 178.0, 480.0))
    ET.indent(t36, space="  ")
    p36.write_text(ET.tostring(r36, encoding="unicode") + "\n", encoding="utf-8")


if __name__ == "__main__":
    fix_0036_g1()
    print("Fixed 0036.g1 cleanly.")
