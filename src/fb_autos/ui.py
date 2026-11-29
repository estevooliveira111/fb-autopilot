"""Lê a tela do celular (XML do uiautomator2) e encontra elementos por seletores.

O mesmo código funciona com o celular real e com o celular falso dos testes,
porque os dois entregam a tela no mesmo formato XML.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from dataclasses import dataclass, field

_BOUNDS = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")


@dataclass(eq=False)
class Node:
    attrs: dict[str, str]
    children: list[Node] = field(default_factory=list)
    parent: Node | None = None

    @property
    def text(self) -> str:
        return self.attrs.get("text", "") or ""

    @property
    def desc(self) -> str:
        return self.attrs.get("content-desc", "") or ""

    @property
    def label(self) -> str:
        return self.text or self.desc

    @property
    def resource_id(self) -> str:
        return self.attrs.get("resource-id", "") or ""

    @property
    def class_name(self) -> str:
        return self.attrs.get("class", "") or ""

    @property
    def clickable(self) -> bool:
        return self.attrs.get("clickable") == "true"

    @property
    def bounds(self) -> tuple[int, int, int, int] | None:
        match = _BOUNDS.fullmatch(self.attrs.get("bounds", ""))
        if not match:
            return None
        x1, y1, x2, y2 = (int(v) for v in match.groups())
        return x1, y1, x2, y2

    @property
    def center(self) -> tuple[int, int]:
        if self.bounds is None:
            raise ValueError(f"Elemento sem posição na tela: {self.label!r}")
        x1, y1, x2, y2 = self.bounds
        return (x1 + x2) // 2, (y1 + y2) // 2

    def iter(self) -> Iterator[Node]:
        yield self
        for child in self.children:
            yield from child.iter()

    def ancestors(self) -> Iterator[Node]:
        node = self.parent
        while node is not None:
            yield node
            node = node.parent


def parse(xml: str) -> Node:
    try:
        element = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise ValueError(f"XML de tela inválido: {exc}") from exc

    def build(el: ET.Element, parent: Node | None) -> Node:
        node = Node(dict(el.attrib), parent=parent)
        node.children = [build(child, node) for child in el]
        return node

    return build(element, None)


@dataclass(frozen=True)
class Selector:
    """Critérios para achar um elemento. Todos os campos preenchidos precisam bater."""

    text: str | None = None
    text_contains: str | None = None
    desc: str | None = None
    desc_contains: str | None = None
    label: str | None = None  # texto OU descrição exatos
    label_contains: str | None = None  # texto OU descrição contêm
    resource_id: str | None = None
    class_name: str | None = None
    clickable: bool | None = None

    def matches(self, node: Node) -> bool:
        checks = (
            self.text is None or node.text == self.text,
            self.text_contains is None or _contains(node.text, self.text_contains),
            self.desc is None or node.desc == self.desc,
            self.desc_contains is None or _contains(node.desc, self.desc_contains),
            self.label is None or self.label in (node.text, node.desc),
            self.label_contains is None
            or _contains(node.text, self.label_contains)
            or _contains(node.desc, self.label_contains),
            self.resource_id is None or node.resource_id == self.resource_id,
            self.class_name is None or node.class_name == self.class_name,
            self.clickable is None or node.clickable == self.clickable,
        )
        return all(checks)


def _contains(haystack: str, needle: str) -> bool:
    return needle.casefold() in haystack.casefold()


def find_all(root: Node, selector: Selector) -> list[Node]:
    return [node for node in root.iter() if selector.matches(node)]


def find_one(root: Node, selector: Selector) -> Node | None:
    return next((node for node in root.iter() if selector.matches(node)), None)


def exists(root: Node, selector: Selector) -> bool:
    return find_one(root, selector) is not None


def normalize(text: str) -> str:
    return " ".join(text.split())
