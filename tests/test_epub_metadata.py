from xml.etree import ElementTree as ET
from zipfile import ZIP_LZMA, ZipFile

import pytest

from app.utils.epub_metadata import import_fields, read_epub_metadata, series_name_key


def metadata(fields):
    return ET.fromstring(f'''<metadata xmlns="http://www.idpf.org/2007/opf"
        xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:opf="http://www.idpf.org/2007/opf">
        {fields}</metadata>''')


def test_removes_only_creators_explicitly_identified_as_translators():
    result = import_fields(metadata('''
        <dc:creator>Unknown Role</dc:creator>
        <dc:creator id="t">EPUB 3 Translator</dc:creator>
        <meta refines="#t" property="role" scheme="marc:relators">trl</meta>
        <dc:creator opf:role="trl">EPUB 2 Translator</dc:creator>
        <dc:creator id="both" opf:role="aut">Author and Translator</dc:creator>
        <meta refines="#both" property="role" scheme="marc:relators">trl</meta>
        <dc:contributor id="other">Contributor</dc:contributor>
        <meta refines="#other" property="role" scheme="marc:relators">trl</meta>
        <dc:creator id="custom">Other Vocabulary</dc:creator>
        <meta refines="#custom" property="role" scheme="custom:vocab">trl</meta>
    '''), '')
    assert result == (['Unknown Role', 'Author and Translator', 'Other Vocabulary'], None)


def test_keeps_upstream_authorship_if_no_creator_would_remain():
    assert import_fields(metadata('<dc:creator opf:role="trl">Translator</dc:creator>'), '') == (None, None)


SERIES = '''
    <meta property="belongs-to-collection" id="series">Test Series</meta>
    <meta property="collection-type" refines="#series">series</meta>
    <meta property="belongs-to-collection" id="other">Test Collection</meta>
    <meta property="group-position" refines="#other">9</meta>
'''


@pytest.mark.parametrize('position, expected', [('', '1'), ('3', '3'), ('2.0', '2'), ('2.2.1', '1'), ('invalid', '1')])
def test_uses_only_the_matching_series_position(position, expected):
    fields = SERIES
    if position:
        fields += f'<meta property="group-position" refines="#series">{position}</meta>'
    assert import_fields(metadata(fields), '') == (None, ('Test Series', expected))


def test_leaves_legacy_series_unchanged():
    assert import_fields(metadata(SERIES), 'Calibre Series') == (None, None)


def test_does_not_guess_between_multiple_series():
    fields = SERIES + '<meta property="collection-type" refines="#other">series</meta>'
    assert import_fields(metadata(fields), '') == (None, None)


def test_series_names_match_case_latvian_vowel_length_and_repeated_whitespace():
    assert series_name_key('RĪGA') == series_name_key('Riga') == series_name_key('Ri\u0304ga')
    assert series_name_key('Vecā Rīga') == series_name_key('  Veca\t  Riga ')
    assert series_name_key('Vecā Rīga') != series_name_key('VecaRiga')
    assert series_name_key('Veca Riga') != series_name_key('Veca-Riga')
    assert series_name_key('Sērija') != series_name_key('Sērijá')
    assert series_name_key('Šahs') != series_name_key('Sahs')
    assert series_name_key('Maße') != series_name_key('Masse')


@pytest.mark.parametrize('author_count, position', [(1, '6'), (2, '2')])
def test_reads_creator_roles_and_series_from_an_epub_package(tmp_path, author_count, position):
    authors = [f'Test Author {i}' for i in range(1, author_count + 1)]
    names = authors + ['Test Translator']
    fields = ''.join(f'<dc:creator id="creator-{i}">{name}</dc:creator>' for i, name in enumerate(names, 1))
    fields += ''.join(
        f'<meta property="role" refines="#creator-{i}" scheme="marc:relators">{role}</meta>'
        for i, role in enumerate(['aut'] * author_count + ['trl'], 1)
    )
    fields += f'''
        <meta property="belongs-to-collection" id="series">Test Series</meta>
        <meta property="collection-type" refines="#series">series</meta>
        <meta property="group-position" refines="#series">{position}</meta>
    '''
    path = tmp_path / 'test.epub'
    with ZipFile(path, 'w') as archive:
        archive.writestr('META-INF/container.xml', '''
            <container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
                <rootfiles><rootfile full-path="book.opf"/></rootfiles>
            </container>''')
        package = ET.Element('{http://www.idpf.org/2007/opf}package')
        package.append(metadata(fields))
        archive.writestr('book.opf', ET.tostring(package))
    assert import_fields(read_epub_metadata(str(path)), '') == (authors, ('Test Series', position))


def test_disallows_document_type_declarations(tmp_path):
    path = tmp_path / 'test.epub'
    with ZipFile(path, 'w') as archive:
        archive.writestr('META-INF/container.xml', '<!DOCTYPE container><container/>')
    with pytest.raises(ValueError, match='DOCTYPE'):
        read_epub_metadata(str(path))


def test_disallows_non_epub_compression(tmp_path):
    path = tmp_path / 'test.epub'
    with ZipFile(path, 'w', compression=ZIP_LZMA) as archive:
        archive.writestr('META-INF/container.xml', '<container/>')
    with pytest.raises(ValueError, match='compression'):
        read_epub_metadata(str(path))
