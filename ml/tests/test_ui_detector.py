"""4.1: detector helpers that don't need a GPU or ultralytics."""
import pytest

from ml.inference import ui_detector as ud
from ml.training import train_ui as tu
from ml.training.prepare_ui import CLASS_NAMES


def test_yolo_line_to_pixels_and_merge():
    name, box = tu.yolo_to_xyxy(f'{CLASS_NAMES.index("SearchBar")} 0.5 0.1 0.8 0.05', 1000, 2000)
    assert name == 'SearchBar' and box == pytest.approx([100, 150, 900, 250])
    assert tu.merge_label(name, tu.MODERN_MERGE) == 'TextInput'


def test_merged_yaml(tmp_path):
    y = tu.write_merged_yaml(tmp_path / 'd.yaml', ['/a/images/train', '/b/images/train'], ['/a/images/val'], '/a/images/test')
    text = y.read_text()
    assert '  - /b/images/train' in text and 'test: /a/images/test' in text and '11: SearchBar' in text


def test_ground_truth_reader(tmp_path):
    from PIL import Image
    (tmp_path / 'images').mkdir(); (tmp_path / 'labels').mkdir()
    Image.new('RGB', (100, 200)).save(tmp_path / 'images' / 's1.jpg')
    (tmp_path / 'labels' / 's1.txt').write_text(f'{CLASS_NAMES.index("SearchBar")} 0.5 0.5 0.2 0.1\n')
    gt, paths = tu.load_ground_truth(tmp_path / 'images', tmp_path / 'labels', merge=tu.MODERN_MERGE)
    assert gt['s1'][0][0] == 'TextInput' and gt['s1'][0][1] == pytest.approx([40, 90, 60, 110])


def test_to_boxes_and_missing_artifact(tmp_path):
    boxes = ud.to_boxes({0: 'Button', 1: 'Text'}, [1, 0, 0], [0.4, 0.9, 0.1], [[0, 0, 5, 5], [1, 1, 9, 9], [2, 2, 3, 3]], 0.25)
    assert [b['label'] for b in boxes] == ['Button', 'Text'] and boxes[0]['confidence'] == 0.9
    img = tmp_path / 'x.jpg'; img.write_bytes(b'x')
    ud._load.cache_clear()
    with pytest.raises(FileNotFoundError, match='No UI detector'):
        ud.detect(str(img), artifact_dir=str(tmp_path))
