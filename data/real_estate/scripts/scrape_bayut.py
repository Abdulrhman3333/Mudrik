"""R1.7 step 1: save Bayut search result pages for Riyadh (for sale), one type at a time.

Status (6 Dec 2026): bayut.sa answered HTTP 401 to this script on the first request, so it
stops at once and nothing has been scraped. The team lead decides what to do next. Do NOT
add tricks to get past the block (browser headers, proxies, headless browsers).

Rules this script keeps:
- search result pages only; robots.txt is checked for every URL (and checked by eye too:
  Python's robotparser misses some wildcard rules). /property/details, /api/ and
  /riyadh-region/ are blocked by robots.txt. Aqar blocks its search pages, so no Aqar.
- 4 to 7 seconds between pages, at most MAX_PAGES per type.
- stops on 401, 403 or 429.
- HTML goes to raw/bayut_html/, which Git ignores (agent names and phone numbers).

Run from the repository root:  python data/real_estate/scripts/scrape_bayut.py
Then run parse_bayut.py (offline, as many times as needed).
"""
import random
import sys
import time
import urllib.robotparser

import requests

from common import RAW

BASE = 'https://www.bayut.sa'
UA = 'MudrikCapstone/0.1 (Tuwaiq Academy student project)'
MAX_PAGES = 30
# Page 1 URL, and the page-N URL with the page number replaced by {page}.
START = {
    'villa': ('https://www.bayut.sa/for-sale/villas/riyadh/', 'https://www.bayut.sa/for-sale/villas/riyadh/page-{page}/'),
    'apartment': ('https://www.bayut.sa/for-sale/apartments/riyadh/', 'https://www.bayut.sa/for-sale/apartments/riyadh/page-{page}/'),
    'land': ('https://www.bayut.sa/for-sale/residential-lands/riyadh/', 'https://www.bayut.sa/for-sale/residential-lands/riyadh/page-{page}/'),
}
STOP_CODES = {401, 403, 429}
OUT = RAW / 'bayut_html'   # ignored by Git


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rp = urllib.robotparser.RobotFileParser(BASE + '/robots.txt')
    rp.read()
    s = requests.Session()
    s.headers['User-Agent'] = UA
    for kind, (page1, page_n) in START.items():
        for page in range(1, MAX_PAGES + 1):
            url = page1 if page == 1 else page_n.format(page=page)
            if not rp.can_fetch(UA, url) or '/property/details' in url or '/api/' in url or '-region/' in url:
                print('robots.txt blocks', url)
                break
            r = s.get(url, timeout=30)
            if r.status_code in STOP_CODES:
                sys.exit(f'site refused ({r.status_code}) on {url}: stopping. Tell the team lead; do not work around it.')
            if r.status_code != 200:
                print('stop', kind, page, r.status_code)
                break
            (OUT / f'{kind}_p{page:03d}.html').write_text(r.text, encoding='utf-8')
            print(kind, page, len(r.text))
            time.sleep(random.uniform(4, 7))   # slow on purpose


if __name__ == '__main__':
    main()
