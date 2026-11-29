import pytest

from fb_autos.ui import Selector, exists, find_all, find_one, normalize, parse

XML = """<hierarchy rotation="0">
  <node text="" content-desc="" class="android.widget.FrameLayout" clickable="false"
        bounds="[0,0][1080,2000]">
    <node text="Confirmar" content-desc="" class="android.widget.Button" clickable="true"
          bounds="[100,200][300,260]" resource-id="fb:id/confirm"/>
    <node text="" content-desc="Enviar mensagem" class="android.widget.Button" clickable="true"
          bounds="[0,0][10,10]"/>
    <node text="sem posição" class="android.widget.TextView"/>
  </node>
</hierarchy>"""


@pytest.fixture
def root():
    return parse(XML)


def test_parse_builds_tree_with_parents(root):
    frame = root.children[0]
    assert frame.parent is root
    assert [c.label for c in frame.children] == ["Confirmar", "Enviar mensagem", "sem posição"]


def test_center_and_bounds(root):
    button = find_one(root, Selector(text="Confirmar"))
    assert button.bounds == (100, 200, 300, 260)
    assert button.center == (200, 230)


def test_center_without_bounds_raises(root):
    node = find_one(root, Selector(text="sem posição"))
    assert node.bounds is None
    with pytest.raises(ValueError):
        _ = node.center


@pytest.mark.parametrize(
    "selector,count",
    [
        (Selector(label="Confirmar"), 1),
        (Selector(label="Enviar mensagem"), 1),
        (Selector(label_contains="enviar"), 1),
        (Selector(text_contains="CONF"), 1),
        (Selector(desc="Enviar mensagem"), 1),
        (Selector(desc_contains="mensagem"), 1),
        (Selector(resource_id="fb:id/confirm"), 1),
        (Selector(class_name="android.widget.Button"), 2),
        (Selector(class_name="android.widget.Button", clickable=False), 0),
        (Selector(clickable=True), 2),
        (Selector(label="Nada"), 0),
    ],
)
def test_selectors(root, selector, count):
    assert len(find_all(root, selector)) == count
    assert exists(root, selector) is (count > 0)


def test_ancestors(root):
    button = find_one(root, Selector(text="Confirmar"))
    assert len(list(button.ancestors())) == 2


def test_invalid_xml():
    with pytest.raises(ValueError, match="XML"):
        parse("<não é xml")


def test_normalize():
    assert normalize("  a \n b\tc ") == "a b c"
