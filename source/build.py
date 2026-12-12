"""Build the nine static Molsans weights and package desktop and web fonts."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from latin import DIST, FACES, FAMILY, LICENSES, make_face, prepare_donor


def build(noto, output):
    with prepare_donor(noto) as donor, TemporaryDirectory(dir=output) as tmp:
        folder = Path(tmp)
        for style, weight in FACES:
            font = make_face(donor, style, weight)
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
            for name,path in files + [('woff2/'+css.name,css)] + list(LICENSES.items()):
                archive.writestr(ZipInfo(name),path.read_bytes(),compress_type=ZIP_DEFLATED)
        for path in folder.iterdir():
            path.replace(output/path.name)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('noto', type=Path, help='Noto Sans 2.015 variable TTF')
    build(parser.parse_args().noto, DIST)
