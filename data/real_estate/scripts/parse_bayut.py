"""R1.7 step 2: parse saved Bayut pages offline.

Reads raw/bayut_html/<type>_pNNN.html (ignored by Git) and writes:
- raw/bayut/items.jsonl: every structured listing record, with contact fields and phone
  numbers removed. This is the raw Bayut data that goes to Git.
- clean/listings_riyadh.csv: listing_id, type, district_id, district_raw, area_m2,
  asking_price_sar, ppm2_asking, beds, scraped_at. Property fields only: no names, phones
  or agent info. The price is an ASKING price, not a sale price.

Field names below are a best guess at schema.org JSON-LD (offers.price, floorSize.value,
address.addressLocality, numberOfRooms). The first run prints one item: check the names and
fix get_field() paths if they differ. Exits cleanly when there are no pages yet.
"""
import datetime as dt
import hashlib
import json
import re
import sys

import pandas as pd

from common import CLEAN, RAW, norm_name

HTML = RAW / 'bayut_html'
OUT = RAW / 'bayut'
DROP = re.compile(r'phone|mobile|whatsapp|email|contact|agent|agency|broker|seller|owner|user|profile|telephone|name_of', re.I)
PHONE = re.compile(r'(\+?966|00966|0)\s?5\d(?:[\s-]?\d){7}')


def ld_items(html: str):
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for b in data if isinstance(data, list) else [data]:
            if not isinstance(b, dict):
                continue
            for it in b.get('itemListElement', []):
                yield it.get('item', it) if isinstance(it, dict) else it


def scrub(x):
    if isinstance(x, dict):
        return {k: scrub(v) for k, v in x.items() if not DROP.search(k)}
    if isinstance(x, list):
        return [scrub(v) for v in x]
    return PHONE.sub('[removed]', x) if isinstance(x, str) else x


def get_field(item, *paths):
    for path in paths:
        v = item
        for k in path.split('.'):
            v = v.get(k) if isinstance(v, dict) else (v[0].get(k) if isinstance(v, list) and v and isinstance(v[0], dict) else None)
        if v not in (None, ''):
            return v
    return None


def num(v):
    try:
        return float(str(v).replace(',', '').split()[0])
    except (ValueError, IndexError):
        return None


def row(item, kind, scraped_at):
    """Property fields ONLY: never seller, agent, phone or profile fields."""
    district = get_field(item, 'address.addressLocality', 'address.streetAddress', 'containedInPlace.name')
    area = num(get_field(item, 'floorSize.value', 'floorSize', 'lotSize.value'))
    price = num(get_field(item, 'offers.price', 'offers.priceSpecification.price', 'price'))
    return {
        'listing_id': hashlib.sha1(str(get_field(item, 'url', '@id', 'name')).encode()).hexdigest()[:16],
        'type': kind,
        'district_raw': district,
        'area_m2': area,
        'asking_price_sar': price,
        'beds': num(get_field(item, 'numberOfRooms', 'numberOfBedrooms')),
        'scraped_at': scraped_at,
    }


def main():
    pages = sorted(HTML.glob('*.html'))
    if not pages:
        sys.exit('No saved pages in raw/bayut_html/ (Bayut returned 401 to the scraper). Nothing to parse.')
    OUT.mkdir(parents=True, exist_ok=True)
    rows, first = [], None
    with open(OUT / 'items.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        for p in pages:
            kind = p.stem.split('_p')[0]
            scraped_at = dt.datetime.fromtimestamp(p.stat().st_mtime).date().isoformat()
            for item in ld_items(p.read_text(encoding='utf-8')):
                clean = scrub(item)
                first = first or clean
                fh.write(json.dumps({'page': p.name, 'scraped_at': scraped_at, **clean}, ensure_ascii=False) + '\n')
                rows.append(row(clean, kind, scraped_at))
    print('first item (check the field names):')
    print(json.dumps(first, ensure_ascii=False, indent=2)[:1500])

    df = pd.DataFrame(rows).drop_duplicates('listing_id')
    names = pd.read_csv(CLEAN / 'district_names.csv').dropna(subset=['district_id']).drop_duplicates('variant')
    lookup = {**{norm_name(v): i for v, i in zip(names['variant'], names['district_id'])},
              **dict(zip(names['variant'], names['district_id']))}
    df['district_id'] = df['district_raw'].map(
        lambda s: lookup.get(str(s).strip(), lookup.get(norm_name(s))) if isinstance(s, str) else None)
    df['ppm2_asking'] = df['asking_price_sar'] / df['area_m2'].where(df['area_m2'] > 0)
    cols = ['listing_id', 'type', 'district_id', 'district_raw', 'area_m2', 'asking_price_sar', 'ppm2_asking', 'beds', 'scraped_at']
    df[cols].to_csv(CLEAN / 'listings_riyadh.csv', index=False, lineterminator='\n')
    print('rows per type:', df.groupby('type').size().to_dict(),
          '| district match rate:', round(df['district_id'].notna().mean(), 3))


if __name__ == '__main__':
    main()
