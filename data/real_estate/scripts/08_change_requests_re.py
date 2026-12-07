"""R2.15: build the real estate change-request set from human-written messages.

Label rules: docs/change_label_guide_real_estate.md. Reuses ml/training/change_data.py (same labels,
duplicate check, stratified test split and kappa as App Maker task 2.3).

    python data/real_estate/scripts/08_change_requests_re.py build   # raw/*.csv -> change_requests_re.csv + agreement sheet
    python data/real_estate/scripts/08_change_requests_re.py kappa   # after label_b is filled

Run from the repository root.
"""
from __future__ import annotations

import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

REPO = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(REPO))
from ml.training.change_data import agreement_sheet, build, kappa, load_raw, normalize  # noqa: E402

BASE = REPO / 'data' / 'real_estate' / 'change_requests_re'
RAW = BASE / 'raw'
OUT = REPO / 'data' / 'real_estate' / 'change_requests_re.csv'
SHEET_B = BASE / 'agreement_100_for_b.csv'      # given to the second labeller: no label_a
SHEET_KEY = BASE / 'agreement_100_key.csv'      # label_a, kept apart
GUIDE = REPO / 'docs' / 'change_label_guide_real_estate.md'
N_TEST, N_AGREE, TOO_CLOSE = 100, 100, 0.85


def guide_examples() -> list[str]:
    """The numbered examples in the guide: rows close to them are dropped (they teach the labels, not the model)."""
    text = GUIDE.read_text(encoding='utf-8').split('## Five examples per label')[1].split('## Borderline')[0]
    return [normalize(m) for m in re.findall(r'^\d+\.\s+(.+)$', text, flags=re.M)]


def cmd_build() -> None:
    raw = load_raw(RAW)
    examples = guide_examples()
    close = raw['text'].map(lambda t: any(SequenceMatcher(None, normalize(t), e).ratio() >= TOO_CLOSE
                                          for e in examples))
    if close.any():
        print(f'dropped {close.sum()} messages too close to the guide examples:',
              raw.loc[close, 'text'].tolist()[:10])
    data = build(raw[~close].reset_index(drop=True), max_test=N_TEST)
    data.to_csv(OUT, index=False, lineterminator='\n')

    sheet = agreement_sheet(data, n=N_AGREE)
    BASE.mkdir(exist_ok=True)
    sheet[['id', 'text', 'label_b']].to_csv(SHEET_B, index=False, lineterminator='\n')
    sheet[['id', 'label_a']].to_csv(SHEET_KEY, index=False, lineterminator='\n')

    print(f'{len(data)} messages -> {OUT.relative_to(REPO)}')
    print('per label:', data['label'].value_counts().to_dict())
    print('per language:', data['language'].value_counts().to_dict())
    print('split:', data['split'].value_counts().to_dict(), '(test is human-written and frozen)')
    print(f'blind sheet for the second labeller: {SHEET_B.relative_to(REPO)}')
    if len(data) < 300:
        print(f'note: {len(data)} of the ~300 target messages so far')


def cmd_kappa() -> None:
    sheet = pd.read_csv(SHEET_B, dtype=str).merge(pd.read_csv(SHEET_KEY, dtype=str), on='id')
    sheet['label_b'] = sheet['label_b'].fillna('').str.strip().str.lower()
    res = kappa(sheet)
    print(f"kappa {res['kappa']:.3f} on {res['n']} messages (raw agreement {res['agreement']:.0%}); "
          f"target >= 0.7")
    print('top confusions (label_a, label_b):', res['top_confusions'])


if __name__ == '__main__':
    {'build': cmd_build, 'kappa': cmd_kappa}.get(sys.argv[1] if len(sys.argv) > 1 else '', lambda: print(__doc__))()
