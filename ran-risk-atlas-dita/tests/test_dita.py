import xml.etree.ElementTree as ET

from ran_risk_atlas_dita.dita import (
    Example,
    Link,
    RelatedRisk,
    RiskTopic,
    lower_first,
    render,
    xml_id,
)


def make_topic(**overrides) -> RiskTopic:
    values = dict(
        id="toxic-output",
        name="Toxic output",
        description="Description & <more>.",
        concern="A concern.",
        group="Value alignment",
        risk_type="output",
        descriptors=["specific to generative AI", "amplified by synthetic data"],
        icon_href="icons/value-alignment.png",
        examples=[
            Example(
                "Chatbot",
                "It said things.",
                [Link("Forbes", "https://x.test/a?b=1&c=2")],
            )
        ],
        related_risks=[
            RelatedRisk(Link("LLM02", "https://owasp.test"), "OWASP"),
            RelatedRisk(Link("No URL", None), "Other"),
        ],
    )
    values.update(overrides)
    return RiskTopic(**values)


def parse(xml: str) -> ET.Element:
    return ET.fromstring(xml.split("\n", 3)[3])  # skip XML declaration and DOCTYPE


def test_render_is_well_formed_and_escaped():
    xml = render(make_topic())
    root = parse(xml)
    assert root.get("id") == "toxic-output"
    assert root.find("title").text == "Toxic output risk for AI"
    assert root.find("shortdesc").text == "Description & <more>."
    assert 'href="https://x.test/a?b=1&amp;c=2"' in xml


def test_tags_follow_template_order_and_classes():
    root = parse(render(make_topic()))
    tags = root.find("conbody/section").findall("p/ph")
    assert [(t.get("outputclass"), t.text) for t in tags] == [
        ("carboncarbon-tag-blue", "Value alignment"),
        ("carboncarbon-tag-green", "output"),
        ("carboncarbon-tag-purple", "specific to generative AI"),
        ("carboncarbon-tag-purple", "amplified by synthetic data"),
    ]


def test_sections():
    root = parse(render(make_topic()))
    titles = [s.findtext("title") for s in root.findall("conbody/section")]
    assert titles == [
        None,
        "Why is toxic output a concern for foundation models?",
        "Related risks",
    ]
    assert root.find(".//fn") is not None
    assert root.find(".//sup") is None
    assert root.find(".//table/tgroup/thead/row/entry").text == "Example: Chatbot"


def test_optional_sections_omitted():
    root = parse(render(make_topic(examples=[], related_risks=[])))
    titles = [s.findtext("title") for s in root.findall("conbody/section")]
    assert titles == [None, "Why is toxic output a concern for foundation models?"]


def test_related_risk_without_url_is_plain_text():
    root = parse(render(make_topic()))
    items = root.findall(".//ul/li")
    assert items[0].find("xref").get("href") == "https://owasp.test"
    assert items[1].find("xref") is None
    assert "".join(items[1].itertext()) == "No URL (Other)"


def test_helpers():
    assert lower_first("Toxic output") == "toxic output"
    assert lower_first("PII leakage") == "PII leakage"
    assert lower_first("RAG poisoning") == "RAG poisoning"
    assert xml_id("1abc d") == "risk-1abc-d"
