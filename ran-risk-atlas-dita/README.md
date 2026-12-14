# Risk Atlas DITA

Exports the IBM AI Risk Atlas entries from AI Atlas Nexus as DITA concept topics, one `.dita` file per risk, following the layout of [`risk-atlas-template.dita`](templates/risk-atlas-template.dita).

## Install extension

Please follow the instructions provided in the [AI Atlas Nexus](https://github.com/IBM/ai-atlas-nexus?tab=readme-ov-file#ai-atlas-nexus-extensions) to install the `ran-risk-atlas-dita` extension.

## Usage

```python
from ai_atlas_nexus import AIAtlasNexus
from ai_atlas_nexus.extension import Extension

ran = AIAtlasNexus()
extension = Extension.load("ran-risk-atlas-dita", ran, output_dir="risk-atlas-dita")

extension.run()                          # all 99 IBM AI Risk Atlas entries
extension.run(["atlas-toxic-output"])    # selected risk ids only; returns the paths written
```

A walkthrough is in [notebooks/usage.ipynb](notebooks/usage.ipynb).

Constructor options:

| Argument | Default | Purpose |
| :--- | :--- | :--- |
| `output_dir` | `risk-atlas-dita` | Where the files are written. |
| `icon_href_template` | `icons/{group}.png` | Icon path for the risk group. `{group}` is the group id without the `ibm-risk-atlas-` prefix (e.g. `value-alignment`). |
| `included_related_taxonomies` | NIST AI RMF and the OWASP lists | Taxonomy ids shown in "Related risks". |

The icon files themselves are not generated; supply them alongside the DITA output.

## How the template is filled

| Template part | Source in AI Atlas Nexus |
| :--- | :--- |
| `concept/@id` | risk `tag` |
| `title` | risk `name` + " risk for AI" |
| `shortdesc` | risk `description` |
| blue tag / group icon | name of the risk group (`isPartOf`) |
| green tag | `risk_type` |
| purple tag(s) | `descriptor` (one per value) |
| "Why is ... a concern" paragraph | risk `concern`, followed by the press-example disclaimer footnote |
| "Example: ..." table (one per incident, omitted if none; title in the header row) | risk incident `name`, `description`; Sources link is incident `author` + `source_uri` |
| Related risks | mapped risks in other taxonomies (exact, close, broad, narrow, related), linked to the risk's `url`, or to its taxonomy's `url` when the risk has none, followed by the taxonomy name |

Differences from the template file: the template's explanatory `<!-- -->` comments are not emitted.

## Tests

```bash
pytest tests
```

## License

Apache 2.0
