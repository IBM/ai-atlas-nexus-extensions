from pathlib import Path
from typing import Iterable, List, Optional, Set, Union

from ai_atlas_nexus import AIAtlasNexus
from ai_atlas_nexus.ai_risk_ontology.datamodel.ai_risk_ontology import Risk
from ai_atlas_nexus.toolkit.logging import configure_logger

from ran_risk_atlas_dita.dita import (
    Example,
    Link,
    RelatedRisk,
    RiskTopic,
    render,
)


logger = configure_logger(__name__)

IBM_RISK_ATLAS = "ibm-risk-atlas"

# Taxonomies shown under "Related risks": NIST and the OWASP lists.
DEFAULT_RELATED_TAXONOMIES = (
    "nist-ai-rmf",
    "owasp-asi",
    "owasp-ast10",
    "owasp-llm-2.0",
    "owasp-mcp-top-10",
)


class Extension:

    def __init__(
        self,
        ai_atlas_nexus: Optional[AIAtlasNexus] = None,
        output_dir: Union[str, Path] = "risk-atlas-dita",
        icon_href_template: str = "icons/{group}.png",
        included_related_taxonomies: Iterable[str] = DEFAULT_RELATED_TAXONOMIES,
    ):
        """Main extension class to run the task

        Args:
            ai_atlas_nexus (AIAtlasNexus, optional): An AI Atlas Nexus instance. Defaults to a new instance.
            output_dir (str | Path): Directory the .dita files are written to.
            icon_href_template (str): Icon path for the risk group. ``{group}`` is the group id
                without the ``ibm-risk-atlas-`` prefix, e.g. ``value-alignment``.
            included_related_taxonomies (Iterable[str]): Taxonomy ids shown in "Related risks".
        """
        self.ai_atlas_nexus = ai_atlas_nexus or AIAtlasNexus()
        self.output_dir = Path(output_dir)
        self.icon_href_template = icon_href_template
        self.included_related_taxonomies = set(included_related_taxonomies)
        self._taxonomies = {t.id: t for t in self.ai_atlas_nexus.get_all_taxonomies()}

    def build_topic(self, risk: Risk) -> RiskTopic:
        """Collect everything the DITA template needs for one IBM AI Risk Atlas risk."""
        group_id = risk.isPartOf or ""
        group = self.ai_atlas_nexus.get_by_id("RiskGroup", group_id) if group_id else None

        return RiskTopic(
            id=risk.tag or risk.id,
            name=risk.name,
            description=risk.description,
            concern=risk.concern or "",
            group=group.name if group else "",
            risk_type=risk.risk_type or "",
            descriptors=list(risk.descriptor or []),
            icon_href=self.icon_href_template.format(group=group_id.removeprefix(f"{IBM_RISK_ATLAS}-")),
            examples=self._examples(risk),
            related_risks=self._related_risks(risk),
        )

    def _examples(self, risk: Risk) -> List[Example]:
        return [
            Example(
                name=incident.name,
                description=incident.description,
                sources=[Link(incident.author.strip(), incident.source_uri)] if incident.author else [],
            )
            for incident in self.ai_atlas_nexus.get_related_risk_incidents(risk=risk)
            # The library's own `taxonomy` filter for incidents is broken, so filter here.
            if incident.isDefinedByTaxonomy == IBM_RISK_ATLAS
        ]

    def _related_risks(self, risk: Risk) -> List[RelatedRisk]:
        related = []
        for other in self.ai_atlas_nexus.get_related_risks(risk=risk):
            if other.isDefinedByTaxonomy not in self.included_related_taxonomies:
                continue
            taxonomy = self._taxonomies.get(other.isDefinedByTaxonomy)
            # Most mapped risks have no URL of their own; fall back to the taxonomy's page.
            href = other.url or (taxonomy.url if taxonomy else None)
            related.append(
                RelatedRisk(
                    link=Link(other.name, href),
                    taxonomy_name=taxonomy.name if taxonomy else other.isDefinedByTaxonomy,
                )
            )
        return sorted(related, key=lambda r: (r.taxonomy_name, r.link.text))

    def run(self, risk_ids: Optional[List[str]] = None) -> List[Path]:
        """Extension run method.

        Writes one ``<risk tag>.dita`` file per IBM AI Risk Atlas entry.

        Args:
            risk_ids (List[str], optional): Only export these risk ids (e.g. ``atlas-toxic-output``).
                Defaults to every IBM AI Risk Atlas entry.

        Returns:
            List[Path]: The files written.
        """
        risks = self.ai_atlas_nexus.get_all_risks(taxonomy=IBM_RISK_ATLAS)
        if risk_ids:
            wanted: Set[str] = set(risk_ids)
            missing = wanted - {r.id for r in risks}
            if missing:
                raise ValueError(f"Not IBM AI Risk Atlas risk ids: {sorted(missing)}")
            risks = [r for r in risks if r.id in wanted]

        self.output_dir.mkdir(parents=True, exist_ok=True)
        written = []
        for risk in risks:
            topic = self.build_topic(risk)
            path = self.output_dir / f"{topic.id}.dita"
            path.write_text(render(topic), encoding="utf-8")
            written.append(path)

        logger.info(f"Wrote {len(written)} DITA topics to {self.output_dir}")
        return written
