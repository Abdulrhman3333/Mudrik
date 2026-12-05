"""2.5: VINS conversion on a tiny fake VINS folder (no download needed)."""
from pathlib import Path

import pytest
from PIL import Image

from ml.training import prepare_modern as pm
from ml.training.prepare_ui import CLASS_NAMES, validate_yolo

XML = """<annotation><filename>{name}.jpg</filename><size><width>100</width><height>200</height></size>
{objects}</annotation>"""
OBJ = '<object><name>{n}</name><bndbox><xmin>{a}</xmin><ymin>{b}</ymin><xmax>{c}</xmax><ymax>{d}</ymax></bndbox></object>'


def make_screen(folder: Path, name: str, objects):
    (folder / 'Annotations').mkdir(parents=True, exist_ok=True)
    (folder / 'JPEGImages').mkdir(parents=True, exist_ok=True)
    body = ''.join(OBJ.format(n=n, a=a, b=b, c=c, d=d) for n, (a, b, c, d) in objects)
    (folder / 'Annotations' / f'{name}.xml').write_text(XML.format(name=name, objects=body))
    Image.new('RGB', (100, 200), 'white').save(folder / 'JPEGImages' / f'{name}.jpg')


def test_subset_detection():
    assert pm.subset_of(Path('All Dataset/iphone/Annotations/a.xml')) == 'iphone'
    assert pm.subset_of(Path('All Dataset/Rico/Annotations/a.xml')) == 'rico'
    assert pm.subset_of(Path('All Dataset/Android/Annotations/a.xml')) == 'android_new'


def test_voc_to_yolo_maps_and_drops():
    ann = {'width': 100, 'height': 200, 'objects': [
        ('TextButton', [10, 20, 30, 60]), ('UpperTaskBar', [0, 0, 100, 10]), ('Text', [0, 0, 0.1, 0.1])]}
    lines, stats = pm.voc_to_yolo(ann)
    assert lines == [f'{CLASS_NAMES.index("Button")} 0.200000 0.200000 0.200000 0.200000']
    assert stats == {'kept': 1, 'dropped_class': 1, 'too_small': 1}


def test_unknown_class_stops_the_run():
    with pytest.raises(ValueError, match='Unmapped'):
        pm.check_classes(['Text', 'FloatingActionButton'])
    pm.check_classes(['Multi_Tab', 'Toolbar', 'Bottom_Navigation', 'Card', 'CheckBox', 'Checkbox', 'Remember', 'Map'])
    lines, _ = pm.voc_to_yolo({'width': 100, 'height': 200, 'objects': [('Multi_Tab', [0, 30, 100, 50])]})
    assert lines[0].startswith(f'{CLASS_NAMES.index("TabBar")} ')


def test_export_keeps_iphone_as_test_and_skips_rico(tmp_path):
    vins = tmp_path / 'All Dataset'
    make_screen(vins / 'iphone', 'ip1', [('Text', (10, 10, 50, 30)), ('Switch', (60, 60, 90, 80))])
    for i in range(10):
        make_screen(vins / 'Android', f'an{i}', [('EditText', (5, 5, 95, 40))])
    make_screen(vins / 'Rico', 'r1', [('Icon', (1, 1, 20, 20))])
    out = tmp_path / 'out'
    manifest = pm.export_vins(vins, out)
    assert set(manifest.loc[manifest.source == 'vins_iphone', 'split']) == {'test'}
    assert set(manifest.loc[manifest.source == 'vins_android_new', 'split']) <= {'train', 'val'}
    assert 'vins_rico' not in set(manifest.source)
    report = validate_yolo(out)['summary']
    assert report['label_files'] == 11 and 'out_of_range' not in report and 'bad_class_id' not in report
    toggles = (out / 'labels' / 'test' / 'vins_iphone_ip1.txt').read_text().split('\n')[1]
    assert toggles.startswith(f'{CLASS_NAMES.index("Toggle")} ')


def test_macos_zip_junk_is_ignored(tmp_path):
    vins = tmp_path / 'All Dataset'
    make_screen(vins / 'iphone', 'ip1', [('Text', (10, 10, 50, 30))])
    junk = tmp_path / '__MACOSX' / 'All Dataset' / 'iphone' / 'Annotations'
    junk.mkdir(parents=True)
    (junk / '._ip1.xml').write_bytes(b'\x00\x05\x16\x07 not xml')
    (vins / 'iphone' / 'Annotations' / '._ip1.xml').write_bytes(b'\x00\x05\x16\x07')
    screens = pm.find_vins(tmp_path)
    assert len(screens) == 1 and screens.iloc[0]['stem'] == 'ip1'
