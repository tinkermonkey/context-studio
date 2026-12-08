# Product

[← Back to README](../README.md)

Product features, capabilities, personas, and milestones.

## Report Index

- [Layer Introduction](#layer-introduction)
- [Intra-Layer Relationships](#intra-layer-relationships)
- [Inter-Layer Dependencies](#inter-layer-dependencies)
- [Inter-Layer Relationships Table](#inter-layer-relationships-table)
- [Element Reference](#element-reference)

## Layer Introduction

| Metric                    | Count |
| ------------------------- | ----- |
| Elements                  | 127   |
| Intra-Layer Relationships | 214   |
| Inter-Layer Relationships | 503   |
| Inbound Relationships     | 393   |
| Outbound Relationships    | 110   |

**Cross-Layer References**:

- **Upstream layers**: [API](./07-api-layer-report.md), [Application](./05-application-layer-report.md), [Technology](./06-technology-layer-report.md), [Testing](./13-testing-layer-report.md), [UX](./10-ux-layer-report.md)
- **Downstream layers**: [Business](./02-business-layer-report.md), [Motivation](./01-motivation-layer-report.md)

## Intra-Layer Relationships

*This layer has >30 elements. Summary table shown instead of diagram.*

| Element                                                              | Type                 | Relationships |
| -------------------------------------------------------------------- | -------------------- | ------------- |
| `product.feature.advocate-concerns-become-claims`                    | `feature`            | 3             |
| `product.feature.advocate-hit-rate`                                  | `feature`            | 3             |
| `product.feature.advocate-opinions-in-review`                        | `feature`            | 2             |
| `product.feature.advocates-page`                                     | `feature`            | 1             |
| `product.feature.apply-failures-point-to-the-fix`                    | `feature`            | 3             |
| `product.feature.approval-policy`                                    | `feature`            | 2             |
| `product.feature.capture-the-why-in-review`                          | `feature`            | 3             |
| `product.feature.change-history-and-sync`                            | `feature`            | 2             |
| `product.feature.chat-panel`                                         | `feature`            | 3             |
| `product.feature.check-drift`                                        | `feature`            | 4             |
| `product.feature.claim-history`                                      | `feature`            | 3             |
| `product.feature.claims-from-conversations`                          | `feature`            | 4             |
| `product.feature.claims-page`                                        | `feature`            | 3             |
| `product.feature.compare-two-pipelines`                              | `feature`            | 4             |
| `product.feature.configuration-settings`                             | `feature`            | 2             |
| `product.feature.dataset-selector`                                   | `feature`            | 2             |
| `product.feature.demo-dataset-loader`                                | `feature`            | 2             |
| `product.feature.export-bundle`                                      | `feature`            | 2             |
| `product.feature.extraction-pre-review`                              | `feature`            | 3             |
| `product.feature.fix-blocked-rules-from-review`                      | `feature`            | 3             |
| `product.feature.fix-rules-on-the-owning-taxonomy`                   | `feature`            | 3             |
| `product.feature.from-scratch-baseline-review`                       | `feature`            | 3             |
| `product.feature.gold-mode`                                          | `feature`            | 5             |
| `product.feature.graph-view`                                         | `feature`            | 2             |
| `product.feature.import-claims-file`                                 | `feature`            | 2             |
| `product.feature.inline-suggesters-in-drawers`                       | `feature`            | 2             |
| `product.feature.installable-desktop-app`                            | `feature`            | 3             |
| `product.feature.litmus-test-library`                                | `feature`            | 1             |
| `product.feature.mapping-pages`                                      | `feature`            | 3             |
| `product.feature.mapping-rule-replacement-suggestions`               | `feature`            | 3             |
| `product.feature.mapping-rules-at-risk`                              | `feature`            | 4             |
| `product.feature.mcp-integration-settings`                           | `feature`            | 5             |
| `product.feature.owl-skos-and-graph-ml-import-and-export`            | `feature`            | 2             |
| `product.feature.pending-changes-on-entity-pages`                    | `feature`            | 2             |
| `product.feature.pipeline-run-wizard`                                | `feature`            | 2             |
| `product.feature.proposal-document`                                  | `feature`            | 3             |
| `product.feature.proposal-queue-and-detail`                          | `feature`            | 7             |
| `product.feature.proposal-review-page`                               | `feature`            | 9             |
| `product.feature.proposal-review-splits-its-reasons-into-claims`     | `feature`            | 3             |
| `product.feature.proposals-resolve-claims`                           | `feature`            | 4             |
| `product.feature.propose-mapping-rule-changes`                       | `feature`            | 4             |
| `product.feature.reference-sources-and-grounding-workflows`          | `feature`            | 2             |
| `product.feature.reversal-proposals`                                 | `feature`            | 6             |
| `product.feature.review-value`                                       | `feature`            | 3             |
| `product.feature.run-cost-and-stage-progress`                        | `feature`            | 2             |
| `product.feature.runs-page`                                          | `feature`            | 2             |
| `product.feature.schema-and-data-pages`                              | `feature`            | 2             |
| `product.feature.source-citations-on-entity-pages`                   | `feature`            | 3             |
| `product.feature.sources-page-and-extract-flow`                      | `feature`            | 5             |
| `product.feature.suggested-mapping-rule-fixes`                       | `feature`            | 3             |
| `product.feature.system-health-and-background-tasks`                 | `feature`            | 2             |
| `product.feature.warn-before-proposing-a-delete`                     | `feature`            | 3             |
| `product.feature.warn-before-removing-an-attribute-or-allowed-value` | `feature`            | 3             |
| `product.milestone.advocates-review-proposals`                       | `milestone`          | 3             |
| `product.milestone.agents-propose-spec-changes-without-workarounds`  | `milestone`          | 1             |
| `product.milestone.agents-work-smoothly-in-context-studio`           | `milestone`          | 2             |
| `product.milestone.chat-with-schema-and-data`                        | `milestone`          | 1             |
| `product.milestone.clean-developer-tooling`                          | `milestone`          | 0             |
| `product.milestone.client-round-trip`                                | `milestone`          | 1             |
| `product.milestone.context-studio-holds-nothing-dr-specific`         | `milestone`          | 3             |
| `product.milestone.context-studios-own-tests-and-tooling-run-clean`  | `milestone`          | 2             |
| `product.milestone.decision-model-groundwork`                        | `milestone`          | 1             |
| `product.milestone.design-system-and-visualization`                  | `milestone`          | 0             |
| `product.milestone.desktop-app-for-mac-os`                           | `milestone`          | 2             |
| `product.milestone.dr-catalog-gaps-proposed`                         | `milestone`          | 0             |
| `product.milestone.dr-proof-of-concept`                              | `milestone`          | 0             |
| `product.milestone.extraction-benchmark`                             | `milestone`          | 0             |
| `product.milestone.extraction-review-and-tuning`                     | `milestone`          | 0             |
| `product.milestone.extraction-review-ux`                             | `milestone`          | 0             |
| `product.milestone.extraction-you-can-trust-on-real-documents`       | `milestone`          | 8             |
| `product.milestone.honest-ci-gates`                                  | `milestone`          | 0             |
| `product.milestone.human-checked-benchmark-gold`                     | `milestone`          | 0             |
| `product.milestone.mapping-fixes-are-guided-not-just-blocked`        | `milestone`          | 11            |
| `product.milestone.navigation-and-entity-pages`                      | `milestone`          | 0             |
| `product.milestone.notarized-public-release`                         | `milestone`          | 6             |
| `product.milestone.ontology-mappings`                                | `milestone`          | 2             |
| `product.milestone.plugged-into-claude-code`                         | `milestone`          | 1             |
| `product.milestone.polish-and-seat-time`                             | `milestone`          | 0             |
| `product.milestone.proposal-api-for-clients`                         | `milestone`          | 1             |
| `product.milestone.proposals-and-shipping`                           | `milestone`          | 1             |
| `product.milestone.real-document-review-fixes`                       | `milestone`          | 0             |
| `product.milestone.reference-proxy-on-reference-api-buddy`           | `milestone`          | 0             |
| `product.milestone.refinement-pipelines`                             | `milestone`          | 1             |
| `product.milestone.review-keeps-its-reasons-as-judged-claims`        | `milestone`          | 7             |
| `product.milestone.review-workflow`                                  | `milestone`          | 3             |
| `product.milestone.security-gaps-closed`                             | `milestone`          | 0             |
| `product.persona.client-maintainer`                                  | `persona`            | 9             |
| `product.persona.ontology-curator`                                   | `persona`            | 52            |
| `product.softwarecapability.agent-access-over-mcp`                   | `softwarecapability` | 2             |
| `product.softwarecapability.chat-assistant`                          | `softwarecapability` | 1             |
| `product.softwarecapability.claims-triage`                           | `softwarecapability` | 8             |
| `product.softwarecapability.client-interchange`                      | `softwarecapability` | 4             |
| `product.softwarecapability.decision-models`                         | `softwarecapability` | 1             |
| `product.softwarecapability.desktop-application-packaging`           | `softwarecapability` | 1             |
| `product.softwarecapability.extraction-benchmarking`                 | `softwarecapability` | 4             |
| `product.softwarecapability.graph-exploration`                       | `softwarecapability` | 1             |
| `product.softwarecapability.pipeline-configuration-and-selection`    | `softwarecapability` | 3             |
| `product.softwarecapability.proposal-review-and-apply`               | `softwarecapability` | 19            |
| `product.softwarecapability.reference-grounding`                     | `softwarecapability` | 2             |
| `product.softwarecapability.schema-and-data-curation`                | `softwarecapability` | 3             |
| `product.softwarecapability.source-extraction`                       | `softwarecapability` | 3             |
| `product.softwarecapability.workspace-administration`                | `softwarecapability` | 2             |
| `product.softwarecapability.workspace-sync`                          | `softwarecapability` | 1             |
| `product.userworkflow.adjudicate-a-client-plan`                      | `userworkflow`       | 6             |
| `product.userworkflow.check-benchmark-gold-workflow`                 | `userworkflow`       | 5             |
| `product.userworkflow.connect-an-agent`                              | `userworkflow`       | 4             |
| `product.userworkflow.extract-a-document-into-a-dataset`             | `userworkflow`       | 5             |
| `product.userworkflow.review-and-decide-a-proposal`                  | `userworkflow`       | 6             |
| `product.workflowstep.add-a-source`                                  | `workflowstep`       | 3             |
| `product.workflowstep.apply-the-decisions`                           | `workflowstep`       | 4             |
| `product.workflowstep.ask-the-agent-about-the-model`                 | `workflowstep`       | 3             |
| `product.workflowstep.check-drift-against-the-client-spec`           | `workflowstep`       | 4             |
| `product.workflowstep.check-the-spurious-candidates`                 | `workflowstep`       | 2             |
| `product.workflowstep.clear-mechanical-operations-by-threshold`      | `workflowstep`       | 4             |
| `product.workflowstep.client-lands-the-decisions`                    | `workflowstep`       | 3             |
| `product.workflowstep.copy-the-mcp-command`                          | `workflowstep`       | 3             |
| `product.workflowstep.extract-into-a-dataset`                        | `workflowstep`       | 4             |
| `product.workflowstep.judge-the-gold-candidates`                     | `workflowstep`       | 4             |
| `product.workflowstep.judge-the-remaining-operations`                | `workflowstep`       | 4             |
| `product.workflowstep.open-the-gold-check`                           | `workflowstep`       | 3             |
| `product.workflowstep.open-the-proposal-from-the-queue`              | `workflowstep`       | 3             |
| `product.workflowstep.receive-the-client-plan`                       | `workflowstep`       | 3             |
| `product.workflowstep.revert-an-applied-proposal`                    | `workflowstep`       | 4             |
| `product.workflowstep.review-the-client-plan`                        | `workflowstep`       | 4             |
| `product.workflowstep.review-the-extraction-proposal`                | `workflowstep`       | 5             |
| `product.workflowstep.see-the-citations`                             | `workflowstep`       | 3             |
| `product.workflowstep.write-the-gold-back`                           | `workflowstep`       | 4             |

## Inter-Layer Dependencies

```mermaid
flowchart TB
  classDef current fill:#f9f,stroke:#333,stroke-width:2px
  motivation["Motivation"]
  business["Business"]
  product["Product"]
  security["Security"]
  application["Application"]
  technology["Technology"]
  api["API"]
  data_model["Data Model"]
  data_store["Data Store"]
  ux["UX"]
  navigation["Navigation"]
  apm["APM"]
  testing["Testing"]
  api --> product
  application --> product
  product --> business
  product --> motivation
  technology --> product
  testing --> product
  ux --> product
  class product current
```

## Inter-Layer Relationships Table

| Relationship ID                                                      | Source Node                                                                           | Dest Node                                                                                    | Dest Layer   | Predicate    | Cardinality  | Strength |
| -------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- | ------------ | ------------ | ------------ | -------- |
| `api.operation.exposes.product.feature`                              | `api.operation.accept-rest-of-comparison`                                             | `product.feature.compare-two-pipelines`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.add-parent-class-to-individual`                                        | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.add-proposal-operations`                                               | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.add-proposal-operations`                                               | `product.feature.proposal-review-page`                                                       | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.add-source`                                                            | `product.feature.sources-page-and-extract-flow`                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.agree-with-claim`                                                      | `product.feature.claims-page`                                                                | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.agree-with-claim`                                                      | `product.feature.proposal-review-splits-its-reasons-into-claims`                             | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.amend-proposal`                                                        | `product.feature.fix-blocked-rules-from-review`                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.amend-proposal`                                                        | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.apply-proposal`                                                        | `product.feature.apply-failures-point-to-the-fix`                                            | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.apply-proposal`                                                        | `product.feature.fix-blocked-rules-from-review`                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.apply-proposal`                                                        | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.ask-advocates`                                                         | `product.feature.advocate-opinions-in-review`                                                | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.build-graph`                                                           | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.cancel-batch-runs`                                                     | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.cancel-pipeline-run`                                                   | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.check-cycle`                                                           | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.check-mapping`                                                         | `product.feature.propose-mapping-rule-changes`                                               | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.clear-claim-verdict`                                                   | `product.feature.claims-page`                                                                | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.clear-proposal-landed`                                                 | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.compare-proposals`                                                     | `product.feature.compare-two-pipelines`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.create-advocate`                                                       | `product.feature.advocates-page`                                                             | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.create-attribute-definition`                                           | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.create-batch`                                                          | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.create-class`                                                          | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.create-conversation`                                                   | `product.feature.chat-panel`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.create-dataset`                                                        | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.create-individual`                                                     | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.create-property-definition`                                            | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.create-proposal`                                                       | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.create-proposal`                                                       | `product.feature.proposals-resolve-claims`                                                   | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.create-proposal`                                                       | `product.feature.warn-before-proposing-a-delete`                                             | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.create-proposal`                                                       | `product.feature.warn-before-removing-an-attribute-or-allowed-value`                         | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.decide-comparison-pair`                                                | `product.feature.compare-two-pipelines`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.delete-attribute-definition`                                           | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.delete-class`                                                          | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.delete-concept-scheme`                                                 | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.delete-conversation`                                                   | `product.feature.chat-panel`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.delete-dataset`                                                        | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.delete-grounding-workflow`                                             | `product.feature.reference-sources-and-grounding-workflows`                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.delete-individual`                                                     | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.delete-property-definition`                                            | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.delete-relationship`                                                   | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.delete-taxonomy`                                                       | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.dr-spec-drift`                                                         | `product.feature.check-drift`                                                                | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.enqueue-batch-runs`                                                    | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.execute-sparql`                                                        | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.export-bundle`                                                         | `product.feature.export-bundle`                                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.export-claims`                                                         | `product.feature.claim-history`                                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.export-claims`                                                         | `product.feature.claims-page`                                                                | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.export-gold`                                                           | `product.feature.gold-mode`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.export-mapping-sssom`                                                  | `product.feature.export-bundle`                                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.export-ontology`                                                       | `product.feature.owl-skos-and-graph-ml-import-and-export`                                    | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.extract-source`                                                        | `product.feature.sources-page-and-extract-flow`                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-advocate`                                                          | `product.feature.advocate-hit-rate`                                                          | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-advocate`                                                          | `product.feature.advocates-page`                                                             | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-all-paths`                                                         | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-approval-policy`                                                   | `product.feature.approval-policy`                                                            | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-attribute-definition`                                              | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-background-task`                                                   | `product.feature.system-health-and-background-tasks`                                         | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-batch`                                                             | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-centrality`                                                        | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-change-history-all`                                                | `product.feature.change-history-and-sync`                                                    | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-change-history-by-entity`                                          | `product.feature.change-history-and-sync`                                                    | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-chat-status`                                                       | `product.feature.chat-panel`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-claim-categories`                                                  | `product.feature.claims-page`                                                                | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-claim`                                                             | `product.feature.claims-page`                                                                | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-class`                                                             | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-class-sources`                                                     | `product.feature.source-citations-on-entity-pages`                                           | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-communities`                                                       | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-concept-scheme`                                                    | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-configuration`                                                     | `product.feature.configuration-settings`                                                     | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-conversation`                                                      | `product.feature.chat-panel`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-database-health`                                                   | `product.feature.system-health-and-background-tasks`                                         | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-degree-distribution`                                               | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-embedding-health`                                                  | `product.feature.system-health-and-background-tasks`                                         | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-graph-metrics`                                                     | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-graph-view`                                                        | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-grounding-workflow`                                                | `product.feature.reference-sources-and-grounding-workflows`                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-import-run`                                                        | `product.feature.owl-skos-and-graph-ml-import-and-export`                                    | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-individual`                                                        | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-individual-extraction-candidates`                                  | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-individual-inherited-properties`                                   | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-individual-sources`                                                | `product.feature.source-citations-on-entity-pages`                                           | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-litmus-test`                                                       | `product.feature.litmus-test-library`                                                        | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-mapping-choices`                                                   | `product.feature.propose-mapping-rule-changes`                                               | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-mapping`                                                           | `product.feature.mapping-pages`                                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-mapping-rules-at-risk`                                             | `product.feature.mapping-rules-at-risk`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-mcp-connection-details`                                            | `product.feature.mcp-integration-settings`                                                   | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-neighbors`                                                         | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-nlp-health`                                                        | `product.feature.system-health-and-background-tasks`                                         | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-panel`                                                             | `product.feature.advocates-page`                                                             | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-pipeline-candidates-generic`                                       | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-pipeline-executions`                                               | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-pipeline-run-change-events`                                        | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-pipeline-run`                                                      | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-property-definition`                                               | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-proposal-decisions`                                                | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-proposal-document`                                                 | `product.feature.proposal-document`                                                          | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-proposal`                                                          | `product.feature.fix-rules-on-the-owning-taxonomy`                                           | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-proposal`                                                          | `product.feature.mapping-rule-replacement-suggestions`                                       | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-proposal`                                                          | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-proposal`                                                          | `product.feature.suggested-mapping-rule-fixes`                                               | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-publish-diff-stats`                                                | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-rdf-triple-count`                                                  | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-rdf-triples`                                                       | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-reference-relations`                                               | `product.feature.reference-sources-and-grounding-workflows`                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-reference-status`                                                  | `product.feature.reference-sources-and-grounding-workflows`                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-relationship`                                                      | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-relationship-sources`                                              | `product.feature.source-citations-on-entity-pages`                                           | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-review-value`                                                      | `product.feature.review-value`                                                               | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-run-change-events`                                                 | `product.feature.owl-skos-and-graph-ml-import-and-export`                                    | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-schema-extraction-candidates`                                      | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-schema-grounding-candidates`                                       | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-schema-refinement-candidates`                                      | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-scheme-class-counts`                                               | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-service-metrics`                                                   | `product.feature.system-health-and-background-tasks`                                         | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-shortest-path`                                                     | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-source`                                                            | `product.feature.sources-page-and-extract-flow`                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-source-text`                                                       | `product.feature.proposal-review-page`                                                       | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-source-text`                                                       | `product.feature.sources-page-and-extract-flow`                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-stats-trends`                                                      | `product.feature.system-health-and-background-tasks`                                         | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-subgraph-by-depth`                                                 | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-subgraph`                                                          | `product.feature.graph-view`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-sync-status`                                                       | `product.feature.change-history-and-sync`                                                    | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-system-health`                                                     | `product.feature.system-health-and-background-tasks`                                         | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-tasks-health`                                                      | `product.feature.system-health-and-background-tasks`                                         | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-taxonomy`                                                          | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.get-taxonomy-scheme-counts`                                            | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.import-ontology`                                                       | `product.feature.owl-skos-and-graph-ml-import-and-export`                                    | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.import-proposal-document`                                              | `product.feature.proposal-document`                                                          | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-advocates`                                                        | `product.feature.advocate-hit-rate`                                                          | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-advocates`                                                        | `product.feature.advocates-page`                                                             | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-background-tasks`                                                 | `product.feature.system-health-and-background-tasks`                                         | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-claims`                                                           | `product.feature.claim-history`                                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-claims`                                                           | `product.feature.claims-page`                                                                | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-class-attribute-definitions`                                      | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-classes`                                                          | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-concept-schemes`                                                  | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-conversations`                                                    | `product.feature.chat-panel`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-datasets`                                                         | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-decision-models`                                                  | `product.feature.pipeline-run-wizard`                                                        | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-demo-datasets`                                                    | `product.feature.demo-dataset-loader`                                                        | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-edge-attributes`                                                  | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-gold`                                                             | `product.feature.gold-mode`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-grounding-workflows`                                              | `product.feature.reference-sources-and-grounding-workflows`                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-import-runs`                                                      | `product.feature.owl-skos-and-graph-ml-import-and-export`                                    | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-individuals`                                                      | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-litmus-tests`                                                     | `product.feature.litmus-test-library`                                                        | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-mapping-uses`                                                     | `product.feature.mapping-pages`                                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-mappings`                                                         | `product.feature.mapping-pages`                                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-pipeline-configurations`                                          | `product.feature.run-cost-and-stage-progress`                                                | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-predicates-by-ids`                                                | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-property-definitions`                                             | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-proposal-opinions`                                                | `product.feature.advocate-opinions-in-review`                                                | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-proposals`                                                        | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-relationships`                                                    | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-sources`                                                          | `product.feature.sources-page-and-extract-flow`                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-taxonomies`                                                       | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-taxonomy-classes`                                                 | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-taxonomy-predicates`                                              | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.list-workflow-runs`                                                    | `product.feature.reference-sources-and-grounding-workflows`                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.load-demo-dataset`                                                     | `product.feature.demo-dataset-loader`                                                        | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.mark-proposal-landed`                                                  | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.mcp-endpoint`                                                          | `product.feature.advocate-concerns-become-claims`                                            | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.mcp-endpoint`                                                          | `product.feature.claims-from-conversations`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.mcp-endpoint`                                                          | `product.feature.proposal-review-splits-its-reasons-into-claims`                             | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.measure-litmus-test`                                                   | `product.feature.litmus-test-library`                                                        | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.preview-revert`                                                        | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.propose-reversal`                                                      | `product.feature.reversal-proposals`                                                         | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.propose-review-why`                                                    | `product.feature.capture-the-why-in-review`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.propose-rule-fixes`                                                    | `product.feature.fix-rules-on-the-owning-taxonomy`                                           | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.publish-taxonomy`                                                      | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.pull-changes`                                                          | `product.feature.change-history-and-sync`                                                    | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.push-changes`                                                          | `product.feature.change-history-and-sync`                                                    | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.reject-proposal`                                                       | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.remove-parent-class-from-individual`                                   | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.remove-source`                                                         | `product.feature.sources-page-and-extract-flow`                                              | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.reopen-operations`                                                     | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.reorder-individual-classes`                                            | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.reset-configuration`                                                   | `product.feature.configuration-settings`                                                     | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.resume-batch-runs`                                                     | `product.feature.runs-page`                                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.retire-advocate`                                                       | `product.feature.advocates-page`                                                             | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.revert-proposal`                                                       | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.run-grounding-workflow`                                                | `product.feature.reference-sources-and-grounding-workflows`                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.search-references`                                                     | `product.feature.reference-sources-and-grounding-workflows`                                  | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.send-message`                                                          | `product.feature.chat-panel`                                                                 | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.set-approval-policy`                                                   | `product.feature.approval-policy`                                                            | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.set-claim-verdict`                                                     | `product.feature.claims-page`                                                                | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.set-panel`                                                             | `product.feature.advocates-page`                                                             | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.split-individual`                                                      | `product.feature.proposal-review-page`                                                       | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.start-from-scratch-review`                                             | `product.feature.from-scratch-baseline-review`                                               | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.submit-claims`                                                         | `product.feature.claims-page`                                                                | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.update-advocate`                                                       | `product.feature.advocates-page`                                                             | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.update-attribute-definition`                                           | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.update-class`                                                          | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.update-configuration-section`                                          | `product.feature.configuration-settings`                                                     | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.update-individual`                                                     | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.update-property-definition`                                            | `product.feature.schema-and-data-pages`                                                      | `product`    | `exposes`    | many-to-many | medium   |
| `api.operation.exposes.product.feature`                              | `api.operation.withdraw-proposal`                                                     | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `exposes`    | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.admin-service`                                        | `product.softwarecapability.workspace-administration`                                        | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.advocate-service`                                     | `product.feature.advocate-hit-rate`                                                          | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.approval-policy-service`                              | `product.feature.approval-policy`                                                            | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.bundle-export-service`                                | `product.feature.export-bundle`                                                              | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.bundle-import-service`                                | `product.softwarecapability.client-interchange`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.chat-service`                                         | `product.softwarecapability.chat-assistant`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.chat-settings`                                        | `product.softwarecapability.chat-assistant`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.chat-tool`                                            | `product.softwarecapability.agent-access-over-mcp`                                           | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.claim-repository`                                     | `product.softwarecapability.claims-triage`                                                   | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.claim-service`                                        | `product.feature.advocate-concerns-become-claims`                                            | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.claim-service`                                        | `product.feature.advocate-hit-rate`                                                          | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.claim-service`                                        | `product.feature.claim-history`                                                              | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.claim-service`                                        | `product.feature.claims-from-conversations`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.claim-service`                                        | `product.feature.import-claims-file`                                                         | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.claim-service`                                        | `product.feature.proposal-review-splits-its-reasons-into-claims`                             | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.claim-service`                                        | `product.feature.proposals-resolve-claims`                                                   | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.claim-service`                                        | `product.softwarecapability.claims-triage`                                                   | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.claim-triage-categories`                              | `product.feature.claims-page`                                                                | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.configuration-store`                                  | `product.softwarecapability.workspace-administration`                                        | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.decision-models`                                      | `product.softwarecapability.decision-models`                                                 | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.demo-dataset-service`                                 | `product.feature.demo-dataset-loader`                                                        | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.drift-import-service`                                 | `product.feature.check-drift`                                                                | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.extraction-repository`                                | `product.softwarecapability.source-extraction`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.extraction-run-repository`                            | `product.softwarecapability.source-extraction`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.extraction-service`                                   | `product.softwarecapability.source-extraction`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.from-scratch-review-service`                          | `product.feature.from-scratch-baseline-review`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.graph-analysis-service`                               | `product.softwarecapability.graph-exploration`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.grounding-adapter-port`                               | `product.softwarecapability.reference-grounding`                                             | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.import-run-service`                                   | `product.feature.owl-skos-and-graph-ml-import-and-export`                                    | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.import-run-service`                                   | `product.softwarecapability.client-interchange`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.litmus-advice`                                        | `product.feature.litmus-test-library`                                                        | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.litmus-measurement`                                   | `product.feature.litmus-test-library`                                                        | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.litmus-service`                                       | `product.feature.litmus-test-library`                                                        | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.metrics-collector`                                    | `product.softwarecapability.workspace-administration`                                        | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.ontology-service`                                     | `product.softwarecapability.schema-and-data-curation`                                        | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.pipeline-registry`                                    | `product.softwarecapability.pipeline-configuration-and-selection`                            | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.pipeline-run-repository`                              | `product.softwarecapability.pipeline-configuration-and-selection`                            | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.pipeline-selection-service`                           | `product.softwarecapability.pipeline-configuration-and-selection`                            | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.proposal-comparison-service`                          | `product.feature.compare-two-pipelines`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.proposal-service`                                     | `product.feature.mapping-rules-at-risk`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.proposal-service`                                     | `product.feature.proposals-resolve-claims`                                                   | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.proposal-service`                                     | `product.feature.reversal-proposals`                                                         | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.proposal-service`                                     | `product.softwarecapability.proposal-review-and-apply`                                       | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.reference-source`                                     | `product.softwarecapability.reference-grounding`                                             | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.revert-service`                                       | `product.softwarecapability.proposal-review-and-apply`                                       | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.review-value-service`                                 | `product.feature.from-scratch-baseline-review`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.review-value-service`                                 | `product.feature.review-value`                                                               | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.review-why-service`                                   | `product.feature.capture-the-why-in-review`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.source-extraction-service`                            | `product.feature.extraction-pre-review`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.source-extraction-service`                            | `product.softwarecapability.source-extraction`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.source-file-store`                                    | `product.softwarecapability.source-extraction`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.source-reader`                                        | `product.softwarecapability.source-extraction`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.source-run-reader`                                    | `product.softwarecapability.source-extraction`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`            | `application.applicationservice.source-service`                                       | `product.feature.sources-page-and-extract-flow`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.sssom-export-service`                                 | `product.softwarecapability.client-interchange`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.sync-target`                                          | `product.softwarecapability.workspace-sync`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.versioning-service`                                   | `product.softwarecapability.workspace-sync`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability` | `application.applicationservice.workspace-context`                                    | `product.softwarecapability.chat-assistant`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.advocate-concerns-become-claims`                                     | `motivation.requirement.agent-claims-stay-apart-from-peoples`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.advocate-hit-rate`                                                   | `motivation.requirement.agent-claims-stay-apart-from-peoples`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.advocate-opinions-in-review`                                         | `motivation.requirement.an-opinion-goes-stale-when-its-operation-changes`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.advocates-page`                                                      | `motivation.requirement.advocates-advise-and-people-decide`                                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.advocates-page`                                                      | `motivation.requirement.an-advocate-can-state-its-bar-for-oppose`                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.approval-policy`                                                     | `motivation.requirement.a-review-only-proposal-is-never-auto-applied`                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.approval-policy`                                                     | `motivation.requirement.an-operation-without-a-probability-never-meets-the-probability-rule` | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.approval-policy`                                                     | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.check-drift`                                                         | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client`    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.claim-history`                                                       | `motivation.requirement.a-claim-never-loses-a-judgment`                                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.claims-from-conversations`                                           | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.configuration-settings`                                              | `motivation.requirement.secrets-stay-in-the-configuration-file`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.dataset-selector`                                                    | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.delivers.motivation.value`                          | `product.feature.export-bundle`                                                       | `motivation.value.knowledge-reusability`                                                     | `motivation` | `delivers`   | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.export-bundle`                                                       | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.export-bundle`                                                       | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.delivers.motivation.value`                          | `product.feature.extraction-pre-review`                                               | `motivation.value.reviewer-time-goes-to-judgment-calls`                                      | `motivation` | `delivers`   | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.extraction-pre-review`                                               | `motivation.requirement.pre-review-is-adopted-only-by-a-rule-set-in-advance`                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.gold-mode`                                                           | `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.gold-mode`                                                           | `motivation.requirement.proposals-record-their-pipeline-and-version`                         | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.installable-desktop-app`                                             | `motivation.requirement.desktop-app-bundles-its-own-runtime`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.mcp-integration-settings`                                            | `motivation.requirement.mcp-requires-a-bearer-token-on-loopback`                             | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.delivers.motivation.value`                          | `product.feature.owl-skos-and-graph-ml-import-and-export`                             | `motivation.value.knowledge-reusability`                                                     | `motivation` | `delivers`   | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.owl-skos-and-graph-ml-import-and-export`                             | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.pipeline-run-wizard`                                                 | `motivation.requirement.one-way-to-select-a-pipeline`                                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-queue-and-detail`                                           | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-queue-and-detail`                                           | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-queue-and-detail`                                           | `motivation.requirement.a-proposer-amends-its-open-proposal-in-place`                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-queue-and-detail`                                           | `motivation.requirement.a-proposer-withdraws-its-open-proposal`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-queue-and-detail`                                           | `motivation.requirement.every-applied-proposal-is-revertible`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-queue-and-detail`                                           | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-queue-and-detail`                                           | `motivation.requirement.proposals-link-to-each-other-through-one-link-model`                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-queue-and-detail`                                           | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.delivers.motivation.value`                          | `product.feature.proposal-review-page`                                                | `motivation.value.reviewer-time-goes-to-judgment-calls`                                      | `motivation` | `delivers`   | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-review-page`                                                | `motivation.requirement.an-anchored-edit-applies-to-the-current-text-or-goes-stale`          | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-review-page`                                                | `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks`                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-review-page`                                                | `motivation.requirement.focus-by-folding-panes-to-rails`                                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-review-page`                                                | `motivation.requirement.reason-codes-for-every-reject`                                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-review-page`                                                | `motivation.requirement.review-columns-go-full-screen-together`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-review-page`                                                | `motivation.requirement.wide-side-by-side-diff`                                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.proposal-review-splits-its-reasons-into-claims`                      | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.reversal-proposals`                                                  | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.reversal-proposals`                                                  | `motivation.requirement.reversal-is-decided-like-any-proposal`                               | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.reversal-proposals`                                                  | `motivation.requirement.reversal-restores-deleted-entities-with-their-ids`                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.reversal-proposals`                                                  | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.schema-and-data-pages`                                               | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.schema-and-data-pages`                                               | `motivation.requirement.relationships-limited-to-allowed-types`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.delivers.motivation.value`                          | `product.feature.source-citations-on-entity-pages`                                    | `motivation.value.every-fact-is-traceable`                                                   | `motivation` | `delivers`   | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.source-citations-on-entity-pages`                                    | `motivation.requirement.extracted-facts-cite-their-source`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                   | `product.feature.sources-page-and-extract-flow`                                       | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                 | `product.milestone.agents-propose-spec-changes-without-workarounds`                   | `motivation.requirement.a-proposal-document-names-distinguish-from-classes-by-identifier`    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                 | `product.milestone.agents-propose-spec-changes-without-workarounds`                   | `motivation.requirement.a-required-attribute-on-a-new-class-is-additive`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                 | `product.milestone.agents-propose-spec-changes-without-workarounds`                   | `motivation.requirement.an-agent-finds-a-predicate-by-name-or-definition`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                 | `product.milestone.agents-propose-spec-changes-without-workarounds`                   | `motivation.requirement.new-classes-can-distinguish-from-each-other-in-one-proposal`         | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                 | `product.milestone.agents-propose-spec-changes-without-workarounds`                   | `motivation.requirement.new-classes-can-name-each-other-in-one-proposal`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                 | `product.milestone.review-keeps-its-reasons-as-judged-claims`                         | `motivation.requirement.a-claim-never-loses-a-judgment`                                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                 | `product.milestone.review-keeps-its-reasons-as-judged-claims`                         | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                 | `product.milestone.review-keeps-its-reasons-as-judged-claims`                         | `motivation.requirement.agent-claims-stay-apart-from-peoples`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.persona.references.business.businessrole`                   | `product.persona.client-maintainer`                                                   | `business.businessrole.client-lander`                                                        | `business`   | `references` | many-to-many | medium   |
| `product.persona.references.motivation.stakeholder`                  | `product.persona.client-maintainer`                                                   | `motivation.stakeholder.documentation-robotics-project`                                      | `motivation` | `references` | many-to-many | medium   |
| `product.persona.references.motivation.stakeholder`                  | `product.persona.client-maintainer`                                                   | `motivation.stakeholder.house-project`                                                       | `motivation` | `references` | many-to-many | medium   |
| `product.persona.references.business.businessrole`                   | `product.persona.ontology-curator`                                                    | `business.businessrole.reviewer`                                                             | `business`   | `references` | many-to-many | medium   |
| `product.persona.references.motivation.stakeholder`                  | `product.persona.ontology-curator`                                                    | `motivation.stakeholder.desktop-application-user`                                            | `motivation` | `references` | many-to-many | medium   |
| `product.persona.references.motivation.stakeholder`                  | `product.persona.ontology-curator`                                                    | `motivation.stakeholder.ontology-owner-and-reviewer`                                         | `motivation` | `references` | many-to-many | medium   |
| `product.softwarecapability.realizes.business.businessfunction`      | `product.softwarecapability.agent-access-over-mcp`                                    | `business.businessfunction.semantic-search`                                                  | `business`   | `realizes`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.agent-access-over-mcp`                                    | `motivation.requirement.mcp-requires-a-bearer-token-on-loopback`                             | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.agent-access-over-mcp`                                    | `motivation.goal.agents-ground-on-the-curated-model`                                         | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.realizes.business.businessfunction`      | `product.softwarecapability.chat-assistant`                                           | `business.businessfunction.semantic-search`                                                  | `business`   | `realizes`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.chat-assistant`                                           | `motivation.goal.agents-ground-on-the-curated-model`                                         | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.claims-triage`                                            | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.client-interchange`                                       | `motivation.requirement.bundle-import-records-its-source-revision`                           | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.client-interchange`                                       | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.client-interchange`                                       | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client`    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.client-interchange`                                       | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.client-interchange`                                       | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.decision-models`                                          | `motivation.goal.trustworthy-extraction-into-datasets`                                       | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.desktop-application-packaging`                            | `motivation.goal.packaged-desktop-application`                                               | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.extraction-benchmarking`                                  | `motivation.requirement.proposals-record-their-pipeline-and-version`                         | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.extraction-benchmarking`                                  | `motivation.goal.every-decision-becomes-data`                                                | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.graph-exploration`                                        | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.pipeline-configuration-and-selection`                     | `motivation.requirement.one-way-to-select-a-pipeline`                                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.pipeline-configuration-and-selection`                     | `motivation.goal.trustworthy-extraction-into-datasets`                                       | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.proposal-review-and-apply`                                | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.proposal-review-and-apply`                                | `motivation.requirement.every-applied-proposal-is-revertible`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.proposal-review-and-apply`                                | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.proposal-review-and-apply`                                | `motivation.requirement.reason-codes-for-every-reject`                                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.proposal-review-and-apply`                                | `motivation.requirement.reversal-is-decided-like-any-proposal`                               | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.proposal-review-and-apply`                                | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.proposal-review-and-apply`                                | `motivation.goal.one-review-surface`                                                         | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.proposal-review-and-apply`                                | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.realizes.business.businessfunction`      | `product.softwarecapability.reference-grounding`                                      | `business.businessfunction.schema-refinement`                                                | `business`   | `realizes`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.reference-grounding`                                      | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.schema-and-data-curation`                                 | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.schema-and-data-curation`                                 | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.source-extraction`                                        | `motivation.requirement.extracted-facts-cite-their-source`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.source-extraction`                                        | `motivation.requirement.relationships-limited-to-allowed-types`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.source-extraction`                                        | `motivation.goal.trustworthy-extraction-into-datasets`                                       | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`        | `product.softwarecapability.workspace-administration`                                 | `motivation.requirement.secrets-stay-in-the-configuration-file`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.workspace-administration`                                 | `motivation.goal.safe-local-first-workspace`                                                 | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`                | `product.softwarecapability.workspace-sync`                                           | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.userworkflow.delivers.motivation.outcome`                   | `product.userworkflow.adjudicate-a-client-plan`                                       | `motivation.outcome.client-changes-land-without-hand-edited-specs`                           | `motivation` | `delivers`   | many-to-many | medium   |
| `product.userworkflow.realizes.business.businessprocess`             | `product.userworkflow.adjudicate-a-client-plan`                                       | `business.businessprocess.client-round-trip`                                                 | `business`   | `realizes`   | many-to-many | medium   |
| `product.userworkflow.delivers.motivation.outcome`                   | `product.userworkflow.check-benchmark-gold-workflow`                                  | `motivation.outcome.extraction-proposals-worth-a-reviewers-time`                             | `motivation` | `delivers`   | many-to-many | medium   |
| `product.userworkflow.realizes.business.businessprocess`             | `product.userworkflow.check-benchmark-gold-workflow`                                  | `business.businessprocess.check-benchmark-gold`                                              | `business`   | `realizes`   | many-to-many | medium   |
| `product.userworkflow.delivers.motivation.outcome`                   | `product.userworkflow.connect-an-agent`                                               | `motivation.outcome.agents-use-the-curated-vocabulary`                                       | `motivation` | `delivers`   | many-to-many | medium   |
| `product.userworkflow.delivers.motivation.outcome`                   | `product.userworkflow.extract-a-document-into-a-dataset`                              | `motivation.outcome.extraction-proposals-worth-a-reviewers-time`                             | `motivation` | `delivers`   | many-to-many | medium   |
| `product.userworkflow.realizes.business.businessprocess`             | `product.userworkflow.extract-a-document-into-a-dataset`                              | `business.businessprocess.extract-a-source-into-a-dataset`                                   | `business`   | `realizes`   | many-to-many | medium   |
| `product.userworkflow.delivers.motivation.outcome`                   | `product.userworkflow.review-and-decide-a-proposal`                                   | `motivation.outcome.curated-domain-ontology`                                                 | `motivation` | `delivers`   | many-to-many | medium   |
| `product.userworkflow.delivers.motivation.outcome`                   | `product.userworkflow.review-and-decide-a-proposal`                                   | `motivation.outcome.every-reason-given-in-review-is-kept-judged-and-measured`                | `motivation` | `delivers`   | many-to-many | medium   |
| `product.userworkflow.realizes.business.businessprocess`             | `product.userworkflow.review-and-decide-a-proposal`                                   | `business.businessprocess.adjudicate-a-proposal`                                             | `business`   | `realizes`   | many-to-many | medium   |
| `technology.technologyservice.realizes.product.softwarecapability`   | `technology.technologyservice.desktop-application-runtime`                            | `product.softwarecapability.desktop-application-packaging`                                   | `product`    | `realizes`   | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.a-decided-proposals-reasons-become-triaged-claims`            | `product.feature.proposal-review-splits-its-reasons-into-claims`                             | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.a-forced-re-split-supersedes-judged-claims`                   | `product.feature.claim-history`                                                              | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.advocate-concerns-split-into-agent-claims`                    | `product.feature.advocate-concerns-become-claims`                                            | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.applying-an-operation-resolves-the-claims-it-names`           | `product.feature.proposals-resolve-claims`                                                   | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.attribute-removal-lists-the-rules-it-would-break`             | `product.feature.warn-before-removing-an-attribute-or-allowed-value`                         | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.blocked-change-offers-rule-fixes-in-review`                   | `product.feature.fix-blocked-rules-from-review`                                              | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.delete-drawer-lists-the-rules-a-delete-would-break`           | `product.feature.warn-before-proposing-a-delete`                                             | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.fix-a-failed-apply-from-the-results`                          | `product.feature.apply-failures-point-to-the-fix`                                            | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.fix-a-rule-before-proposing-a-delete`                         | `product.feature.warn-before-proposing-a-delete`                                             | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.fix-a-rule-before-removing-an-allowed-value`                  | `product.feature.warn-before-removing-an-attribute-or-allowed-value`                         | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.flag-a-rule-at-risk-on-the-mapping-page`                      | `product.feature.mapping-rules-at-risk`                                                      | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.gold-notes-show-for-a-spurious-candidate`                     | `product.feature.gold-mode`                                                                  | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.gold-page-labels-the-spurious-candidates-check`               | `product.feature.gold-mode`                                                                  | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.hit-rate-counts-an-advocate-versions-judged-claims`           | `product.feature.advocate-hit-rate`                                                          | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.mapping-apply-failure-offers-its-fix-and-retry`               | `product.feature.apply-failures-point-to-the-fix`                                            | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.merge-rename-and-split-surface-a-replacement-for-each-rule`   | `product.feature.mapping-rule-replacement-suggestions`                                       | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.owning-taxonomy-fix-proposal-is-linked-to-the-blocked-change` | `product.feature.fix-rules-on-the-owning-taxonomy`                                           | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.propose-a-rule-fix-from-the-mapping-page`                     | `product.feature.propose-mapping-rule-changes`                                               | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.retry-a-mapping-in-use-failure-once-its-rule-is-fixed`        | `product.feature.apply-failures-point-to-the-fix`                                            | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.rule-editor-builds-each-kinds-params`                         | `product.feature.propose-mapping-rule-changes`                                               | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.rule-of-another-taxonomy-offers-a-proposal-there`             | `product.feature.fix-rules-on-the-owning-taxonomy`                                           | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.rules-at-risk-read`                                           | `product.feature.mapping-rules-at-risk`                                                      | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.sme-judgment-over-mcp-lands-on-the-existing-claim`            | `product.feature.claims-from-conversations`                                                  | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.spurious-candidates-check-is-told-by-its-candidates`          | `product.feature.gold-mode`                                                                  | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.staged-fix-applies-ahead-of-the-change-it-unblocks`           | `product.feature.fix-blocked-rules-from-review`                                              | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.start-the-fix-on-the-owning-taxonomy`                         | `product.feature.fix-rules-on-the-owning-taxonomy`                                           | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.suggested-fix-lets-an-orphaning-change-through`               | `product.feature.suggested-mapping-rule-fixes`                                               | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.unblock-a-delete-from-review`                                 | `product.feature.fix-blocked-rules-from-review`                                              | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.warn-when-the-proposal-already-changes-the-rule`              | `product.feature.propose-mapping-rule-changes`                                               | `product`    | `tests`      | many-to-many | medium   |
| `testing.testcoveragetarget.covers.product.feature`                  | `testing.testcoveragetarget.mapping-pages`                                            | `product.feature.mapping-pages`                                                              | `product`    | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.product.feature`                  | `testing.testcoveragetarget.mapping-pages`                                            | `product.feature.mapping-rules-at-risk`                                                      | `product`    | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.product.feature`                  | `testing.testcoveragetarget.one-review-page`                                          | `product.feature.proposal-review-page`                                                       | `product`    | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.product.feature`                  | `testing.testcoveragetarget.proposal-reversal`                                        | `product.feature.reversal-proposals`                                                         | `product`    | `covers`     | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.advocate-form-modal`                                                         | `product.feature.advocates-page`                                                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.advocates-view`                                                              | `product.feature.advocate-hit-rate`                                                          | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.advocates-view`                                                              | `product.feature.advocates-page`                                                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.app-shell-view`                                                              | `product.feature.chat-panel`                                                                 | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.app-shell-view`                                                              | `product.feature.system-health-and-background-tasks`                                         | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.batch-detail-view`                                                           | `product.feature.runs-page`                                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.benchmark-gold-view`                                                         | `product.feature.gold-mode`                                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.cascade-delete-dialog`                                                       | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.claims-view`                                                                 | `product.feature.claim-history`                                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.claims-view`                                                                 | `product.feature.claims-page`                                                                | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.claims-view`                                                                 | `product.feature.proposal-review-splits-its-reasons-into-claims`                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.class-detail-view`                                                           | `product.feature.mapping-pages`                                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.class-detail-view`                                                           | `product.feature.pending-changes-on-entity-pages`                                            | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.class-detail-view`                                                           | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.class-drawer`                                                                | `product.feature.inline-suggesters-in-drawers`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.class-drawer`                                                                | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.class-drawer`                                                                | `product.feature.warn-before-proposing-a-delete`                                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.classes-view`                                                                | `product.feature.dataset-selector`                                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.classes-view`                                                                | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.concept-scheme-detail-view`                                                  | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.concept-schemes-index-view`                                                  | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.concept-schemes-view`                                                        | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.create-dataset-modal`                                                        | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.create-drawer`                                                               | `product.feature.inline-suggesters-in-drawers`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.create-drawer`                                                               | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.dashboard-view`                                                              | `product.feature.dataset-selector`                                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.dashboard-view`                                                              | `product.feature.demo-dataset-loader`                                                        | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.dashboard-view`                                                              | `product.feature.system-health-and-background-tasks`                                         | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.datasets-view`                                                               | `product.feature.dataset-selector`                                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.datasets-view`                                                               | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.delete-dataset-dialog`                                                       | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.dr-spec-drift-dialog`                                                        | `product.feature.check-drift`                                                                | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.extract-source-view`                                                         | `product.feature.from-scratch-baseline-review`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.extract-source-view`                                                         | `product.feature.run-cost-and-stage-progress`                                                | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.extract-source-view`                                                         | `product.feature.sources-page-and-extract-flow`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.graph-view`                                                                  | `product.feature.dataset-selector`                                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.graph-view`                                                                  | `product.feature.graph-view`                                                                 | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.grounding-workflow-drawer`                                                   | `product.feature.reference-sources-and-grounding-workflows`                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.grounding-workflows-view`                                                    | `product.feature.reference-sources-and-grounding-workflows`                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.individual-detail-view`                                                      | `product.feature.dataset-selector`                                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.individual-detail-view`                                                      | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.individual-detail-view`                                                      | `product.feature.source-citations-on-entity-pages`                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.individual-drawer`                                                           | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.individuals-view`                                                            | `product.feature.dataset-selector`                                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.individuals-view`                                                            | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.mapping-detail-view`                                                         | `product.feature.mapping-pages`                                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.mapping-detail-view`                                                         | `product.feature.mapping-rules-at-risk`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.mapping-detail-view`                                                         | `product.feature.propose-mapping-rule-changes`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.pipeline-runs-view`                                                          | `product.feature.runs-page`                                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.pipelines-view`                                                              | `product.feature.pipeline-run-wizard`                                                        | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.properties-view`                                                             | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.property-drawer`                                                             | `product.feature.inline-suggesters-in-drawers`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.property-drawer`                                                             | `product.feature.mapping-pages`                                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.property-drawer`                                                             | `product.feature.pending-changes-on-entity-pages`                                            | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.property-drawer`                                                             | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.property-drawer`                                                             | `product.feature.warn-before-proposing-a-delete`                                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.proposal-compare-view`                                                       | `product.feature.compare-two-pipelines`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.proposal-detail-view`                                                        | `product.feature.apply-failures-point-to-the-fix`                                            | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.proposal-detail-view`                                                        | `product.feature.fix-blocked-rules-from-review`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.proposal-detail-view`                                                        | `product.feature.fix-rules-on-the-owning-taxonomy`                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.proposal-detail-view`                                                        | `product.feature.gold-mode`                                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.proposal-detail-view`                                                        | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.proposal-detail-view`                                                        | `product.feature.proposal-review-page`                                                       | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.proposal-detail-view`                                                        | `product.feature.reversal-proposals`                                                         | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.proposals-view`                                                              | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.propose-delete-drawer`                                                       | `product.feature.fix-rules-on-the-owning-taxonomy`                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.propose-delete-drawer`                                                       | `product.feature.warn-before-proposing-a-delete`                                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.propose-delete-drawer`                                                       | `product.feature.warn-before-removing-an-attribute-or-allowed-value`                         | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.propose-mapping-change-drawer`                                               | `product.feature.fix-blocked-rules-from-review`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.propose-mapping-change-drawer`                                               | `product.feature.propose-mapping-rule-changes`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.propose-mapping-change-drawer`                                               | `product.feature.warn-before-proposing-a-delete`                                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.propose-reversal-dialog`                                                     | `product.feature.reversal-proposals`                                                         | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.reference-source-drawer`                                                     | `product.feature.reference-sources-and-grounding-workflows`                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.reference-sources-view`                                                      | `product.feature.reference-sources-and-grounding-workflows`                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.relationship-drawer`                                                         | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.relationship-drawer`                                                         | `product.feature.source-citations-on-entity-pages`                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.relationships-view`                                                          | `product.feature.dataset-selector`                                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.relationships-view`                                                          | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.retire-advocate-dialog`                                                      | `product.feature.advocates-page`                                                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.revert-proposal-dialog`                                                      | `product.feature.proposal-queue-and-detail`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.review-value-view`                                                           | `product.feature.from-scratch-baseline-review`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.review-value-view`                                                           | `product.feature.review-value`                                                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.run-detail-drawer`                                                           | `product.feature.runs-page`                                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.run-wizard-view`                                                             | `product.feature.pipeline-run-wizard`                                                        | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.scheme-drawer`                                                               | `product.feature.inline-suggesters-in-drawers`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.scheme-drawer`                                                               | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.settings-view`                                                               | `product.feature.configuration-settings`                                                     | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.settings-view`                                                               | `product.feature.mcp-integration-settings`                                                   | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.sources-view`                                                                | `product.feature.sources-page-and-extract-flow`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.taxonomies-view`                                                             | `product.feature.dataset-selector`                                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.taxonomies-view`                                                             | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.taxonomy-detail-view`                                                        | `product.feature.check-drift`                                                                | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.taxonomy-detail-view`                                                        | `product.feature.export-bundle`                                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.taxonomy-detail-view`                                                        | `product.feature.mapping-pages`                                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.taxonomy-detail-view`                                                        | `product.feature.pending-changes-on-entity-pages`                                            | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.taxonomy-detail-view`                                                        | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.taxonomy-drawer`                                                             | `product.feature.inline-suggesters-in-drawers`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.taxonomy-drawer`                                                             | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.taxonomy-publish-dialog`                                                     | `product.feature.schema-and-data-pages`                                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.versioning-view`                                                             | `product.feature.change-history-and-sync`                                                    | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                                   | `ux.view.wide-diff-overlay`                                                           | `product.feature.proposal-review-page`                                                       | `product`    | `realizes`   | many-to-many | medium   |

## Element Reference

### Advocate concerns become claims {#advocate-concerns-become-claims}

**ID**: `product.feature.advocate-concerns-become-claims`

**Type**: `feature`

#2024: notes_to_claims reads an advocate's oppose and concern opinions as notes (note ref opinion:&lt;opinion id&gt;, text the rationale, subject the operation's target, the cited ids and the target shown to the splitter and the claim's affected entities when it names none, the suggested change shown as what to propose); support and no view are skipped. The claims carry note source agent naming the advocate and persona version (stored on the note, with the advocate id and version derived from the opinion), and a proposal's claims include them. An amended operation leaves its claims in place. advocate_review can end with the split and a triage when asked (claims: split or triage, over the API, the chat and MCP). Over MCP a client's own observations are agent claims too (submit_claims with note_source agent and note_agent).

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                    | Predicate       | Direction |
| ----------- | ------------------------------------------------------------------ | --------------- | --------- |
| inter-layer | `api.operation.mcp-endpoint`                                       | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.claim-service`                     | `realizes`      | inbound   |
| inter-layer | `motivation.requirement.agent-claims-stay-apart-from-peoples`      | `satisfies`     | outbound  |
| inter-layer | `testing.testcasesketch.advocate-concerns-split-into-agent-claims` | `tests`         | inbound   |
| intra-layer | `product.softwarecapability.claims-triage`                         | `realizes`      | outbound  |
| intra-layer | `product.milestone.review-keeps-its-reasons-as-judged-claims`      | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                 | `serves`        | outbound  |

### Advocate hit rate {#advocate-hit-rate}

**ID**: `product.feature.advocate-hit-rate`

**Type**: `feature`

#2025: per advocate and per persona version, of its judged claims how many were real defects, works as designed, judgment calls or out of scope, with the number of judged claims behind it; shown on the Advocates page and in list_advocates.

#### Attributes

| Name     | Value   |
| -------- | ------- |
| priority | medium  |
| status   | planned |

#### Relationships

| Type        | Related Element                                                             | Predicate       | Direction |
| ----------- | --------------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.get-advocate`                                                | `exposes`       | inbound   |
| inter-layer | `api.operation.list-advocates`                                              | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.advocate-service`                           | `realizes`      | inbound   |
| inter-layer | `application.applicationservice.claim-service`                              | `realizes`      | inbound   |
| inter-layer | `motivation.requirement.agent-claims-stay-apart-from-peoples`               | `satisfies`     | outbound  |
| inter-layer | `testing.testcasesketch.hit-rate-counts-an-advocate-versions-judged-claims` | `tests`         | inbound   |
| inter-layer | `ux.view.advocates-view`                                                    | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.claims-triage`                                  | `realizes`      | outbound  |
| intra-layer | `product.milestone.review-keeps-its-reasons-as-judged-claims`               | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                          | `serves`        | outbound  |

### Advocate opinions in review {#advocate-opinions-in-review}

**ID**: `product.feature.advocate-opinions-in-review`

**Type**: `feature`

The proposal review surface shows each operation's opinions (stance per advocate, rationale on open, stale ones marked) and a panel summary, with an Ask the advocates action.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                           | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.ask-advocates`                                             | `exposes`   | inbound   |
| inter-layer | `api.operation.list-proposal-opinions`                                    | `exposes`   | inbound   |
| inter-layer | `motivation.requirement.an-opinion-goes-stale-when-its-operation-changes` | `satisfies` | outbound  |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                    | `realizes`  | outbound  |
| intra-layer | `product.persona.ontology-curator`                                        | `serves`    | outbound  |

### Advocates page {#advocates-page}

**ID**: `product.feature.advocates-page`

**Type**: `feature`

Define, edit and retire advocates, and assign a panel of them to each taxonomy. Each advocate shows its hit rate per persona version from judged claims (#2025).

#### Attributes

| Name     | Value    |
| -------- | -------- |
| priority | medium   |
| status   | proposed |

#### Relationships

| Type        | Related Element                                                   | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.create-advocate`                                   | `exposes`   | inbound   |
| inter-layer | `api.operation.get-advocate`                                      | `exposes`   | inbound   |
| inter-layer | `api.operation.get-panel`                                         | `exposes`   | inbound   |
| inter-layer | `api.operation.list-advocates`                                    | `exposes`   | inbound   |
| inter-layer | `api.operation.retire-advocate`                                   | `exposes`   | inbound   |
| inter-layer | `api.operation.set-panel`                                         | `exposes`   | inbound   |
| inter-layer | `api.operation.update-advocate`                                   | `exposes`   | inbound   |
| inter-layer | `motivation.requirement.advocates-advise-and-people-decide`       | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.an-advocate-can-state-its-bar-for-oppose` | `satisfies` | outbound  |
| inter-layer | `ux.view.advocate-form-modal`                                     | `realizes`  | inbound   |
| inter-layer | `ux.view.advocates-view`                                          | `realizes`  | inbound   |
| inter-layer | `ux.view.retire-advocate-dialog`                                  | `realizes`  | inbound   |
| intra-layer | `product.persona.ontology-curator`                                | `serves`    | outbound  |

### Apply Failures Point to the Fix {#apply-failures-point-to-the-fix}

**ID**: `product.feature.apply-failures-point-to-the-fix`

**Type**: `feature`

An operation whose apply failed with mapping_in_use names the mapping rules that block it and offers the fix as actions, in the apply results table and in the review inspector: for a rule this proposal can fix, the actions of Fix Blocked Rules from Review (Point at, Remove rule, Edit rule); for a rule on another taxonomy, a link to that taxonomy and to the mapping. Once nothing names the entity (read whenever the proposal is read), the failure says so and offers Retry; when every rule is fixed by a staged operation, Retry with its fixes applies those fixes and the change together, a later-seq fix running just ahead of the change (#1869).

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                                | Predicate       | Direction |
| ----------- | ------------------------------------------------------------------------------ | --------------- | --------- |
| inter-layer | `api.operation.apply-proposal`                                                 | `exposes`       | inbound   |
| inter-layer | `testing.testcasesketch.fix-a-failed-apply-from-the-results`                   | `tests`         | inbound   |
| inter-layer | `testing.testcasesketch.mapping-apply-failure-offers-its-fix-and-retry`        | `tests`         | inbound   |
| inter-layer | `testing.testcasesketch.retry-a-mapping-in-use-failure-once-its-rule-is-fixed` | `tests`         | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                                                 | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                         | `realizes`      | outbound  |
| intra-layer | `product.milestone.mapping-fixes-are-guided-not-just-blocked`                  | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                             | `serves`        | outbound  |

### Approval Policy {#approval-policy}

**ID**: `product.feature.approval-policy`

**Type**: `feature`

Per-taxonomy auto-apply rules for routine changes. REST only; no screen.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                                              | Predicate   | Direction |
| ----------- | -------------------------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.get-approval-policy`                                                          | `exposes`   | inbound   |
| inter-layer | `api.operation.set-approval-policy`                                                          | `exposes`   | inbound   |
| inter-layer | `application.applicationservice.approval-policy-service`                                     | `realizes`  | inbound   |
| inter-layer | `motivation.requirement.a-review-only-proposal-is-never-auto-applied`                        | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.an-operation-without-a-probability-never-meets-the-probability-rule` | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `satisfies` | outbound  |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                                       | `realizes`  | outbound  |
| intra-layer | `product.persona.client-maintainer`                                                          | `serves`    | outbound  |

### Capture the Why in Review {#capture-the-why-in-review}

**ID**: `product.feature.capture-the-why-in-review`

**Type**: `feature`

Next to Accept and Reject on an extracted element, 'Why?' records what it should have been (another class, a new entity the taxonomy has no class for, or nothing) and one line on why. It becomes a proposal on the class's taxonomy, held for review: an example (origin reviewer) on each litmus test between the two classes, or a draft test that tells them apart when none can take one (#1995).

#### Attributes

| Name     | Value      |
| -------- | ---------- |
| priority | medium     |
| status   | developing |

#### Relationships

| Type        | Related Element                                                | Predicate       | Direction |
| ----------- | -------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.propose-review-why`                             | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.review-why-service`            | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`         | `realizes`      | outbound  |
| intra-layer | `product.milestone.extraction-you-can-trust-on-real-documents` | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                             | `serves`        | outbound  |

### Change History and Sync {#change-history-and-sync}

**ID**: `product.feature.change-history-and-sync`

**Type**: `feature`

/app/versioning: change history list and sync status, push and pull.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | low       |
| status   | delivered |

#### Relationships

| Type        | Related Element                              | Predicate  | Direction |
| ----------- | -------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.get-change-history-all`       | `exposes`  | inbound   |
| inter-layer | `api.operation.get-change-history-by-entity` | `exposes`  | inbound   |
| inter-layer | `api.operation.get-sync-status`              | `exposes`  | inbound   |
| inter-layer | `api.operation.pull-changes`                 | `exposes`  | inbound   |
| inter-layer | `api.operation.push-changes`                 | `exposes`  | inbound   |
| inter-layer | `ux.view.versioning-view`                    | `realizes` | inbound   |
| intra-layer | `product.softwarecapability.workspace-sync`  | `realizes` | outbound  |
| intra-layer | `product.persona.ontology-curator`           | `serves`   | outbound  |

### Chat Panel {#chat-panel}

**ID**: `product.feature.chat-panel`

**Type**: `feature`

The in-app chat (Cmd-J) mounted in the app shell, so it is on every page, with 'Ask about this' entry points on entity pages and proposal cards.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                               | Predicate       | Direction |
| ----------- | --------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.create-conversation`           | `exposes`       | inbound   |
| inter-layer | `api.operation.delete-conversation`           | `exposes`       | inbound   |
| inter-layer | `api.operation.get-chat-status`               | `exposes`       | inbound   |
| inter-layer | `api.operation.get-conversation`              | `exposes`       | inbound   |
| inter-layer | `api.operation.list-conversations`            | `exposes`       | inbound   |
| inter-layer | `api.operation.send-message`                  | `exposes`       | inbound   |
| inter-layer | `ux.view.app-shell-view`                      | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.chat-assistant`   | `realizes`      | outbound  |
| intra-layer | `product.milestone.chat-with-schema-and-data` | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`            | `serves`        | outbound  |

### Check Drift {#check-drift}

**ID**: `product.feature.check-drift`

**Type**: `feature`

Compare the mirrored dr_spec taxonomy with the DR spec on disk and propose the difference (from the taxonomy page).

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                                           | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.dr-spec-drift`                                                             | `exposes`   | inbound   |
| inter-layer | `application.applicationservice.drift-import-service`                                     | `realizes`  | inbound   |
| inter-layer | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client` | `satisfies` | outbound  |
| inter-layer | `ux.view.dr-spec-drift-dialog`                                                            | `realizes`  | inbound   |
| inter-layer | `ux.view.taxonomy-detail-view`                                                            | `realizes`  | inbound   |
| intra-layer | `product.softwarecapability.client-interchange`                                           | `realizes`  | outbound  |
| intra-layer | `product.persona.client-maintainer`                                                       | `serves`    | outbound  |
| intra-layer | `product.persona.ontology-curator`                                                        | `serves`    | outbound  |
| intra-layer | `product.workflowstep.check-drift-against-the-client-spec`                                | `uses`      | inbound   |

### Claim history {#claim-history}

**ID**: `product.feature.claim-history`

**Type**: `feature`

#2028: a claim reads open, triaged, judged, resolved, not a defect or superseded; lists and the Claims page default to those still needing attention. A re-split supersedes instead of deleting, verdicts keep their history, a note's text is stored once, and the claims export carries states, verdict history and supersession.

#### Attributes

| Name     | Value   |
| -------- | ------- |
| priority | high    |
| status   | planned |

#### Relationships

| Type        | Related Element                                                     | Predicate       | Direction |
| ----------- | ------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.export-claims`                                       | `exposes`       | inbound   |
| inter-layer | `api.operation.list-claims`                                         | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.claim-service`                      | `realizes`      | inbound   |
| inter-layer | `motivation.requirement.a-claim-never-loses-a-judgment`             | `satisfies`     | outbound  |
| inter-layer | `testing.testcasesketch.a-forced-re-split-supersedes-judged-claims` | `tests`         | inbound   |
| inter-layer | `ux.view.claims-view`                                               | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.claims-triage`                          | `realizes`      | outbound  |
| intra-layer | `product.milestone.review-keeps-its-reasons-as-judged-claims`       | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                  | `serves`        | outbound  |

### Claims from conversations {#claims-from-conversations}

**ID**: `product.feature.claims-from-conversations`

**Type**: `feature`

#2021: when a subject-matter expert works through a taxonomy with Claude Code or another MCP client, a problem or intent they state becomes a claim (submit_claims, note source reviewer, note ref conversation:&lt;client&gt;:&lt;date&gt;, note text their words) and their judgment a verdict (judge_claim, adjudicated_by their name). The agent checks list_claims on the entity first so a judgment lands on the existing claim. The MCP server's instructions say when to record; the practice's rules (tinkermonkey/claude-plugins) say the same for Claude Code sessions.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                            | Predicate       | Direction |
| ----------- | -------------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.mcp-endpoint`                                               | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.claim-service`                             | `realizes`      | inbound   |
| inter-layer | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`        | `satisfies`     | outbound  |
| inter-layer | `testing.testcasesketch.sme-judgment-over-mcp-lands-on-the-existing-claim` | `tests`         | inbound   |
| intra-layer | `product.softwarecapability.agent-access-over-mcp`                         | `realizes`      | outbound  |
| intra-layer | `product.softwarecapability.claims-triage`                                 | `realizes`      | outbound  |
| intra-layer | `product.milestone.review-keeps-its-reasons-as-judged-claims`              | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                         | `serves`        | outbound  |

### Claims Page {#claims-page}

**ID**: `product.feature.claims-page`

**Type**: `feature`

/app/claims: filter (by state, default those still needing attention, and by the proposal a claim's note came from), claim inspector (state, verdict history, the resolving proposal, supersession), verdicts, a one-click agree on claims from the person's own decision reasons, and export (#2022, #2023, #2028).

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                          | Predicate  | Direction |
| ----------- | -------------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.agree-with-claim`                         | `exposes`  | inbound   |
| inter-layer | `api.operation.clear-claim-verdict`                      | `exposes`  | inbound   |
| inter-layer | `api.operation.export-claims`                            | `exposes`  | inbound   |
| inter-layer | `api.operation.get-claim-categories`                     | `exposes`  | inbound   |
| inter-layer | `api.operation.get-claim`                                | `exposes`  | inbound   |
| inter-layer | `api.operation.list-claims`                              | `exposes`  | inbound   |
| inter-layer | `api.operation.set-claim-verdict`                        | `exposes`  | inbound   |
| inter-layer | `api.operation.submit-claims`                            | `exposes`  | inbound   |
| inter-layer | `application.applicationservice.claim-triage-categories` | `realizes` | inbound   |
| inter-layer | `ux.view.claims-view`                                    | `realizes` | inbound   |
| intra-layer | `product.softwarecapability.claims-triage`               | `realizes` | outbound  |
| intra-layer | `product.softwarecapability.decision-models`             | `realizes` | outbound  |
| intra-layer | `product.persona.ontology-curator`                       | `serves`   | outbound  |

### Compare Two Pipelines {#compare-two-pipelines}

**ID**: `product.feature.compare-two-pipelines`

**Type**: `feature`

/app/proposals/$id/compare/$otherId: two pipelines' proposals for one source, decided once for both.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                              | Predicate       | Direction |
| ----------- | ------------------------------------------------------------ | --------------- | --------- |
| inter-layer | `api.operation.accept-rest-of-comparison`                    | `exposes`       | inbound   |
| inter-layer | `api.operation.compare-proposals`                            | `exposes`       | inbound   |
| inter-layer | `api.operation.decide-comparison-pair`                       | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.proposal-comparison-service` | `realizes`      | inbound   |
| inter-layer | `ux.view.proposal-compare-view`                              | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.extraction-benchmarking`         | `realizes`      | outbound  |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`       | `realizes`      | outbound  |
| intra-layer | `product.milestone.review-workflow`                          | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                           | `serves`        | outbound  |

### Configuration Settings {#configuration-settings}

**ID**: `product.feature.configuration-settings`

**Type**: `feature`

/app/settings: edit, reset and inspect config.json sections (LLM providers, decision models, sources, sync, MCP).

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                 | Predicate   | Direction |
| ----------- | --------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.get-configuration`                               | `exposes`   | inbound   |
| inter-layer | `api.operation.reset-configuration`                             | `exposes`   | inbound   |
| inter-layer | `api.operation.update-configuration-section`                    | `exposes`   | inbound   |
| inter-layer | `motivation.requirement.secrets-stay-in-the-configuration-file` | `satisfies` | outbound  |
| inter-layer | `ux.view.settings-view`                                         | `realizes`  | inbound   |
| intra-layer | `product.softwarecapability.workspace-administration`           | `realizes`  | outbound  |
| intra-layer | `product.persona.ontology-curator`                              | `serves`    | outbound  |

### Dataset Selector {#dataset-selector}

**ID**: `product.feature.dataset-selector`

**Type**: `feature`

A dataset picker (DatasetSelect, also inside the entity navigator) that scopes the dashboard, graph, relationships and data pages.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                                            | Predicate   | Direction |
| ----------- | ---------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.individuals-belong-to-one-dataset` | `satisfies` | outbound  |
| inter-layer | `ux.view.classes-view`                                     | `realizes`  | inbound   |
| inter-layer | `ux.view.dashboard-view`                                   | `realizes`  | inbound   |
| inter-layer | `ux.view.datasets-view`                                    | `realizes`  | inbound   |
| inter-layer | `ux.view.graph-view`                                       | `realizes`  | inbound   |
| inter-layer | `ux.view.individual-detail-view`                           | `realizes`  | inbound   |
| inter-layer | `ux.view.individuals-view`                                 | `realizes`  | inbound   |
| inter-layer | `ux.view.relationships-view`                               | `realizes`  | inbound   |
| inter-layer | `ux.view.taxonomies-view`                                  | `realizes`  | inbound   |
| intra-layer | `product.softwarecapability.schema-and-data-curation`      | `realizes`  | outbound  |
| intra-layer | `product.persona.ontology-curator`                         | `serves`    | outbound  |

### Demo Dataset Loader {#demo-dataset-loader}

**ID**: `product.feature.demo-dataset-loader`

**Type**: `feature`

Load a demo dataset (Software Architecture, or the Documentation Robotics spec taxonomy) from an empty Dashboard, with the starter advocates seated on the panels of the taxonomies it loads.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | low       |
| status   | delivered |

#### Relationships

| Type        | Related Element                                       | Predicate  | Direction |
| ----------- | ----------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.list-demo-datasets`                    | `exposes`  | inbound   |
| inter-layer | `api.operation.load-demo-dataset`                     | `exposes`  | inbound   |
| inter-layer | `application.applicationservice.demo-dataset-service` | `realizes` | inbound   |
| inter-layer | `ux.view.dashboard-view`                              | `realizes` | inbound   |
| intra-layer | `product.softwarecapability.schema-and-data-curation` | `realizes` | outbound  |
| intra-layer | `product.persona.ontology-curator`                    | `serves`   | outbound  |

### Export Bundle {#export-bundle}

**ID**: `product.feature.export-bundle`

**Type**: `feature`

JSON snapshot of a taxonomy, optionally with a dataset or schema only, from the taxonomy page.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                           | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.export-bundle`                                             | `exposes`   | inbound   |
| inter-layer | `api.operation.export-mapping-sssom`                                      | `exposes`   | inbound   |
| inter-layer | `application.applicationservice.bundle-export-service`                    | `realizes`  | inbound   |
| inter-layer | `motivation.value.knowledge-reusability`                                  | `delivers`  | outbound  |
| inter-layer | `motivation.requirement.bundle-renames-re-import-as-updates`              | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics` | `satisfies` | outbound  |
| inter-layer | `ux.view.taxonomy-detail-view`                                            | `realizes`  | inbound   |
| intra-layer | `product.softwarecapability.client-interchange`                           | `realizes`  | outbound  |
| intra-layer | `product.persona.client-maintainer`                                       | `serves`    | outbound  |

### Extraction Pre-Review {#extraction-pre-review}

**ID**: `product.feature.extraction-pre-review`

**Type**: `feature`

An optional stage of individual extraction that reviews each extracted element before a person does: it splits an element that names several things and retypes one whose class is not the best fit. Built behind a pipeline configuration's pre_review setting, which no built-in configuration has. Assessed 2026-11-23 (documentation/extraction/experiments/2026-11-22-pre-review-stage.md): inconclusive, so it stays off; showing its verdicts in a proposal is not built.

#### Attributes

| Name     | Value    |
| -------- | -------- |
| priority | medium   |
| size     | m        |
| status   | proposed |

#### Relationships

| Type        | Related Element                                                              | Predicate   | Direction |
| ----------- | ---------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.source-extraction-service`                   | `realizes`  | inbound   |
| inter-layer | `motivation.value.reviewer-time-goes-to-judgment-calls`                      | `delivers`  | outbound  |
| inter-layer | `motivation.requirement.pre-review-is-adopted-only-by-a-rule-set-in-advance` | `satisfies` | outbound  |
| intra-layer | `product.softwarecapability.source-extraction`                               | `realizes`  | outbound  |
| intra-layer | `product.persona.ontology-curator`                                           | `serves`    | outbound  |
| intra-layer | `product.workflowstep.review-the-extraction-proposal`                        | `uses`      | inbound   |

### Fix Blocked Rules from Review {#fix-blocked-rules-from-review}

**ID**: `product.feature.fix-blocked-rules-from-review`

**Type**: `feature`

On the proposal review page, a delete (or allowed-value removal) that mapping rules block offers the server's suggested fixes as actions, per rule: Remove rule, Edit rule (the rule editor drawer, prefilled, adding to this proposal) and Point at &lt;entity&gt; for each replacement candidate with its basis and effect, never pre-selected. Choosing one adds the operation to the same proposal at the seq the server gives, so review then shows the use as fixed. Rules on another taxonomy get a note that their fix needs a proposal there (#1866). #1865.

#### Attributes

| Name     | Value      |
| -------- | ---------- |
| priority | high       |
| status   | developing |

#### Relationships

| Type        | Related Element                                                             | Predicate       | Direction |
| ----------- | --------------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.amend-proposal`                                              | `exposes`       | inbound   |
| inter-layer | `api.operation.apply-proposal`                                              | `exposes`       | inbound   |
| inter-layer | `testing.testcasesketch.blocked-change-offers-rule-fixes-in-review`         | `tests`         | inbound   |
| inter-layer | `testing.testcasesketch.staged-fix-applies-ahead-of-the-change-it-unblocks` | `tests`         | inbound   |
| inter-layer | `testing.testcasesketch.unblock-a-delete-from-review`                       | `tests`         | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                                              | `realizes`      | inbound   |
| inter-layer | `ux.view.propose-mapping-change-drawer`                                     | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                      | `realizes`      | outbound  |
| intra-layer | `product.milestone.mapping-fixes-are-guided-not-just-blocked`               | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                          | `serves`        | outbound  |

### Fix Rules on the Owning Taxonomy {#fix-rules-on-the-owning-taxonomy}

**ID**: `product.feature.fix-rules-on-the-owning-taxonomy`

**Type**: `feature`

When the mapping rules that block a delete (or allowed-value removal) belong to a mapping on another taxonomy, each of the server's suggested fixes for such a rule is offered under 'Start a proposal on &lt;taxonomy&gt;'. Where the chosen fix goes: with no open proposal there, a new one whose rationale names the blocked proposal; with one open, that one (named); with several open, the user first picks which one the fix joins, or a new proposal; nothing is picked for them. In the review inspector, the apply-failure state and the propose-delete drawer. The blocked change then shows which proposal must land first and its state; once it lands, the rule no longer names the entity, the refusal clears and the failure says the change can now be applied (#1866). The link is computed, not stored.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                                       | Predicate       | Direction |
| ----------- | ------------------------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.get-proposal`                                                          | `exposes`       | inbound   |
| inter-layer | `api.operation.propose-rule-fixes`                                                    | `exposes`       | inbound   |
| inter-layer | `testing.testcasesketch.owning-taxonomy-fix-proposal-is-linked-to-the-blocked-change` | `tests`         | inbound   |
| inter-layer | `testing.testcasesketch.rule-of-another-taxonomy-offers-a-proposal-there`             | `tests`         | inbound   |
| inter-layer | `testing.testcasesketch.start-the-fix-on-the-owning-taxonomy`                         | `tests`         | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                                                        | `realizes`      | inbound   |
| inter-layer | `ux.view.propose-delete-drawer`                                                       | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                                | `realizes`      | outbound  |
| intra-layer | `product.milestone.mapping-fixes-are-guided-not-just-blocked`                         | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                                    | `serves`        | outbound  |

### From-Scratch Baseline Review {#from-scratch-baseline-review}

**ID**: `product.feature.from-scratch-baseline-review`

**Type**: `feature`

Start an empty review of a source from its Extract page, with no pipeline, and add every element from the text by hand. It is timed and recorded like any review, and Review value shows it as the baseline row each pipeline is measured against.

#### Attributes

| Name     | Value      |
| -------- | ---------- |
| priority | medium     |
| status   | developing |

#### Relationships

| Type        | Related Element                                                | Predicate       | Direction |
| ----------- | -------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.start-from-scratch-review`                      | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.from-scratch-review-service`   | `realizes`      | inbound   |
| inter-layer | `application.applicationservice.review-value-service`          | `realizes`      | inbound   |
| inter-layer | `ux.view.extract-source-view`                                  | `realizes`      | inbound   |
| inter-layer | `ux.view.review-value-view`                                    | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.extraction-benchmarking`           | `realizes`      | outbound  |
| intra-layer | `product.milestone.extraction-you-can-trust-on-real-documents` | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                             | `serves`        | outbound  |

### Gold Mode {#gold-mode}

**ID**: `product.feature.gold-mode`

**Type**: `feature`

/app/pipelines/gold: review gold-check proposals for benchmark documents and export gold.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                              | Predicate       | Direction |
| ----------- | ---------------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.export-gold`                                                  | `exposes`       | inbound   |
| inter-layer | `api.operation.list-gold`                                                    | `exposes`       | inbound   |
| inter-layer | `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each`     | `satisfies`     | outbound  |
| inter-layer | `motivation.requirement.proposals-record-their-pipeline-and-version`         | `satisfies`     | outbound  |
| inter-layer | `testing.testcasesketch.gold-notes-show-for-a-spurious-candidate`            | `tests`         | inbound   |
| inter-layer | `testing.testcasesketch.gold-page-labels-the-spurious-candidates-check`      | `tests`         | inbound   |
| inter-layer | `testing.testcasesketch.spurious-candidates-check-is-told-by-its-candidates` | `tests`         | inbound   |
| inter-layer | `ux.view.benchmark-gold-view`                                                | `realizes`      | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                                               | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.extraction-benchmarking`                         | `realizes`      | outbound  |
| intra-layer | `product.milestone.review-workflow`                                          | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                           | `serves`        | outbound  |
| intra-layer | `product.workflowstep.open-the-gold-check`                                   | `uses`          | inbound   |
| intra-layer | `product.workflowstep.write-the-gold-back`                                   | `uses`          | inbound   |

### Graph View {#graph-view}

**ID**: `product.feature.graph-view`

**Type**: `feature`

/app/graph: layouts, focus, metrics, path finder and SPARQL editor.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                | Predicate  | Direction |
| ----------- | ---------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.build-graph`                    | `exposes`  | inbound   |
| inter-layer | `api.operation.check-cycle`                    | `exposes`  | inbound   |
| inter-layer | `api.operation.execute-sparql`                 | `exposes`  | inbound   |
| inter-layer | `api.operation.get-all-paths`                  | `exposes`  | inbound   |
| inter-layer | `api.operation.get-centrality`                 | `exposes`  | inbound   |
| inter-layer | `api.operation.get-communities`                | `exposes`  | inbound   |
| inter-layer | `api.operation.get-degree-distribution`        | `exposes`  | inbound   |
| inter-layer | `api.operation.get-graph-metrics`              | `exposes`  | inbound   |
| inter-layer | `api.operation.get-graph-view`                 | `exposes`  | inbound   |
| inter-layer | `api.operation.get-neighbors`                  | `exposes`  | inbound   |
| inter-layer | `api.operation.get-rdf-triple-count`           | `exposes`  | inbound   |
| inter-layer | `api.operation.get-rdf-triples`                | `exposes`  | inbound   |
| inter-layer | `api.operation.get-shortest-path`              | `exposes`  | inbound   |
| inter-layer | `api.operation.get-subgraph-by-depth`          | `exposes`  | inbound   |
| inter-layer | `api.operation.get-subgraph`                   | `exposes`  | inbound   |
| inter-layer | `ux.view.graph-view`                           | `realizes` | inbound   |
| intra-layer | `product.softwarecapability.graph-exploration` | `realizes` | outbound  |
| intra-layer | `product.persona.ontology-curator`             | `serves`   | outbound  |

### Import Claims File {#import-claims-file}

**ID**: `product.feature.import-claims-file`

**Type**: `feature`

Import a client's review claims from a context-studio-claims JSONL file (scripts/import_claims.py), with no client-specific code in Context Studio.

#### Attributes

| Name     | Value      |
| -------- | ---------- |
| priority | high       |
| status   | developing |

#### Relationships

| Type        | Related Element                                              | Predicate       | Direction |
| ----------- | ------------------------------------------------------------ | --------------- | --------- |
| inter-layer | `application.applicationservice.claim-service`               | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.claims-triage`                   | `realizes`      | outbound  |
| intra-layer | `product.milestone.context-studio-holds-nothing-dr-specific` | `scheduled-for` | outbound  |

### Inline Suggesters in Drawers {#inline-suggesters-in-drawers}

**ID**: `product.feature.inline-suggesters-in-drawers`

**Type**: `feature`

SuggestField in the taxonomy, scheme, class, property and create drawers: run a refinement or grounding suggestion and receive it as a proposal.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                  | Predicate  | Direction |
| ----------- | ------------------------------------------------ | ---------- | --------- |
| inter-layer | `ux.view.class-drawer`                           | `realizes` | inbound   |
| inter-layer | `ux.view.create-drawer`                          | `realizes` | inbound   |
| inter-layer | `ux.view.property-drawer`                        | `realizes` | inbound   |
| inter-layer | `ux.view.scheme-drawer`                          | `realizes` | inbound   |
| inter-layer | `ux.view.taxonomy-drawer`                        | `realizes` | inbound   |
| intra-layer | `product.softwarecapability.reference-grounding` | `realizes` | outbound  |
| intra-layer | `product.persona.ontology-curator`               | `serves`   | outbound  |

### Installable Desktop App {#installable-desktop-app}

**ID**: `product.feature.installable-desktop-app`

**Type**: `feature`

A Tauri desktop build of Context Studio that starts the local server from a bundled runtime and opens the UI without ./dev.sh. app/build_release.sh builds the app and DMG.

#### Attributes

| Name     | Value   |
| -------- | ------- |
| priority | high    |
| status   | planned |

#### Relationships

| Type        | Related Element                                              | Predicate       | Direction |
| ----------- | ------------------------------------------------------------ | --------------- | --------- |
| inter-layer | `motivation.requirement.desktop-app-bundles-its-own-runtime` | `satisfies`     | outbound  |
| intra-layer | `product.softwarecapability.desktop-application-packaging`   | `realizes`      | outbound  |
| intra-layer | `product.milestone.desktop-app-for-mac-os`                   | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                           | `serves`        | outbound  |

### Litmus Test Library {#litmus-test-library}

**ID**: `product.feature.litmus-test-library`

**Type**: `feature`

Each taxonomy has a library of litmus tests: polarizing yes/no questions ("Is this part of the application being modeled?") that separate near-neighbours, each attached with a polarity (a yes pulls toward the node, or pushes away) to the classes, predicates, individuals and relationships it separates, with examples (a snippet, the expected answer, a one-line reason, and where it came from: gold, reviewer or draft). Tests change only through proposals and are read over REST and MCP. In v1 they are advisory: nothing retypes on its own (#1993, design #1333).

#### Attributes

| Name     | Value      |
| -------- | ---------- |
| priority | high       |
| status   | developing |

#### Relationships

| Type        | Related Element                                                | Predicate       | Direction |
| ----------- | -------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.get-litmus-test`                                | `exposes`       | inbound   |
| inter-layer | `api.operation.list-litmus-tests`                              | `exposes`       | inbound   |
| inter-layer | `api.operation.measure-litmus-test`                            | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.litmus-advice`                 | `realizes`      | inbound   |
| inter-layer | `application.applicationservice.litmus-measurement`            | `realizes`      | inbound   |
| inter-layer | `application.applicationservice.litmus-service`                | `realizes`      | inbound   |
| intra-layer | `product.milestone.extraction-you-can-trust-on-real-documents` | `scheduled-for` | outbound  |

### Mapping Pages {#mapping-pages}

**ID**: `product.feature.mapping-pages`

**Type**: `feature`

A read-only page for a mapping between taxonomies (rules by kind, in order, as source-to-target chips, broken references marked from the check), mapping and mapping-rule operations on the review page, and 'Used by mapping rules' on class and relationship-type pages. Editing stays in proposals.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                                        | Predicate       | Direction |
| ----------- | ------------------------------------------------------ | --------------- | --------- |
| inter-layer | `api.operation.get-mapping`                            | `exposes`       | inbound   |
| inter-layer | `api.operation.list-mapping-uses`                      | `exposes`       | inbound   |
| inter-layer | `api.operation.list-mappings`                          | `exposes`       | inbound   |
| inter-layer | `testing.testcoveragetarget.mapping-pages`             | `covers`        | inbound   |
| inter-layer | `ux.view.class-detail-view`                            | `realizes`      | inbound   |
| inter-layer | `ux.view.mapping-detail-view`                          | `realizes`      | inbound   |
| inter-layer | `ux.view.property-drawer`                              | `realizes`      | inbound   |
| inter-layer | `ux.view.taxonomy-detail-view`                         | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.proposal-review-and-apply` | `realizes`      | outbound  |
| intra-layer | `product.milestone.ontology-mappings`                  | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                     | `serves`        | outbound  |

### Mapping Rule Replacement Suggestions {#mapping-rule-replacement-suggestions}

**ID**: `product.feature.mapping-rule-replacement-suggestions`

**Type**: `feature`

When a proposal deletes, merges, splits or renames a class, predicate or relationship type a mapping rule (or a mapping's settings) names, its suggested fixes offer each replacement candidate as its own ready retarget: the successor the proposal names (merge, rename, split), the class's parent, or a same-named entity on the taxonomy (or one the proposal creates). Each says where it came from (basis) and what the retargeted rule would then match (effect: the individuals or relationships of its source taxonomy's data, a count and a sample). Never picks for the user; the one-click edit in review is #1865.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| size     | m         |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                                     | Predicate       | Direction |
| ----------- | ----------------------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.get-proposal`                                                        | `exposes`       | inbound   |
| inter-layer | `testing.testcasesketch.merge-rename-and-split-surface-a-replacement-for-each-rule` | `tests`         | inbound   |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                              | `realizes`      | outbound  |
| intra-layer | `product.milestone.mapping-fixes-are-guided-not-just-blocked`                       | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                                  | `serves`        | outbound  |

### Mapping Rules At Risk {#mapping-rules-at-risk}

**ID**: `product.feature.mapping-rules-at-risk`

**Type**: `feature`

On the mapping page, each rule (and the mapping's settings) that a pending or failed delete, or allowed-value removal, in an open proposal would orphan is flagged before it blocks anyone. The flag names the proposal and operation, links to it, and offers the fix there: Propose a change or Propose delete opens the drawer with that proposal picked (#1868).

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                  | Predicate       | Direction |
| ----------- | ---------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.get-mapping-rules-at-risk`                        | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.proposal-service`                | `realizes`      | inbound   |
| inter-layer | `testing.testcasesketch.flag-a-rule-at-risk-on-the-mapping-page` | `tests`         | inbound   |
| inter-layer | `testing.testcasesketch.rules-at-risk-read`                      | `tests`         | inbound   |
| inter-layer | `testing.testcoveragetarget.mapping-pages`                       | `covers`        | inbound   |
| inter-layer | `ux.view.mapping-detail-view`                                    | `realizes`      | inbound   |
| intra-layer | `product.feature.propose-mapping-rule-changes`                   | `depends-on`    | outbound  |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`           | `realizes`      | outbound  |
| intra-layer | `product.milestone.mapping-fixes-are-guided-not-just-blocked`    | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                               | `serves`        | outbound  |

### MCP Integration Settings {#mcp-integration-settings}

**ID**: `product.feature.mcp-integration-settings`

**Type**: `feature`

Configuration, Integrations: shows the MCP token and the claude mcp add command.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                  | Predicate   | Direction |
| ----------- | ---------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.get-mcp-connection-details`                       | `exposes`   | inbound   |
| inter-layer | `motivation.requirement.mcp-requires-a-bearer-token-on-loopback` | `satisfies` | outbound  |
| inter-layer | `ux.view.settings-view`                                          | `realizes`  | inbound   |
| intra-layer | `product.softwarecapability.agent-access-over-mcp`               | `realizes`  | outbound  |
| intra-layer | `product.persona.client-maintainer`                              | `serves`    | outbound  |
| intra-layer | `product.persona.ontology-curator`                               | `serves`    | outbound  |
| intra-layer | `product.workflowstep.ask-the-agent-about-the-model`             | `uses`      | inbound   |
| intra-layer | `product.workflowstep.copy-the-mcp-command`                      | `uses`      | inbound   |

### OWL SKOS and GraphML Import and Export {#owl-skos-and-graphml-import-and-export}

**ID**: `product.feature.owl-skos-and-graph-ml-import-and-export`

**Type**: `feature`

Import and export a taxonomy as OWL, SKOS or GraphML, with import runs and their change events. REST only; no screen.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | low       |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                           | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.export-ontology`                                           | `exposes`   | inbound   |
| inter-layer | `api.operation.get-import-run`                                            | `exposes`   | inbound   |
| inter-layer | `api.operation.get-run-change-events`                                     | `exposes`   | inbound   |
| inter-layer | `api.operation.import-ontology`                                           | `exposes`   | inbound   |
| inter-layer | `api.operation.list-import-runs`                                          | `exposes`   | inbound   |
| inter-layer | `application.applicationservice.import-run-service`                       | `realizes`  | inbound   |
| inter-layer | `motivation.value.knowledge-reusability`                                  | `delivers`  | outbound  |
| inter-layer | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics` | `satisfies` | outbound  |
| intra-layer | `product.softwarecapability.client-interchange`                           | `realizes`  | outbound  |
| intra-layer | `product.persona.client-maintainer`                                       | `serves`    | outbound  |

### Pending Changes on Entity Pages {#pending-changes-on-entity-pages}

**ID**: `product.feature.pending-changes-on-entity-pages`

**Type**: `feature`

Pending proposal operations shown on taxonomy and class pages and the property drawer, linking to the proposal.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                        | Predicate  | Direction |
| ----------- | ------------------------------------------------------ | ---------- | --------- |
| inter-layer | `ux.view.class-detail-view`                            | `realizes` | inbound   |
| inter-layer | `ux.view.property-drawer`                              | `realizes` | inbound   |
| inter-layer | `ux.view.taxonomy-detail-view`                         | `realizes` | inbound   |
| intra-layer | `product.softwarecapability.proposal-review-and-apply` | `realizes` | outbound  |
| intra-layer | `product.persona.ontology-curator`                     | `serves`   | outbound  |

### Pipeline Run Wizard {#pipeline-run-wizard}

**ID**: `product.feature.pipeline-run-wizard`

**Type**: `feature`

/app/pipelines and the per-type run wizard: choose implementation and configuration and start a run.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                   | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.list-decision-models`                              | `exposes`   | inbound   |
| inter-layer | `motivation.requirement.one-way-to-select-a-pipeline`             | `satisfies` | outbound  |
| inter-layer | `ux.view.pipelines-view`                                          | `realizes`  | inbound   |
| inter-layer | `ux.view.run-wizard-view`                                         | `realizes`  | inbound   |
| intra-layer | `product.softwarecapability.pipeline-configuration-and-selection` | `realizes`  | outbound  |
| intra-layer | `product.persona.ontology-curator`                                | `serves`    | outbound  |

### Proposal Document {#proposal-document}

**ID**: `product.feature.proposal-document`

**Type**: `feature`

Submit a proposal as a context-studio-proposal document, and export any proposal, decided or not, as the same document with every operation's decision, edits and replacement. Over REST, the chat/MCP tools and two scripts.

#### Attributes

| Name     | Value      |
| -------- | ---------- |
| priority | high       |
| status   | developing |

#### Relationships

| Type        | Related Element                                              | Predicate       | Direction |
| ----------- | ------------------------------------------------------------ | --------------- | --------- |
| inter-layer | `api.operation.get-proposal-document`                        | `exposes`       | inbound   |
| inter-layer | `api.operation.import-proposal-document`                     | `exposes`       | inbound   |
| intra-layer | `product.softwarecapability.client-interchange`              | `realizes`      | outbound  |
| intra-layer | `product.milestone.context-studio-holds-nothing-dr-specific` | `scheduled-for` | outbound  |
| intra-layer | `product.persona.client-maintainer`                          | `serves`        | outbound  |

### Proposal Queue and Detail {#proposal-queue-and-detail}

**ID**: `product.feature.proposal-queue-and-detail`

**Type**: `feature`

Proposal list with the needs-decision banner, status filters (reversed included) and a search box (words or the start of an id), and each proposal's header and status strip: the copyable short id, apply, revert in place while unlanded (with a preview of overwritten edits) or propose the reversal once landed, landed and reversal chips, apply results, revert conflicts, export and compare. /app/proposals/&lt;short id&gt; opens a proposal by its short id.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                              | Predicate   | Direction |
| ----------- | ---------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.add-proposal-operations`                                      | `exposes`   | inbound   |
| inter-layer | `api.operation.amend-proposal`                                               | `exposes`   | inbound   |
| inter-layer | `api.operation.apply-proposal`                                               | `exposes`   | inbound   |
| inter-layer | `api.operation.clear-proposal-landed`                                        | `exposes`   | inbound   |
| inter-layer | `api.operation.create-proposal`                                              | `exposes`   | inbound   |
| inter-layer | `api.operation.get-proposal-decisions`                                       | `exposes`   | inbound   |
| inter-layer | `api.operation.get-proposal`                                                 | `exposes`   | inbound   |
| inter-layer | `api.operation.list-proposals`                                               | `exposes`   | inbound   |
| inter-layer | `api.operation.mark-proposal-landed`                                         | `exposes`   | inbound   |
| inter-layer | `api.operation.preview-revert`                                               | `exposes`   | inbound   |
| inter-layer | `api.operation.reject-proposal`                                              | `exposes`   | inbound   |
| inter-layer | `api.operation.reopen-operations`                                            | `exposes`   | inbound   |
| inter-layer | `api.operation.revert-proposal`                                              | `exposes`   | inbound   |
| inter-layer | `api.operation.withdraw-proposal`                                            | `exposes`   | inbound   |
| inter-layer | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`     | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`      | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.a-proposer-amends-its-open-proposal-in-place`        | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.a-proposer-withdraws-its-open-proposal`              | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.every-applied-proposal-is-revertible`                | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`          | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.proposals-link-to-each-other-through-one-link-model` | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.reversed-proposal-status`                            | `satisfies` | outbound  |
| inter-layer | `ux.view.proposal-detail-view`                                               | `realizes`  | inbound   |
| inter-layer | `ux.view.proposals-view`                                                     | `realizes`  | inbound   |
| inter-layer | `ux.view.revert-proposal-dialog`                                             | `realizes`  | inbound   |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                       | `realizes`  | outbound  |
| intra-layer | `product.persona.ontology-curator`                                           | `serves`    | outbound  |
| intra-layer | `product.workflowstep.apply-the-decisions`                                   | `uses`      | inbound   |
| intra-layer | `product.workflowstep.client-lands-the-decisions`                            | `uses`      | inbound   |
| intra-layer | `product.workflowstep.open-the-proposal-from-the-queue`                      | `uses`      | inbound   |
| intra-layer | `product.workflowstep.receive-the-client-plan`                               | `uses`      | inbound   |
| intra-layer | `product.workflowstep.revert-an-applied-proposal`                            | `uses`      | inbound   |

### Proposal Review Page {#proposal-review-page}

**ID**: `product.feature.proposal-review-page`

**Type**: `feature`

/app/proposals/$id: the one review surface for every proposal (extraction, client plan, MCP, bundle, reflection, gold check, reversal). A source pane when the proposal cites a passage; the list with change-plan groupings, Select and the bulk bar (not on gold checks), conflict cards and filters; the review inspector for every operation kind with reason codes; panes that fold to rails; a wide side-by-side diff overlay. /review and ?op= redirect here.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | critical  |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                                     | Predicate       | Direction |
| ----------- | ----------------------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.add-proposal-operations`                                             | `exposes`       | inbound   |
| inter-layer | `api.operation.get-source-text`                                                     | `exposes`       | inbound   |
| inter-layer | `api.operation.split-individual`                                                    | `exposes`       | inbound   |
| inter-layer | `motivation.value.reviewer-time-goes-to-judgment-calls`                             | `delivers`      | outbound  |
| inter-layer | `motivation.requirement.an-anchored-edit-applies-to-the-current-text-or-goes-stale` | `satisfies`     | outbound  |
| inter-layer | `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks`        | `satisfies`     | outbound  |
| inter-layer | `motivation.requirement.focus-by-folding-panes-to-rails`                            | `satisfies`     | outbound  |
| inter-layer | `motivation.requirement.reason-codes-for-every-reject`                              | `satisfies`     | outbound  |
| inter-layer | `motivation.requirement.review-columns-go-full-screen-together`                     | `satisfies`     | outbound  |
| inter-layer | `motivation.requirement.wide-side-by-side-diff`                                     | `satisfies`     | outbound  |
| inter-layer | `testing.testcoveragetarget.one-review-page`                                        | `covers`        | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                                                      | `realizes`      | inbound   |
| inter-layer | `ux.view.wide-diff-overlay`                                                         | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                              | `realizes`      | outbound  |
| intra-layer | `product.milestone.review-workflow`                                                 | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                                  | `serves`        | outbound  |
| intra-layer | `product.feature.reversal-proposals`                                                | `depends-on`    | inbound   |
| intra-layer | `product.workflowstep.clear-mechanical-operations-by-threshold`                     | `uses`          | inbound   |
| intra-layer | `product.workflowstep.judge-the-gold-candidates`                                    | `uses`          | inbound   |
| intra-layer | `product.workflowstep.judge-the-remaining-operations`                               | `uses`          | inbound   |
| intra-layer | `product.workflowstep.review-the-client-plan`                                       | `uses`          | inbound   |
| intra-layer | `product.workflowstep.review-the-extraction-proposal`                               | `uses`          | inbound   |

### Proposal review splits its reasons into claims {#proposal-review-splits-its-reasons-into-claims}

**ID**: `product.feature.proposal-review-splits-its-reasons-into-claims`

**Type**: `feature`

#2023: once a proposal's operations are decided, an agent runs notes_to_claims with scope proposal_id (proposers' op:&lt;operation id&gt; notes and decision:&lt;decision id&gt; reasons, and advocates' opinions) and then claim_triage on the claims it stored, over MCP (so it works for a mirrored taxonomy such as dr_spec); the proposal tools' descriptions and the practice's proposal review (practice:pr-review, /review-and-merge) say to. Claims split from Austin's own decision reasons wait for his verdict, with a one-click agree on the Claims page; the Claims page filters by the proposal a claim's note came from.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                            | Predicate       | Direction |
| ----------- | -------------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.agree-with-claim`                                           | `exposes`       | inbound   |
| inter-layer | `api.operation.mcp-endpoint`                                               | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.claim-service`                             | `realizes`      | inbound   |
| inter-layer | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`        | `satisfies`     | outbound  |
| inter-layer | `testing.testcasesketch.a-decided-proposals-reasons-become-triaged-claims` | `tests`         | inbound   |
| inter-layer | `ux.view.claims-view`                                                      | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.claims-triage`                                 | `realizes`      | outbound  |
| intra-layer | `product.milestone.review-keeps-its-reasons-as-judged-claims`              | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                         | `serves`        | outbound  |

### Proposals resolve claims {#proposals-resolve-claims}

**ID**: `product.feature.proposals-resolve-claims`

**Type**: `feature`

#2022: a proposal's operation names the claims it resolves (resolves_claim_ids: REST create and amend, MCP propose_changes); once that operation applies, each claim reads resolved with the operation and its proposal named (resolved_by_operation_id, resolved_by_proposal_id, derived on read from the applied operation, not stored on the claim). Rejected, withdrawn or reverted, the claims stay or return to open. list_claims and the Claims page show the state (open, resolved, not a defect) and filter by it.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                             | Predicate       | Direction |
| ----------- | --------------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.create-proposal`                                             | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.claim-service`                              | `realizes`      | inbound   |
| inter-layer | `application.applicationservice.proposal-service`                           | `realizes`      | inbound   |
| inter-layer | `testing.testcasesketch.applying-an-operation-resolves-the-claims-it-names` | `tests`         | inbound   |
| intra-layer | `product.softwarecapability.claims-triage`                                  | `realizes`      | outbound  |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                      | `realizes`      | outbound  |
| intra-layer | `product.milestone.review-keeps-its-reasons-as-judged-claims`               | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                          | `serves`        | outbound  |

### Propose Mapping-Rule Changes {#propose-mapping-rule-changes}

**ID**: `product.feature.propose-mapping-rule-changes`

**Type**: `feature`

On the mapping page each rule and the mapping's settings get Propose a change and Propose delete: an editor for that rule kind's params (entity pickers scoped to the mapping's source or target taxonomy) adds a mapping_rule or mapping operation to an open proposal on the mapping's source taxonomy, or starts one. Rules the check marks broken show the server's suggested fixes, each opening the editor pre-filled. 'Used by mapping rules' entries deep-link to the rule on the mapping page (#1874).

#### Attributes

| Name     | Value      |
| -------- | ---------- |
| priority | high       |
| status   | developing |

#### Relationships

| Type        | Related Element                                                          | Predicate       | Direction |
| ----------- | ------------------------------------------------------------------------ | --------------- | --------- |
| inter-layer | `api.operation.check-mapping`                                            | `exposes`       | inbound   |
| inter-layer | `api.operation.get-mapping-choices`                                      | `exposes`       | inbound   |
| inter-layer | `testing.testcasesketch.propose-a-rule-fix-from-the-mapping-page`        | `tests`         | inbound   |
| inter-layer | `testing.testcasesketch.rule-editor-builds-each-kinds-params`            | `tests`         | inbound   |
| inter-layer | `testing.testcasesketch.warn-when-the-proposal-already-changes-the-rule` | `tests`         | inbound   |
| inter-layer | `ux.view.mapping-detail-view`                                            | `realizes`      | inbound   |
| inter-layer | `ux.view.propose-mapping-change-drawer`                                  | `realizes`      | inbound   |
| intra-layer | `product.feature.mapping-rules-at-risk`                                  | `depends-on`    | inbound   |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                   | `realizes`      | outbound  |
| intra-layer | `product.milestone.mapping-fixes-are-guided-not-just-blocked`            | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                       | `serves`        | outbound  |

### Reference Sources and Grounding Workflows {#reference-sources-and-grounding-workflows}

**ID**: `product.feature.reference-sources-and-grounding-workflows`

**Type**: `feature`

/app/reference: reference source settings and grounding workflows, with their drawers.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | low       |
| status   | delivered |

#### Relationships

| Type        | Related Element                                  | Predicate  | Direction |
| ----------- | ------------------------------------------------ | ---------- | --------- |
| inter-layer | `api.operation.delete-grounding-workflow`        | `exposes`  | inbound   |
| inter-layer | `api.operation.get-grounding-workflow`           | `exposes`  | inbound   |
| inter-layer | `api.operation.get-reference-relations`          | `exposes`  | inbound   |
| inter-layer | `api.operation.get-reference-status`             | `exposes`  | inbound   |
| inter-layer | `api.operation.list-grounding-workflows`         | `exposes`  | inbound   |
| inter-layer | `api.operation.list-workflow-runs`               | `exposes`  | inbound   |
| inter-layer | `api.operation.run-grounding-workflow`           | `exposes`  | inbound   |
| inter-layer | `api.operation.search-references`                | `exposes`  | inbound   |
| inter-layer | `ux.view.grounding-workflow-drawer`              | `realizes` | inbound   |
| inter-layer | `ux.view.grounding-workflows-view`               | `realizes` | inbound   |
| inter-layer | `ux.view.reference-source-drawer`                | `realizes` | inbound   |
| inter-layer | `ux.view.reference-sources-view`                 | `realizes` | inbound   |
| intra-layer | `product.softwarecapability.reference-grounding` | `realizes` | outbound  |
| intra-layer | `product.persona.ontology-curator`               | `serves`   | outbound  |

### Reversal Proposals {#reversal-proposals}

**ID**: `product.feature.reversal-proposals`

**Type**: `feature`

Undo a landed proposal by proposing its reversal: a new proposal built from the run's change events (restoring deleted entities with their ids), decided one by one or all at once, linked both ways to the original, which becomes reversed ('N of M changes reversed').

#### Attributes

| Name     | Value   |
| -------- | ------- |
| priority | high    |
| size     | l       |
| status   | planned |

#### Relationships

| Type        | Related Element                                                             | Predicate       | Direction |
| ----------- | --------------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.propose-reversal`                                            | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.proposal-service`                           | `realizes`      | inbound   |
| inter-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal` | `satisfies`     | outbound  |
| inter-layer | `motivation.requirement.reversal-is-decided-like-any-proposal`              | `satisfies`     | outbound  |
| inter-layer | `motivation.requirement.reversal-restores-deleted-entities-with-their-ids`  | `satisfies`     | outbound  |
| inter-layer | `motivation.requirement.reversed-proposal-status`                           | `satisfies`     | outbound  |
| inter-layer | `testing.testcoveragetarget.proposal-reversal`                              | `covers`        | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                                              | `realizes`      | inbound   |
| inter-layer | `ux.view.propose-reversal-dialog`                                           | `realizes`      | inbound   |
| intra-layer | `product.feature.proposal-review-page`                                      | `depends-on`    | outbound  |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                      | `realizes`      | outbound  |
| intra-layer | `product.milestone.proposal-api-for-clients`                                | `scheduled-for` | outbound  |
| intra-layer | `product.persona.client-maintainer`                                         | `serves`        | outbound  |
| intra-layer | `product.persona.ontology-curator`                                          | `serves`        | outbound  |
| intra-layer | `product.workflowstep.revert-an-applied-proposal`                           | `uses`          | inbound   |

### Review Value {#review-value}

**ID**: `product.feature.review-value`

**Type**: `feature`

/app/pipelines/review-value: what each extraction pipeline and version saves the person reviewing it, from normal reviews: kept as proposed, class changed, rejected, added per document, minutes per kept element, cost per document and why elements are rejected.

#### Attributes

| Name     | Value      |
| -------- | ---------- |
| priority | high       |
| status   | developing |

#### Relationships

| Type        | Related Element                                                | Predicate       | Direction |
| ----------- | -------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.get-review-value`                               | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.review-value-service`          | `realizes`      | inbound   |
| inter-layer | `ux.view.review-value-view`                                    | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.extraction-benchmarking`           | `realizes`      | outbound  |
| intra-layer | `product.milestone.extraction-you-can-trust-on-real-documents` | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                             | `serves`        | outbound  |

### Run Cost and Stage Progress {#run-cost-and-stage-progress}

**ID**: `product.feature.run-cost-and-stage-progress`

**Type**: `feature`

A run records its token split and cost; configurations of priced models show a price so the Extract page estimates one; schema runs report every stage.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                   | Predicate  | Direction |
| ----------- | ----------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.list-pipeline-configurations`                      | `exposes`  | inbound   |
| inter-layer | `ux.view.extract-source-view`                                     | `realizes` | inbound   |
| intra-layer | `product.softwarecapability.pipeline-configuration-and-selection` | `realizes` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                | `serves`   | outbound  |

### Runs Page {#runs-page}

**ID**: `product.feature.runs-page`

**Type**: `feature`

/app/pipelines/runs: filter runs, run detail drawer with per-pipeline review, apply selected candidates, revert; batch detail.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | medium    |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                   | Predicate  | Direction |
| ----------- | ----------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.cancel-batch-runs`                                 | `exposes`  | inbound   |
| inter-layer | `api.operation.cancel-pipeline-run`                               | `exposes`  | inbound   |
| inter-layer | `api.operation.create-batch`                                      | `exposes`  | inbound   |
| inter-layer | `api.operation.enqueue-batch-runs`                                | `exposes`  | inbound   |
| inter-layer | `api.operation.get-batch`                                         | `exposes`  | inbound   |
| inter-layer | `api.operation.get-individual-extraction-candidates`              | `exposes`  | inbound   |
| inter-layer | `api.operation.get-pipeline-candidates-generic`                   | `exposes`  | inbound   |
| inter-layer | `api.operation.get-pipeline-executions`                           | `exposes`  | inbound   |
| inter-layer | `api.operation.get-pipeline-run-change-events`                    | `exposes`  | inbound   |
| inter-layer | `api.operation.get-pipeline-run`                                  | `exposes`  | inbound   |
| inter-layer | `api.operation.get-schema-extraction-candidates`                  | `exposes`  | inbound   |
| inter-layer | `api.operation.get-schema-grounding-candidates`                   | `exposes`  | inbound   |
| inter-layer | `api.operation.get-schema-refinement-candidates`                  | `exposes`  | inbound   |
| inter-layer | `api.operation.resume-batch-runs`                                 | `exposes`  | inbound   |
| inter-layer | `ux.view.batch-detail-view`                                       | `realizes` | inbound   |
| inter-layer | `ux.view.pipeline-runs-view`                                      | `realizes` | inbound   |
| inter-layer | `ux.view.run-detail-drawer`                                       | `realizes` | inbound   |
| intra-layer | `product.softwarecapability.pipeline-configuration-and-selection` | `realizes` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                | `serves`   | outbound  |

### Schema and Data Pages {#schema-and-data-pages}

**ID**: `product.feature.schema-and-data-pages`

**Type**: `feature`

Taxonomy, scheme, class, property, relationship, dataset and individual pages, list and detail, sharing the entity navigator and the CRUD drawers and dialogs.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | critical  |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                 | Predicate   | Direction |
| ----------- | --------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.add-parent-class-to-individual`                  | `exposes`   | inbound   |
| inter-layer | `api.operation.create-attribute-definition`                     | `exposes`   | inbound   |
| inter-layer | `api.operation.create-class`                                    | `exposes`   | inbound   |
| inter-layer | `api.operation.create-dataset`                                  | `exposes`   | inbound   |
| inter-layer | `api.operation.create-individual`                               | `exposes`   | inbound   |
| inter-layer | `api.operation.create-property-definition`                      | `exposes`   | inbound   |
| inter-layer | `api.operation.delete-attribute-definition`                     | `exposes`   | inbound   |
| inter-layer | `api.operation.delete-class`                                    | `exposes`   | inbound   |
| inter-layer | `api.operation.delete-concept-scheme`                           | `exposes`   | inbound   |
| inter-layer | `api.operation.delete-dataset`                                  | `exposes`   | inbound   |
| inter-layer | `api.operation.delete-individual`                               | `exposes`   | inbound   |
| inter-layer | `api.operation.delete-property-definition`                      | `exposes`   | inbound   |
| inter-layer | `api.operation.delete-relationship`                             | `exposes`   | inbound   |
| inter-layer | `api.operation.delete-taxonomy`                                 | `exposes`   | inbound   |
| inter-layer | `api.operation.get-attribute-definition`                        | `exposes`   | inbound   |
| inter-layer | `api.operation.get-class`                                       | `exposes`   | inbound   |
| inter-layer | `api.operation.get-concept-scheme`                              | `exposes`   | inbound   |
| inter-layer | `api.operation.get-individual`                                  | `exposes`   | inbound   |
| inter-layer | `api.operation.get-individual-inherited-properties`             | `exposes`   | inbound   |
| inter-layer | `api.operation.get-property-definition`                         | `exposes`   | inbound   |
| inter-layer | `api.operation.get-publish-diff-stats`                          | `exposes`   | inbound   |
| inter-layer | `api.operation.get-relationship`                                | `exposes`   | inbound   |
| inter-layer | `api.operation.get-scheme-class-counts`                         | `exposes`   | inbound   |
| inter-layer | `api.operation.get-taxonomy`                                    | `exposes`   | inbound   |
| inter-layer | `api.operation.get-taxonomy-scheme-counts`                      | `exposes`   | inbound   |
| inter-layer | `api.operation.list-class-attribute-definitions`                | `exposes`   | inbound   |
| inter-layer | `api.operation.list-classes`                                    | `exposes`   | inbound   |
| inter-layer | `api.operation.list-concept-schemes`                            | `exposes`   | inbound   |
| inter-layer | `api.operation.list-datasets`                                   | `exposes`   | inbound   |
| inter-layer | `api.operation.list-edge-attributes`                            | `exposes`   | inbound   |
| inter-layer | `api.operation.list-individuals`                                | `exposes`   | inbound   |
| inter-layer | `api.operation.list-predicates-by-ids`                          | `exposes`   | inbound   |
| inter-layer | `api.operation.list-property-definitions`                       | `exposes`   | inbound   |
| inter-layer | `api.operation.list-relationships`                              | `exposes`   | inbound   |
| inter-layer | `api.operation.list-taxonomies`                                 | `exposes`   | inbound   |
| inter-layer | `api.operation.list-taxonomy-classes`                           | `exposes`   | inbound   |
| inter-layer | `api.operation.list-taxonomy-predicates`                        | `exposes`   | inbound   |
| inter-layer | `api.operation.publish-taxonomy`                                | `exposes`   | inbound   |
| inter-layer | `api.operation.remove-parent-class-from-individual`             | `exposes`   | inbound   |
| inter-layer | `api.operation.reorder-individual-classes`                      | `exposes`   | inbound   |
| inter-layer | `api.operation.update-attribute-definition`                     | `exposes`   | inbound   |
| inter-layer | `api.operation.update-class`                                    | `exposes`   | inbound   |
| inter-layer | `api.operation.update-individual`                               | `exposes`   | inbound   |
| inter-layer | `api.operation.update-property-definition`                      | `exposes`   | inbound   |
| inter-layer | `motivation.requirement.individuals-belong-to-one-dataset`      | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.relationships-limited-to-allowed-types` | `satisfies` | outbound  |
| inter-layer | `ux.view.cascade-delete-dialog`                                 | `realizes`  | inbound   |
| inter-layer | `ux.view.class-detail-view`                                     | `realizes`  | inbound   |
| inter-layer | `ux.view.class-drawer`                                          | `realizes`  | inbound   |
| inter-layer | `ux.view.classes-view`                                          | `realizes`  | inbound   |
| inter-layer | `ux.view.concept-scheme-detail-view`                            | `realizes`  | inbound   |
| inter-layer | `ux.view.concept-schemes-index-view`                            | `realizes`  | inbound   |
| inter-layer | `ux.view.concept-schemes-view`                                  | `realizes`  | inbound   |
| inter-layer | `ux.view.create-dataset-modal`                                  | `realizes`  | inbound   |
| inter-layer | `ux.view.create-drawer`                                         | `realizes`  | inbound   |
| inter-layer | `ux.view.datasets-view`                                         | `realizes`  | inbound   |
| inter-layer | `ux.view.delete-dataset-dialog`                                 | `realizes`  | inbound   |
| inter-layer | `ux.view.individual-detail-view`                                | `realizes`  | inbound   |
| inter-layer | `ux.view.individual-drawer`                                     | `realizes`  | inbound   |
| inter-layer | `ux.view.individuals-view`                                      | `realizes`  | inbound   |
| inter-layer | `ux.view.properties-view`                                       | `realizes`  | inbound   |
| inter-layer | `ux.view.property-drawer`                                       | `realizes`  | inbound   |
| inter-layer | `ux.view.relationship-drawer`                                   | `realizes`  | inbound   |
| inter-layer | `ux.view.relationships-view`                                    | `realizes`  | inbound   |
| inter-layer | `ux.view.scheme-drawer`                                         | `realizes`  | inbound   |
| inter-layer | `ux.view.taxonomies-view`                                       | `realizes`  | inbound   |
| inter-layer | `ux.view.taxonomy-detail-view`                                  | `realizes`  | inbound   |
| inter-layer | `ux.view.taxonomy-drawer`                                       | `realizes`  | inbound   |
| inter-layer | `ux.view.taxonomy-publish-dialog`                               | `realizes`  | inbound   |
| intra-layer | `product.softwarecapability.schema-and-data-curation`           | `realizes`  | outbound  |
| intra-layer | `product.persona.ontology-curator`                              | `serves`    | outbound  |

### Source Citations on Entity Pages {#source-citations-on-entity-pages}

**ID**: `product.feature.source-citations-on-entity-pages`

**Type**: `feature`

EntitySources on individual pages and the relationship drawer: the source, page and quote each fact came from.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                                            | Predicate   | Direction |
| ----------- | ---------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.get-class-sources`                          | `exposes`   | inbound   |
| inter-layer | `api.operation.get-individual-sources`                     | `exposes`   | inbound   |
| inter-layer | `api.operation.get-relationship-sources`                   | `exposes`   | inbound   |
| inter-layer | `motivation.value.every-fact-is-traceable`                 | `delivers`  | outbound  |
| inter-layer | `motivation.requirement.extracted-facts-cite-their-source` | `satisfies` | outbound  |
| inter-layer | `ux.view.individual-detail-view`                           | `realizes`  | inbound   |
| inter-layer | `ux.view.relationship-drawer`                              | `realizes`  | inbound   |
| intra-layer | `product.softwarecapability.source-extraction`             | `realizes`  | outbound  |
| intra-layer | `product.persona.ontology-curator`                         | `serves`    | outbound  |
| intra-layer | `product.workflowstep.see-the-citations`                   | `uses`      | inbound   |

### Sources Page and Extract Flow {#sources-page-and-extract-flow}

**ID**: `product.feature.sources-page-and-extract-flow`

**Type**: `feature`

Add a file, page or text as a source, pick a dataset and configuration, and follow extraction stage progress to its proposal.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                | Predicate       | Direction |
| ----------- | -------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.add-source`                                     | `exposes`       | inbound   |
| inter-layer | `api.operation.extract-source`                                 | `exposes`       | inbound   |
| inter-layer | `api.operation.get-source`                                     | `exposes`       | inbound   |
| inter-layer | `api.operation.get-source-text`                                | `exposes`       | inbound   |
| inter-layer | `api.operation.list-sources`                                   | `exposes`       | inbound   |
| inter-layer | `api.operation.remove-source`                                  | `exposes`       | inbound   |
| inter-layer | `application.applicationservice.source-service`                | `realizes`      | inbound   |
| inter-layer | `motivation.requirement.individuals-belong-to-one-dataset`     | `satisfies`     | outbound  |
| inter-layer | `ux.view.extract-source-view`                                  | `realizes`      | inbound   |
| inter-layer | `ux.view.sources-view`                                         | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.source-extraction`                 | `realizes`      | outbound  |
| intra-layer | `product.milestone.extraction-you-can-trust-on-real-documents` | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                             | `serves`        | outbound  |
| intra-layer | `product.workflowstep.add-a-source`                            | `uses`          | inbound   |
| intra-layer | `product.workflowstep.extract-into-a-dataset`                  | `uses`          | inbound   |

### Suggested Mapping-Rule Fixes {#suggested-mapping-rule-fixes}

**ID**: `product.feature.suggested-mapping-rule-fixes`

**Type**: `feature`

When a proposed change would orphan a mapping rule, the proposal shows, for each rule nothing in it fixes yet, ready fixes: retarget the rule to the replacement the delete names, narrow its guard, drop the parts that name the entity, edit the mapping's settings, or delete the rule. A person or an agent adds one to the proposal (amend) and the change goes through; a rule of another taxonomy's mapping is fixed by proposing the operation there.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | high      |
| size     | m         |
| status   | delivered |

#### Relationships

| Type        | Related Element                                                         | Predicate       | Direction |
| ----------- | ----------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.get-proposal`                                            | `exposes`       | inbound   |
| inter-layer | `testing.testcasesketch.suggested-fix-lets-an-orphaning-change-through` | `tests`         | inbound   |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                  | `realizes`      | outbound  |
| intra-layer | `product.milestone.mapping-fixes-are-guided-not-just-blocked`           | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                      | `serves`        | outbound  |

### System Health and Background Tasks {#system-health-and-background-tasks}

**ID**: `product.feature.system-health-and-background-tasks`

**Type**: `feature`

Health of the database, embedding, NLP and LLM services, usage trends and background tasks, shown on the Dashboard and in the status bar.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| priority | low       |
| status   | delivered |

#### Relationships

| Type        | Related Element                                       | Predicate  | Direction |
| ----------- | ----------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.get-background-task`                   | `exposes`  | inbound   |
| inter-layer | `api.operation.get-database-health`                   | `exposes`  | inbound   |
| inter-layer | `api.operation.get-embedding-health`                  | `exposes`  | inbound   |
| inter-layer | `api.operation.get-nlp-health`                        | `exposes`  | inbound   |
| inter-layer | `api.operation.get-service-metrics`                   | `exposes`  | inbound   |
| inter-layer | `api.operation.get-stats-trends`                      | `exposes`  | inbound   |
| inter-layer | `api.operation.get-system-health`                     | `exposes`  | inbound   |
| inter-layer | `api.operation.get-tasks-health`                      | `exposes`  | inbound   |
| inter-layer | `api.operation.list-background-tasks`                 | `exposes`  | inbound   |
| inter-layer | `ux.view.app-shell-view`                              | `realizes` | inbound   |
| inter-layer | `ux.view.dashboard-view`                              | `realizes` | inbound   |
| intra-layer | `product.softwarecapability.workspace-administration` | `realizes` | outbound  |
| intra-layer | `product.persona.ontology-curator`                    | `serves`   | outbound  |

### Warn Before Proposing a Delete {#warn-before-proposing-a-delete}

**ID**: `product.feature.warn-before-proposing-a-delete`

**Type**: `feature`

In the class and relationship-type drawers, deleting something mapping rules name (a class's attributes included) opens a Propose delete drawer instead of deleting directly: it lists each rule with the server's suggested fixes (Point at &lt;entity&gt;, Remove rule, Edit rule and the other fix kinds, as in review), none pre-selected. Chosen fixes are held in the drawer; Propose delete creates one proposal with the delete and every chosen fix at the seq the server suggested, so the proposal arrives with those rules shown as fixed. A fix whose seq comes after the delete still runs ahead of it at apply. A rule left unfixed is fixed in review. #1870.

#### Attributes

| Name     | Value      |
| -------- | ---------- |
| priority | high       |
| status   | developing |

#### Relationships

| Type        | Related Element                                                             | Predicate       | Direction |
| ----------- | --------------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.create-proposal`                                             | `exposes`       | inbound   |
| inter-layer | `testing.testcasesketch.delete-drawer-lists-the-rules-a-delete-would-break` | `tests`         | inbound   |
| inter-layer | `testing.testcasesketch.fix-a-rule-before-proposing-a-delete`               | `tests`         | inbound   |
| inter-layer | `ux.view.class-drawer`                                                      | `realizes`      | inbound   |
| inter-layer | `ux.view.property-drawer`                                                   | `realizes`      | inbound   |
| inter-layer | `ux.view.propose-delete-drawer`                                             | `realizes`      | inbound   |
| inter-layer | `ux.view.propose-mapping-change-drawer`                                     | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                      | `realizes`      | outbound  |
| intra-layer | `product.milestone.mapping-fixes-are-guided-not-just-blocked`               | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                          | `serves`        | outbound  |

### Warn Before Removing an Attribute or Allowed Value {#warn-before-removing-an-attribute-or-allowed-value}

**ID**: `product.feature.warn-before-removing-an-attribute-or-allowed-value`

**Type**: `feature`

In the class drawer's Attributes list and the relationship-type drawer's Edge Attributes, each attribute has Remove and each of its allowed values (when it has two or more) a remove ×. When a mapping rule names the attribute, the removal opens the Propose delete drawer: the rules it would break with review's fixes from a dry run, chosen fixes held and proposed with the removal in one proposal. When none does, a confirm, then the change is made directly. #1949, follow-up to #1870.

#### Attributes

| Name     | Value      |
| -------- | ---------- |
| priority | medium     |
| status   | developing |

#### Relationships

| Type        | Related Element                                                           | Predicate       | Direction |
| ----------- | ------------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `api.operation.create-proposal`                                           | `exposes`       | inbound   |
| inter-layer | `testing.testcasesketch.attribute-removal-lists-the-rules-it-would-break` | `tests`         | inbound   |
| inter-layer | `testing.testcasesketch.fix-a-rule-before-removing-an-allowed-value`      | `tests`         | inbound   |
| inter-layer | `ux.view.propose-delete-drawer`                                           | `realizes`      | inbound   |
| intra-layer | `product.softwarecapability.proposal-review-and-apply`                    | `realizes`      | outbound  |
| intra-layer | `product.milestone.mapping-fixes-are-guided-not-just-blocked`             | `scheduled-for` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                        | `serves`        | outbound  |

### Advocates review proposals {#advocates-review-proposals}

**ID**: `product.milestone.advocates-review-proposals`

**Type**: `milestone`

Reusable advocate personas, assigned to taxonomies as panels, give opinions on a change proposal's operations when a person or an agent asks; people still decide.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Reusable advocate personas, assigned to taxonomies as panels, give opinions on a change proposal's operations when a person or an agent asks; people still decide. Parent issue #1776, GitHub milestone 19.

- \[x\] Advocates are defined and assigned to taxonomy panels, with five starter advocates (#1777, #1783, #1786)
- \[x\] A person or an MCP agent can ask a panel about a proposal and read its opinions per operation, stale ones marked (#1778-#1781, #1784)
- \[x\] Advocates look up the taxonomy themselves (#1782)
- \[x\] Whether opinions help review is measured (#1785)

Reached 2026-12-04. |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |

#### Relationships

| Type        | Related Element                                                | Predicate  | Direction |
| ----------- | -------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.milestone.extraction-you-can-trust-on-real-documents` | `precedes` | outbound  |
| intra-layer | `product.milestone.notarized-public-release`                   | `precedes` | outbound  |
| intra-layer | `product.milestone.review-keeps-its-reasons-as-judged-claims`  | `precedes` | outbound  |

### Agents propose spec changes without workarounds {#agents-propose-spec-changes-without-workarounds}

**ID**: `product.milestone.agents-propose-spec-changes-without-workarounds`

**Type**: `milestone`

The propose_changes and read tools do what agents filing DR spec proposals expect, so a proposal session needs no follow-up proposals or hand-reading of the compiled spec.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                     |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Criteria:
- A proposal's new classes can name each other in distinguish_from, the tool says which fields take anchored edits, and a new class's required attributes score additive (#1944)
- An agent can read a class's attribute ids without the whole class, and list limits are honoured up to the documented max (#1945)
- A mapping_rule create lands at the position given (#1962) |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                 |

#### Relationships

| Type        | Related Element                                                                           | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.a-proposal-document-names-distinguish-from-classes-by-identifier` | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.a-required-attribute-on-a-new-class-is-additive`                  | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.an-agent-finds-a-predicate-by-name-or-definition`                 | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.new-classes-can-distinguish-from-each-other-in-one-proposal`      | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.new-classes-can-name-each-other-in-one-proposal`                  | `satisfies` | outbound  |
| intra-layer | `product.milestone.agents-work-smoothly-in-context-studio`                                | `precedes`  | inbound   |

### Agents work smoothly in Context Studio {#agents-work-smoothly-in-context-studio}

**ID**: `product.milestone.agents-work-smoothly-in-context-studio`

**Type**: `milestone`

The fixes dogfooding turned up for agents building and using Context Studio: worktree setup shares one venv and checks disk, the review-page E2E tests run without huggingface.co, proposals show their short id, and the SQLAlchemy models are typed.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | The fixes dogfooding turned up for agents building and using Context Studio: worktree setup shares one venv and checks disk, the review-page E2E tests run without huggingface.co, proposals show their short id, and the SQLAlchemy models are typed. GitHub milestone 21.

Reached 2026-12-01.

- \[x\] dev.sh --worktree --setup shares one venv across worktrees and checks free disk first (#1814)
- \[x\] The review-page E2E tests run where huggingface.co is unreachable (#1808)
- \[x\] The proposal list and header show a copyable short id that search and the route accept (#1800)
- \[x\] The SQLAlchemy models use Mapped\[\] and the 1.4 stubs are gone (#1812) |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |

#### Relationships

| Type        | Related Element                                                     | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.milestone.agents-propose-spec-changes-without-workarounds` | `precedes` | outbound  |
| intra-layer | `product.milestone.context-studios-own-tests-and-tooling-run-clean` | `precedes` | outbound  |

### Chat with schema and data {#chat-with-schema-and-data}

**ID**: `product.milestone.chat-with-schema-and-data`

**Type**: `milestone`

App-wide chat over the schema and data with tool calling and a user-configurable model.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                 |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | App-wide chat over the schema and data with tool calling and a user-configurable model. GitHub milestone 5.

Reached 2026-10-25.

- \[x\] App-wide chat with tool calling over schema and data
- \[x\] The chat model is configurable |
| status        | completed                                                                                                                                                                                                                             |

#### Relationships

| Type        | Related Element              | Predicate       | Direction |
| ----------- | ---------------------------- | --------------- | --------- |
| intra-layer | `product.feature.chat-panel` | `scheduled-for` | inbound   |

### Clean developer tooling {#clean-developer-tooling}

**ID**: `product.milestone.clean-developer-tooling`

**Type**: `milestone`

The dev tooling stops costing agents time: no tracked DR state file, worktree scripts that leave tests runnable, formatters pinned and enforced, an index-clean migration history, and mypy clean at 3.14.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | The dev tooling stops costing agents time: no tracked DR state file, worktree scripts that leave tests runnable, formatters pinned and enforced, an index-clean migration history, and mypy clean at 3.14. GitHub milestone 16.

Reached 2026-12-01.

- \[x\] documentation-robotics/changesets/.active is no longer tracked (#1705)
- \[x\] dev.sh --worktree --stop keeps the venv and node_modules links (#1706)
- \[x\] The loopback test fixture is fixed and documented (#1707)
- \[x\] ORM models and Alembic history agree on indexes (#1712)
- \[x\] black pinned and enforced, with a one-time clean-up (#1729)
- \[x\] prettier and the selector registry agree (#1730)
- \[x\] mypy at 3.14 reports no errors, and CI runs it (#1761) |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |

### Client round trip {#client-round-trip}

**ID**: `product.milestone.client-round-trip`

**Type**: `milestone`

The DR and House round trip is complete and drift-free: first-class predicates and relationship structure carried in bundle v1, named datasets that share one schema, operational definitions and operation notes, and client-started pipelines.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | The DR and House round trip is complete and drift-free: first-class predicates and relationship structure carried in bundle v1, named datasets that share one schema, operational definitions and operation notes, and client-started pipelines. GitHub milestone 13.

Reached 2026-11-11.

- \[x\] Predicates and relationship structure round-trip in bundle v1
- \[x\] Named datasets share one schema
- \[x\] Class operational definitions and operation notes round-trip to DR
- \[x\] Definition enrichment, notes to claims and triage run only when a client starts them over MCP
- \[x\] DR and House landed their side |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |

#### Relationships

| Type        | Related Element                                                | Predicate  | Direction |
| ----------- | -------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.milestone.extraction-you-can-trust-on-real-documents` | `precedes` | outbound  |

### Context Studio holds nothing DR-specific {#context-studio-holds-nothing-dr-specific}

**ID**: `product.milestone.context-studio-holds-nothing-dr-specific`

**Type**: `milestone`

Context Studio offers only standard, stable interfaces and data models for exchange (its bundle, SSSOM and the like), and Documentation Robotics owns every translation to and from its spec and models.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Context Studio offers only standard, stable interfaces and data models for exchange (its bundle, SSSOM and the like), and Documentation Robotics owns every translation to and from its spec and models. Waits on the decision of what moves to DR and which standard interfaces replace it. GitHub milestone 25.

- \[ \] Every DR-specific script, schema, migration, test and UI surface in Context Studio is listed with the standard interface that replaces it
- \[ \] The translation work that leaves is tasks and issues in the Documentation Robotics project
- \[ \] Context Studio exchanges with DR only through standard formats
- \[ \] No DR-specific code is left in Context Studio's server, scripts or UI |
| status        | active                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |

#### Relationships

| Type        | Related Element                              | Predicate       | Direction |
| ----------- | -------------------------------------------- | --------------- | --------- |
| intra-layer | `product.feature.import-claims-file`         | `scheduled-for` | inbound   |
| intra-layer | `product.feature.proposal-document`          | `scheduled-for` | inbound   |
| intra-layer | `product.milestone.notarized-public-release` | `precedes`      | outbound  |

### Context Studio's own tests and tooling run clean {#context-studio-s-own-tests-and-tooling-run-clean}

**ID**: `product.milestone.context-studios-own-tests-and-tooling-run-clean`

**Type**: `milestone`

The full test suites pass on Linux and offline, migrations hold up on real databases, and the dev tooling says what it enforces, so agents and people working on Context Studio aren't tripped by its own tooling.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | The full test suites pass on Linux and offline, migrations hold up on real databases, and the dev tooling says what it enforces, so agents and people working on Context Studio aren't tripped by its own tooling. GitHub milestone 24.

- \[x\] pytest, Vitest and E2E pass on Linux without reaching huggingface.co (#1822, #1823, #1824)
- \[x\] A server run from source on a database behind the code says so and how to migrate, and migrations are idempotent (#1887, #1863)
- \[x\] CLAUDE.md names the formatter CI enforces and the dev requirements don't fight it (#1850)
- \[x\] import_bundle.py --dry-run validates a bundle for a new taxonomy (#1844)

Reached 2026-12-04. |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |

#### Relationships

| Type        | Related Element                                            | Predicate  | Direction |
| ----------- | ---------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.milestone.agents-work-smoothly-in-context-studio` | `precedes` | inbound   |
| intra-layer | `product.milestone.notarized-public-release`               | `precedes` | outbound  |

### Decision model groundwork {#decision-model-groundwork}

**ID**: `product.milestone.decision-model-groundwork`

**Type**: `milestone`

The groundwork for refinement: a DecisionModel port with Clef as one configured instance, decisions saved as gold, evidence packs and background runs.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                             |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | The groundwork for refinement: a DecisionModel port with Clef as one configured instance, decisions saved as gold, evidence packs and background runs. GitHub milestone 10.

Reached 2026-11-06.

- \[x\] Earlier leftovers and bugs fixed
- \[x\] A DecisionModel port exists, with Clef as one configured instance
- \[x\] Reviewer decisions are saved as gold
- \[x\] Evidence packs and background runs work |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                         |

#### Relationships

| Type        | Related Element                          | Predicate  | Direction |
| ----------- | ---------------------------------------- | ---------- | --------- |
| intra-layer | `product.milestone.refinement-pipelines` | `precedes` | outbound  |

### Design system and visualization {#design-system-and-visualization}

**ID**: `product.milestone.design-system-and-visualization`

**Type**: `milestone`

Set aside.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| documentation | Set aside. The graph views and design system brought up to date: searchable selectors, labelled data and schema graphs linked to entity pages, Heimdall's latest graph components (including its layered-graph framework in place of the custom layout), and light-canvas fixes. GitHub milestone 7.

- \[ \] Searchable Layers and Classes selectors in the graph view (#1318)
- \[ \] A labelled data graph and an ontology (schema) graph view (#1319)
- \[ \] Graph nodes link to their entity pages (#1320)
- \[ \] The visualizations use Heimdall's latest graph components, including LayeredGraphExplorer (#1448)
- \[ \] Dark- and light-canvas colour bugs fixed (#1321, #1545) |
| status        | proposed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |

### Desktop app for macOS {#desktop-app-for-macos}

**ID**: `product.milestone.desktop-app-for-mac-os`

**Type**: `milestone`

Context Studio packaged as a Tauri desktop app for macOS on Apple Silicon, as scoped on #1671: a bundled Python 3.14 runtime and model, the back end serving the UI on loopback, no updater.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Context Studio packaged as a Tauri desktop app for macOS on Apple Silicon, as scoped on #1671: a bundled Python 3.14 runtime and model, the back end serving the UI on loopback, no updater. GitHub milestone 15.

Reached 2026-12-02.

- \[x\] A first run with no LLM key reaches Settings (#1717)
- \[x\] The server starts from app-data paths, binds its own loopback sockets on port 8765 with fallback, and serves the built UI (#1718-#1720, #1692, #1509)
- \[x\] The desktop shell supervises the server, with a splash, an error page and a single instance (#1723)
- \[x\] Within the size and start-up budget (#1721, #1722, #1724)
- \[x\] Build and run docs written (#1726) |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |

#### Relationships

| Type        | Related Element                              | Predicate       | Direction |
| ----------- | -------------------------------------------- | --------------- | --------- |
| intra-layer | `product.feature.installable-desktop-app`    | `scheduled-for` | inbound   |
| intra-layer | `product.milestone.notarized-public-release` | `precedes`      | outbound  |

### DR catalog gaps proposed {#dr-catalog-gaps-proposed}

**ID**: `product.milestone.dr-catalog-gaps-proposed`

**Type**: `milestone`

Dropped 2026-12-01: these are DR spec gaps, so Documentation Robotics tracks them (documentation_robotics#1545-#1550).

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Dropped 2026-12-01: these are DR spec gaps, so Documentation Robotics tracks them (documentation_robotics#1545-#1550). GitHub milestone 18 closed.

- \[ \] Gaps from an Electron desktop app proposed (#1654)
- \[ \] UX triggers, network types and non-HTTP API gaps proposed (#1670)
- \[ \] Gaps from planning a cloud service proposed (#1731)
- \[ \] Gaps from modelling toland-cad proposed (#1742)
- \[ \] Gaps the viewer's C4 diagrams expose proposed (#1764)
- \[ \] The proposals reviewed in Context Studio |
| status        | cancelled                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |

### DR proof of concept {#dr-proof-of-concept}

**ID**: `product.milestone.dr-proof-of-concept`

**Type**: `milestone`

A proof of concept on the Documentation Robotics model: the DR model of Context Studio loaded as instance data, visualized by layer, and run through the extraction review flow.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                    |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | A proof of concept on the Documentation Robotics model: the DR model of Context Studio loaded as instance data, visualized by layer, and run through the extraction review flow. GitHub milestone 2 (PR #1282).

Reached 2026-10-24.

- \[x\] DR model importer (#1279)
- \[x\] Layered visualization (#1280)
- \[x\] Extraction review UX (#1230-#1232)
- \[x\] Demo end to end (#1233) |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                |

### Extraction benchmark {#extraction-benchmark}

**ID**: `product.milestone.extraction-benchmark`

**Type**: `milestone`

Gold DR extractions of three real documents (GitLab architecture, Edit check, Wikimedia Enterprise) as fixtures and workspace datasets, with the refinement loop retargeted at them (PR #1587, follow-ups #1590-#1592).

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| documentation | Gold DR extractions of three real documents (GitLab architecture, Edit check, Wikimedia Enterprise) as fixtures and workspace datasets, with the refinement loop retargeted at them (PR #1587, follow-ups #1590-#1592).

Reached 2026-11-13.

- \[x\] Gold extractions of three real documents, split into dev and holdout
- \[x\] Benchmark datasets in the workspace (bench-\*)
- \[x\] The refinement loop scores against the benchmark |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                  |

### Extraction review and tuning {#extraction-review-and-tuning}

**ID**: `product.milestone.extraction-review-and-tuning`

**Type**: `milestone`

The extraction review became a tool for testing and tuning the pipelines: example paragraphs, visible stage prompts, and corrections captured.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                       |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | The extraction review became a tool for testing and tuning the pipelines: example paragraphs, visible stage prompts, and corrections captured. GitHub milestone 6.

Reached 2026-11-09.

- \[x\] An example library of paragraphs (#1499)
- \[x\] Visible stage prompts (#1490)
- \[x\] No scheme picker; review fixes (#1314, #1445-#1447) |
| status        | completed                                                                                                                                                                                                                                                                                                                                   |

### Extraction review UX {#extraction-review-ux}

**ID**: `product.milestone.extraction-review-ux`

**Type**: `milestone`

A user pastes a paragraph, runs it through the schema and individual extraction pipelines, and reviews items, relationships, mapped nodes, dedup hits and source spans before accepting.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                          |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | A user pastes a paragraph, runs it through the schema and individual extraction pipelines, and reviews items, relationships, mapped nodes, dedup hits and source spans before accepting. GitHub milestone 1.

Reached 2026-10-23.

- \[x\] Paste text and run both pipelines
- \[x\] Review extracted items with source spans before accepting |
| status        | completed                                                                                                                                                                                                                                                                                                                                      |

### Extraction you can trust on real documents {#extraction-you-can-trust-on-real-documents}

**ID**: `product.milestone.extraction-you-can-trust-on-real-documents`

**Type**: `milestone`

Extraction runs on real sources from the UI and over MCP into named datasets, its pipeline is finished, and how well it extracts and how much review saves are measured on human-checked gold.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Extraction runs on real sources from the UI and over MCP into named datasets, its pipeline is finished, and how well it extracts and how much review saves are measured on human-checked gold. GitHub milestone 12.

- \[x\] Extraction runs on files, uploads and web pages from the UI, into a proposal with provenance (#1450)
- \[x\] Extraction and round-trip tools work over MCP (#1451)
- \[x\] Named datasets share one schema (#1452)
- \[ \] Litmus tests and examples on schema and data are answered by a decision model (#1333)
- \[x\] edit_check gold checked by a person
- \[ \] gitlab_architecture gold checked
- \[ \] The holdout gold and the spurious items checked
- \[ \] Ten or more documents with human-confirmed gold and a real holdout
- \[ \] single_call confirmed on human-checked gold, with its noise measured over three takes
- \[ \] Review value per pipeline and version, with a from-scratch baseline (#1616) |
| status        | active                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |

#### Relationships

| Type        | Related Element                                 | Predicate       | Direction |
| ----------- | ----------------------------------------------- | --------------- | --------- |
| intra-layer | `product.feature.capture-the-why-in-review`     | `scheduled-for` | inbound   |
| intra-layer | `product.feature.from-scratch-baseline-review`  | `scheduled-for` | inbound   |
| intra-layer | `product.feature.litmus-test-library`           | `scheduled-for` | inbound   |
| intra-layer | `product.feature.review-value`                  | `scheduled-for` | inbound   |
| intra-layer | `product.feature.sources-page-and-extract-flow` | `scheduled-for` | inbound   |
| intra-layer | `product.milestone.advocates-review-proposals`  | `precedes`      | inbound   |
| intra-layer | `product.milestone.client-round-trip`           | `precedes`      | inbound   |
| intra-layer | `product.milestone.notarized-public-release`    | `precedes`      | outbound  |

### Honest CI gates {#honest-ci-gates}

**ID**: `product.milestone.honest-ci-gates`

**Type**: `milestone`

The checks catch what they claim to: a real OpenAPI freshness check, gates that fail when they should, and Python 3.14 everywhere.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                            |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| documentation | The checks catch what they claim to: a real OpenAPI freshness check, gates that fail when they should, and Python 3.14 everywhere.

Reached 2026-11-24.

- \[x\] The pre-commit hook runs lint-staged with --no-stash (#1684)
- \[x\] The OpenAPI check is real (#1647) and gates #1649 and #1650 are honest
- \[x\] Python 3.14 in the venv, mypy, CI and the bundled runtime (#1648, PR #1701) |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                        |

### Human-checked benchmark gold {#human-checked-benchmark-gold}

**ID**: `product.milestone.human-checked-benchmark-gold`

**Type**: `milestone`

Dropped 2026-12-01: merged into "Extraction you can trust on real documents", which carries its criteria.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                            |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Dropped 2026-12-01: merged into "Extraction you can trust on real documents", which carries its criteria.

- \[x\] edit_check gold checked by a person
- \[ \] gitlab_architecture gold checked
- \[ \] The holdout gold and the spurious items checked
- \[ \] Ten or more documents with human-confirmed gold and a real holdout
- \[ \] single_call confirmed on human-checked gold, with its noise measured over three takes |
| status        | cancelled                                                                                                                                                                                                                                                                                                                                                                                                                        |

### Mapping fixes are guided, not just blocked {#mapping-fixes-are-guided-not-just-blocked}

**ID**: `product.milestone.mapping-fixes-are-guided-not-just-blocked`

**Type**: `milestone`

When a change would orphan a mapping rule, Context Studio offers the fix (suggested rule edits, a linked proposal on the owning taxonomy, early warnings) instead of only refusing it.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | When a change would orphan a mapping rule, Context Studio offers the fix (suggested rule edits, a linked proposal on the owning taxonomy, early warnings) instead of only refusing it. GitHub milestone 22.

- \[x\] Each rule a change would orphan comes with suggested fixes, over REST and MCP (#1871, #1867)
- \[x\] A person can fix own-taxonomy and cross-taxonomy blocks from the review page without hand-writing operations (#1865, #1866, #1869)
- \[x\] Rules at risk show before a delete is proposed and on the mapping page, which can propose rule changes (#1868, #1870, #1874)

Reached 2026-12-04. |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |

#### Relationships

| Type        | Related Element                                                      | Predicate       | Direction |
| ----------- | -------------------------------------------------------------------- | --------------- | --------- |
| intra-layer | `product.feature.apply-failures-point-to-the-fix`                    | `scheduled-for` | inbound   |
| intra-layer | `product.feature.fix-blocked-rules-from-review`                      | `scheduled-for` | inbound   |
| intra-layer | `product.feature.fix-rules-on-the-owning-taxonomy`                   | `scheduled-for` | inbound   |
| intra-layer | `product.feature.mapping-rule-replacement-suggestions`               | `scheduled-for` | inbound   |
| intra-layer | `product.feature.mapping-rules-at-risk`                              | `scheduled-for` | inbound   |
| intra-layer | `product.feature.propose-mapping-rule-changes`                       | `scheduled-for` | inbound   |
| intra-layer | `product.feature.suggested-mapping-rule-fixes`                       | `scheduled-for` | inbound   |
| intra-layer | `product.feature.warn-before-proposing-a-delete`                     | `scheduled-for` | inbound   |
| intra-layer | `product.feature.warn-before-removing-an-attribute-or-allowed-value` | `scheduled-for` | inbound   |
| intra-layer | `product.milestone.notarized-public-release`                         | `precedes`      | outbound  |
| intra-layer | `product.milestone.ontology-mappings`                                | `precedes`      | inbound   |

### Navigation and entity pages {#navigation-and-entity-pages}

**ID**: `product.milestone.navigation-and-entity-pages`

**Type**: `milestone`

Entity pages for taxonomies, schemes, classes and individuals, and hierarchy-tree navigation through schema and data, with global search, the graph and chat linking into them.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Entity pages for taxonomies, schemes, classes and individuals, and hierarchy-tree navigation through schema and data, with global search, the graph and chat linking into them. GitHub milestone 4.

Reached 2026-10-25.

- \[x\] Entity pages for taxonomies, schemes, classes and individuals
- \[x\] Hierarchy-tree navigation through schema and data
- \[x\] Search, graph and chat link into the entity pages |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                           |

### Notarized public release {#notarized-public-release}

**ID**: `product.milestone.notarized-public-release`

**Type**: `milestone`

The macOS desktop app signed with a Developer ID and notarized by Apple, so people outside the project can install it, with its payload pinned and slimmed, secrets in the keychain and clear upstream errors.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | The macOS desktop app signed with a Developer ID and notarized by Apple, so people outside the project can install it, with its payload pinned and slimmed, secrets in the keychain and clear upstream errors. Waits on the Apple Developer Program decision. GitHub milestone 23.

- \[ \] The release .app and DMG are signed with a Developer ID and notarized
- \[ \] A fresh Mac installs from the DMG and launches without a Gatekeeper warning
- \[ \] The payload's packages are pinned to the versions the tests run (#1858)
- \[ \] Embeddings run without PyTorch, or the payload size it costs is justified (#1880)
- \[ \] LLM keys and the MCP token live in the macOS keychain (#1727)
- \[ \] A reference service that is down gives the user a clear error (#1877) |
| status        | active                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |

#### Relationships

| Type        | Related Element                                                     | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.milestone.advocates-review-proposals`                      | `precedes` | inbound   |
| intra-layer | `product.milestone.context-studio-holds-nothing-dr-specific`        | `precedes` | inbound   |
| intra-layer | `product.milestone.context-studios-own-tests-and-tooling-run-clean` | `precedes` | inbound   |
| intra-layer | `product.milestone.desktop-app-for-mac-os`                          | `precedes` | inbound   |
| intra-layer | `product.milestone.extraction-you-can-trust-on-real-documents`      | `precedes` | inbound   |
| intra-layer | `product.milestone.mapping-fixes-are-guided-not-just-blocked`       | `precedes` | inbound   |

### Ontology mappings {#ontology-mappings}

**ID**: `product.milestone.ontology-mappings`

**Type**: `milestone`

Context Studio holds mappings between any two taxonomies as reviewable, typed rules (element, identity, containment, fold, relationship, derived), checks them, and imports and exports them in a standard format (custom JSON with SSSOM fields, plus SSSOM).

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Context Studio holds mappings between any two taxonomies as reviewable, typed rules (element, identity, containment, fold, relationship, derived), checks them, and imports and exports them in a standard format (custom JSON with SSSOM fields, plus SSSOM). Parent issue #1733, GitHub milestone 20.

Reached 2026-12-01.

- \[x\] A mapping and its rules are stored and checked, and a delete that would orphan a rule is caught (#1751, #1753)
- \[x\] Mapping rules are proposed and reviewed like any other change, over MCP and in the UI (#1752, #1754, #1758)
- \[x\] Any taxonomy's mapping imports and exports with no hand edit, as JSON and as SSSOM (#1755, #1756, #1757) |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |

#### Relationships

| Type        | Related Element                                               | Predicate       | Direction |
| ----------- | ------------------------------------------------------------- | --------------- | --------- |
| intra-layer | `product.feature.mapping-pages`                               | `scheduled-for` | inbound   |
| intra-layer | `product.milestone.mapping-fixes-are-guided-not-just-blocked` | `precedes`      | outbound  |

### Plugged into Claude Code {#plugged-into-claude-code}

**ID**: `product.milestone.plugged-into-claude-code`

**Type**: `milestone`

Context Studio is useful to Claude Code before any write path exists: taxonomies carry a vision, the chat's tools are served read-only over MCP, and House's schema and DR 0.10.0 are imported.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Context Studio is useful to Claude Code before any write path exists: taxonomies carry a vision, the chat's tools are served read-only over MCP, and House's schema and DR 0.10.0 are imported. GitHub milestone 8.

Reached 2026-11-05.

- \[x\] Taxonomies have a vision field and both charters are written
- \[x\] The chat's read-only tools and the taxonomy summary are served over MCP
- \[x\] The project bundle loader imports House's schema and starter vocabulary
- \[x\] DR 0.10.0 is re-imported |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |

#### Relationships

| Type        | Related Element                            | Predicate  | Direction |
| ----------- | ------------------------------------------ | ---------- | --------- |
| intra-layer | `product.milestone.proposals-and-shipping` | `precedes` | outbound  |

### Polish and seat time {#polish-and-seat-time}

**ID**: `product.milestone.polish-and-seat-time`

**Type**: `milestone`

The rough edges in what was built finished, then guided seat time with the app and a friction log, with no new capabilities.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                        |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | The rough edges in what was built finished, then guided seat time with the app and a friction log, with no new capabilities. GitHub milestone 3.

Reached 2026-10-25.

- \[x\] Housekeeping done
- \[x\] Rough edges in shipped features fixed
- \[x\] Seat time with a friction log (#1297) |
| status        | completed                                                                                                                                                                                                                                                                                    |

### Proposal API for clients {#proposal-api-for-clients}

**ID**: `product.milestone.proposal-api-for-clients`

**Type**: `milestone`

DR and House can drive the whole proposal lifecycle over the API and MCP: amend, withdraw and supersede with one proposal-link model, reversal proposals, export flags, and anchored edits of long text fields.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | DR and House can drive the whole proposal lifecycle over the API and MCP: amend, withdraw and supersede with one proposal-link model, reversal proposals, export flags, and anchored edits of long text fields.

Reached 2026-11-25.

- \[x\] Proposal API issues done: #1623, #1626, #1628, #1633, #1634
- \[x\] Amend, withdraw and supersede, with one proposal-link model (#1624)
- \[x\] Review back end: #1659, #1666, and reversal proposals (#1667)
- \[x\] Anchored edits of description and vision (#1630) |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |

#### Relationships

| Type        | Related Element                      | Predicate       | Direction |
| ----------- | ------------------------------------ | --------------- | --------- |
| intra-layer | `product.feature.reversal-proposals` | `scheduled-for` | inbound   |

### Proposals and shipping {#proposals-and-shipping}

**ID**: `product.milestone.proposals-and-shipping`

**Type**: `milestone`

Agents propose and people decide: change proposals with an approval policy, MCP and chat write tools behind a token, a review queue, bundle export and import-as-proposal, and relationship attributes.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| documentation | Agents propose and people decide: change proposals with an approval policy, MCP and chat write tools behind a token, a review queue, bundle export and import-as-proposal, and relationship attributes. GitHub milestone 9.

Reached 2026-11-05.

- \[x\] Change proposals apply and revert as runs, with a per-taxonomy approval policy
- \[x\] Chat and MCP propose tools work behind a bearer token
- \[x\] A review queue lists and decides proposals
- \[x\] Bundle export, and bundle import as a proposal, work for House and DR
- \[x\] Relationship attributes are first-class for House kits |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |

#### Relationships

| Type        | Related Element                              | Predicate  | Direction |
| ----------- | -------------------------------------------- | ---------- | --------- |
| intra-layer | `product.milestone.plugged-into-claude-code` | `precedes` | inbound   |

### Real-document review fixes {#real-document-review-fixes}

**ID**: `product.milestone.real-document-review-fixes`

**Type**: `milestone`

What reviewing real documents showed: relationships that will fail at apply are flagged, an element naming several things can be split, and PDFs with no headings don't defeat the boilerplate skip.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| documentation | What reviewing real documents showed: relationships that will fail at apply are flagged, an element naming several things can be split, and PDFs with no headings don't defeat the boilerplate skip. GitHub milestone 17.

Reached 2026-12-01.

- \[x\] The review page flags relationships that will fail at apply (#1678)
- \[x\] The review page splits an element that names several things (#1679)
- \[x\] The boilerplate skip handles a PDF with no detected headings, or says it can't (#1680) |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |

### Reference proxy on reference-api-buddy {#reference-proxy-on-reference-api-buddy}

**ID**: `product.milestone.reference-proxy-on-reference-api-buddy`

**Type**: `milestone`

External reference lookups (ConceptNet, DBpedia, Wikidata) go through the reference-api-buddy caching proxy, fixed upstream rather than worked around.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                          |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | External reference lookups (ConceptNet, DBpedia, Wikidata) go through the reference-api-buddy caching proxy, fixed upstream rather than worked around.

Reached 2026-11-24.

- \[x\] reference-api-buddy 0.5.1 and 0.5.2 released with the fixes
- \[x\] Context Studio pins 0.5.2 and drops its workarounds (#1508, PR #1716)
- \[x\] The ConceptNet upstream is reached through config.json's proxy settings |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                      |

### Refinement pipelines {#refinement-pipelines}

**ID**: `product.milestone.refinement-pipelines`

**Type**: `milestone`

DR's refinement loop runs inside Context Studio: the sorting-questions pipeline emits proposals, the review queue applies them in tiers, and change records carry the instance migration.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                      |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | DR's refinement loop runs inside Context Studio: the sorting-questions pipeline emits proposals, the review queue applies them in tiers, and change records carry the instance migration. GitHub milestone 11.

Reached 2026-11-07.

- \[x\] The sorting-questions refinement pipeline emits proposals
- \[x\] The review queue applies proposals in probability tiers
- \[x\] Change records carry the instance migration |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                  |

#### Relationships

| Type        | Related Element                               | Predicate  | Direction |
| ----------- | --------------------------------------------- | ---------- | --------- |
| intra-layer | `product.milestone.decision-model-groundwork` | `precedes` | inbound   |

### Review keeps its reasons as judged claims {#review-keeps-its-reasons-as-judged-claims}

**ID**: `product.milestone.review-keeps-its-reasons-as-judged-claims`

**Type**: `milestone`

Context Studio's claims are used in its own review loop: proposal review and advocate review split their reasons into triaged claims, SME conversations record claims and verdicts over MCP, a proposal closes the claims it resolves, claims never lose a judgment, and advocates get a hit rate from verdicts. Workstream Use claims in review (#2026), GitHub milestone 27.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Criteria:
- An SME's stated problem in a conversation becomes a claim and their judgment a verdict with their name; judge_claim refuses a verdict without adjudicated_by (#2021)
- A proposal sent with claims it resolves marks them resolved on apply; the Claims page and list_claims show and filter the state (#2022)
- A forced re-split leaves judged claims in place as superseded, a changed verdict keeps the old one, notes are stored once, and the export carries states, history and supersession (#2028)
- After a proposal is decided, its reasons are claims with triage; claims from Austin's own reasons wait for a one-click agree (#2023)
- An advocate review's oppose and concern opinions become triaged claims with source agent naming the advocate version (#2024)
- An advocate with judged claims shows its hit rate per version in the app and over MCP (#2025) |
| status        | planned                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |

#### Relationships

| Type        | Related Element                                                     | Predicate       | Direction |
| ----------- | ------------------------------------------------------------------- | --------------- | --------- |
| inter-layer | `motivation.requirement.a-claim-never-loses-a-judgment`             | `satisfies`     | outbound  |
| inter-layer | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment` | `satisfies`     | outbound  |
| inter-layer | `motivation.requirement.agent-claims-stay-apart-from-peoples`       | `satisfies`     | outbound  |
| intra-layer | `product.feature.advocate-concerns-become-claims`                   | `scheduled-for` | inbound   |
| intra-layer | `product.feature.advocate-hit-rate`                                 | `scheduled-for` | inbound   |
| intra-layer | `product.feature.claim-history`                                     | `scheduled-for` | inbound   |
| intra-layer | `product.feature.claims-from-conversations`                         | `scheduled-for` | inbound   |
| intra-layer | `product.feature.proposal-review-splits-its-reasons-into-claims`    | `scheduled-for` | inbound   |
| intra-layer | `product.feature.proposals-resolve-claims`                          | `scheduled-for` | inbound   |
| intra-layer | `product.milestone.advocates-review-proposals`                      | `precedes`      | inbound   |

### Review workflow {#review-workflow}

**ID**: `product.milestone.review-workflow`

**Type**: `milestone`

Extraction review as a normal workflow: review an extraction against its source on one review surface, check the benchmark gold, and compare two pipelines.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Extraction review as a normal workflow: review an extraction against its source on one review surface, check the benchmark gold, and compare two pipelines. Measuring review value (#1616) moved to "Extraction you can trust on real documents". GitHub milestone 14.

Reached 2026-12-01.

- \[x\] Review against the source: add missed elements, accept with an edited class, rejection reasons, timing (#1609-#1614)
- \[x\] Gold check and write-gold work end to end
- \[x\] Compare two pipelines (#1615)
- \[x\] One review surface at /app/proposals/$id (#1635) |
| status        | completed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |

#### Relationships

| Type        | Related Element                         | Predicate       | Direction |
| ----------- | --------------------------------------- | --------------- | --------- |
| intra-layer | `product.feature.compare-two-pipelines` | `scheduled-for` | inbound   |
| intra-layer | `product.feature.gold-mode`             | `scheduled-for` | inbound   |
| intra-layer | `product.feature.proposal-review-page`  | `scheduled-for` | inbound   |

### Security gaps closed {#security-gaps-closed}

**ID**: `product.milestone.security-gaps-closed`

**Type**: `milestone`

The two known security gaps, treated as requirements to fix rather than accepted risks, are closed.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                          |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | The two known security gaps, treated as requirements to fix rather than accepted risks, are closed.

Reached 2026-11-24.

- \[x\] No LAN exposure through the Vite dev server (#1655, PR #1686)
- \[x\] URL sources guarded against SSRF, checked at connect time and against path traversal (#1656, PR #1690) |
| status        | completed                                                                                                                                                                                                                                                                                                      |

### Client Maintainer {#client-maintainer}

**ID**: `product.persona.client-maintainer`

**Type**: `persona`

Maintainer of a client project (DR, House) who sends plans through an agent and lands decisions in the client repo.

#### Attributes

| Name        | Value     |
| ----------- | --------- |
| category    | secondary |
| proficiency | expert    |

#### Relationships

| Type        | Related Element                                           | Predicate    | Direction |
| ----------- | --------------------------------------------------------- | ------------ | --------- |
| inter-layer | `business.businessrole.client-lander`                     | `references` | outbound  |
| inter-layer | `motivation.stakeholder.documentation-robotics-project`   | `references` | outbound  |
| inter-layer | `motivation.stakeholder.house-project`                    | `references` | outbound  |
| intra-layer | `product.feature.approval-policy`                         | `serves`     | inbound   |
| intra-layer | `product.feature.check-drift`                             | `serves`     | inbound   |
| intra-layer | `product.feature.export-bundle`                           | `serves`     | inbound   |
| intra-layer | `product.feature.mcp-integration-settings`                | `serves`     | inbound   |
| intra-layer | `product.feature.owl-skos-and-graph-ml-import-and-export` | `serves`     | inbound   |
| intra-layer | `product.feature.proposal-document`                       | `serves`     | inbound   |
| intra-layer | `product.feature.reversal-proposals`                      | `serves`     | inbound   |
| intra-layer | `product.userworkflow.adjudicate-a-client-plan`           | `serves`     | inbound   |
| intra-layer | `product.userworkflow.connect-an-agent`                   | `serves`     | inbound   |

### Ontology Curator {#ontology-curator}

**ID**: `product.persona.ontology-curator`

**Type**: `persona`

Expert who designs schemas, writes taxonomy visions and adjudicates proposals; works locally, often alongside Claude Code.

#### Attributes

| Name        | Value   |
| ----------- | ------- |
| category    | primary |
| proficiency | expert  |

#### Relationships

| Type        | Related Element                                                      | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `business.businessrole.reviewer`                                     | `references` | outbound  |
| inter-layer | `motivation.stakeholder.desktop-application-user`                    | `references` | outbound  |
| inter-layer | `motivation.stakeholder.ontology-owner-and-reviewer`                 | `references` | outbound  |
| intra-layer | `product.feature.advocate-concerns-become-claims`                    | `serves`     | inbound   |
| intra-layer | `product.feature.advocate-hit-rate`                                  | `serves`     | inbound   |
| intra-layer | `product.feature.advocate-opinions-in-review`                        | `serves`     | inbound   |
| intra-layer | `product.feature.advocates-page`                                     | `serves`     | inbound   |
| intra-layer | `product.feature.apply-failures-point-to-the-fix`                    | `serves`     | inbound   |
| intra-layer | `product.feature.capture-the-why-in-review`                          | `serves`     | inbound   |
| intra-layer | `product.feature.change-history-and-sync`                            | `serves`     | inbound   |
| intra-layer | `product.feature.chat-panel`                                         | `serves`     | inbound   |
| intra-layer | `product.feature.check-drift`                                        | `serves`     | inbound   |
| intra-layer | `product.feature.claim-history`                                      | `serves`     | inbound   |
| intra-layer | `product.feature.claims-from-conversations`                          | `serves`     | inbound   |
| intra-layer | `product.feature.claims-page`                                        | `serves`     | inbound   |
| intra-layer | `product.feature.compare-two-pipelines`                              | `serves`     | inbound   |
| intra-layer | `product.feature.configuration-settings`                             | `serves`     | inbound   |
| intra-layer | `product.feature.dataset-selector`                                   | `serves`     | inbound   |
| intra-layer | `product.feature.demo-dataset-loader`                                | `serves`     | inbound   |
| intra-layer | `product.feature.extraction-pre-review`                              | `serves`     | inbound   |
| intra-layer | `product.feature.fix-blocked-rules-from-review`                      | `serves`     | inbound   |
| intra-layer | `product.feature.fix-rules-on-the-owning-taxonomy`                   | `serves`     | inbound   |
| intra-layer | `product.feature.from-scratch-baseline-review`                       | `serves`     | inbound   |
| intra-layer | `product.feature.gold-mode`                                          | `serves`     | inbound   |
| intra-layer | `product.feature.graph-view`                                         | `serves`     | inbound   |
| intra-layer | `product.feature.inline-suggesters-in-drawers`                       | `serves`     | inbound   |
| intra-layer | `product.feature.installable-desktop-app`                            | `serves`     | inbound   |
| intra-layer | `product.feature.mapping-pages`                                      | `serves`     | inbound   |
| intra-layer | `product.feature.mapping-rule-replacement-suggestions`               | `serves`     | inbound   |
| intra-layer | `product.feature.mapping-rules-at-risk`                              | `serves`     | inbound   |
| intra-layer | `product.feature.mcp-integration-settings`                           | `serves`     | inbound   |
| intra-layer | `product.feature.pending-changes-on-entity-pages`                    | `serves`     | inbound   |
| intra-layer | `product.feature.pipeline-run-wizard`                                | `serves`     | inbound   |
| intra-layer | `product.feature.proposal-queue-and-detail`                          | `serves`     | inbound   |
| intra-layer | `product.feature.proposal-review-page`                               | `serves`     | inbound   |
| intra-layer | `product.feature.proposal-review-splits-its-reasons-into-claims`     | `serves`     | inbound   |
| intra-layer | `product.feature.proposals-resolve-claims`                           | `serves`     | inbound   |
| intra-layer | `product.feature.propose-mapping-rule-changes`                       | `serves`     | inbound   |
| intra-layer | `product.feature.reference-sources-and-grounding-workflows`          | `serves`     | inbound   |
| intra-layer | `product.feature.reversal-proposals`                                 | `serves`     | inbound   |
| intra-layer | `product.feature.review-value`                                       | `serves`     | inbound   |
| intra-layer | `product.feature.run-cost-and-stage-progress`                        | `serves`     | inbound   |
| intra-layer | `product.feature.runs-page`                                          | `serves`     | inbound   |
| intra-layer | `product.feature.schema-and-data-pages`                              | `serves`     | inbound   |
| intra-layer | `product.feature.source-citations-on-entity-pages`                   | `serves`     | inbound   |
| intra-layer | `product.feature.sources-page-and-extract-flow`                      | `serves`     | inbound   |
| intra-layer | `product.feature.suggested-mapping-rule-fixes`                       | `serves`     | inbound   |
| intra-layer | `product.feature.system-health-and-background-tasks`                 | `serves`     | inbound   |
| intra-layer | `product.feature.warn-before-proposing-a-delete`                     | `serves`     | inbound   |
| intra-layer | `product.feature.warn-before-removing-an-attribute-or-allowed-value` | `serves`     | inbound   |
| intra-layer | `product.userworkflow.adjudicate-a-client-plan`                      | `serves`     | inbound   |
| intra-layer | `product.userworkflow.check-benchmark-gold-workflow`                 | `serves`     | inbound   |
| intra-layer | `product.userworkflow.connect-an-agent`                              | `serves`     | inbound   |
| intra-layer | `product.userworkflow.extract-a-document-into-a-dataset`             | `serves`     | inbound   |
| intra-layer | `product.userworkflow.review-and-decide-a-proposal`                  | `serves`     | inbound   |

### Agent Access over MCP {#agent-access-over-mcp}

**ID**: `product.softwarecapability.agent-access-over-mcp`

**Type**: `softwarecapability`

MCP tools and resources behind a bearer token, from the same registry the chat uses.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                                  | Predicate   | Direction |
| ----------- | ---------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.chat-tool`                       | `realizes`  | inbound   |
| inter-layer | `business.businessfunction.semantic-search`                      | `realizes`  | outbound  |
| inter-layer | `motivation.requirement.mcp-requires-a-bearer-token-on-loopback` | `satisfies` | outbound  |
| inter-layer | `motivation.goal.agents-ground-on-the-curated-model`             | `supports`  | outbound  |
| intra-layer | `product.feature.claims-from-conversations`                      | `realizes`  | inbound   |
| intra-layer | `product.feature.mcp-integration-settings`                       | `realizes`  | inbound   |

### Chat Assistant {#chat-assistant}

**ID**: `product.softwarecapability.chat-assistant`

**Type**: `softwarecapability`

In-app agent over the same tools; drafts proposals as cards.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `application.applicationservice.chat-service`        | `realizes` | inbound   |
| inter-layer | `application.applicationservice.chat-settings`       | `realizes` | inbound   |
| inter-layer | `application.applicationservice.workspace-context`   | `realizes` | inbound   |
| inter-layer | `business.businessfunction.semantic-search`          | `realizes` | outbound  |
| inter-layer | `motivation.goal.agents-ground-on-the-curated-model` | `supports` | outbound  |
| intra-layer | `product.feature.chat-panel`                         | `realizes` | inbound   |

### Claims Triage {#claims-triage}

**ID**: `product.softwarecapability.claims-triage`

**Type**: `softwarecapability`

Notes to atomic claims, decision-model triage and reviewer verdicts.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                                  | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `application.applicationservice.claim-repository`                | `realizes` | inbound   |
| inter-layer | `application.applicationservice.claim-service`                   | `realizes` | inbound   |
| inter-layer | `motivation.goal.ontology-workbench-for-client-projects`         | `supports` | outbound  |
| intra-layer | `product.feature.advocate-concerns-become-claims`                | `realizes` | inbound   |
| intra-layer | `product.feature.advocate-hit-rate`                              | `realizes` | inbound   |
| intra-layer | `product.feature.claim-history`                                  | `realizes` | inbound   |
| intra-layer | `product.feature.claims-from-conversations`                      | `realizes` | inbound   |
| intra-layer | `product.feature.claims-page`                                    | `realizes` | inbound   |
| intra-layer | `product.feature.import-claims-file`                             | `realizes` | inbound   |
| intra-layer | `product.feature.proposal-review-splits-its-reasons-into-claims` | `realizes` | inbound   |
| intra-layer | `product.feature.proposals-resolve-claims`                       | `realizes` | inbound   |

### Client Interchange {#client-interchange}

**ID**: `product.softwarecapability.client-interchange`

**Type**: `softwarecapability`

Bundle import and export, DR reflection plans, drift checks, decisions, spec changes and landing records.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                                                           | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.bundle-import-service`                                    | `realizes`  | inbound   |
| inter-layer | `application.applicationservice.import-run-service`                                       | `realizes`  | inbound   |
| inter-layer | `application.applicationservice.sssom-export-service`                                     | `realizes`  | inbound   |
| inter-layer | `motivation.requirement.bundle-import-records-its-source-revision`                        | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.bundle-renames-re-import-as-updates`                              | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client` | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                 | `satisfies` | outbound  |
| inter-layer | `motivation.goal.ontology-workbench-for-client-projects`                                  | `supports`  | outbound  |
| intra-layer | `product.feature.check-drift`                                                             | `realizes`  | inbound   |
| intra-layer | `product.feature.export-bundle`                                                           | `realizes`  | inbound   |
| intra-layer | `product.feature.owl-skos-and-graph-ml-import-and-export`                                 | `realizes`  | inbound   |
| intra-layer | `product.feature.proposal-document`                                                       | `realizes`  | inbound   |

### Decision Models {#decision-models}

**ID**: `product.softwarecapability.decision-models`

**Type**: `softwarecapability`

Choice, score and yes/no probabilities through a port (clef on Workers AI, with an LLM fallback).

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                        | Predicate  | Direction |
| ----------- | ------------------------------------------------------ | ---------- | --------- |
| inter-layer | `application.applicationservice.decision-models`       | `realizes` | inbound   |
| inter-layer | `motivation.goal.trustworthy-extraction-into-datasets` | `supports` | outbound  |
| intra-layer | `product.feature.claims-page`                          | `realizes` | inbound   |

### Desktop Application Packaging {#desktop-application-packaging}

**ID**: `product.softwarecapability.desktop-application-packaging`

**Type**: `softwarecapability`

Context Studio packaged as an installable Tauri desktop app (/app): a shell, a bundled Python runtime, the server, the UI and the embedding model, built into an ad-hoc signed app and DMG.

#### Attributes

| Name   | Value   |
| ------ | ------- |
| status | planned |

#### Relationships

| Type        | Related Element                                            | Predicate  | Direction |
| ----------- | ---------------------------------------------------------- | ---------- | --------- |
| inter-layer | `motivation.goal.packaged-desktop-application`             | `supports` | outbound  |
| inter-layer | `technology.technologyservice.desktop-application-runtime` | `realizes` | inbound   |
| intra-layer | `product.feature.installable-desktop-app`                  | `realizes` | inbound   |

### Extraction Benchmarking {#extraction-benchmarking}

**ID**: `product.softwarecapability.extraction-benchmarking`

**Type**: `softwarecapability`

Benchmark replay, gold check and write-back (the gold itself, then the recorded runs' spurious items), and comparing two pipelines' proposals.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                                      | Predicate   | Direction |
| ----------- | -------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.proposals-record-their-pipeline-and-version` | `satisfies` | outbound  |
| inter-layer | `motivation.goal.every-decision-becomes-data`                        | `supports`  | outbound  |
| intra-layer | `product.feature.compare-two-pipelines`                              | `realizes`  | inbound   |
| intra-layer | `product.feature.from-scratch-baseline-review`                       | `realizes`  | inbound   |
| intra-layer | `product.feature.gold-mode`                                          | `realizes`  | inbound   |
| intra-layer | `product.feature.review-value`                                       | `realizes`  | inbound   |

### Graph Exploration {#graph-exploration}

**ID**: `product.softwarecapability.graph-exploration`

**Type**: `softwarecapability`

Layered and clustered layouts, focus, metrics, path finding and SPARQL over the ontology graph.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                          | Predicate  | Direction |
| ----------- | -------------------------------------------------------- | ---------- | --------- |
| inter-layer | `application.applicationservice.graph-analysis-service`  | `realizes` | inbound   |
| inter-layer | `motivation.goal.ontology-workbench-for-client-projects` | `supports` | outbound  |
| intra-layer | `product.feature.graph-view`                             | `realizes` | inbound   |

### Pipeline Configuration and Selection {#pipeline-configuration-and-selection}

**ID**: `product.softwarecapability.pipeline-configuration-and-selection`

**Type**: `softwarecapability`

Pipeline types, implementations and configurations; registry defaults; runs and their audit.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                             | Predicate   | Direction |
| ----------- | ----------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.pipeline-registry`          | `realizes`  | inbound   |
| inter-layer | `application.applicationservice.pipeline-run-repository`    | `realizes`  | inbound   |
| inter-layer | `application.applicationservice.pipeline-selection-service` | `realizes`  | inbound   |
| inter-layer | `motivation.requirement.one-way-to-select-a-pipeline`       | `satisfies` | outbound  |
| inter-layer | `motivation.goal.trustworthy-extraction-into-datasets`      | `supports`  | outbound  |
| intra-layer | `product.feature.pipeline-run-wizard`                       | `realizes`  | inbound   |
| intra-layer | `product.feature.run-cost-and-stage-progress`               | `realizes`  | inbound   |
| intra-layer | `product.feature.runs-page`                                 | `realizes`  | inbound   |

### Proposal Review and Apply {#proposal-review-and-apply}

**ID**: `product.softwarecapability.proposal-review-and-apply`

**Type**: `softwarecapability`

Tiered review, edit-then-accept, reject with reason, apply, revert and gold recording.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                                             | Predicate   | Direction |
| ----------- | --------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.proposal-service`                           | `realizes`  | inbound   |
| inter-layer | `application.applicationservice.revert-service`                             | `realizes`  | inbound   |
| inter-layer | `motivation.requirement.breaking-changes-never-auto-apply`                  | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.every-applied-proposal-is-revertible`               | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal` | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.reason-codes-for-every-reject`                      | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.reversal-is-decided-like-any-proposal`              | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.reversed-proposal-status`                           | `satisfies` | outbound  |
| inter-layer | `motivation.goal.one-review-surface`                                        | `supports`  | outbound  |
| inter-layer | `motivation.goal.ontology-workbench-for-client-projects`                    | `supports`  | outbound  |
| intra-layer | `product.feature.advocate-opinions-in-review`                               | `realizes`  | inbound   |
| intra-layer | `product.feature.apply-failures-point-to-the-fix`                           | `realizes`  | inbound   |
| intra-layer | `product.feature.approval-policy`                                           | `realizes`  | inbound   |
| intra-layer | `product.feature.capture-the-why-in-review`                                 | `realizes`  | inbound   |
| intra-layer | `product.feature.compare-two-pipelines`                                     | `realizes`  | inbound   |
| intra-layer | `product.feature.fix-blocked-rules-from-review`                             | `realizes`  | inbound   |
| intra-layer | `product.feature.fix-rules-on-the-owning-taxonomy`                          | `realizes`  | inbound   |
| intra-layer | `product.feature.mapping-pages`                                             | `realizes`  | inbound   |
| intra-layer | `product.feature.mapping-rule-replacement-suggestions`                      | `realizes`  | inbound   |
| intra-layer | `product.feature.mapping-rules-at-risk`                                     | `realizes`  | inbound   |
| intra-layer | `product.feature.pending-changes-on-entity-pages`                           | `realizes`  | inbound   |
| intra-layer | `product.feature.proposal-queue-and-detail`                                 | `realizes`  | inbound   |
| intra-layer | `product.feature.proposal-review-page`                                      | `realizes`  | inbound   |
| intra-layer | `product.feature.proposals-resolve-claims`                                  | `realizes`  | inbound   |
| intra-layer | `product.feature.propose-mapping-rule-changes`                              | `realizes`  | inbound   |
| intra-layer | `product.feature.reversal-proposals`                                        | `realizes`  | inbound   |
| intra-layer | `product.feature.suggested-mapping-rule-fixes`                              | `realizes`  | inbound   |
| intra-layer | `product.feature.warn-before-proposing-a-delete`                            | `realizes`  | inbound   |
| intra-layer | `product.feature.warn-before-removing-an-attribute-or-allowed-value`        | `realizes`  | inbound   |

### Reference Grounding {#reference-grounding}

**ID**: `product.softwarecapability.reference-grounding`

**Type**: `softwarecapability`

ConceptNet, DBpedia, Wikidata and schema.org lookups through the caching proxy, used by refinement pipelines and suggesters.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| inter-layer | `application.applicationservice.grounding-adapter-port`     | `realizes` | inbound   |
| inter-layer | `application.applicationservice.reference-source`           | `realizes` | inbound   |
| inter-layer | `business.businessfunction.schema-refinement`               | `realizes` | outbound  |
| inter-layer | `motivation.goal.ontology-workbench-for-client-projects`    | `supports` | outbound  |
| intra-layer | `product.feature.inline-suggesters-in-drawers`              | `realizes` | inbound   |
| intra-layer | `product.feature.reference-sources-and-grounding-workflows` | `realizes` | inbound   |

### Schema and Data Curation {#schema-and-data-curation}

**ID**: `product.softwarecapability.schema-and-data-curation`

**Type**: `softwarecapability`

Taxonomies, concept schemes, classes, relationship types, datasets, individuals and their provenance.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                            | Predicate   | Direction |
| ----------- | ---------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.ontology-service`          | `realizes`  | inbound   |
| inter-layer | `motivation.requirement.individuals-belong-to-one-dataset` | `satisfies` | outbound  |
| inter-layer | `motivation.goal.ontology-workbench-for-client-projects`   | `supports`  | outbound  |
| intra-layer | `product.feature.dataset-selector`                         | `realizes`  | inbound   |
| intra-layer | `product.feature.demo-dataset-loader`                      | `realizes`  | inbound   |
| intra-layer | `product.feature.schema-and-data-pages`                    | `realizes`  | inbound   |

### Source Extraction {#source-extraction}

**ID**: `product.softwarecapability.source-extraction`

**Type**: `softwarecapability`

Files, web pages and text turned into proposals of cited individuals and relationships.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                                 | Predicate   | Direction |
| ----------- | --------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.extraction-repository`          | `realizes`  | inbound   |
| inter-layer | `application.applicationservice.extraction-run-repository`      | `realizes`  | inbound   |
| inter-layer | `application.applicationservice.extraction-service`             | `realizes`  | inbound   |
| inter-layer | `application.applicationservice.source-extraction-service`      | `realizes`  | inbound   |
| inter-layer | `application.applicationservice.source-file-store`              | `realizes`  | inbound   |
| inter-layer | `application.applicationservice.source-reader`                  | `realizes`  | inbound   |
| inter-layer | `application.applicationservice.source-run-reader`              | `realizes`  | inbound   |
| inter-layer | `motivation.requirement.extracted-facts-cite-their-source`      | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.relationships-limited-to-allowed-types` | `satisfies` | outbound  |
| inter-layer | `motivation.goal.trustworthy-extraction-into-datasets`          | `supports`  | outbound  |
| intra-layer | `product.feature.extraction-pre-review`                         | `realizes`  | inbound   |
| intra-layer | `product.feature.source-citations-on-entity-pages`              | `realizes`  | inbound   |
| intra-layer | `product.feature.sources-page-and-extract-flow`                 | `realizes`  | inbound   |

### Workspace Administration {#workspace-administration}

**ID**: `product.softwarecapability.workspace-administration`

**Type**: `softwarecapability`

Configuration sections, system and service health, statistics and background tasks for the local workspace.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                                 | Predicate   | Direction |
| ----------- | --------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.admin-service`                  | `realizes`  | inbound   |
| inter-layer | `application.applicationservice.configuration-store`            | `realizes`  | inbound   |
| inter-layer | `application.applicationservice.metrics-collector`              | `realizes`  | inbound   |
| inter-layer | `motivation.requirement.secrets-stay-in-the-configuration-file` | `satisfies` | outbound  |
| inter-layer | `motivation.goal.safe-local-first-workspace`                    | `supports`  | outbound  |
| intra-layer | `product.feature.configuration-settings`                        | `realizes`  | inbound   |
| intra-layer | `product.feature.system-health-and-background-tasks`            | `realizes`  | inbound   |

### Workspace Sync {#workspace-sync}

**ID**: `product.softwarecapability.workspace-sync`

**Type**: `softwarecapability`

Optional push and pull of change events to S3 or DuckDB/Parquet.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | delivered |

#### Relationships

| Type        | Related Element                                          | Predicate  | Direction |
| ----------- | -------------------------------------------------------- | ---------- | --------- |
| inter-layer | `application.applicationservice.sync-target`             | `realizes` | inbound   |
| inter-layer | `application.applicationservice.versioning-service`      | `realizes` | inbound   |
| inter-layer | `motivation.goal.ontology-workbench-for-client-projects` | `supports` | outbound  |
| intra-layer | `product.feature.change-history-and-sync`                | `realizes` | inbound   |

### Adjudicate a Client Plan {#adjudicate-a-client-plan}

**ID**: `product.userworkflow.adjudicate-a-client-plan`

**Type**: `userworkflow`

A client's plan arrives as a proposal, the curator reviews it, and the client reads the decisions and lands them.

#### Attributes

| Name       | Value   |
| ---------- | ------- |
| complexity | complex |

#### Relationships

| Type        | Related Element                                                    | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------ | ---------- | --------- |
| inter-layer | `motivation.outcome.client-changes-land-without-hand-edited-specs` | `delivers` | outbound  |
| inter-layer | `business.businessprocess.client-round-trip`                       | `realizes` | outbound  |
| intra-layer | `product.workflowstep.check-drift-against-the-client-spec`         | `composes` | outbound  |
| intra-layer | `product.workflowstep.client-lands-the-decisions`                  | `composes` | outbound  |
| intra-layer | `product.workflowstep.receive-the-client-plan`                     | `composes` | outbound  |
| intra-layer | `product.workflowstep.review-the-client-plan`                      | `composes` | outbound  |
| intra-layer | `product.persona.client-maintainer`                                | `serves`   | outbound  |
| intra-layer | `product.persona.ontology-curator`                                 | `serves`   | outbound  |

### Check Benchmark Gold Workflow {#check-benchmark-gold-workflow}

**ID**: `product.userworkflow.check-benchmark-gold-workflow`

**Type**: `userworkflow`

Open a gold-check proposal in gold mode, judge it on the Review page and write the gold back; then check the recorded runs' spurious items against the checked gold the same way.

#### Attributes

| Name       | Value    |
| ---------- | -------- |
| complexity | moderate |

#### Relationships

| Type        | Related Element                                                  | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `motivation.outcome.extraction-proposals-worth-a-reviewers-time` | `delivers` | outbound  |
| inter-layer | `business.businessprocess.check-benchmark-gold`                  | `realizes` | outbound  |
| intra-layer | `product.workflowstep.check-the-spurious-candidates`             | `composes` | outbound  |
| intra-layer | `product.workflowstep.judge-the-gold-candidates`                 | `composes` | outbound  |
| intra-layer | `product.workflowstep.open-the-gold-check`                       | `composes` | outbound  |
| intra-layer | `product.workflowstep.write-the-gold-back`                       | `composes` | outbound  |
| intra-layer | `product.persona.ontology-curator`                               | `serves`   | outbound  |

### Connect an Agent {#connect-an-agent}

**ID**: `product.userworkflow.connect-an-agent`

**Type**: `userworkflow`

Copy the token and command from Settings, run claude mcp add, and ask the agent about the model.

#### Attributes

| Name       | Value  |
| ---------- | ------ |
| complexity | simple |

#### Relationships

| Type        | Related Element                                        | Predicate  | Direction |
| ----------- | ------------------------------------------------------ | ---------- | --------- |
| inter-layer | `motivation.outcome.agents-use-the-curated-vocabulary` | `delivers` | outbound  |
| intra-layer | `product.workflowstep.ask-the-agent-about-the-model`   | `composes` | outbound  |
| intra-layer | `product.workflowstep.copy-the-mcp-command`            | `composes` | outbound  |
| intra-layer | `product.persona.client-maintainer`                    | `serves`   | outbound  |
| intra-layer | `product.persona.ontology-curator`                     | `serves`   | outbound  |

### Extract a Document into a Dataset {#extract-a-document-into-a-dataset}

**ID**: `product.userworkflow.extract-a-document-into-a-dataset`

**Type**: `userworkflow`

Add a source, extract it into a dataset, review the proposal and see the citations.

#### Attributes

| Name       | Value    |
| ---------- | -------- |
| complexity | moderate |

#### Relationships

| Type        | Related Element                                                  | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `motivation.outcome.extraction-proposals-worth-a-reviewers-time` | `delivers` | outbound  |
| inter-layer | `business.businessprocess.extract-a-source-into-a-dataset`       | `realizes` | outbound  |
| intra-layer | `product.workflowstep.add-a-source`                              | `composes` | outbound  |
| intra-layer | `product.workflowstep.extract-into-a-dataset`                    | `composes` | outbound  |
| intra-layer | `product.workflowstep.review-the-extraction-proposal`            | `composes` | outbound  |
| intra-layer | `product.workflowstep.see-the-citations`                         | `composes` | outbound  |
| intra-layer | `product.persona.ontology-curator`                               | `serves`   | outbound  |

### Review and Decide a Proposal {#review-and-decide-a-proposal}

**ID**: `product.userworkflow.review-and-decide-a-proposal`

**Type**: `userworkflow`

Open a proposal, clear the mechanical tier by threshold, judge the rest, apply, and revert if needed.

#### Attributes

| Name       | Value    |
| ---------- | -------- |
| complexity | moderate |

#### Relationships

| Type        | Related Element                                                               | Predicate  | Direction |
| ----------- | ----------------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `motivation.outcome.curated-domain-ontology`                                  | `delivers` | outbound  |
| inter-layer | `motivation.outcome.every-reason-given-in-review-is-kept-judged-and-measured` | `delivers` | outbound  |
| inter-layer | `business.businessprocess.adjudicate-a-proposal`                              | `realizes` | outbound  |
| intra-layer | `product.workflowstep.apply-the-decisions`                                    | `composes` | outbound  |
| intra-layer | `product.workflowstep.clear-mechanical-operations-by-threshold`               | `composes` | outbound  |
| intra-layer | `product.workflowstep.judge-the-remaining-operations`                         | `composes` | outbound  |
| intra-layer | `product.workflowstep.open-the-proposal-from-the-queue`                       | `composes` | outbound  |
| intra-layer | `product.workflowstep.revert-an-applied-proposal`                             | `composes` | outbound  |
| intra-layer | `product.persona.ontology-curator`                                            | `serves`   | outbound  |

### Add a Source {#add-a-source}

**ID**: `product.workflowstep.add-a-source`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                       |
| -------- | ----------------------------------------------------------- |
| action   | Upload a file, paste text or give a URL on the Sources page |
| outcome  | The source is stored and readable                           |
| sequence | 1                                                           |

#### Relationships

| Type        | Related Element                                          | Predicate  | Direction |
| ----------- | -------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.extract-a-document-into-a-dataset` | `composes` | inbound   |
| intra-layer | `product.workflowstep.extract-into-a-dataset`            | `flows-to` | outbound  |
| intra-layer | `product.feature.sources-page-and-extract-flow`          | `uses`     | outbound  |

### Apply the Decisions {#apply-the-decisions}

**ID**: `product.workflowstep.apply-the-decisions`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                              |
| -------- | ---------------------------------- |
| action   | Apply the accepted operations      |
| outcome  | Change events and gold are written |
| sequence | 4                                  |

#### Relationships

| Type        | Related Element                                       | Predicate  | Direction |
| ----------- | ----------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.review-and-decide-a-proposal`   | `composes` | inbound   |
| intra-layer | `product.workflowstep.revert-an-applied-proposal`     | `flows-to` | outbound  |
| intra-layer | `product.feature.proposal-queue-and-detail`           | `uses`     | outbound  |
| intra-layer | `product.workflowstep.judge-the-remaining-operations` | `flows-to` | inbound   |

### Ask the Agent About the Model {#ask-the-agent-about-the-model}

**ID**: `product.workflowstep.ask-the-agent-about-the-model`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                   |
| -------- | ------------------------------------------------------- |
| action   | Ask the connected agent about classes and relationships |
| outcome  | The agent answers in the model's vocabulary             |
| sequence | 2                                                       |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.connect-an-agent`     | `composes` | inbound   |
| intra-layer | `product.feature.mcp-integration-settings`  | `uses`     | outbound  |
| intra-layer | `product.workflowstep.copy-the-mcp-command` | `flows-to` | inbound   |

### Check Drift Against the Client Spec {#check-drift-against-the-client-spec}

**ID**: `product.workflowstep.check-drift-against-the-client-spec`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                        |
| -------- | ------------------------------------------------------------ |
| action   | Compare the mirrored taxonomy with the client's spec on disk |
| optional | true                                                         |
| outcome  | Any difference becomes a proposal                            |
| sequence | 3                                                            |

#### Relationships

| Type        | Related Element                                   | Predicate  | Direction |
| ----------- | ------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.adjudicate-a-client-plan`   | `composes` | inbound   |
| intra-layer | `product.workflowstep.client-lands-the-decisions` | `flows-to` | outbound  |
| intra-layer | `product.feature.check-drift`                     | `uses`     | outbound  |
| intra-layer | `product.workflowstep.review-the-client-plan`     | `flows-to` | inbound   |

### Check the Spurious Candidates {#check-the-spurious-candidates}

**ID**: `product.workflowstep.check-the-spurious-candidates`

**Type**: `workflowstep`

extraction_benchmark.py check --spurious proposes, in the document's gold-check dataset, what 2+ recorded runs (--min-runs) extract that matches nothing in gold, each with its earliest passage, run count and near-match gold elements; the reviewer accepts it (a new gold element), accepts it as a near match (its title becomes an alias) or rejects it (excluded), and write-gold writes the verdicts back.

#### Attributes

| Name     | Value                                                                                                  |
| -------- | ------------------------------------------------------------------------------------------------------ |
| action   | Propose the recorded runs' spurious items in the gold check, judge them and write them back            |
| outcome  | Gold holds what the runs found and it missed, the names it lacked as aliases, and the rest as excluded |
| sequence | 4                                                                                                      |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.check-benchmark-gold-workflow` | `composes` | inbound   |
| intra-layer | `product.workflowstep.write-the-gold-back`           | `flows-to` | inbound   |

### Clear Mechanical Operations by Threshold {#clear-mechanical-operations-by-threshold}

**ID**: `product.workflowstep.clear-mechanical-operations-by-threshold`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                              |
| -------- | ------------------------------------------------------------------ |
| action   | Accept the mechanical tier in bulk above the probability threshold |
| outcome  | Only judgment rows remain                                          |
| sequence | 2                                                                  |

#### Relationships

| Type        | Related Element                                         | Predicate  | Direction |
| ----------- | ------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.review-and-decide-a-proposal`     | `composes` | inbound   |
| intra-layer | `product.workflowstep.judge-the-remaining-operations`   | `flows-to` | outbound  |
| intra-layer | `product.feature.proposal-review-page`                  | `uses`     | outbound  |
| intra-layer | `product.workflowstep.open-the-proposal-from-the-queue` | `flows-to` | inbound   |

### Client Lands the Decisions {#client-lands-the-decisions}

**ID**: `product.workflowstep.client-lands-the-decisions`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                                                 |
| -------- | ------------------------------------------------------------------------------------- |
| action   | The client reads decisions and spec changes, lands them and marks the proposal landed |
| outcome  | The proposal shows where it landed                                                    |
| sequence | 4                                                                                     |

#### Relationships

| Type        | Related Element                                            | Predicate  | Direction |
| ----------- | ---------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.adjudicate-a-client-plan`            | `composes` | inbound   |
| intra-layer | `product.workflowstep.check-drift-against-the-client-spec` | `flows-to` | inbound   |
| intra-layer | `product.feature.proposal-queue-and-detail`                | `uses`     | outbound  |

### Copy the MCP Command {#copy-the-mcp-command}

**ID**: `product.workflowstep.copy-the-mcp-command`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                                     |
| -------- | ------------------------------------------------------------------------- |
| action   | Copy the token and the claude mcp add command from Settings, Integrations |
| outcome  | The agent can be registered                                               |
| sequence | 1                                                                         |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.connect-an-agent`              | `composes` | inbound   |
| intra-layer | `product.workflowstep.ask-the-agent-about-the-model` | `flows-to` | outbound  |
| intra-layer | `product.feature.mcp-integration-settings`           | `uses`     | outbound  |

### Extract into a Dataset {#extract-into-a-dataset}

**ID**: `product.workflowstep.extract-into-a-dataset`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                 |
| -------- | ----------------------------------------------------- |
| action   | Pick a dataset and configuration and start extraction |
| outcome  | One proposal of cited candidates                      |
| sequence | 2                                                     |

#### Relationships

| Type        | Related Element                                          | Predicate  | Direction |
| ----------- | -------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.extract-a-document-into-a-dataset` | `composes` | inbound   |
| intra-layer | `product.workflowstep.add-a-source`                      | `flows-to` | inbound   |
| intra-layer | `product.workflowstep.review-the-extraction-proposal`    | `flows-to` | outbound  |
| intra-layer | `product.feature.sources-page-and-extract-flow`          | `uses`     | outbound  |

### Judge the Gold Candidates {#judge-the-gold-candidates}

**ID**: `product.workflowstep.judge-the-gold-candidates`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                        |
| -------- | ------------------------------------------------------------ |
| action   | Accept, fix or reject each gold candidate on the Review page |
| outcome  | The gold is human-checked                                    |
| sequence | 2                                                            |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.check-benchmark-gold-workflow` | `composes` | inbound   |
| intra-layer | `product.workflowstep.write-the-gold-back`           | `flows-to` | outbound  |
| intra-layer | `product.feature.proposal-review-page`               | `uses`     | outbound  |
| intra-layer | `product.workflowstep.open-the-gold-check`           | `flows-to` | inbound   |

### Judge the Remaining Operations {#judge-the-remaining-operations}

**ID**: `product.workflowstep.judge-the-remaining-operations`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                                     |
| -------- | ------------------------------------------------------------------------- |
| action   | Accept, edit or reject each remaining candidate beside its source passage |
| outcome  | Every operation has a decision                                            |
| sequence | 3                                                                         |

#### Relationships

| Type        | Related Element                                                 | Predicate  | Direction |
| ----------- | --------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.review-and-decide-a-proposal`             | `composes` | inbound   |
| intra-layer | `product.workflowstep.clear-mechanical-operations-by-threshold` | `flows-to` | inbound   |
| intra-layer | `product.workflowstep.apply-the-decisions`                      | `flows-to` | outbound  |
| intra-layer | `product.feature.proposal-review-page`                          | `uses`     | outbound  |

### Open the Gold Check {#open-the-gold-check}

**ID**: `product.workflowstep.open-the-gold-check`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                        |
| -------- | ------------------------------------------------------------ |
| action   | Open a benchmark document's gold-check proposal in gold mode |
| outcome  | Gold candidates are shown beside the document                |
| sequence | 1                                                            |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.check-benchmark-gold-workflow` | `composes` | inbound   |
| intra-layer | `product.workflowstep.judge-the-gold-candidates`     | `flows-to` | outbound  |
| intra-layer | `product.feature.gold-mode`                          | `uses`     | outbound  |

### Open the Proposal from the Queue {#open-the-proposal-from-the-queue}

**ID**: `product.workflowstep.open-the-proposal-from-the-queue`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                        |
| -------- | ------------------------------------------------------------ |
| action   | Open a proposal that needs a decision from the proposal list |
| outcome  | The proposal's operations, tiers and source are shown        |
| sequence | 1                                                            |

#### Relationships

| Type        | Related Element                                                 | Predicate  | Direction |
| ----------- | --------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.review-and-decide-a-proposal`             | `composes` | inbound   |
| intra-layer | `product.workflowstep.clear-mechanical-operations-by-threshold` | `flows-to` | outbound  |
| intra-layer | `product.feature.proposal-queue-and-detail`                     | `uses`     | outbound  |

### Receive the Client Plan {#receive-the-client-plan}

**ID**: `product.workflowstep.receive-the-client-plan`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                           |
| -------- | --------------------------------------------------------------- |
| action   | The client's agent submits a reflection plan or bundle over MCP |
| outcome  | The plan is a proposal in the queue                             |
| sequence | 1                                                               |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.adjudicate-a-client-plan` | `composes` | inbound   |
| intra-layer | `product.workflowstep.review-the-client-plan`   | `flows-to` | outbound  |
| intra-layer | `product.feature.proposal-queue-and-detail`     | `uses`     | outbound  |

### Revert an Applied Proposal {#revert-an-applied-proposal}

**ID**: `product.workflowstep.revert-an-applied-proposal`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                                                                                                            |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| action   | Revert the applied proposal in place while unlanded, after reading conflicts and the edits it would overwrite; once landed, propose its reversal |
| optional | true                                                                                                                                             |
| outcome  | Unlanded: the changes are undone in one transaction. Landed: a linked reversal proposal is opened for review                                     |
| sequence | 5                                                                                                                                                |

#### Relationships

| Type        | Related Element                                     | Predicate  | Direction |
| ----------- | --------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.review-and-decide-a-proposal` | `composes` | inbound   |
| intra-layer | `product.workflowstep.apply-the-decisions`          | `flows-to` | inbound   |
| intra-layer | `product.feature.proposal-queue-and-detail`         | `uses`     | outbound  |
| intra-layer | `product.feature.reversal-proposals`                | `uses`     | outbound  |

### Review the Client Plan {#review-the-client-plan}

**ID**: `product.workflowstep.review-the-client-plan`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                   |
| -------- | --------------------------------------- |
| action   | Review and decide the plan's operations |
| outcome  | Decisions are recorded and applied      |
| sequence | 2                                       |

#### Relationships

| Type        | Related Element                                            | Predicate  | Direction |
| ----------- | ---------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.adjudicate-a-client-plan`            | `composes` | inbound   |
| intra-layer | `product.workflowstep.receive-the-client-plan`             | `flows-to` | inbound   |
| intra-layer | `product.workflowstep.check-drift-against-the-client-spec` | `flows-to` | outbound  |
| intra-layer | `product.feature.proposal-review-page`                     | `uses`     | outbound  |

### Review the Extraction Proposal {#review-the-extraction-proposal}

**ID**: `product.workflowstep.review-the-extraction-proposal`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                              |
| -------- | -------------------------------------------------- |
| action   | Review the candidates on the Review page and apply |
| outcome  | Individuals and relationships land in the dataset  |
| sequence | 3                                                  |

#### Relationships

| Type        | Related Element                                          | Predicate  | Direction |
| ----------- | -------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.extract-a-document-into-a-dataset` | `composes` | inbound   |
| intra-layer | `product.workflowstep.extract-into-a-dataset`            | `flows-to` | inbound   |
| intra-layer | `product.workflowstep.see-the-citations`                 | `flows-to` | outbound  |
| intra-layer | `product.feature.extraction-pre-review`                  | `uses`     | outbound  |
| intra-layer | `product.feature.proposal-review-page`                   | `uses`     | outbound  |

### See the Citations {#see-the-citations}

**ID**: `product.workflowstep.see-the-citations`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                                |
| -------- | ---------------------------------------------------- |
| action   | Open an individual to see its source, page and quote |
| optional | true                                                 |
| outcome  | Each fact is traceable to its passage                |
| sequence | 4                                                    |

#### Relationships

| Type        | Related Element                                          | Predicate  | Direction |
| ----------- | -------------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.extract-a-document-into-a-dataset` | `composes` | inbound   |
| intra-layer | `product.workflowstep.review-the-extraction-proposal`    | `flows-to` | inbound   |
| intra-layer | `product.feature.source-citations-on-entity-pages`       | `uses`     | outbound  |

### Write the Gold Back {#write-the-gold-back}

**ID**: `product.workflowstep.write-the-gold-back`

**Type**: `workflowstep`

#### Attributes

| Name     | Value                                    |
| -------- | ---------------------------------------- |
| action   | Export the gold and replay the benchmark |
| outcome  | Pipelines are re-scored on checked gold  |
| sequence | 3                                        |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| intra-layer | `product.userworkflow.check-benchmark-gold-workflow` | `composes` | inbound   |
| intra-layer | `product.workflowstep.judge-the-gold-candidates`     | `flows-to` | inbound   |
| intra-layer | `product.workflowstep.check-the-spurious-candidates` | `flows-to` | outbound  |
| intra-layer | `product.feature.gold-mode`                          | `uses`     | outbound  |

---

Generated: 2026-12-08T02:01:09.909Z | Model Version: 0.1.0
