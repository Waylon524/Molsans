"""Verify all nine static Molsans weights against each other and the optional Noto source."""
from argparse import ArgumentParser
from io import BytesIO
from math import atan2, cos, degrees, dist, radians, sin
from pathlib import Path
from unicodedata import normalize
from zipfile import ZipFile

from fontTools import subset
from fontTools.misc.roundTools import otRound
from fontTools.pens.pointInsidePen import PointInsidePen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

DIST = Path(__file__).resolve().parents[1] / 'dist'
SIGNS = '←→↔⇌≈≠≤≥'
SCRIPTS = '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻₀₁₂₃₄₅₆₇₈₉'
MEMBERS = {'OFL.txt': DIST/'OFL.txt', 'MIT-Molsans.txt': DIST.parent/'LICENSE'}
STYLES = 'Thin ExtraLight Light Regular Medium SemiBold Bold ExtraBold Black'.split()


def contour(font, name):
    glyf = font['glyf']
    return glyf[name].getCoordinates(glyf)


def ink(font, name, point):
    pen = PointInsidePen(None,point)
    font['glyf'][name].draw(pen,font['glyf'])
    return pen.getResult()


def verify_spacing(font):
    table = font['GPOS'].table
    index = len(table.LookupList.Lookup)-1
    assert all(index in r.Feature.LookupListIndex for r in table.FeatureList.FeatureRecord
               if r.FeatureTag == 'kern')
    sub, = table.LookupList.Lookup[index].SubTable
    pairs = {(a, r.SecondGlyph): r.Value1.XAdvance
             for a, ps in zip(sub.Coverage.glyphs, sub.PairSet)
             for r in ps.PairValueRecord}
    assert pairs['l','s'] == 18
    g = font['glyf']
    for a,b in ['fT','fV','fY','KA','RA','AA','vv','vy','yv','yy','VV','YY']:
        advance = font['hmtx'][a][0] + pairs.get((a,b),0)
        if a == 'K':
            end = max(x for x,y in g[a].coordinates if y == 0)
        else:
            end = g[a].xMax
        start = min(x for x,y in g[b].coordinates if y == g[b].yMax) if b == 'y' else g[b].xMin
        assert advance + start - end >= 24, (a,b,advance,end,start)
    assert pairs['K','A'] == pairs['K','Aacute']
    assert pairs['f_f','V'] == pairs['f','V']
    for a,b in [('A','slash'),('K','slash'),('R','slash'),('slash','V'),('slash','W'),('slash','Y')]:
        gap = font['hmtx'][a][0] + pairs.get((a,b),0) + g[b].xMin - g[a].xMax
        assert gap >= 32, (a,b,gap)
    for a,b in ['fy','fv','ry','rv']:
        end = max(x for x,y in g[a].coordinates if y < 600)
        start = min(x for x,y in g[b].coordinates if y == g[b].yMax)
        gap = font['hmtx'][a][0] + pairs[a,b] + start - end
        assert 30 <= gap <= 34, (a,b,gap)
    if font['OS/2'].usWeightClass >= 400:
        for a in ('f','f_f'):
            assert font['hmtx'][a][0] + pairs[a,'question'] + g['question'].xMin - g[a].xMax >= 6
    if font['OS/2'].usWeightClass >= 700:
        foot = g['l'].coordinates
        assert foot[8][1] - foot[5][1] <= 18
        assert foot[2][1] - foot[5][1] >= 72


def verify_upper_shoulders(font, name, eye_left, eye_right):
    glyph = font['glyf'][name]
    pts = glyph.coordinates
    x = (pts[eye_left][0]+pts[eye_right][0])/2
    y = glyph.yMax/2
    # Compare ink along paired rays through the actual bowl, including
    # diagonals well above the horizontal midpoint of the letter.
    for degrees_up in (15,25,35,45,55,65,75):
        angle = radians(degrees_up)
        dx,dy = cos(angle),sin(angle)
        widths = [sum(ink(font,name,(x+sign*r*dx,y+r*dy))
                      for r in range(glyph.xMax-glyph.xMin))
                  for sign in (-1,1)]
        assert min(widths) > 0 and abs(widths[0]-widths[1]) <= max(2,.045*max(widths)), (name,degrees_up,widths)


def verify_open_bowl(font, name, model):
    g,o = (font['glyf'][key] for key in (name,model))
    assert g.numberOfContours == 1
    assert all(p != g.coordinates[i-1] for i,p in enumerate(g.coordinates))
    # Measure the silhouette on both sides of the lower bowl and on the
    # closed side above the opening, independently of the stored point order.
    # Differences in design units from the fitted O at the same height.
    shaping = min(1., (font['OS/2'].usWeightClass-100)/300) if name == 'G' else 0
    right_sweep = {.07:13, .19:11, .34:7, .47:2}
    width = font['hmtx'][name][0] - 2*g.xMin
    for height in (.07,.19,.34,.47,.63,.83):
        gy = g.yMin + height*(g.yMax-g.yMin)
        oy = o.yMin + height*(o.yMax-o.yMin)
        for right in ((False,True) if height < .5 else (False,)):
            def edge(key,glyph,y):
                xs = range(glyph.xMax,glyph.xMin,-1) if right else range(glyph.xMin,glyph.xMax)
                return next(x for x in xs if ink(font,key,(x,y)))
            ref = (edge(model,o,oy)-o.xMin)/(o.xMax-o.xMin)
            expected = g.xMin + ref*width + (shaping*right_sweep[height] if right else 0)
            assert abs(edge(name,g,gy)-expected) < 2
    stem = o.coordinates[o.endPtsOfContours[0]+1][0] - o.xMin
    mid = (g.yMin+g.yMax)/2
    assert not ink(font,name,(g.xMax-stem/2,mid+.10*(g.yMax-g.yMin)))
    assert ink(font,name,(g.xMin+.68*(g.xMax-g.xMin),mid-10))


def audit_joins(face, native, name):
    glyph, original = face['glyf'][name], native['glyf'][name]
    points = [(otRound(x),otRound(y)) for x,y in original.coordinates]
    assert face['hmtx'][name] == native['hmtx'][name]
    start = cursor = 0
    for end,new_end in zip(original.endPtsOfContours,glyph.endPtsOfContours,strict=True):
        for i in range(start,end+1):
            p = points[i]
            entry = glyph.coordinates[cursor]
            if entry == p:
                assert glyph.flags[cursor]&1 == original.flags[i]&1
                cursor += 1
                continue
            a = points[i-1 if i > start else end]
            b = points[i+1 if i < end else start]
            control,exit_point = glyph.coordinates[cursor+1:cursor+3]
            assert control == p and [f&1 for f in glyph.flags[cursor:cursor+3]] == [1,0,1], (name,i,p,entry,control)
            assert (a[0] == p[0] and b[1] == p[1]) or (a[1] == p[1] and b[0] == p[0])
            for cut,neighbor in [(entry,a),(exit_point,b)]:
                dx,dy = cut[0]-p[0],cut[1]-p[1]
                vx,vy = neighbor[0]-p[0],neighbor[1]-p[1]
                assert dx*vy == dy*vx and dx*vx+dy*vy > 0
                assert 0 < abs(dx)+abs(dy) <= 14
            cursor += 3
        assert cursor == new_end+1
        start = end+1


def audit_noto(donor, face, weight):
    native = instantiateVariableFont(donor, {'wght':weight, 'wdth':100})
    # Compare to a serialized instance: intermediate donor axes have
    # fractional outline coordinates until written to the TrueType grid.
    encoded = BytesIO()
    native.save(encoded)
    native.close()
    encoded.seek(0)
    native = TTFont(encoded)
    cmap, upstream = face.getBestCmap(), native.getBestCmap()
    assert set(cmap)-set(upstream) == set(map(ord,SIGNS))
    rounded = 'B D E F H L P R T f t AE OE b.sc d.sc e.sc f.sc h.sc l.sc p.sc r.sc t.sc ae.sc oe.sc gamma.sc'.split()
    for name in rounded:
        audit_joins(face,native,name)
    # End faces of all three arms of E and the four stems of H stay square.
    for name, tips in [('E',(0,3,4,7,8,11)),('H',(0,1,4,5,6,7,10,11))]:
        points = face['glyf'][name].coordinates
        assert all(native['glyf'][name].coordinates[i] in points for i in tips)
    for cp, name in cmap.items():
        if cp not in upstream:
            continue
        char = chr(cp)
        # Greek composites share the Latin corner treatment and upright I.
        if char in 'ΒΕΗΙΡΤ':
            assert contour(face,name) == contour(face,dict(zip('ΒΕΗΙΡΤ', 'BEHIPT'))[char])
            continue
        base = normalize('NFD',char)[0]
        if (base in 'MIJGQaeglλα1æBDEFHLPRTftÆŒSs' or char in 'Ŀŀ'
                or (weight < 400 and any(mark in normalize('NFD',char) for mark in '\u0304\u0308'))):
            continue
        assert contour(face,name) == contour(native,upstream[cp]), (weight,char)
        assert face['hmtx'][name] == native['hmtx'][upstream[cp]], (weight,char)
    for name,lower,upper in [('S',8,32),('s',7,28),('s.sc',8,30)]:
        points, ends, flags = contour(face,name)
        original, old_ends, old_flags = contour(native,name)
        assert ends == old_ends and flags == old_flags
        assert face['hmtx'][name][0] == native['hmtx'][name][0]
        for cut,direction in [(lower,1),(upper,-1)]:
            dy = sum(points[i][1]-original[i][1] for i in (cut,cut+1))/2
            assert 20 <= direction*dy <= 34
            def tip_angle(coordinates):
                (x,y),(u,v) = coordinates[cut:cut+2]
                return degrees(atan2(v-y,u-x))
            assert abs(tip_angle(original)-tip_angle(points)-18) < 2.1
            assert abs(dist(*points[cut:cut+2])-dist(*original[cut:cut+2])) < 1.5
        for i,point in enumerate(points):
            if i not in range(lower-1,lower+3) and i not in range(upper-1,upper+3):
                assert point == original[i]
    points, ends, flags = contour(face,'g')
    original, native_ends, original_flags = contour(native,'g')
    # The descender and lower outside of the bowl remain native, as does
    # the floor of the counter where the upper-wall adjustment fades out.
    assert points[5:31] == original[7:33]
    start, native_start = ends[0]+1, native_ends[0]+1
    assert points[start+6:start+9] == original[native_start+6:native_start+9]
    assert flags[ends[0]+1:] == original_flags[native_ends[0]+1:]
    assert face['hmtx']['a'] == native['hmtx']['uni0251']
    ipa = native['glyf']['uni0251'].coordinates
    shoulder = face['glyf']['a'].coordinates
    assert shoulder[6][1] == shoulder[7][1] == shoulder[8][1] == ipa[6][1]
    assert shoulder[38][1] == shoulder[39][1] == shoulder[40][1] == ipa[39][1]
    assert 18 <= native['glyf']['uni0251'].xMax - face['glyf']['a'].xMax <= 30
    assert face['hmtx']['g'] == native['hmtx']['g']
    native_g = native['glyf']['G'].coordinates
    assert abs(g_bar(face)[1]-g_bar(face)[0] - (native_g[0][1]-native_g[-1][1])) <= 1
    assert contour(face,'M.science') == contour(native,'M')
    assert face['hmtx']['J'] == native['hmtx']['J.salt']
    assert face['glyf']['I'].xMax-face['glyf']['I'].xMin == native['glyf']['I.salt'].xMax-native['glyf']['I.salt'].xMin
    for ch in SCRIPTS + 'ᵈᵉʳˢªº':
        name = cmap[ord(ch)]
        assert contour(face,name) == contour(native,upstream[ord(ch)]), (weight,ch)
        assert face['hmtx'][name] == native['hmtx'][upstream[ord(ch)]], (weight,ch)
        if face['glyf'][name].isComposite():
            assert [c.getComponentInfo() for c in face['glyf'][name].components] == [
                c.getComponentInfo() for c in native['glyf'][upstream[ord(ch)]].components]
    native.close()


def g_bar(font):
    points = font['glyf']['G'].coordinates
    return next((y,v) for (x,y),(u,v) in zip(points,points[1:])
                if x == u and v > y and .50 < x/font['hmtx']['G'][0] < .54)


def verify(donor_path=None):
    repertoire = set(subset.parse_unicodes((DIST.parent/'source/repertoire.txt').read_text()))
    assert len(repertoire) == 295
    greek = 'ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩαβγδεζηθικλμνξοπρςστυφχψωϑϕϖϰϱϵ'
    assert set(map(ord, greek + 'ɪᴇ℃')) <= repertoire
    donor = None
    if donor_path:
        donor = TTFont(donor_path)
        opts = subset.Options()
        opts.glyph_names = True
        opts.layout_features = ['*']
        s = subset.Subsetter(options=opts)
        s.populate(unicodes=repertoire, glyphs=['uni0251','I.salt'])
        s.subset(donor)
    css_path = DIST/'molsans.css'
    css = css_path.read_text()
    MEMBERS['woff2/'+css_path.name] = css_path
    assert css.count('@font-face') == css.count("font-family: 'Molsans';") == len(STYLES)
    last_stem = 0
    for index,style in enumerate(STYLES,1):
        weight = index*100
        ps = f'Molsans-{style}'
        assert f"font-weight: {weight};\n  src: url('{ps}.woff2')" in css
        with TTFont(DIST/f'{ps}.ttf') as font, TTFont(DIST/f'{ps}.woff2') as web:
            cmap, glyf = font.getBestCmap(), font['glyf']
            assert set(cmap) == repertoire
            assert cmap == web.getBestCmap() and font.getGlyphOrder() == web.getGlyphOrder()
            assert font['hmtx'].metrics == web['hmtx'].metrics
            for name in font.getGlyphOrder():
                assert contour(font,name) == contour(web,name), (style,name)
            for f in (font,web):
                assert f['OS/2'].usWeightClass == weight
                assert f['name'].getDebugName(16) == 'Molsans'
                assert f['name'].getDebugName(6) == ps and f['name'].getDebugName(5) == 'Version 2.000'
                assert abs(f['head'].fontRevision-2.000) < 1/65536
                assert f['name'].getDebugName(17) == style
                assert f['name'].getDebugName(1) == ('Molsans' if style in ('Regular','Bold') else f'Molsans {style}')
                assert f['name'].getDebugName(2) == ('Bold' if style == 'Bold' else 'Regular')
                assert bool(f['OS/2'].fsSelection & 32) == bool(f['head'].macStyle & 1) == (weight == 700)
                assert 'The Noto Project Authors' in f['name'].getDebugName(0)
                assert 'fvar' not in f and 'gasp' in f
            for table in ('GSUB','GPOS','GDEF'):
                assert font.getTableData(table) == web.getTableData(table)
            features = {r.FeatureTag for r in font['GSUB'].table.FeatureList.FeatureRecord}
            assert {'ss01','calt','ccmp','sups','subs','liga'} <= features
            assert glyf['M'].yMax-glyf['M.low'].yMax == 24
            assert contour(font,'Mu') == contour(font,'M.science')
            assert all(glyf[cmap[ord(c)]].numberOfContours for c in greek + 'ɪᴇ℃')
            assert glyf['I'].numberOfContours == 1 and len(glyf['I'].coordinates) == 4
            stem = glyf['I'].xMax - glyf['I'].xMin
            assert stem > last_stem
            last_stem = stem
            assert glyf['l'].numberOfContours == glyf['lambda'].numberOfContours == 1
            for name, crown, join in [('a',7,11), ('g',0,4)]:
                glyph = glyf[name]
                arc = list(glyph.coordinates[crown:join+2])
                assert glyph.numberOfContours == 2
                assert all((flag & 1) == 0 for flag in glyph.flags[crown+1:join])
                assert arc[0][1] == arc[1][1]
                lean = .072 if name == 'a' else 0
                inside = 35 if name == 'a' else 47
                for edge,handle in [(join,join-1),(inside,inside+1)]:
                    x,y = glyph.coordinates[edge]
                    u,v = glyph.coordinates[handle]
                    assert abs((u-x)-lean*(v-y)) <= 1
                assert all(y >= v for (_,y),(_,v) in zip(arc,arc[1:]))
                verify_upper_shoulders(font,name,43 if name == 'a' else 38,inside)
            # Sample actual ink on both sides of the counter where the
            # shoulder lands. The published Black previously differed by 21 units.
            a = glyf['a']
            y = a.coordinates[11][1]+.1
            split = (a.coordinates[43][0]+a.coordinates[35][0])//2
            left = sum(ink(font,'a',(x+.5,y)) for x in range(a.xMin,split))
            right = sum(ink(font,'a',(x+.5,y)) for x in range(split,a.xMax+1))
            assert abs(left-right) <= 2, (style,left,right)
            e = glyf['e']
            for first,last in [(5,6),(32,33)] if weight <= 200 else [(5,6),(27,28)]:
                x,y = e.coordinates[first]
                u,v = e.coordinates[last]
                assert abs((v-y)/(u-x) - 0.2) < 0.003
            ae = glyf['ae']
            assert ae.numberOfContours == 3
            eye = ae.endPtsOfContours[-2]+1
            outer,left_eye,_ = ae.endPtsOfContours
            upper = eye+(7 if weight == 100 else 3)
            for indices in [(outer-17,outer-16,upper,upper+1),
                            (outer+1,left_eye,6,5)]:
                # The two ends of *each* half lie on one line, within grid rounding.
                intercepts = [y-.2*x for x,y in (ae.coordinates[i] for i in indices)]
                assert max(intercepts)-min(intercepts) <= 1.01
            for x in range(ae.coordinates[left_eye][0],ae.coordinates[6][0]+1,4):
                edge_y = ae.coordinates[6][1]+.2*(x-ae.coordinates[6][0])
                assert ink(font,'ae',(x,edge_y+10))
            floor_x,floor_y = ae.coordinates[outer+7]
            left_x,left_y = ae.coordinates[outer+1]
            assert left_y + .2*(floor_x-left_x) - floor_y >= 60
            verify_spacing(font)
            verify_open_bowl(font,'G','O')
            verify_open_bowl(font,'g.sc','o.sc')
            bottom,top = g_bar(font)
            assert abs(top - (357+min(18,(weight-100)*.06))) <= 2
            if weight in (100,400):
                assert (bottom,top) == ((334,359) if weight == 100 else (295,375))
            assert all(ink(font,'G',(450,y)) for y in (bottom+1,top-1))
            assert not any(ink(font,'G',(450,y)) for y in (bottom-1,top+1))
            if weight == 100:
                # Across the upper-left shoulder, along a unit-length radial.
                thickness = sum(ink(font,'e',(280-.8*r,268+.6*r)) for r in range(100,320))
                assert 24 <= thickness <= 28
            assert -20-.34*stem <= glyf['Q'].yMin < -10 and glyf['Q'].numberOfContours == 2
            # The tail must reach into the counter, even as heavier bowls narrow it.
            assert any(ink(font,'Q',(x,195)) and not ink(font,'O',(x,195))
                       for x in range(font['hmtx']['Q'][0]//2,glyf['O'].xMax,4))
            for name in ('one','one.lf','one.osf'):
                coords = contour(font,name)[0]
                floor = [x for x,y in coords if y == 0]
                assert len(floor) == 2 and max(floor)-min(floor) > .4*font['hmtx'][name][0]
            assert glyf['one.tosf'].components[0].glyphName == 'one.osf'
            assert glyf['alpha'].numberOfContours == 2
            def right_edge(y):
                return next(x for x in range(glyf['alpha'].xMax,0,-2) if ink(font,'alpha',(x,y)))
            assert right_edge(480) > right_edge(270) + 25
            # The thicker crossing naturally occupies more of the waist.
            assert right_edge(50) > right_edge(270) + (50 if weight <= 400 else 15)
            for char in 'èéêë':
                assert glyf[cmap[ord(char)]].components[0].glyphName == 'e'
            assert glyf['J'].yMin == glyf['o'].yMin and glyf['J'].yMax == glyf['I'].yMax
            assert contour(font,'J') == contour(font,'J.salt')
            assert font['hmtx']['ldot'][0] >= font['hmtx']['l'][0]
            for char in 'àáâãäåā':
                name = cmap[ord(char)]
                assert glyf[name].components[0].glyphName == 'a'
                assert font['hmtx'][name][0] == font['hmtx']['a'][0]
            assert glyf['amacron'].components[1].y == 22
            for ch, count in zip(SIGNS, (1,1,1,2,2,1,2,2)):
                assert glyf[cmap[ord(ch)]].numberOfContours == count, (style,ch)
            if donor:
                audit_noto(donor,font,weight)
            for ext in ('ttf','woff2'):
                name = f'{ps}.{ext}'
                MEMBERS[f'{ext}/{name}'] = DIST/name
    if donor:
        donor.close()
    with ZipFile(DIST/'Molsans-Family.zip') as archive:
        assert set(archive.namelist()) == set(MEMBERS)
        for name,path in MEMBERS.items():
            assert archive.read(name) == path.read_bytes(), name


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('noto', nargs='?', type=Path)
    verify(parser.parse_args().noto)
    print('Molsans v2.0 verified in all nine weights, TTF, WOFF2, CSS and ZIP.')
