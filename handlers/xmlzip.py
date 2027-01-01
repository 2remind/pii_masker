"""XML 묶음 압축 파일(xlsx·hwpx) 공통 도구."""
import re
import zipfile

from lxml import etree

from handlers.base import HandlerError

_PARSER = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True)
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
XML_SUFFIXES = (".xml", ".rels", ".vml", ".hpf", ".rdf")
_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def local(element):
    tag = element.tag
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def iter_local(root, *names):
    for element in root.iter():
        if local(element) in names:
            yield element


def child(element, name):
    return next((c for c in element if local(c) == name), None)


def children(element, name):
    return [c for c in element if local(c) == name]


def sibling_tag(element, name):
    """element 와 같은 이름 공간의 태그 이름."""
    return element.tag.rsplit("}", 1)[0] + "}" + name if "}" in element.tag else name


# 이미 바꾼 글자를 다시 찾지 않도록, 저장 준비가 끝날 때까지 문서에서 쓰지 않는 글자 영역(16번 평면)에 옮겨 둡니다.
_HIDDEN = re.compile("[\U00100000-\U0010fffd]")


def hide(text):
    return "".join(c if c.isspace() or ord(c) > 0xffff else chr(0x100000 + ord(c)) for c in text)


def show(text):
    return _HIDDEN.sub(lambda m: chr(ord(m.group()) - 0x100000), text)


class HidingSweeper:
    """바꾼 글자를 숨겨서 돌려주는 Sweeper."""

    def __init__(self, sweeper):
        self.find, self._spans = sweeper.find, sweeper.spans

    def spans(self, text):
        return [(start, end, hide(new), method) for start, end, new, method in self._spans(text)]

    def text(self, text):
        for start, end, new, _ in reversed(self.spans(text)):
            text = text[:start] + new + text[end:]
        return text


class Package:
    def __init__(self, path):
        try:
            with zipfile.ZipFile(path) as archive:
                self.infos = archive.infolist()
                self.data = {i.filename: archive.read(i) for i in self.infos}
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError):
            raise HandlerError("암호가 걸렸거나 손상된 파일이라 열 수 없습니다.")
        self.names = [i.filename for i in self.infos]
        self._trees = {}
        self.dirty = set()
        self.removed = set()

    def xml(self, name):
        """XML 부분의 최상위 요소. 해석할 수 없으면 None."""
        if name not in self._trees:
            data = self.data.get(name)
            try:
                self._trees[name] = etree.fromstring(data, _PARSER).getroottree() if data else None
            except etree.XMLSyntaxError:
                self._trees[name] = None
        tree = self._trees[name]
        return None if tree is None else tree.getroot()

    def xml_names(self):
        return [n for n in self.names
                if n.lower().endswith(XML_SUFFIXES) and n not in self.removed]

    def has_unreadable(self):
        """해석하지 못해 검사 없이 그대로 옮기는 XML 부분이 있는지.
        VML 은 엑셀이 만든 것도 XML 규칙에 어긋날 수 있어 셈에서 뺍니다."""
        return any(self.data.get(n) and self.xml(n) is None
                   for n in self.xml_names() if not n.lower().endswith(".vml"))

    def touch(self, name):
        self.dirty.add(name)

    def reveal(self):
        """hide() 로 숨긴 글자를 되돌립니다."""
        for name in self.dirty:
            root = self.xml(name)
            for element in root.iter() if root is not None else ():
                if not isinstance(element.tag, str):
                    continue
                for key, value in element.attrib.items():
                    if _HIDDEN.search(value):
                        element.set(key, show(value))
                for where in ("text", "tail"):
                    value = getattr(element, where)
                    if value and _HIDDEN.search(value):
                        setattr(element, where, show(value))

    def replace(self, name, data):
        self.data[name] = data
        self._trees.pop(name, None)
        self.dirty.discard(name)

    def remove(self, name):
        self.removed.add(name)

    def _bytes(self, name):
        if name not in self.dirty:
            return self.data[name]
        tree = self._trees[name]
        return etree.tostring(tree, xml_declaration=True, encoding="UTF-8",
                              standalone=tree.docinfo.standalone)

    def save(self, path, first=None):
        infos = sorted((i for i in self.infos if i.filename not in self.removed),
                       key=lambda i: i.filename != first)
        with zipfile.ZipFile(path, "w") as archive:
            for info in infos:
                entry = zipfile.ZipInfo(info.filename, info.date_time)
                entry.compress_type = (zipfile.ZIP_STORED if info.filename == first
                                       else info.compress_type)
                entry.external_attr = info.external_attr
                archive.writestr(entry, self._bytes(info.filename))


class Segments:
    """여러 XML 요소에 나뉘어 있는 글자를 한 덩어리로 다룹니다.
    각 조각은 (요소, 위치) 이며 위치는 'text', 'tail', 속성 이름, 또는 None(바꿀 수 없는 글자)."""

    def __init__(self):
        self.parts = []     # [요소, 위치, 글자]

    def add(self, element, where, text=None):
        if text is None:
            text = element.text if where == "text" else (
                element.tail if where == "tail" else element.get(where))
        if text:
            self.parts.append([element, where, text])
        return self

    @property
    def text(self):
        return "".join(part[2] for part in self.parts)

    def replace(self, spans):
        """spans: (시작, 끝, 대체값, ...) 목록 (겹치지 않아야 함).
        길이가 같으면 조각 경계를 지켜 서식을 보존합니다."""
        ranges, offset = [], 0
        for part in self.parts:
            ranges.append((offset, offset + len(part[2])))
            offset += len(part[2])
        changed = set()
        for start, end, new, *_ in sorted(spans, key=lambda s: s[0], reverse=True):
            hit = [i for i, (a, b) in enumerate(ranges) if a < end and b > start]
            editable = [i for i in hit if self.parts[i][1] is not None]
            if not editable:
                continue
            same = len(new) == end - start
            pieces = {i: "" for i in editable}
            if same:
                for position, char in enumerate(new, start):
                    index = next(i for i in hit if ranges[i][0] <= position < ranges[i][1])
                    if index in pieces:
                        pieces[index] += char
                    elif not char.isspace():
                        pieces[min(editable, key=lambda i: abs(i - index))] += char
            else:
                pieces[editable[0]] = new
            for i in editable:
                a = ranges[i][0]
                text = self.parts[i][2]
                self.parts[i][2] = (text[:max(start - a, 0)] + pieces[i]
                                    + text[max(end - a, 0):])
                changed.add(i)
        for i in changed:
            element, where, text = self.parts[i]
            text = _ILLEGAL.sub("", text)
            if where == "text":
                element.text = text
                if local(element) == "t" and text != text.strip() \
                        and "spreadsheetml" in element.tag:
                    element.set(XML_SPACE, "preserve")
            elif where == "tail":
                element.tail = text
            else:
                element.set(where, text)
        return bool(changed)


def sweep_tree(root, sweeper, skip=lambda element: False):
    """XML 안의 모든 글자·속성에서 탐지된 원문을 바꿉니다."""
    changed = False
    for element in root.iter():
        if not isinstance(element.tag, str) or skip(element):
            continue
        for key, value in element.attrib.items():
            new = sweeper.text(value)
            if new != value:
                element.set(key, new)
                changed = True
        for where in ("text", "tail"):
            value = getattr(element, where)
            if value and value.strip():
                new = sweeper.text(value)
                if new != value:
                    setattr(element, where, new)
                    changed = True
    return changed


def tree_strings(root):
    for element in root.iter():
        if not isinstance(element.tag, str):
            continue
        yield from element.attrib.values()
        for value in (element.text, element.tail):
            if value and value.strip():
                yield value
