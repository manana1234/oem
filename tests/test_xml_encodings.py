import gzip

import pytest
from astropy.time import Time

from oem import OrbitEphemerisMessage as OEM
from oem.components import State
from oem.tools import is_kvn


@pytest.fixture
def message():
    return OEM.from_states(
        [
            State(Time(t, scale="utc"), "EME2000", "EARTH", [7000, y, 0], [0, 7.5, 0])
            for t, y in (("2024-01-01T00:00:00", 0), ("2024-01-01T00:01:00", 450))
        ],
        object_name="TEST",
        object_id="2024-001A",
        originator="TEST",
    )


def _utf16_xml(tmp_path, message, encoding, compressed):
    baseline = tmp_path / "baseline.xml"
    message.save_as(baseline, file_format="xml")
    text = baseline.read_text(encoding="utf-8")
    text = "<?xml version='1.0' encoding='UTF-16'?>\n" + text.split("\n", 1)[1]
    if encoding == "utf-16":
        payload = text.encode("utf-16")  # includes a BOM
    elif encoding == "utf-16-le":
        payload = b"\xff\xfe" + text.encode("utf-16-le")
    else:
        payload = b"\xfe\xff" + text.encode("utf-16-be")
    path = tmp_path / ("utf16.xml.gz" if compressed else "utf16.xml")
    path.write_bytes(gzip.compress(payload) if compressed else payload)
    return path


@pytest.mark.parametrize("encoding", ("utf-16", "utf-16-le", "utf-16-be"))
@pytest.mark.parametrize("compressed", (False, True))
def test_open_utf16_xml(tmp_path, message, encoding, compressed):
    path = _utf16_xml(tmp_path, message, encoding, compressed)
    assert not is_kvn(path)
    assert OEM.open(path) == message


@pytest.mark.parametrize("encoding", ("utf-16", "utf-16-le", "utf-16-be"))
@pytest.mark.parametrize("compressed", (False, True))
def test_convert_utf16_xml_to_kvn(tmp_path, message, encoding, compressed):
    path = _utf16_xml(tmp_path, message, encoding, compressed)
    output = tmp_path / "converted.oem"
    OEM.convert(path, output, "kvn")
    assert OEM.open(output) == message
