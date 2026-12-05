"""4.1: TabBar and SearchBar labels mined from RICO view hierarchies (CLAY has neither)."""
import json

import pandas as pd

from ml.training import prepare_ui as pu


def node(pointer, cls, bounds, ancestors=(), children=(), **extra):
    return {'pointer': pointer, 'class': cls, 'ancestors': list(ancestors), 'bounds': bounds,
            'visible-to-user': True, 'children': list(children), **extra}


def fake_screen(tmp_path):
    root = node('root', 'com.android.internal.policy.PhoneWindow$DecorView', [0, 0, 1440, 2560], children=[
        node('sv', 'android.support.v7.widget.SearchView', [0, 100, 1440, 250], ['android.widget.LinearLayout'], children=[
            node('sv_edit', 'android.support.v7.widget.SearchView$SearchAutoComplete', [100, 120, 1300, 230],
                 ['android.widget.AutoCompleteTextView', 'android.widget.EditText'])]),
        node('tabs', 'com.foo.a.b', [0, 260, 1440, 400], ['android.support.design.widget.TabLayout'], children=[
            node('tab1', 'android.support.design.widget.TabLayout$TabView', [0, 260, 720, 400], ['android.widget.LinearLayout'])]),
        node('q', 'android.widget.EditText', [0, 500, 1440, 640], **{'resource-id': 'com.shop:id/search_box'}),
        node('name', 'android.widget.EditText', [0, 700, 1440, 840], **{'resource-id': 'com.shop:id/full_name'}),
        node('search_icon', 'android.widget.SearchView', [1300, 900, 1440, 1040]),  # icon-only: not a bar
        node('hidden_tabs', 'android.widget.TabWidget', [0, 1100, 1440, 1240], **{'visible-to-user': False}),
    ])
    path = tmp_path / '1.json'
    path.write_text(json.dumps({'activity': {'root': root}}))
    return path


def test_mining_finds_bars_by_class_and_ancestors(tmp_path):
    found = pu.mine_tab_search(fake_screen(tmp_path))
    assert found['sv'][0] == 'SearchBar'            # SearchView subclass
    assert found['tabs'][0] == 'TabBar'             # obfuscated class, TabLayout ancestor
    assert found['q'][0] == 'SearchBar'             # EditText with "search" in its id
    assert found['sv_edit'][0] == '_inside_search'  # field inside the search bar
    assert 'tab1' not in found                      # nested inside the tab bar
    assert 'name' not in found and 'search_icon' not in found and 'hidden_tabs' not in found


def test_screen_labels_with_mining(tmp_path):
    js = fake_screen(tmp_path)
    clay = pd.DataFrame({'node_id': ['sv_edit', 'q', 'name', 'tabs'],
                         'mudrik_class': ['TextInput', 'TextInput', 'TextInput', None]})
    plain, _ = pu.screen_to_yolo(clay, js, (1440, 2560))
    lines, stats = pu.screen_to_yolo(clay, js, (1440, 2560), mined=pu.mine_tab_search(js))
    by_class = pd.Series([pu.CLASS_NAMES[int(l.split()[0])] for l in lines]).value_counts().to_dict()
    assert by_class == {'SearchBar': 2, 'TabBar': 1, 'TextInput': 1}  # 'name' stays TextInput
    assert stats['dropped_inside_search'] == 1
    assert sorted(pu.CLASS_NAMES[int(l.split()[0])] for l in plain) == ['TextInput'] * 3  # mining off = unchanged
