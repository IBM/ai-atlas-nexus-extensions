"""Render IBM AI Risk Atlas entries as DITA concept topics.

The output follows ``templates/risk-atlas-template.dita``. Nothing here calls
AI Atlas Nexus, so the renderer can be tested without loading the knowledge graph.
"""

import re
from dataclasses import dataclass, field
from typing import List, Optional
from xml.sax.saxutils import escape, quoteattr


FOOTNOTE_DISCLAIMER = (
    "We provide examples covered by the press to help explain many of the "
    "foundation models' risks. Many of these events covered by the press are "
    "either still evolving or have been resolved, and referencing them can help "
    "the reader understand the potential risks and work toward mitigations. "
    "Highlighting these examples are for illustrative purposes only."
)

# "carboncarbon" matches the class names in the template.
GROUP_TAG_CLASS = "carboncarbon-tag-blue"
TYPE_TAG_CLASS = "carboncarbon-tag-green"
DESCRIPTOR_TAG_CLASS = "carboncarbon-tag-purple"


@dataclass
class Link:
    """A hyperlink. ``href`` is None when no URL is known."""

    text: str
    href: Optional[str] = None


@dataclass
class RelatedRisk:
    """A mapped risk from another taxonomy."""

    link: Link
    taxonomy_name: str


@dataclass
class Example:
    """A press example (risk incident)."""

    name: str
    description: str
    sources: List[Link] = field(default_factory=list)


@dataclass
class RiskTopic:
    """Everything needed to render one topic."""

    id: str
    name: str
    description: str
    concern: str
    group: str
    risk_type: str
    descriptors: List[str]
    icon_href: str
    examples: List[Example] = field(default_factory=list)
    related_risks: List[RelatedRisk] = field(default_factory=list)


def clean(text: Optional[str]) -> str:
    """Collapse whitespace runs (from YAML folded text) into single spaces."""
    return re.sub(r"\s+", " ", text or "").strip()


def text(value: Optional[str]) -> str:
    """Escape for XML element content."""
    return escape(clean(value))


def attr(value: str) -> str:
    """Quote and escape for an XML attribute value."""
    return quoteattr(clean(value))


def xml_id(value: str) -> str:
    """Turn a string into a valid XML ID, which must start with a letter."""
    value = re.sub(r"[^A-Za-z0-9_.-]", "-", value)
    return value if re.match(r"[A-Za-z_]", value) else f"risk-{value}"


def lower_first(name: str) -> str:
    """Lower-case the first letter of a name, except in acronyms like PII."""
    head, _, rest = name.partition(" ")
    return name if head.isupper() or any(c.isupper() for c in head[1:]) else name[:1].lower() + name[1:]


def _xref(link: Link) -> str:
    if not link.href:
        return text(link.text)
    return f'<xref format="html" scope="external" href={attr(link.href)}>{text(link.text)}</xref>'


def _example(example: Example) -> str:
    sources = "".join(f"\n        <dd>{_xref(s)}</dd>" for s in example.sources)
    source_block = (
        f"\n        <dl><dlentry><dt>Sources:</dt>{sources}\n        </dlentry></dl>" if sources else ""
    )
    return f"""    <div><table frame="all" rowsep="1" colsep="1">
      <tgroup cols="1">
        <thead>
          <row>
            <entry>Example: {text(example.name)}</entry>
          </row>
        </thead>
        <tbody>
          <row>
            <entry><p>{text(example.description)}</p>{source_block}</entry>
          </row>
        </tbody>
      </tgroup>
    </table>
  </div>
"""


def render(topic: RiskTopic) -> str:
    """Render a ``RiskTopic`` as a DITA concept."""
    tags = [f'<ph outputclass="{GROUP_TAG_CLASS}">{text(topic.group)}</ph>']
    tags.append(f'<ph outputclass="{TYPE_TAG_CLASS}">{text(topic.risk_type)}</ph>')
    tags += [f'<ph outputclass="{DESCRIPTOR_TAG_CLASS}">{text(d)}</ph>' for d in topic.descriptors]

    out = [
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE concept PUBLIC "-//OASIS//DTD DITA Concept//EN"\n'
        '  "concept.dtd">\n'
        f'<concept id={attr(xml_id(topic.id))} xml:lang="en-US">\n'
        f"  <title>{text(topic.name)} risk for AI</title>\n"
        f"  <shortdesc>{text(topic.description)}</shortdesc>\n"
        "  <conbody>\n"
        f'  <section><p><fig><image placement="inline" alt="icon" href={attr(topic.icon_href)}></image></fig> '
        f'{" ".join(tags)}</p></section>\n'
        f"  <section><title>Why is {text(lower_first(topic.name))} a concern for foundation models?</title>\n"
        f"  <p>{text(topic.concern)} <fn>{text(FOOTNOTE_DISCLAIMER)}</fn></p></section>\n"
    ]

    for example in topic.examples:
        out.append(_example(example))

    if topic.related_risks:
        items = "\n".join(
            f"  <li>{_xref(r.link)} ({text(r.taxonomy_name)})</li>" for r in topic.related_risks
        )
        out.append(f"  <section><title>Related risks</title>\n  <ul>{items.lstrip()}\n  </ul>\n  </section>\n")

    out.append("  </conbody>\n</concept>\n")
    return "".join(out)
