"""Read explicit author roles and a single EPUB series for new book uploads."""

from collections import defaultdict
import re
from unicodedata import normalize
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

CONTAINER = '{urn:oasis:names:tc:opendocument:xmlns:container}'
OPF = '{http://www.idpf.org/2007/opf}'
DC = '{http://purl.org/dc/elements/1.1/}'
MAX_XML_BYTES = 1024 * 1024
_LATVIAN_LONG_VOWELS = str.maketrans('āēīū', 'aeiu')


def series_name_key(name: str) -> str:
    """Match case, Latvian vowel length, and repeated whitespace."""
    spelling = normalize('NFC', name).lower().translate(_LATVIAN_LONG_VOWELS)
    return ' '.join(spelling.split())


class _NoDoctype(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ValueError('DOCTYPE is not supported in EPUB metadata')


def _read_xml(archive: ZipFile, path: str) -> ET.Element:
    info = archive.getinfo(path)
    if info.compress_type not in (ZIP_STORED, ZIP_DEFLATED):
        raise ValueError('Unsupported compression in EPUB metadata')
    with archive.open(info) as member:
        data = member.read(MAX_XML_BYTES + 1)
    if len(data) > MAX_XML_BYTES:
        raise ValueError('EPUB metadata exceeds the read limit')
    return ET.fromstring(data, parser=ET.XMLParser(target=_NoDoctype()))


def read_epub_metadata(path: str) -> ET.Element:
    # Match the upload parser's first rootfile. Do not extract any archive members.
    with ZipFile(path) as archive:
        container = _read_xml(archive, 'META-INF/container.xml')
        rootfile = container.find(f'{CONTAINER}rootfiles/{CONTAINER}rootfile')
        if rootfile is None or not rootfile.get('full-path'):
            raise ValueError('Missing EPUB package path')
        package = _read_xml(archive, rootfile.attrib['full-path'])
    metadata = package.find(f'{OPF}metadata')
    if metadata is None:
        raise ValueError('Missing EPUB package metadata')
    return metadata


def _text(element: ET.Element) -> str:
    return (element.text or '').strip()


def _refinements(metadata: ET.Element) -> dict[str, list[ET.Element]]:
    targets: dict[str, list[ET.Element]] = defaultdict(list)
    ids = set()
    for element in metadata:
        identifier = element.get('id')
        if identifier:
            if identifier in ids:
                raise ValueError('Duplicate IDs in EPUB metadata')
            ids.add(identifier)
        target = element.get('refines', '')
        if element.tag == f'{OPF}meta' and target.startswith('#') and len(target) > 1:
            targets[target[1:]].append(element)
    return targets


def _creator_roles(creator: ET.Element, refinements: dict[str, list[ET.Element]]) -> set[str]:
    roles = {creator.get(f'{OPF}role', '').strip()} - {''}
    roles.update(
        _text(meta) if meta.get('scheme') in (None, 'marc:relators') else 'other-scheme'
        for meta in refinements.get(creator.get('id', ''), ())
        if meta.get('property') == 'role'
    )
    return roles


def _series_collection(metadata: ET.Element, refinements: dict[str, list[ET.Element]]) -> tuple[str, str] | None:
    candidates = []
    for entry in metadata.findall(f'{OPF}meta'):
        if entry.get('property') != 'belongs-to-collection' or entry.get('refines') or not _text(entry):
            continue
        linked = refinements.get(entry.get('id', ''), ())
        kinds = {_text(meta) for meta in linked if meta.get('property') == 'collection-type'}
        if kinds == {'series'}:
            candidates.append((_text(entry), linked))
    if len(candidates) != 1:
        return None
    series, linked = candidates[0]
    positions = {_text(meta) for meta in linked if meta.get('property') == 'group-position'}
    return series, next(iter(positions)) if len(positions) == 1 else ''


def describe_metadata(metadata: ET.Element) -> dict:
    """Display metadata from the OPF without applying upload defaults."""
    refinements = _refinements(metadata)
    authors, translators = [], []
    for creator in metadata.findall(f'{DC}creator'):
        value = _text(creator)
        if value:
            values = translators if _creator_roles(creator, refinements) == {'trl'} else authors
            values.append(value)
    legacy = {meta.get('name'): (meta.get('content') or '').strip() for meta in metadata.findall(f'{OPF}meta')}
    if legacy.get('calibre:series'):
        series = legacy['calibre:series'], legacy.get('calibre:series_index', '')
    else:
        series = _series_collection(metadata, refinements) or ('', '')
    values = {name: metadata.findtext(f'{DC}{name}', '').strip()
              for name in ('title', 'publisher', 'language', 'description')}
    return {**values, 'authors': authors, 'translators': translators, 'series': series[0],
            'position': series[1], 'tags': [_text(entry) for entry in metadata.findall(f'{DC}subject')]}


def integer_series_position(value: str) -> int | None:
    """Accept whole numbers including 2.0, but not fractions or hierarchies."""
    if not re.fullmatch(r'[0-9]{1,16}(?:\.0{1,16})?', value):
        return None
    position = int(value.split('.')[0])
    return position if position <= 2**53 - 1 else None  # SQLite REAL exact integer range.


def import_fields(metadata: ET.Element, existing_series: str) -> tuple[list[str] | None, tuple[str, str] | None]:
    """Return replacement creator values and series, or None to keep upstream data."""
    refinements = _refinements(metadata)
    creators = []
    removed_translator = False
    for creator in metadata.findall(f'{DC}creator'):
        value = _text(creator)
        if not value:
            continue
        if _creator_roles(creator, refinements) == {'trl'}:
            removed_translator = True
        else:
            creators.append(value)
    replacement_authors = creators if removed_translator and creators else None

    if existing_series:
        return replacement_authors, None
    collection = _series_collection(metadata, refinements)
    if collection is None:
        return replacement_authors, None
    series, position = collection
    index = integer_series_position(position)
    return replacement_authors, (series, str(index) if index is not None else '1')
