"""Five-series survey diagrams. This module never builds a flange body or a bore."""
import math

WARNING = "REFERENCE ONLY - NOT FOR FABRICATION / NO CUTTING"
ZH = "仅供参考，禁止制造及下料"
BASIS = "DN IS NOMINAL. BORE / THICKNESS UNKNOWN. VERIFY FACE, CLOCKING AND EDITION."
NOTE65 = "DN65: VERIFY 4 OR 8 HOLES ON SITE. THIS EN PN16 TABLE SHOWS 8."
COLORS = {"HG":5, "EN":4, "ANSI":2, "JIS":3, "GOST":1}


def code(row):
    return row["standard"].split()[0].split("/")[0]


def points(row):
    n = int(row["bolt_count"])
    radius = float(row["pcd_mm"]) / 2
    for j in range(n):
        a = (2*j+1)*math.pi/n
        yield radius*math.cos(a), radius*math.sin(a), float(row["bolt_hole_mm"])/2


def escape(text):
    return "".join(c if 32 <= ord(c) < 127 else "\\U+%04X" % ord(c) for c in text)


def drawing(rows):
    """Plain ASCII R12. Coincident circles are listed once and keep all contributing labels."""
    dn, = {int(r["dn_mm"]) for r in rows}
    od = max(float(r["od_mm"]) for r in rows)
    x, h = -.58 * od, od * .022
    lines = [f"DN{dn}  /  mm  /  STRADDLE EXAMPLE  /  MAZELU Heat Exchange",
             BASIS, "PCD IS A DIMENSION ONLY. SHARED FEATURES DRAWN ONCE."]
    if dn == 65: lines.append(NOTE65)
    circles = {}
    for row in rows:
        s = code(row)
        lines.append(f"{row['standard']} {row['pressure_class']} | OD {row['od_mm']:g} | PCD {row['pcd_mm']:g} | {row['bolt_count']} x DIA {row['bolt_hole_mm']:g}")
        for a,b,r in [(0,0,row["od_mm"]/2), *points(row)]:
            key = (round(a,6),round(b,6),round(r,6))
            circles.setdefault(key, []).append(s)
    lines.append("sales@wxjnhr.com  /  www.wxjnhr.com")
    layers = {"0":7,"CENTERLINE":8,"NOTES":7,"WARNING":1}
    data = []
    def tags(*pairs):
        for k,v in pairs: data.extend((str(k),str(v)))
    groups = {}
    for key, series in circles.items():
        name = ("REF_OD_" if key[:2] == (0,0) else "REF_HOLES_") + "_".join(series)
        groups[key] = name
        layers[name] = (COLORS[series[0]] if len(series)==1 else 7)
    tags((0,"SECTION"),(2,"HEADER"),(9,"$ACADVER"),(1,"AC1009"),(9,"$MEASUREMENT"),(70,1),(9,"$LUNITS"),(70,2),
         (9,"$EXTMIN"),(10,x-h),(20,round(-od*.60-len(lines)*h*1.45,4)),(30,0),
         (9,"$EXTMAX"),(10,.76*od),(20,.70*od),(30,0),(0,"ENDSEC"),
         (0,"SECTION"),(2,"TABLES"),(0,"TABLE"),(2,"LTYPE"),(70,2))
    for name,pattern in [("CONTINUOUS",()),("DASHDOT",(10,-2.5,0,-2.5))]:
        tags((0,"LTYPE"),(2,name),(70,0),(3,name),(72,65),(73,len(pattern)),(40,sum(abs(x) for x in pattern)))
        for p in pattern: tags((49,p))
    tags((0,"ENDTAB"),(0,"TABLE"),(2,"LAYER"),(70,len(layers)))
    for name,colour in layers.items():
        tags((0,"LAYER"),(2,name),(70,0),(62,colour),(6,"DASHDOT" if name=="CENTERLINE" else "CONTINUOUS"))
    tags((0,"ENDTAB"),(0,"TABLE"),(2,"STYLE"),(70,2))
    for name,font in [("STANDARD","txt"),("CJK","simhei.ttf")]:
        tags((0,"STYLE"),(2,name),(70,0),(40,0),(41,1),(50,0),(71,0),(42,2.5),(3,font),(4,""))
    tags((0,"ENDTAB"),(0,"ENDSEC"),(0,"SECTION"),(2,"BLOCKS"),(0,"ENDSEC"),(0,"SECTION"),(2,"ENTITIES"))
    for a,b in [(od*.54,0),(0,od*.54)]:
        tags((0,"LINE"),(8,"CENTERLINE"),(10,-a),(20,-b),(30,0),(11,a),(21,b),(31,0))
    for (a,b,r),name in groups.items():
        tags((0,"CIRCLE"),(8,name),(10,a),(20,b),(30,0),(40,r))
    def label(t,y,size,warning=False,chinese=False):
        tags((0,"TEXT"),(8,"WARNING" if warning else "NOTES"),(10,x),(20,round(y,4)),(30,0),
             (40,round(size,4)),(41,1 if chinese else .74),(1,escape(t)),(7,"CJK" if chinese else "STANDARD"))
    label(WARNING,od*.62,h*1.36,True)
    label(ZH+"  内孔及厚度未定，须核对原图与实物",od*.565,h*1.45,True,True)
    for i,t in enumerate(lines): label(t,-.59*od-i*h*1.45,h)
    tags((0,"ENDSEC"),(0,"EOF"))
    return "\n".join(data)+"\n"


def markers(rows):
    """Solid dots at bolt positions and four smaller OD witness dots. Z is display spacing."""
    for i,row in enumerate(rows):
        for x,y,r in points(row):
            yield x,y,r,3*i
        r = row["od_mm"]*.004
        edge = row["od_mm"]/2-r
        for x,y in ((edge,0),(-edge,0),(0,edge),(0,-edge)):
            yield x,y,r,3*i


def triangles(rows):
    result = []
    for x,y,r,z in markers(rows):
        points_xy = [(round(x+r*math.cos(math.pi*i/16),6),round(y+r*math.sin(math.pi*i/16),6)) for i in range(32)]
        for a,b in zip(points_xy,points_xy[1:]+points_xy[:1]):
            A,B,C,D = (*a,z),(*b,z),(*b,z+1),(*a,z+1)
            result.extend([((x,y,z),B,A),((x,y,z+1),D,C),(A,B,C),(A,C,D)])
    return result


def recipe(rows):
    return dict(kind="bolt_pattern_markers_only",warning=WARNING,warning_zh=ZH,
                note="No flange body, bore or thickness. Marker height 1 mm and 3 mm series offsets are visual only.",
                patterns=[{k:r[k] for k in ("standard","pressure_class","dn_mm","od_mm","pcd_mm","bolt_count","bolt_hole_mm")} for r in rows])
