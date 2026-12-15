"""Small Benjamin Moore reference palette. HEX values are digital sRGB, not paint measurements."""

from .paint_palettes import Swatch

PALETTE_NAME = 'Benjamin Moore Favorites'
# Codes identify the paint independently of lighting, display, and physical swatch variation.
FAVORITES = (
    ('oc_65', 'OC-65', 'Chantilly Lace', '#F4F6F1'),
    ('oc_17', 'OC-17', 'White Dove', '#EFEEE5'),
    ('oc_117', 'OC-117', 'Simply White', '#F6F6ED'),
    ('oc_52', 'OC-52', 'Gray Owl', '#D3D4CC'),
    ('oc_20', 'OC-20', 'Pale Oak', '#DDD9CE'),
    ('hc_173', 'HC-173', 'Edgecomb Gray', '#D9D3C4'),
    ('hc_172', 'HC-172', 'Revere Pewter', '#CBC6B8'),
    ('oc_12', 'OC-12', 'Muslin', '#E1D6C1'),
    ('hc_114', 'HC-114', 'Saybrook Sage', '#B1B7A2'),
    ('smoke_2122_40', '2122-40', 'Smoke', '#BAC8C9'),
)
BY_ID = {key: (code, name, value) for key, code, name, value in FAVORITES}
ENUM_ITEMS = [(key, f'{name} · {code}', f'Digital reference {value}')
              for key, code, name, value in FAVORITES]


def swatch(key):
    code, name, value = BY_ID[key]
    rgb = tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return Swatch(code, name, rgb, PALETTE_NAME)


def choice(key):
    code, name, value = BY_ID[key]
    return {'id': 'bm-' + code.lower(), 'label': f'{name} · {code}', 'hex': value}
