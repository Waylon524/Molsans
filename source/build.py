"""Build Molsans directly from the variable Noto Sans source."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fontTools import subset
from fontTools.misc.roundTools import otRound
from fontTools.otlLib.builder import (buildCoverage, buildLigatureSubstSubtable, buildLookup,
                                     buildPairPosGlyphsSubtable, buildSingleSubstSubtable,
                                     buildValue)
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib.featureVars import buildFeatureRecord, sortFeatureList
from fontTools.varLib.instancer import instantiateVariableFont

from letters import apply_letters
from symbols import MISSING, add_relations

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
VERSION = '2.000'
FAMILY = 'Molsans'
NOTO_SHA256 = '7b8cac46a1c86d2533a616b1fcf4e1926b8e39bda69034508b0df96791f56d97'
STYLES = 'Thin ExtraLight Light Regular Medium SemiBold Bold ExtraBold Black'.split()
FACES = [(style, i*100) for i,style in enumerate(STYLES, 1)]


def extend_layout(font):
    table = font['GSUB'].table
    lookups = table.LookupList.Lookup
    records = table.FeatureList.FeatureRecord
    cmap = font.getBestCmap()
    def append(sub, flags=0):
        lookups.append(buildLookup([sub], flags=flags))
        return len(lookups)-1

    def contextual(inputs, following, action, flags=0):
        glyph_map = font.getReverseGlyphMap()
        sub = ot.ChainContextSubst()
        sub.Format = 3
        sub.BacktrackCoverage = []
        sub.InputCoverage = [buildCoverage(names, glyph_map) for names in inputs]
        sub.LookAheadCoverage = [buildCoverage(following, glyph_map)]
        rule = ot.SubstLookupRecord()
        rule.SequenceIndex, rule.LookupListIndex = 0, action
        sub.SubstLookupRecord = [rule]
        return append(sub, flags)

    lower = {name for cp,name in cmap.items() if chr(cp).islower()}
    lower_m = append(buildSingleSubstSubtable({'M':'M.low'}))
    dot = cmap[0xb7]
    # Match l·l only before the second l. Scientific multiplication uses the
    # native centred dot elsewhere. Explicit a + macron gets the lifted bar.
    catalan = []
    for base, dotted in [('l','ldot'), ('L','Ldot')]:
        lig = append(buildLigatureSubstSubtable({(base,dot):dotted}))
        catalan.append(contextual([[base],[dot]], [base], lig))
    macron = append(buildLigatureSubstSubtable({('a',cmap[0x304]):cmap[0x101]}))
    additions = {
        'calt':[contextual([['M']], lower, lower_m, flags=8)],
        'ss01':[append(buildSingleSubstSubtable({'M':'M.science','M.low':'M.science'}))],
        'ccmp':[*catalan, macron],
        'sups':[append(buildSingleSubstSubtable({
            cmap[ord(a)]:cmap[ord(b)] for a,b in zip('−-ders','⁻⁻ᵈᵉʳˢ')}))],
    }
    # Keep upstream shaping and kerning. Attach these few new lookups beside
    # the original ones, including language-specific Latin feature records.
    for tag, indices in additions.items():
        new_index = None
        seen = set()
        for script in table.ScriptList.ScriptRecord:
            if script.ScriptTag not in ('DFLT','latn','grek'):
                continue
            systems = [script.Script.DefaultLangSys] + [r.LangSys for r in script.Script.LangSysRecord]
            for system in filter(None, systems):
                existing = next((i for i in system.FeatureIndex if records[i].FeatureTag == tag), None)
                if existing is None:
                    if new_index is None:
                        new_index = len(records)
                        records.append(buildFeatureRecord(tag, indices))
                    system.FeatureIndex.append(new_index)
                elif existing != new_index and existing not in seen:
                    records[existing].Feature.LookupListIndex.extend(indices)
                    seen.add(existing)
    table.FeatureList.FeatureCount = len(records)
    table.LookupList.LookupCount = len(lookups)
    sortFeatureList(table)
    for name in ('M.low','M.science'):
        font['GDEF'].table.GlyphClassDef.classDefs[name] = 1


def add_optical_spacing(font):
    """Keep opposing tips apart without tracking the rest of the word."""
    glyf, metrics = font['glyf'], font['hmtx']
    cmap = font.getBestCmap()
    pairs = {('l', 's'): 18}

    def forms(name):
        if name == 'A':
            return [cmap[ord(c)] for c in 'AÀÁÂÃÄÅĀ']
        return ['f', 'f_f'] if name == 'f' else [name]

    def pad(left, right, delta):
        if delta > 0:
            for a in forms(left):
                for b in forms(right):
                    pairs[a,b] = otRound(delta)

    def separate(lefts, rights, gap, *, top=False):
        # Only compare the ends that face each other. For example, V's
        # upper left and K's lower right can overlap horizontally.
        def edge(name, extreme):
            g = glyf[name]
            baseline = g.yMax if top else 0
            return extreme(x for x,y in g.coordinates if abs(y-baseline) < 2)

        for left in lefts:
            right_edge = glyf['f'].xMax if left == 'f' else edge(left, max)
            for right in rights:
                space = metrics[left][0] + edge(right, min) - right_edge
                pad(left, right, gap-space)

    separate('f', ['T','V','W','X','Y','Z','seven'], 27, top=True)
    separate('AKRXk', 'AXx', 32)
    separate('KVWY', 'VWY', 30, top=True)
    separate('vwy', 'vwy', 26, top=True)

    # The f crossbar, not its overhanging ascender, faces the next
    # lowercase shoulder. Leave about the same opening after an r.
    x_height = glyf['v'].yMax
    bar = max(x for x,y in glyf['f'].coordinates if abs(y-x_height) < 2)
    for left, end in [('f', bar), ('r', glyf['r'].xMax)]:
        for right in 'vy':
            start = min(x for x,y in glyf[right].coordinates if y == glyf[right].yMax)
            pad(left, right, 32 - (metrics[left][0] + start - end))

    # The question mark faces the f ascender only from Regular upward.
    # These tips and the ends of R/S and v/Vmax meet near their ink bounds.
    def clearance(left, right, gap):
        space = metrics[left][0] + glyf[right].xMin - glyf[left].xMax
        pad(left, right, gap-space)

    if font['OS/2'].usWeightClass >= 400:
        clearance('f', 'question', 8)
    for left in 'AKR':
        clearance(left, 'slash', 34)
    for right in 'VWY':
        clearance('slash', right, 32)
    values = {key: (buildValue({'XAdvance': delta}), None) for key,delta in pairs.items()}
    pair = buildPairPosGlyphsSubtable(values, font.getReverseGlyphMap())
    table = font['GPOS'].table
    lookups = table.LookupList.Lookup
    index = len(lookups)
    lookups.append(buildLookup([pair]))
    table.LookupList.LookupCount = len(lookups)
    for record in table.FeatureList.FeatureRecord:
        if record.FeatureTag == 'kern':
            record.Feature.LookupListIndex.append(index)


def identify(font, style, weight, notices):
    names = font['name']
    ps = f'Molsans-{style}'
    full = f'{FAMILY} {style}'
    values = {
        0:names.getDebugName(0) + '. Molsans modifications copyright 2026 Weilun Qian.',
        1:FAMILY if style in ('Regular','Bold') else full,
        2:'Bold' if style == 'Bold' else 'Regular', 3:f'{ps}:{VERSION}',
        4:full, 5:f'Version {VERSION}', 6:ps, 13:notices,
        14:'https://openfontlicense.org/open-font-license-official-text/',
        16:FAMILY, 17:style,
    }
    for r in list(names.names):
        if r.nameID in values:
            names.setName(values[r.nameID],r.nameID,r.platformID,r.platEncID,r.langID)
    for i,s in values.items():
        names.setName(s,i,3,1,0x409)
    # Static family members do not need the donor's variable-axis names.
    names.removeNames(nameID=25)
    if 'STAT' in font:
        del font['STAT']
    font['head'].fontRevision = float(VERSION)
    font['head'].macStyle = (font['head'].macStyle & ~1) | (style == 'Bold')
    font['OS/2'].fsSelection = (font['OS/2'].fsSelection & ~0x60) | (0x20 if style == 'Bold' else 0x40)
    font['OS/2'].usWeightClass = weight
    font['OS/2'].recalcAvgCharWidth(font)
    font['OS/2'].recalcUnicodeRanges(font)


def build(noto, output):
    if sha256(noto.read_bytes()).hexdigest() != NOTO_SHA256:
        raise ValueError('Expected the original Noto Sans 2.015 variable TTF (wght, wdth).')
    licenses = {'OFL.txt':DIST/'OFL.txt', 'MIT-Molsans.txt':ROOT/'LICENSE'}
    notices = '\n\n'.join(path.read_text(encoding='utf-8') for path in licenses.values())
    repertoire = set(subset.parse_unicodes(Path(__file__).with_name('repertoire.txt').read_text()))
    with TTFont(noto, recalcTimestamp=False) as donor, TemporaryDirectory(dir=output) as tmp:
        if repertoire - donor.getBestCmap().keys() != set(map(ord,MISSING)):
            raise ValueError('The input repertoire or Noto symbol coverage changed.')
        opt = subset.Options()
        opt.glyph_names = opt.notdef_outline = True
        opt.name_IDs = opt.layout_features = ['*']
        sub = subset.Subsetter(options=opt)
        sub.populate(unicodes=repertoire, glyphs=['uni0251','I.salt'])
        sub.subset(donor)
        # The IPA alpha is a construction glyph, not an extra encoded letter.
        for table in donor['cmap'].tables:
            if table.isUnicode():
                table.cmap.pop(0x0251, None)
        folder = Path(tmp)
        for style, weight in FACES:
            font = instantiateVariableFont(donor, {'wght':weight,'wdth':100})
            # Taper the extra ink on Thin's dots and macrons up to Regular.
            accents = None
            if weight < 400:
                accent_weight = weight + otRound(65*(400-weight)/300)
                accents = donor.getGlyphSet(location={'wght':accent_weight})
            apply_letters(font, accents)
            add_relations(font)
            extend_layout(font)
            add_optical_spacing(font)
            identify(font, style, weight, notices)
            for ext in ('ttf','woff2'):
                font.flavor = None if ext == 'ttf' else ext
                font.save(folder/f'Molsans-{style}.{ext}')
            font.close()
        fonts = sorted(folder.glob('Molsans-*'))
        css = folder/'molsans.css'
        css.write_text('\n'.join(
            f"@font-face {{\n  font-family: '{FAMILY}';\n  font-style: normal;\n"
            f"  font-weight: {weight};\n  src: url('Molsans-{style}.woff2') format('woff2');\n}}\n"
            for style, weight in FACES), encoding='utf-8')
        with ZipFile(folder/'Molsans-Family.zip','w') as archive:
            files = [(f'{p.suffix[1:]}/{p.name}',p) for p in fonts]
            for name,path in files + [('woff2/'+css.name,css)] + list(licenses.items()):
                archive.writestr(ZipInfo(name),path.read_bytes(),compress_type=ZIP_DEFLATED)
        for path in folder.iterdir():
            path.replace(output/path.name)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('noto', type=Path, help='Noto Sans 2.015 variable TTF')
    build(parser.parse_args().noto, DIST)
