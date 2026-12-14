import xml.etree.ElementTree as ET

import pytest


pytest.importorskip("ai_atlas_nexus")

from ran_risk_atlas_dita.main import Extension  # noqa: E402


@pytest.fixture(scope="module")
def extension(tmp_path_factory):
    return Extension(output_dir=tmp_path_factory.mktemp("dita"))


def test_toxic_output(extension):
    (path,) = extension.run(["atlas-toxic-output"])
    assert path.name == "toxic-output.dita"
    root = ET.fromstring(path.read_text().split("\n", 3)[3])
    assert root.findtext("title") == "Toxic output risk for AI"
    assert any(e.text == "Example: Toxic and Aggressive Chatbot Responses" for e in root.iter("entry"))
    hrefs = [x.get("href") for x in root.iter("xref")]
    assert any("forbes.com" in h for h in hrefs)
    assert any("nist.gov" in h for h in hrefs)


def test_unknown_risk_id(extension):
    with pytest.raises(ValueError):
        extension.run(["not-a-risk"])


def test_all_entries_export_as_well_formed_xml(extension):
    paths = extension.run()
    assert len(paths) == len({p.name for p in paths}) >= 99
    for path in paths:
        ET.fromstring(path.read_text().split("\n", 3)[3])
