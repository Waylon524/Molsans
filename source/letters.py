"""Molsans signature letters built from outlines in the static Noto instance."""
from copy import deepcopy
from math import cos, hypot, radians, sin

import pathops
from fontTools.misc.bezierTools import splitQuadraticAtT
from fontTools.misc.roundTools import otRound
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from joins import LETTER_JOINS, round_joins


def round_bowl_join(glyph, model, outside, counter, lean=0):
    """Fit both upper shoulders around a common crown axis using the native o."""
    pts = glyph.coordinates
    left, crown, right = outside
    inner_left, inner_crown, inner_right = counter
    # Register the outer and inner crowns over the bowl itself. In the donor
    # the crown of an earless Black g was over 70 units left of its counter.
    axis = sum(pts[i][0] for i in (left,right,inner_left,inner_right))/4
    for l,top,r in (outside,counter):
        y = pts[top][1]
        rise = y-(pts[l][1]+pts[r][1])/2
        pts[top] = otRound(axis + lean*rise/2), y
    # The leaning upright widens the outside of a's right shoulder. Carry
    # the counter toward it in proportion to the actual crown thickness.
    x,y = pts[inner_crown]
    pts[inner_crown] = x+otRound(lean*(pts[crown][1]-y)*.85), y

    def shoulder(top_index, side_index, tangent, indices, middle_shift=0):
        x0,y0 = pts[top_index]
        x1,y1 = pts[side_index]
        top, *handles, side = (model.coordinates[i] for i in indices)
        fitted = []
        for i,(x,y) in enumerate(handles):
            u = (x-top[0])/(side[0]-top[0])
            v = (y-top[1])/(side[1]-top[1])
            height = y0 + v*(y1-y0)
            px = x0 + u*(x1-x0) + tangent*(u-v)*(y0-y1)
            if i == 1:
                px += middle_shift
            fitted.append((otRound(px),otRound(height)))
        return fitted

    def slope(side, adjacent):
        x,y = pts[side]
        u,v = pts[adjacent]
        return (u-x)/(v-y)

    outside_model, inside_model = (14,15,16,17,0), (30,29,28,27,26)
    # Follow a's lean through the eye as well as at its very top, leaving
    # the handles at both tangent points free of lateral displacement.
    eye_shift = .40*lean*(pts[crown][1]-pts[inner_crown][1])
    # Store each contour in its original direction, including the two arcs
    # of g whose crown coincides with the first point of their contour.
    outer_end, inner_end = glyph.endPtsOfContours
    left_stop = crown if left < crown else outer_end+1
    right_stop = inner_crown if inner_right < inner_crown else inner_end+1
    replacements = [
        (left,left_stop,shoulder(crown,left,slope(left,left-1),outside_model)[::-1]),
        (crown,right,shoulder(crown,right,lean,outside_model)),
        (inner_crown,inner_left,shoulder(inner_crown,inner_left,slope(inner_left,inner_left+1),inside_model,eye_shift)),
        (inner_right,right_stop,shoulder(inner_crown,inner_right,lean,inside_model,eye_shift)[::-1]),
    ]
    coords = list(pts)
    for start,stop,handles in sorted(replacements,reverse=True):
        coords[start+1:stop] = handles
        glyph.flags[start+1:stop] = bytes(len(handles))
        if start <= outer_end:
            glyph.endPtsOfContours[0] += len(handles)-(stop-start-1)
    glyph.coordinates = GlyphCoordinates(coords)
    glyph.endPtsOfContours[1] = len(coords)-1
    glyph.removeHinting()
    return glyph


def earless_g(source, model):
    glyph = deepcopy(source)
    p = glyph.coordinates
    # Give the shoulder more room to turn into the descender. Leave enough
    # straight inner stem between the upper and lower halves of the bowl.
    side_y = p[48][1]-min(16,otRound(.45*(p[48][1]-p[47][1])))
    p[6] = p[6][0],side_y
    p[48] = p[48][0],side_y
    # In the heavier instances the left wall of g is wider than the stem.
    # Centre the upper counter and ease back into its original floor.
    offset = ((p[39][0]-p[32][0])-(p[6][0]-p[48][0]))/2
    floor = p[42][1]
    for i in range(35,52):
        x,y = p[i]
        t = min(1,max(0,(y-floor)/(side_y-floor)))
        p[i] = x-otRound(offset*t*t*(3-2*t)),y
    for i in (46,47):
        p[i] = p[48][0],p[i][1]
    return round_bowl_join(glyph,model,(32,0,6),(39,35,48))


def rising_e(source, lift=0):
    result = deepcopy(source)
    eye = source.endPtsOfContours[-2] + 1
    pivot = (source.coordinates[5][0] + source.coordinates[6][0]) / 2
    # Both edges rise one unit per five across the aperture. Ease the
    # displacement out through the adjacent controls, before the crown.
    for index, influence in ((3,.5), (4,1), (5,1), (6,1), (7,.55),
                             (eye+2,.55), (eye+3,1), (eye+4,1), (eye+5,.55)):
        x, y = source.coordinates[index]
        result.coordinates[index] = x, y + otRound(((x-pivot)*.2+lift)*influence)
    result.removeHinting()
    return result


def thin_e(source, lift=0):
    # Clip the original Noto curves where they meet each edge of the tilted
    # bar. Moving their handles independently would vary the bowl thickness.
    p = source.coordinates
    eye = source.endPtsOfContours[-2]+1
    pivot = (p[5][0]+p[6][0])/2
    slope = .2
    depth = (p[eye+3][1]-p[6][1]) * hypot(1, slope)

    def midpoint(i, j):
        return tuple((a+b)/2 for a,b in zip(p[i],p[j]))

    def clip(segment, height):
        def side(pt):
            return pt[1] - p[6][1] - slope*(pt[0]-pivot) - height - lift
        lo, hi = 0., 1.
        assert side(segment[0])*side(segment[-1]) < 0
        for _ in range(24):
            t = (lo+hi)/2
            left, right = splitQuadraticAtT(*segment,t)
            if side(left[0])*side(right[0]) > 0:
                lo = t
            else:
                hi = t
        return left, right

    lower_left = (p[6],p[7],midpoint(7,8))
    upper_right, _ = clip((midpoint(2,3),p[3],p[4]),0)
    _, bottom = clip(lower_left,0)
    bridge, _ = clip(lower_left,depth)
    _, counter = clip((p[eye+4],p[eye+5],midpoint(eye+5,eye+6)),depth)
    # The lowercase ae has the same two joins, with an extra counter between
    # them. Keep everything between these two local replacements intact.
    connector = (p[6][0], (p[eye+3][1]+p[6][1])/2)
    coords = list(p[:3]) + [*upper_right,*bottom] + list(p[8:eye+4])
    coords += [connector,p[6],*bridge[1:],*counter] + list(p[eye+6:])
    flags = source.flags
    result = deepcopy(source)
    result.coordinates = GlyphCoordinates([(otRound(x),otRound(y)) for x,y in coords])
    result.flags = bytearray([*flags[:3],1,0,1,1,0,1,*flags[8:eye+4],
                              0,1,0,1,1,0,1,*flags[eye+6:]])
    result.flags[0] &= 1
    result.endPtsOfContours = [end+1 for end in source.endPtsOfContours[:-1]] + [len(coords)-1]
    result.removeHinting()
    return result


def lift_e_terminal(glyph):
    # Both the light and regular bar constructions leave the cap eleven
    # points before the end of the outside contour.
    cap = glyph.endPtsOfContours[0] - 11
    for index, dx, dy in ((cap-1, 4, 7), (cap, 15, 26), (cap+1, 15, 26), (cap+2, 4, 7)):
        x, y = glyph.coordinates[index]
        glyph.coordinates[index] = x + dx, y + dy
    return glyph


def thicken_e_bar(glyph):
    p = glyph.coordinates
    outer_end = glyph.endPtsOfContours[0]
    light = not glyph.flags[4] & 1
    right = outer_end + (9 if light else 5)
    # Keep the counter open by adding weight to the lower edge of the bar.
    bar = (p[right][1] - .2 * p[right][0]) - (p[5][1] - .2 * p[5][0])
    growth = min(8, max(3, otRound(.065 * bar)))
    for index, amount in ((5, growth), (6, growth), (7, otRound(growth / 3))):
        x, y = p[index]
        p[index] = x, y - amount
    return glyph


def short_foot_a(source, model):
    a = deepcopy(source)
    p = a.coordinates
    stem = p[12][0]
    side_y = p[36][1]
    p[12] = stem,side_y
    left = p[6][0] - 75
    lean = .072
    for i,(x,y) in enumerate(p):
        blend = min(1, max(0, (x-left)/160))
        dx = lean * max(0,y-120) * blend
        if 15 <= i <= 25 and x > stem:
            dx -= .30*(x-stem)
        p[i] = otRound(x+dx), y

    # Shift the counter toward the fuller side. The original offset is
    # negligible in Thin and more pronounced above mid-height in Black.
    left_stroke = p[42][0]-p[3][0]
    right_stroke = p[12][0]-p[36][0]
    correction = max(0, (left_stroke-right_stroke)/2)
    floor,roof = p[31][1],p[39][1]
    for i in range(31,len(p)):
        x,y = p[i]
        if y <= side_y:
            t = max(0,(y-floor)/(side_y-floor))
            influence = t*t*(3-2*t)
        else:
            t = min(1,(y-side_y)/(roof-side_y))
            influence = 1+t*t*(3-2*t)
        p[i] = x-otRound(correction*influence), y
    # Carry the tangent through the short straight segment below the eye.
    for i in (34,35):
        p[i] = otRound(p[36][0]+lean*(p[i][1]-side_y)),p[i][1]
    return round_bowl_join(a,model,(3,6,12),(42,39,36),lean)


def continuous_ae(glyph, counter_drop=0):
    """Continue the e crossbar through the left bowl on two parallel rails."""
    p = glyph.coordinates
    outer_end, left_end, last = glyph.endPtsOfContours
    # The two contours of the left bowl end at the shared central stroke.
    left_eye = outer_end+1
    upper_join = outer_end-16
    right_eye = left_end+1
    # Give the small left counter some of the added depth of the heavy bowl.
    for i in range(left_eye+3,left_end):
        x,y = p[i]
        p[i] = x, y-counter_drop
    # The long straight segment of the upper eye is the top edge of the bar.
    upper_left = max((i for i in range(right_eye,last) if glyph.flags[i]&glyph.flags[i+1]&1),
                     key=lambda i: p[i+1][0]-p[i][0])
    slope = .2
    low = p[6][1] - slope*p[6][0]
    high = p[upper_left][1] - slope*p[upper_left][0]

    def rail(index, offset):
        x,_ = p[index]
        p[index] = x, otRound(offset+slope*x)

    # Retain the floor and the vertical tangent at the far left. The widest
    # part of the bowl moves down with the bar, avoiding a pinched counter.
    side = outer_end-21
    drop = (p[upper_join][1] - (high+slope*p[upper_join][0]))*.40
    for index, fraction in [(side-2,.22),(side-1,.72),(side,1),(left_eye+3,1),
                            (left_eye+4,.64)]:
        x,y = p[index]
        p[index] = x, otRound(y-drop*fraction)

    # Ease both upper-left curves into the same oblique strip. Keep each
    # handle below its rail until the final tangent, avoiding a flat spot.
    for base,first,offset in [(side,side+1,high),(left_eye+3,left_eye+2,low)]:
        x,y = p[base]
        rise = offset+slope*x-y
        p[first] = x,otRound(y+.71*rise)
    x,_ = p[side+2]
    p[side+2] = x,otRound(high+slope*x-.12*(high+slope*p[side][0]-p[side][1]))

    # Shorten the right wall of the left counter proportionally to its new
    # height, preserving the vertical tangent where it meets the underside.
    floor = p[left_eye+6][1]
    scale = (low+slope*p[left_end][0]-floor)/(p[left_end][1]-floor)
    for index in range(left_eye+7,left_end):
        x,y = p[index]
        p[index] = x, otRound(floor+(y-floor)*scale)
    for i in (upper_join-2,upper_join-1,upper_join,upper_left,upper_left+1):
        rail(i,high)
    for i in (left_eye+1,left_eye,left_end,6,5):
        rail(i,low)
    if counter_drop:
        # The left extremum needs a vertical tangent between floor and roof.
        wall = left_eye+3
        x,y = p[wall]
        height = low+slope*x-floor
        y = min(y, otRound(floor+.55*height))
        p[wall] = x,y
        p[wall-1] = x,otRound(y+.70*(low+slope*x-y))
        p[wall+1] = x,otRound(floor+.42*(y-floor))
    return glyph


def curled_s(source, terminals):
    """Turn each terminal and its two tangent handles as one piece."""
    result = deepcopy(source)
    points = source.coordinates
    angle = radians(18)
    for rim, cut, inside in terminals:
        tip_x,tip_y = ((a+b)/2 for a,b in zip(points[cut],points[cut+1]))
        bowl_x,bowl_y = ((a+b)/2 for a,b in zip(points[rim],points[inside]))
        pivot_x,pivot_y = (tip_x+bowl_x)/2,(tip_y+bowl_y)/2
        for i in range(cut-1,cut+3):
            x,y = points[i]
            dx,dy = x-pivot_x,y-pivot_y
            result.coordinates[i] = (otRound(pivot_x + cos(angle)*dx + sin(angle)*dy),
                                     otRound(pivot_y - sin(angle)*dx + cos(angle)*dy))
    result.removeHinting()
    return result


def open_bowl_g(font, name, round_name, shaping=0.):
    """Open the matching O at the upper right and join a bar across its eye."""
    glyf = font['glyf']
    source, model = glyf[name], glyf[round_name]
    ring = pathops.Path()
    model.draw(ring.getPen(),glyf)
    outer, eye = ring.contours
    x0,y0,x1,y1 = outer.bounds
    ix0,_,ix1,_ = eye.bounds
    left = source.xMin
    right = font['hmtx'][name][0] - left
    sy = (source.yMax-source.yMin)/(y1-y0)
    dy = source.yMin-sy*y0
    sx = (right-left)/(x1-x0)
    outer = outer.transform(sx,0,0,sy,left-sx*x0,dy)
    # Fit the counter separately to retain the side strokes of this weight.
    inside_left,inside_right = left+(ix0-x0), right-(x1-ix1)
    inner_sx = (inside_right-inside_left)/(ix1-ix0)
    eye = eye.transform(inner_sx,0,0,sy,inside_left-inner_sx*ix0,dy)

    axis = outer.points[0][1]  # Rightmost on-curve point of either O master.
    bar_lift = otRound(18*shaping)
    bar_top = axis+bar_lift
    bar_start = 0 if name == 'G' else 31
    thickness = source.coordinates[bar_start][1]-source.coordinates[bar_start-1][1]
    center = (left+right)/2
    bar_left = otRound(center+.015*(right-left))
    far = right + (right-left)
    def polygon(points):
        path = pathops.Path()
        path.moveTo(*points[0])
        for pt in points[1:]:
            path.lineTo(*pt)
        path.close()
        return path

    bar = polygon([(bar_left,bar_top-thickness),(far,bar_top-thickness),
                   (far,bar_top),(bar_left,bar_top)])
    # Slide the apex along the existing cut to keep the upper terminal fixed.
    cut_slope = .66
    opening = polygon([(center+bar_lift/cut_slope,bar_top),(far,bar_top),
                       (far,axis+cut_slope*(far-center))])
    # Cut the aperture and the counter together. The crossbar terminates
    # against the same outer contour that runs down both sides of the bowl.
    eye = pathops.op(eye,bar,pathops.PathOp.DIFFERENCE)
    eye = pathops.op(eye,opening,pathops.PathOp.UNION)
    glyph = path_glyph(pathops.op(outer,eye,pathops.PathOp.DIFFERENCE))
    if shaping:
        # Push both edges outward together below the bar. Fade into the
        # floor of the bowl, keeping its lowest point and tangent in place.
        for i,(x,y) in enumerate(glyph.coordinates):
            if x > bar_left and y < bar_top:
                t = min(1,(x-bar_left)/(.60*(right-bar_left)))
                sweep = .045*shaping*(bar_top-y)*t*t*(3-2*t)
                glyph.coordinates[i] = otRound(x+sweep), y
    # A cut very near a quadratic endpoint can round its handle onto the
    # endpoint. This remaining segment is straight on the TrueType grid.
    for i in range(len(glyph.coordinates)-2,0,-1):
        if (not glyph.flags[i]&1 and glyph.flags[i-1]&glyph.flags[i+1]&1
                and glyph.coordinates[i] in (glyph.coordinates[i-1],glyph.coordinates[i+1])):
            del glyph.coordinates[i]
            del glyph.flags[i]
            glyph.endPtsOfContours[0] -= 1
    return glyph


def path_glyph(path):
    path = pathops.simplify(path, clockwise=True)
    path.convertConicsToQuads(.2)
    pen = TTGlyphPen(None)
    path.draw(Cu2QuPen(pen, max_err=.35))
    return pen.glyph()


def crossed_q(font):
    bowl = font['glyf']['O']
    path = pathops.Path()
    bowl.draw(path.getPen(),font['glyf'])
    stem = bowl.coordinates[18][0] - bowl.xMin
    left, right = bowl.xMin+stem/2, bowl.xMax-stem/2
    width = right-left
    # The old Molsans tail crosses the counter and ends near the baseline.
    tail = pathops.Path()
    tail.moveTo(left+.64*width, .295*bowl.yMax)
    tail.lineTo(right+.01*width, -.028*bowl.yMax)
    tail.stroke(.87*stem,pathops.LineCap.BUTT_CAP,pathops.LineJoin.MITER_JOIN,4)
    return path_glyph(pathops.op(path,tail,pathops.PathOp.UNION))


def loop_alpha(source):
    # Fit the original Molsans crossed loop to Noto's bowl height and use
    # the Noto alpha's vertical and horizontal stroke widths independently.
    p = source.coordinates
    vertical = p[45][0]-p[4][0]
    horizontal = p[7][1]-p[42][1]
    left = source.xMin + vertical/2
    bottom, top = source.yMin+horizontal/2, source.yMax-horizontal/2
    sx = (source.xMax - vertical/4 - left)/(540-82)
    sy = (top-bottom)/(493-32)
    def pt(x,y):
        return left+(x-82)*sx, (bottom+(y-32)*sy)*vertical/horizontal
    path = pathops.Path()
    path.moveTo(*pt(509,501))
    path.cubicTo(*pt(470,439),*pt(433,329),*pt(400,222))
    path.cubicTo(*pt(362,100),*pt(317,32),*pt(242,32))
    path.cubicTo(*pt(144,32),*pt(82,125),*pt(82,258))
    path.cubicTo(*pt(82,396),*pt(146,493),*pt(247,493))
    path.cubicTo(*pt(345,493),*pt(383,394),*pt(418,258))
    path.cubicTo(*pt(451,130),*pt(473,40),*pt(540,34))
    path.stroke(vertical,pathops.LineCap.BUTT_CAP,pathops.LineJoin.ROUND_JOIN,4)
    return path_glyph(path.transform(1,0,0,horizontal/vertical,0,0))


def footed_one(source, advance, thickness):
    p = list(source.coordinates)
    flags = list(source.flags)
    base = next(i for i in range(len(p)-1) if p[i][1] == p[i+1][1] == 0)
    right,left = p[base][0],p[base+1][0]
    center = (right+left)/2
    half = min(.29*advance, advance-center-16, center-16)
    lo,hi = otRound(center-half),otRound(center+half)
    p[base:base+2] = [(right,thickness),(hi,thickness),(hi,0),
                       (lo,0),(lo,thickness),(left,thickness)]
    flags[base:base+2] = [1]*6
    return contour_like(source,p,flags)


def bent_l(font):
    # Splice the lower contours of Noto t onto the native l upright. Narrow
    # only the sweep beyond the right edge of the stem to fit l's advance.
    g = font['glyf']
    foot, stem = g['t'], g['l']
    outer, inner = stem.xMin, stem.xMax
    t_outer, t_inner = foot.coordinates[11][0], foot.coordinates[22][0]
    tip = font['hmtx']['l'][0] - 20
    def point(i):
        x, y = foot.coordinates[i]
        if x > t_inner:
            sweep = (x-t_inner)/(foot.xMax-t_inner)
            nx = inner + sweep*(tip-inner)
            y += otRound(12*sweep*sweep)
        else:
            nx = outer + (x-t_outer)*(inner-outer)/(t_inner-t_outer)
        return otRound(nx), y
    ids = [*range(22,25), *range(12)]
    coords = [(outer, stem.yMax), (inner, stem.yMax)] + [point(i) for i in ids]
    # At high weights the native t leaves too little room for l's return.
    # Start the bend higher and reduce the rise of the tip, keeping the
    # outside bearing fixed for ls, the fl ligatures and the Catalan dot.
    blend = max(0, (font['OS/2'].usWeightClass - 400) / 500)
    if blend:
        run = tip - inner
        floor = coords[5][1]
        base = coords[12][0]
        arc = [
            (inner, floor+86), (inner, floor+26), (inner+.20*run, floor),
            (inner+.59*run, floor), (inner+.76*run, floor),
            (tip-.08*run, floor+5), (tip, floor+8),
            (tip, 5), (tip-.2*run, -2), (base+.5*run, -10), (base, -10),
        ]
        for i, (x,y) in enumerate(arc, 2):
            u,v = coords[i]
            coords[i] = otRound(u+(x-u)*blend), otRound(v+(y-v)*blend)
    return contour_like(foot, coords, [1, 1] + [foot.flags[i] & 1 for i in ids])


def contour_like(source, points, flags):
    glyph = deepcopy(source)
    glyph.coordinates = GlyphCoordinates(points)
    glyph.flags = bytearray(flags)
    glyph.endPtsOfContours = [len(points)-1]
    glyph.numberOfContours = 1
    glyph.removeHinting()
    return glyph


def bent_lambda(original):
    # Reflect the actual right foot into the two rails of the left diagonal.
    # Interpolation between the rails keeps their separate slopes at the join.
    pts = original.coordinates
    def rail(i, j, y):
        x0,y0 = pts[i]
        x1,y1 = pts[j]
        return x0 + (x1-x0)*(y-y0)/(y1-y0)
    def mirror(point):
        x,y = point
        inner, outer = rail(4,5,y), rail(33,34,y)
        a, b = rail(14,15,y), rail(16,17,y)
        return otRound(a + (b-a)*(x-inner)/(outer-inner)), y
    ids = [*range(4,-1,-1), *range(45,33,-1)]
    points = list(pts[:15]) + [mirror(pts[i]) for i in ids] + list(pts[17:])
    flags = list(original.flags[:15]) + [original.flags[i] for i in ids] + list(original.flags[17:])
    return contour_like(original, points, [f & 1 for f in flags])


def apply_letters(font, accent_source):
    g, hm = font['glyf'], font['hmtx']
    def put(name, glyph, advance=None):
        g[name] = glyph
        glyph.recalcBounds(g)
        hm[name] = (hm[name][0] if advance is None else advance), glyph.xMin

    # Native m supplies both arches. Extend only its straight uprights.
    native_m = g['M']
    put('M.science', deepcopy(native_m), hm['M'][0])
    # Greek capital mu references the Latin M upstream. Keep its diagonals
    # even when the Latin letter uses the double arch.
    g['Mu'].components[0].glyphName = 'M.science'
    for name, top in [('M', native_m.yMax), ('M.low', native_m.yMax-24)]:
        arches = deepcopy(g['m'])
        dx = otRound((hm['M'][0] - hm['m'][0])/2)
        lift = top - arches.yMax
        for i,(x,y) in enumerate(arches.coordinates):
            arches.coordinates[i] = x+dx, y+lift if y else 0
        put(name, arches, hm['M'][0])

    upright = deepcopy(g['I.salt'])
    upright.coordinates.translate((otRound((hm['I'][0]-hm['I.salt'][0])/2), 0))
    put('I', upright)
    # Noto's Latin alpha already has a single bowl and an upturned exit.
    # Its own advance leaves space for the foot; propagate that to the accents.
    alpha = 'uni0251'
    width_delta = hm[alpha][0]-hm['a'][0]
    shift = otRound(width_delta/2)
    put('a', short_foot_a(g[alpha],g['o']), hm[alpha][0])
    put('g', earless_g(g['g'],g['o']))
    weight = font['OS/2'].usWeightClass
    # Intermediate light faces ease into the approved Regular G and fillets.
    shaping = min(1., (weight-100)/300)
    tilt_bar = thin_e if weight <= 200 else rising_e
    put('e', thicken_e_bar(lift_e_terminal(tilt_bar(g['e']))))
    # The longer ae bridge already crosses the next curve segment at 200.
    tilt_ae = thin_e if weight == 100 else rising_e
    heavy = max(0., (weight-400)/500)
    ae = tilt_ae(g['ae'],lift=10+otRound(24*heavy))
    put('ae', continuous_ae(ae,counter_drop=otRound(16*heavy)))
    for name, terminals in [('S', ((4,8,12),(29,32,36))),
                            ('s', ((4,7,11),(25,28,32))),
                            ('s.sc', ((4,8,12),(27,30,34)))]:
        put(name, curled_s(g[name],terminals))
    put('G', open_bowl_g(font,'G','O',shaping))
    put('g.sc', open_bowl_g(font,'g.sc','o.sc'))
    put('Q', crossed_q(font))
    put('alpha', loop_alpha(g['alpha']))
    bar = g['equal'].coordinates
    foot_thickness = bar[1][1]-bar[0][1]
    for name in ('one','one.lf','one.osf'):
        put(name, footed_one(g[name],hm[name][0],foot_thickness))
    # Noto's upright J alternate has a baseline hook with its own sidebearings.
    # Align its actual lowest point to the bowl of o, leaving cap height fixed.
    baseline_j = deepcopy(g['J.salt'])
    shift_hook = g['o'].yMin - baseline_j.yMin
    for i,(x,y) in enumerate(baseline_j.coordinates):
        if y < baseline_j.yMax:
            baseline_j.coordinates[i] = x, y + shift_hook
    put('J', baseline_j, hm['J.salt'][0])
    put('J.salt', deepcopy(baseline_j))
    put('l', bent_l(font))
    lam = bent_lambda(g['lambda'])
    lam.recalcBounds(g)
    inset = g['lambda'].xMin - lam.xMin
    lam.coordinates.translate((inset,0))
    put('lambda', lam, hm['lambda'][0]+inset)
    for name,corners in LETTER_JOINS.items():
        put(name,round_joins(g[name],corners,otRound(8+6*shaping)))

    for name in font.getGlyphOrder():
        letter = g[name]
        if not letter.isComposite() or letter.components[0].glyphName != 'a':
            continue
        for mark in letter.components[1:]:
            mark.x += shift
            if name == 'amacron':
                mark.y += 22
        put(name, letter, hm[name][0]+width_delta)
    for lookup in font['GPOS'].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            if hasattr(sub,'BaseCoverage') and 'a' in sub.BaseCoverage.glyphs:
                index = sub.BaseCoverage.glyphs.index('a')
                record = deepcopy(sub.BaseArray.BaseRecord[index])
                sub.BaseArray.BaseRecord[index] = record
                for anchor in record.BaseAnchor:
                    if anchor:
                        anchor.XCoordinate += shift
            if hasattr(sub,'BaseCoverage') and 'M' in sub.BaseCoverage.glyphs:
                index = sub.BaseCoverage.glyphs.index('M')
                for name in ('M.science', 'M.low'):
                    record = deepcopy(sub.BaseArray.BaseRecord[index])
                    for anchor in record.BaseAnchor:
                        if anchor and name == 'M.low' and anchor.YCoordinate > 0:
                            anchor.YCoordinate -= 24
                    sub.BaseCoverage.glyphs.append(name)
                    sub.BaseArray.BaseRecord.append(record)
    if accent_source is not None:
        # All native composed and combining forms reference these two shapes.
        for name in ('macronmod','dieresis'):
            pen = TTGlyphPen(None)
            accent_source[name].draw(pen)
            mark = pen.glyph()
            mark.recalcBounds(g)
            original = g[name]
            mark.coordinates.translate((otRound((original.xMin+original.xMax-mark.xMin-mark.xMax)/2),
                                        otRound((original.yMin+original.yMax-mark.yMin-mark.yMax)/2)))
            put(name, mark)
    # Refresh bearings of the native composites with changed bases.
    for name in font.getGlyphOrder():
        if g[name].isComposite():
            g[name].recalcBounds(g)
            hm[name] = hm[name][0], g[name].xMin
    font.setGlyphOrder(list(g.glyphOrder))
