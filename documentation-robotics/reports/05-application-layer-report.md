# Application

[← Back to README](../README.md)

Application components, services, and interactions.

## Report Index

- [Layer Introduction](#layer-introduction)
- [Intra-Layer Relationships](#intra-layer-relationships)
- [Inter-Layer Dependencies](#inter-layer-dependencies)
- [Inter-Layer Relationships Table](#inter-layer-relationships-table)
- [Element Reference](#element-reference)

## Layer Introduction

| Metric                    | Count |
| ------------------------- | ----- |
| Elements                  | 240   |
| Intra-Layer Relationships | 541   |
| Inter-Layer Relationships | 632   |
| Inbound Relationships     | 304   |
| Outbound Relationships    | 328   |

**Cross-Layer References**:

- **Upstream layers**: [API](./07-api-layer-report.md), [APM](./12-apm-layer-report.md), [Data Store](./09-data-store-layer-report.md), [Technology](./06-technology-layer-report.md), [Testing](./13-testing-layer-report.md)
- **Downstream layers**: [Business](./02-business-layer-report.md), [Data Model](./08-data-model-layer-report.md), [Data Store](./09-data-store-layer-report.md), [Motivation](./01-motivation-layer-report.md), [Product](./03-product-layer-report.md), [Security](./04-security-layer-report.md)

## Intra-Layer Relationships

*This layer has >30 elements. Summary table shown instead of diagram.*

| Element                                                                     | Type                       | Relationships |
| --------------------------------------------------------------------------- | -------------------------- | ------------- |
| `application.applicationcollaboration.hexagonal-port-adapter-wiring`        | `applicationcollaboration` | 14            |
| `application.applicationcomponent.advocate-chat-tools`                      | `applicationcomponent`     | 6             |
| `application.applicationcomponent.anthropic-chat-model`                     | `applicationcomponent`     | 3             |
| `application.applicationcomponent.anthropic-llm-provider`                   | `applicationcomponent`     | 3             |
| `application.applicationcomponent.background-run-executor`                  | `applicationcomponent`     | 10            |
| `application.applicationcomponent.cached-reference-source`                  | `applicationcomponent`     | 4             |
| `application.applicationcomponent.caching-embedding-service`                | `applicationcomponent`     | 4             |
| `application.applicationcomponent.canon-demo-dataset-loader`                | `applicationcomponent`     | 7             |
| `application.applicationcomponent.cascade-individual-recognizer`            | `applicationcomponent`     | 6             |
| `application.applicationcomponent.change-event-recorder`                    | `applicationcomponent`     | 2             |
| `application.applicationcomponent.claim-chat-tools`                         | `applicationcomponent`     | 4             |
| `application.applicationcomponent.claims-file-importer`                     | `applicationcomponent`     | 4             |
| `application.applicationcomponent.concept-net-reference-source`             | `applicationcomponent`     | 4             |
| `application.applicationcomponent.database-manager`                         | `applicationcomponent`     | 2             |
| `application.applicationcomponent.dbpedia-reference-source`                 | `applicationcomponent`     | 3             |
| `application.applicationcomponent.decision-model-registry`                  | `applicationcomponent`     | 4             |
| `application.applicationcomponent.desktop-shell`                            | `applicationcomponent`     | 2             |
| `application.applicationcomponent.dr-claims-importer`                       | `applicationcomponent`     | 3             |
| `application.applicationcomponent.dr-decisions-exporter`                    | `applicationcomponent`     | 2             |
| `application.applicationcomponent.dr-predicate-rules`                       | `applicationcomponent`     | 3             |
| `application.applicationcomponent.dr-reflection-plan-importer`              | `applicationcomponent`     | 4             |
| `application.applicationcomponent.dr-relationship-rules`                    | `applicationcomponent`     | 3             |
| `application.applicationcomponent.dr-spec-changes-exporter`                 | `applicationcomponent`     | 4             |
| `application.applicationcomponent.dr-spec-drift-planner`                    | `applicationcomponent`     | 4             |
| `application.applicationcomponent.dr-spec-reader`                           | `applicationcomponent`     | 2             |
| `application.applicationcomponent.duck-db-sync-adapter`                     | `applicationcomponent`     | 3             |
| `application.applicationcomponent.graph-ml-interchange-adapter`             | `applicationcomponent`     | 3             |
| `application.applicationcomponent.grounding-adapter`                        | `applicationcomponent`     | 8             |
| `application.applicationcomponent.html-reader`                              | `applicationcomponent`     | 2             |
| `application.applicationcomponent.http-page-fetcher`                        | `applicationcomponent`     | 2             |
| `application.applicationcomponent.in-process-event-publisher`               | `applicationcomponent`     | 2             |
| `application.applicationcomponent.interchange-chat-tools`                   | `applicationcomponent`     | 9             |
| `application.applicationcomponent.json-file-config-store`                   | `applicationcomponent`     | 2             |
| `application.applicationcomponent.litmus-chat-tools`                        | `applicationcomponent`     | 3             |
| `application.applicationcomponent.llm-decision-model`                       | `applicationcomponent`     | 4             |
| `application.applicationcomponent.llm-provider-router`                      | `applicationcomponent`     | 13            |
| `application.applicationcomponent.local-reference-repository`               | `applicationcomponent`     | 1             |
| `application.applicationcomponent.local-server`                             | `applicationcomponent`     | 7             |
| `application.applicationcomponent.local-source-file-store`                  | `applicationcomponent`     | 2             |
| `application.applicationcomponent.markdown-reader`                          | `applicationcomponent`     | 2             |
| `application.applicationcomponent.mcp-server`                               | `applicationcomponent`     | 12            |
| `application.applicationcomponent.network-x-graph-engine-adapter`           | `applicationcomponent`     | 4             |
| `application.applicationcomponent.no-op-sync-adapter`                       | `applicationcomponent`     | 2             |
| `application.applicationcomponent.ontology-chat-tools`                      | `applicationcomponent`     | 6             |
| `application.applicationcomponent.ontology-workspace-context`               | `applicationcomponent`     | 4             |
| `application.applicationcomponent.open-ai-llm-provider`                     | `applicationcomponent`     | 3             |
| `application.applicationcomponent.open-router-chat-model`                   | `applicationcomponent`     | 4             |
| `application.applicationcomponent.open-router-llm-provider`                 | `applicationcomponent`     | 4             |
| `application.applicationcomponent.owl-interchange-adapter`                  | `applicationcomponent`     | 3             |
| `application.applicationcomponent.pdf-text-reader`                          | `applicationcomponent`     | 2             |
| `application.applicationcomponent.pipeline-orchestrator-factory`            | `applicationcomponent`     | 6             |
| `application.applicationcomponent.plain-text-reader`                        | `applicationcomponent`     | 2             |
| `application.applicationcomponent.proposal-chat-tools`                      | `applicationcomponent`     | 8             |
| `application.applicationcomponent.proposal-document-scripts`                | `applicationcomponent`     | 2             |
| `application.applicationcomponent.rdflib-query-engine-adapter`              | `applicationcomponent`     | 2             |
| `application.applicationcomponent.request-guard`                            | `applicationcomponent`     | 2             |
| `application.applicationcomponent.run-chat-tools`                           | `applicationcomponent`     | 3             |
| `application.applicationcomponent.s3-sync-adapter`                          | `applicationcomponent`     | 3             |
| `application.applicationcomponent.schema-org-reference-source`              | `applicationcomponent`     | 3             |
| `application.applicationcomponent.sentence-transformer-embedding-adapter`   | `applicationcomponent`     | 4             |
| `application.applicationcomponent.sklearn-clusterer`                        | `applicationcomponent`     | 2             |
| `application.applicationcomponent.skos-interchange-adapter`                 | `applicationcomponent`     | 3             |
| `application.applicationcomponent.source-chat-tools`                        | `applicationcomponent`     | 3             |
| `application.applicationcomponent.spa-cy-nlp-processor`                     | `applicationcomponent`     | 3             |
| `application.applicationcomponent.sqlite-advocate-repository`               | `applicationcomponent`     | 1             |
| `application.applicationcomponent.sqlite-approval-policy-repository`        | `applicationcomponent`     | 2             |
| `application.applicationcomponent.sqlite-batch-repository`                  | `applicationcomponent`     | 3             |
| `application.applicationcomponent.sqlite-change-proposal-repository`        | `applicationcomponent`     | 2             |
| `application.applicationcomponent.sqlite-change-repository`                 | `applicationcomponent`     | 3             |
| `application.applicationcomponent.sqlite-claim-repository`                  | `applicationcomponent`     | 2             |
| `application.applicationcomponent.sqlite-conversation-repository`           | `applicationcomponent`     | 2             |
| `application.applicationcomponent.sqlite-entity-source-repository`          | `applicationcomponent`     | 2             |
| `application.applicationcomponent.sqlite-extraction-repository`             | `applicationcomponent`     | 2             |
| `application.applicationcomponent.sqlite-extraction-run-repository`         | `applicationcomponent`     | 1             |
| `application.applicationcomponent.sqlite-individual-vector-index`           | `applicationcomponent`     | 4             |
| `application.applicationcomponent.sqlite-interchange-repository`            | `applicationcomponent`     | 2             |
| `application.applicationcomponent.sqlite-litmus-repository`                 | `applicationcomponent`     | 1             |
| `application.applicationcomponent.sqlite-ontology-repository`               | `applicationcomponent`     | 2             |
| `application.applicationcomponent.sqlite-pipeline-configuration-repository` | `applicationcomponent`     | 1             |
| `application.applicationcomponent.sqlite-pipeline-repository`               | `applicationcomponent`     | 5             |
| `application.applicationcomponent.sqlite-schema-vector-index`               | `applicationcomponent`     | 4             |
| `application.applicationcomponent.sqlite-source-repository`                 | `applicationcomponent`     | 2             |
| `application.applicationcomponent.sqlite-transaction-scope`                 | `applicationcomponent`     | 2             |
| `application.applicationcomponent.system-metrics-collector-adapter`         | `applicationcomponent`     | 5             |
| `application.applicationcomponent.telemetry-lifecycle`                      | `applicationcomponent`     | 1             |
| `application.applicationcomponent.ui-static-route`                          | `applicationcomponent`     | 2             |
| `application.applicationcomponent.wikidata-reference-source`                | `applicationcomponent`     | 3             |
| `application.applicationcomponent.workers-ai-decision-model`                | `applicationcomponent`     | 2             |
| `application.applicationevent.extraction-completed-event`                   | `applicationevent`         | 1             |
| `application.applicationevent.graph-invalidated-event`                      | `applicationevent`         | 1             |
| `application.applicationevent.ontology-changed-event`                       | `applicationevent`         | 1             |
| `application.applicationevent.sync-completed-event`                         | `applicationevent`         | 1             |
| `application.applicationfunction.advocate-hit-rate`                         | `applicationfunction`      | 3             |
| `application.applicationfunction.advocate-lookup-tools`                     | `applicationfunction`      | 2             |
| `application.applicationfunction.anchored-text-edits`                       | `applicationfunction`      | 2             |
| `application.applicationfunction.boilerplate-section-skip`                  | `applicationfunction`      | 1             |
| `application.applicationfunction.claim-ref-resolution`                      | `applicationfunction`      | 4             |
| `application.applicationfunction.definition-enrichment`                     | `applicationfunction`      | 4             |
| `application.applicationfunction.domain-import-check`                       | `applicationfunction`      | 0             |
| `application.applicationfunction.embedding-generation`                      | `applicationfunction`      | 2             |
| `application.applicationfunction.evidence-pack-building`                    | `applicationfunction`      | 5             |
| `application.applicationfunction.fix-on-the-owning-taxonomy`                | `applicationfunction`      | 3             |
| `application.applicationfunction.grounding-scoring`                         | `applicationfunction`      | 2             |
| `application.applicationfunction.in-use-inspection`                         | `applicationfunction`      | 3             |
| `application.applicationfunction.individual-extraction-apply`               | `applicationfunction`      | 3             |
| `application.applicationfunction.individual-pre-review`                     | `applicationfunction`      | 7             |
| `application.applicationfunction.llm-provider-routing`                      | `applicationfunction`      | 1             |
| `application.applicationfunction.mapping-check`                             | `applicationfunction`      | 2             |
| `application.applicationfunction.mapping-in-use-check`                      | `applicationfunction`      | 6             |
| `application.applicationfunction.mapping-rule-choices`                      | `applicationfunction`      | 0             |
| `application.applicationfunction.mapping-rule-effect`                       | `applicationfunction`      | 2             |
| `application.applicationfunction.mapping-rule-fix-suggestions`              | `applicationfunction`      | 5             |
| `application.applicationfunction.mapping-rule-replacement-candidates`       | `applicationfunction`      | 4             |
| `application.applicationfunction.mapping-rules-at-risk`                     | `applicationfunction`      | 2             |
| `application.applicationfunction.network-metrics-function`                  | `applicationfunction`      | 2             |
| `application.applicationfunction.proposal-amendment`                        | `applicationfunction`      | 2             |
| `application.applicationfunction.proposal-document-export`                  | `applicationfunction`      | 3             |
| `application.applicationfunction.proposal-document-import`                  | `applicationfunction`      | 4             |
| `application.applicationfunction.proposal-linking`                          | `applicationfunction`      | 3             |
| `application.applicationfunction.proposal-withdrawal`                       | `applicationfunction`      | 3             |
| `application.applicationfunction.reversal-planning`                         | `applicationfunction`      | 2             |
| `application.applicationfunction.revert-preview`                            | `applicationfunction`      | 3             |
| `application.applicationfunction.schema-connection-refinement-apply`        | `applicationfunction`      | 2             |
| `application.applicationfunction.schema-definition-refinement-apply`        | `applicationfunction`      | 2             |
| `application.applicationfunction.schema-extraction-apply`                   | `applicationfunction`      | 2             |
| `application.applicationfunction.schema-grounding-apply`                    | `applicationfunction`      | 2             |
| `application.applicationfunction.schema-neighborhood-traversal`             | `applicationfunction`      | 6             |
| `application.applicationfunction.sparql-query-function`                     | `applicationfunction`      | 2             |
| `application.applicationfunction.spec-changes-for-a-proposal`               | `applicationfunction`      | 1             |
| `application.applicationfunction.split-witness`                             | `applicationfunction`      | 2             |
| `application.applicationfunction.staged-mapping-fixes-apply-first`          | `applicationfunction`      | 3             |
| `application.applicationfunction.tool-loop`                                 | `applicationfunction`      | 4             |
| `application.applicationinteraction.domain-event-publication`               | `applicationinteraction`   | 1             |
| `application.applicationinteraction.external-reference-enrichment`          | `applicationinteraction`   | 1             |
| `application.applicationinteraction.llm-provider-request`                   | `applicationinteraction`   | 1             |
| `application.applicationinterface.mcp-interface`                            | `applicationinterface`     | 1             |
| `application.applicationinterface.rest-api-interface`                       | `applicationinterface`     | 2             |
| `application.applicationprocess.advocate-review-pipeline`                   | `applicationprocess`       | 12            |
| `application.applicationprocess.alembic-migration-runner`                   | `applicationprocess`       | 2             |
| `application.applicationprocess.background-task-executor`                   | `applicationprocess`       | 6             |
| `application.applicationprocess.claim-triage-pipeline`                      | `applicationprocess`       | 8             |
| `application.applicationprocess.find-then-type-individual-extraction`       | `applicationprocess`       | 3             |
| `application.applicationprocess.individual-extraction-pipeline`             | `applicationprocess`       | 6             |
| `application.applicationprocess.litmus-drafting-pipeline`                   | `applicationprocess`       | 7             |
| `application.applicationprocess.local-server-lifecycle`                     | `applicationprocess`       | 2             |
| `application.applicationprocess.local-server-start-up`                      | `applicationprocess`       | 4             |
| `application.applicationprocess.no-op-pipeline`                             | `applicationprocess`       | 3             |
| `application.applicationprocess.notes-to-claims-pipeline`                   | `applicationprocess`       | 9             |
| `application.applicationprocess.open-individual-extraction`                 | `applicationprocess`       | 8             |
| `application.applicationprocess.open-schema-extraction`                     | `applicationprocess`       | 8             |
| `application.applicationprocess.reference-data-import-process`              | `applicationprocess`       | 1             |
| `application.applicationprocess.schema-connection-refinement-pipeline`      | `applicationprocess`       | 4             |
| `application.applicationprocess.schema-definition-refinement-pipeline`      | `applicationprocess`       | 6             |
| `application.applicationprocess.schema-extraction-pipeline`                 | `applicationprocess`       | 5             |
| `application.applicationprocess.schema-node-grounding-pipeline`             | `applicationprocess`       | 7             |
| `application.applicationprocess.schema-relationship-reflection-pipeline`    | `applicationprocess`       | 7             |
| `application.applicationprocess.single-call-individual-extraction`          | `applicationprocess`       | 5             |
| `application.applicationservice.admin-service`                              | `applicationservice`       | 4             |
| `application.applicationservice.advocate-service`                           | `applicationservice`       | 6             |
| `application.applicationservice.approval-policy-repository`                 | `applicationservice`       | 3             |
| `application.applicationservice.approval-policy-service`                    | `applicationservice`       | 3             |
| `application.applicationservice.batch-repository`                           | `applicationservice`       | 2             |
| `application.applicationservice.batch-run-repository`                       | `applicationservice`       | 2             |
| `application.applicationservice.bundle-export-service`                      | `applicationservice`       | 1             |
| `application.applicationservice.bundle-import-service`                      | `applicationservice`       | 3             |
| `application.applicationservice.change-proposal-repository`                 | `applicationservice`       | 3             |
| `application.applicationservice.change-record-port`                         | `applicationservice`       | 2             |
| `application.applicationservice.change-repository`                          | `applicationservice`       | 7             |
| `application.applicationservice.chat-model`                                 | `applicationservice`       | 6             |
| `application.applicationservice.chat-service`                               | `applicationservice`       | 17            |
| `application.applicationservice.chat-settings`                              | `applicationservice`       | 2             |
| `application.applicationservice.chat-tool`                                  | `applicationservice`       | 12            |
| `application.applicationservice.claim-repository`                           | `applicationservice`       | 2             |
| `application.applicationservice.claim-service`                              | `applicationservice`       | 14            |
| `application.applicationservice.claim-triage-categories`                    | `applicationservice`       | 3             |
| `application.applicationservice.clustering-port`                            | `applicationservice`       | 3             |
| `application.applicationservice.configuration-store`                        | `applicationservice`       | 3             |
| `application.applicationservice.conversation-repository`                    | `applicationservice`       | 2             |
| `application.applicationservice.decision-model`                             | `applicationservice`       | 6             |
| `application.applicationservice.decision-models`                            | `applicationservice`       | 3             |
| `application.applicationservice.demo-dataset-loader`                        | `applicationservice`       | 2             |
| `application.applicationservice.demo-dataset-service`                       | `applicationservice`       | 2             |
| `application.applicationservice.drift-import-service`                       | `applicationservice`       | 4             |
| `application.applicationservice.drift-planner`                              | `applicationservice`       | 2             |
| `application.applicationservice.embedding-service`                          | `applicationservice`       | 11            |
| `application.applicationservice.entity-source-repository`                   | `applicationservice`       | 2             |
| `application.applicationservice.extraction-port`                            | `applicationservice`       | 4             |
| `application.applicationservice.extraction-repository`                      | `applicationservice`       | 2             |
| `application.applicationservice.extraction-run-repository`                  | `applicationservice`       | 2             |
| `application.applicationservice.extraction-service`                         | `applicationservice`       | 32            |
| `application.applicationservice.extraction-usage-repository`                | `applicationservice`       | 1             |
| `application.applicationservice.from-scratch-review-service`                | `applicationservice`       | 3             |
| `application.applicationservice.graph-analysis-service`                     | `applicationservice`       | 11            |
| `application.applicationservice.graph-engine`                               | `applicationservice`       | 2             |
| `application.applicationservice.grounding-adapter-port`                     | `applicationservice`       | 2             |
| `application.applicationservice.health-checkable-embedding`                 | `applicationservice`       | 3             |
| `application.applicationservice.health-checkable-llm`                       | `applicationservice`       | 2             |
| `application.applicationservice.health-checkable-nlp`                       | `applicationservice`       | 2             |
| `application.applicationservice.import-run-service`                         | `applicationservice`       | 9             |
| `application.applicationservice.individual-recognizer`                      | `applicationservice`       | 3             |
| `application.applicationservice.individual-vector-index`                    | `applicationservice`       | 6             |
| `application.applicationservice.litmus-advice`                              | `applicationservice`       | 3             |
| `application.applicationservice.litmus-measurement`                         | `applicationservice`       | 3             |
| `application.applicationservice.litmus-service`                             | `applicationservice`       | 7             |
| `application.applicationservice.llmprovider`                                | `applicationservice`       | 22            |
| `application.applicationservice.metrics-collector`                          | `applicationservice`       | 3             |
| `application.applicationservice.nlpprocessor`                               | `applicationservice`       | 4             |
| `application.applicationservice.ontology-deserializer`                      | `applicationservice`       | 3             |
| `application.applicationservice.ontology-repository`                        | `applicationservice`       | 46            |
| `application.applicationservice.ontology-serializer`                        | `applicationservice`       | 3             |
| `application.applicationservice.ontology-service`                           | `applicationservice`       | 25            |
| `application.applicationservice.opinion-service`                            | `applicationservice`       | 1             |
| `application.applicationservice.page-fetcher`                               | `applicationservice`       | 2             |
| `application.applicationservice.pipeline-registry`                          | `applicationservice`       | 1             |
| `application.applicationservice.pipeline-run-repository`                    | `applicationservice`       | 3             |
| `application.applicationservice.pipeline-run-status-writer`                 | `applicationservice`       | 15            |
| `application.applicationservice.pipeline-run-submitter`                     | `applicationservice`       | 2             |
| `application.applicationservice.pipeline-selection-service`                 | `applicationservice`       | 26            |
| `application.applicationservice.proposal-apply-rules`                       | `applicationservice`       | 3             |
| `application.applicationservice.proposal-comparison-service`                | `applicationservice`       | 2             |
| `application.applicationservice.proposal-service`                           | `applicationservice`       | 52            |
| `application.applicationservice.reference-source`                           | `applicationservice`       | 6             |
| `application.applicationservice.revert-service`                             | `applicationservice`       | 6             |
| `application.applicationservice.review-value-service`                       | `applicationservice`       | 2             |
| `application.applicationservice.review-why-service`                         | `applicationservice`       | 2             |
| `application.applicationservice.schema-vector-index`                        | `applicationservice`       | 6             |
| `application.applicationservice.semantic-query-engine`                      | `applicationservice`       | 2             |
| `application.applicationservice.source-extraction-service`                  | `applicationservice`       | 15            |
| `application.applicationservice.source-file-store`                          | `applicationservice`       | 2             |
| `application.applicationservice.source-reader`                              | `applicationservice`       | 5             |
| `application.applicationservice.source-repository`                          | `applicationservice`       | 5             |
| `application.applicationservice.source-run-reader`                          | `applicationservice`       | 2             |
| `application.applicationservice.source-service`                             | `applicationservice`       | 12            |
| `application.applicationservice.sssom-export-service`                       | `applicationservice`       | 1             |
| `application.applicationservice.sync-target`                                | `applicationservice`       | 4             |
| `application.applicationservice.transaction-scope`                          | `applicationservice`       | 5             |
| `application.applicationservice.versioning-service`                         | `applicationservice`       | 11            |
| `application.applicationservice.workspace-context`                          | `applicationservice`       | 2             |
| `application.dataobject.dr-spec-demo-bundles`                               | `dataobject`               | 1             |
| `application.dataobject.starter-advocates`                                  | `dataobject`               | 1             |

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
  api --> application
  apm --> application
  application --> business
  application --> data_model
  application --> data_store
  application --> motivation
  application --> product
  application --> security
  data_store --> application
  technology --> application
  testing --> application
  class application current
```

## Inter-Layer Relationships Table

| Relationship ID                                                        | Source Node                                                                           | Dest Node                                                                                    | Dest Layer    | Predicate    | Cardinality  | Strength |
| ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- | ------------- | ------------ | ------------ | -------- |
| `api.operation.references.application.applicationservice`              | `api.operation.accept-rest-of-comparison`                                             | `application.applicationservice.proposal-comparison-service`                                 | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.add-parent-class-to-individual`                                        | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.add-proposal-operations`                                               | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.add-source`                                                            | `application.applicationservice.source-service`                                              | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.agree-with-claim`                                                      | `application.applicationservice.claim-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.amend-proposal`                                                        | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.analyze-text`                                                          | `application.applicationservice.extraction-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.apply-pipeline-run`                                                    | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.apply-proposal`                                                        | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.ask-advocates`                                                         | `application.applicationservice.advocate-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.build-graph`                                                           | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.cancel-batch-runs`                                                     | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.cancel-pipeline-run`                                                   | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.check-cycle`                                                           | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.realizes.application.applicationfunction`               | `api.operation.check-mapping`                                                         | `application.applicationfunction.mapping-check`                                              | `application` | `realizes`   | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.clear-claim-verdict`                                                   | `application.applicationservice.claim-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.clear-proposal-landed`                                                 | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.compare-proposals`                                                     | `application.applicationservice.proposal-comparison-service`                                 | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-advocate`                                                       | `application.applicationservice.advocate-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-attribute-definition`                                           | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-batch`                                                          | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-class`                                                          | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-concept-scheme`                                                 | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-conversation`                                                   | `application.applicationservice.chat-service`                                                | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-dataset`                                                        | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-grounding-workflow`                                             | `application.applicationservice.extraction-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-individual`                                                     | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-pipeline-configuration`                                         | `application.applicationservice.pipeline-registry`                                           | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-property-definition`                                            | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-proposal`                                                       | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-relationship`                                                   | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.create-taxonomy`                                                       | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.decide-comparison-pair`                                                | `application.applicationservice.proposal-comparison-service`                                 | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.delete-attribute-definition`                                           | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.delete-class`                                                          | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.delete-concept-scheme`                                                 | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.delete-conversation`                                                   | `application.applicationservice.chat-service`                                                | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.delete-dataset`                                                        | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.delete-grounding-workflow`                                             | `application.applicationservice.extraction-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.delete-individual`                                                     | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.delete-pipeline-configuration`                                         | `application.applicationservice.pipeline-registry`                                           | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.delete-property-definition`                                            | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.delete-relationship`                                                   | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.delete-taxonomy`                                                       | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.dr-spec-drift`                                                         | `application.applicationservice.drift-import-service`                                        | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.enqueue-batch-runs`                                                    | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.enrich-from-references`                                                | `application.applicationservice.extraction-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.execute-pipeline`                                                      | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.execute-sparql`                                                        | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.export-bundle`                                                         | `application.applicationservice.bundle-export-service`                                       | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.export-claims`                                                         | `application.applicationservice.claim-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.export-gold`                                                           | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.export-mapping-sssom`                                                  | `application.applicationservice.sssom-export-service`                                        | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.export-ontology`                                                       | `application.applicationservice.import-run-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.extract-entities`                                                      | `application.applicationservice.extraction-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.extract-source`                                                        | `application.applicationservice.source-extraction-service`                                   | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-advocate`                                                          | `application.applicationservice.advocate-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-all-paths`                                                         | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-approval-policy`                                                   | `application.applicationservice.approval-policy-service`                                     | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-attribute-definition`                                              | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-background-task`                                                   | `application.applicationservice.admin-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-batch`                                                             | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-centrality`                                                        | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-change-history-all`                                                | `application.applicationservice.versioning-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-change-history-by-entity`                                          | `application.applicationservice.versioning-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-chat-status`                                                       | `application.applicationservice.chat-service`                                                | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-claim-categories`                                                  | `application.applicationservice.claim-triage-categories`                                     | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-claim`                                                             | `application.applicationservice.claim-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-class`                                                             | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-class-sources`                                                     | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-communities`                                                       | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-concept-scheme`                                                    | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-configuration`                                                     | `application.applicationservice.admin-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-conversation`                                                      | `application.applicationservice.chat-service`                                                | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-database-health`                                                   | `application.applicationservice.admin-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-degree-distribution`                                               | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-embedding-health`                                                  | `application.applicationservice.admin-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-graph-metrics`                                                     | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-graph-view`                                                        | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-grounding-workflow`                                                | `application.applicationservice.extraction-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-import-run`                                                        | `application.applicationservice.import-run-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-individual-extraction-candidates`                                  | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-individual-inherited-properties`                                   | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-individual`                                                        | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-individual-sources`                                                | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-litmus-test`                                                       | `application.applicationservice.litmus-service`                                              | `application` | `references` | many-to-many | medium   |
| `api.operation.realizes.application.applicationfunction`               | `api.operation.get-mapping-choices`                                                   | `application.applicationfunction.mapping-rule-choices`                                       | `application` | `realizes`   | many-to-many | medium   |
| `api.operation.realizes.application.applicationfunction`               | `api.operation.get-mapping-rules-at-risk`                                             | `application.applicationfunction.mapping-rules-at-risk`                                      | `application` | `realizes`   | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-mcp-connection-details`                                            | `application.applicationservice.admin-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-neighbors`                                                         | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-nlp-health`                                                        | `application.applicationservice.admin-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-panel`                                                             | `application.applicationservice.advocate-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-pipeline-candidates-generic`                                       | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-pipeline-configuration`                                            | `application.applicationservice.pipeline-registry`                                           | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-pipeline-executions`                                               | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-pipeline-run-change-events`                                        | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-pipeline-run`                                                      | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-property-definition`                                               | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-proposal-decisions`                                                | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.realizes.application.applicationfunction`               | `api.operation.get-proposal-document`                                                 | `application.applicationfunction.proposal-document-export`                                   | `application` | `realizes`   | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-proposal-document`                                                 | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-proposal`                                                          | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-publish-diff-stats`                                                | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-rdf-triple-count`                                                  | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-rdf-triples`                                                       | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-reference-relations`                                               | `application.applicationservice.extraction-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-reference-status`                                                  | `application.applicationservice.extraction-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-relationship`                                                      | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-relationship-sources`                                              | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-review-value`                                                      | `application.applicationservice.review-value-service`                                        | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-run-change-events`                                                 | `application.applicationservice.import-run-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-schema-extraction-candidates`                                      | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-schema-grounding-candidates`                                       | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-schema-refinement-candidates`                                      | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-scheme-class-counts`                                               | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-service-metrics`                                                   | `application.applicationservice.admin-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-shortest-path`                                                     | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-source`                                                            | `application.applicationservice.source-service`                                              | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-source-text`                                                       | `application.applicationservice.source-service`                                              | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-stats-trends`                                                      | `application.applicationservice.admin-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-subgraph-by-depth`                                                 | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-subgraph`                                                          | `application.applicationservice.graph-analysis-service`                                      | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-sync-status`                                                       | `application.applicationservice.versioning-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-system-health`                                                     | `application.applicationservice.admin-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-tasks-health`                                                      | `application.applicationservice.admin-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-taxonomy`                                                          | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.get-taxonomy-scheme-counts`                                            | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.import-bundle`                                                         | `application.applicationservice.bundle-import-service`                                       | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.import-ontology`                                                       | `application.applicationservice.import-run-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.realizes.application.applicationfunction`               | `api.operation.import-proposal-document`                                              | `application.applicationfunction.proposal-document-import`                                   | `application` | `realizes`   | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.import-proposal-document`                                              | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-advocates`                                                        | `application.applicationservice.advocate-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-background-tasks`                                                 | `application.applicationservice.admin-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-claims`                                                           | `application.applicationservice.claim-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-class-attribute-definitions`                                      | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-classes`                                                          | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-concept-schemes`                                                  | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-conversations`                                                    | `application.applicationservice.chat-service`                                                | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-datasets`                                                         | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-demo-datasets`                                                    | `application.applicationservice.demo-dataset-service`                                        | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-edge-attributes`                                                  | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-gold`                                                             | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-grounding-workflows`                                              | `application.applicationservice.extraction-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-implementations`                                                  | `application.applicationservice.pipeline-registry`                                           | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-import-runs`                                                      | `application.applicationservice.import-run-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-individuals`                                                      | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-litmus-tests`                                                     | `application.applicationservice.litmus-service`                                              | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-pipeline-configurations`                                          | `application.applicationservice.pipeline-registry`                                           | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-pipeline-types`                                                   | `application.applicationservice.pipeline-registry`                                           | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-predicates-by-ids`                                                | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-property-definitions`                                             | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-proposal-opinions`                                                | `application.applicationservice.advocate-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-proposals`                                                        | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-relationships`                                                    | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-sources`                                                          | `application.applicationservice.source-service`                                              | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-taxonomies`                                                       | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-taxonomy-classes`                                                 | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-taxonomy-predicates`                                              | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.list-workflow-runs`                                                    | `application.applicationservice.extraction-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.load-demo-dataset`                                                     | `application.applicationservice.demo-dataset-service`                                        | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.mark-proposal-landed`                                                  | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.uses.application.applicationinterface`                  | `api.operation.mcp-endpoint`                                                          | `application.applicationinterface.mcp-interface`                                             | `application` | `uses`       | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.measure-litmus-test`                                                   | `application.applicationservice.litmus-measurement`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.move-class`                                                            | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.realizes.application.applicationfunction`               | `api.operation.preview-revert`                                                        | `application.applicationfunction.revert-preview`                                             | `application` | `realizes`   | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.preview-revert`                                                        | `application.applicationservice.revert-service`                                              | `application` | `references` | many-to-many | medium   |
| `api.operation.realizes.application.applicationfunction`               | `api.operation.propose-reversal`                                                      | `application.applicationfunction.reversal-planning`                                          | `application` | `realizes`   | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.propose-reversal`                                                      | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.propose-review-why`                                                    | `application.applicationservice.review-why-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.propose-rule-fixes`                                                    | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.publish-taxonomy`                                                      | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.pull-changes`                                                          | `application.applicationservice.versioning-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.push-changes`                                                          | `application.applicationservice.versioning-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.reject-proposal`                                                       | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.remove-parent-class-from-individual`                                   | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.remove-source`                                                         | `application.applicationservice.source-service`                                              | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.reopen-operations`                                                     | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.reorder-individual-classes`                                            | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.reset-configuration`                                                   | `application.applicationservice.admin-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.resume-batch-runs`                                                     | `application.applicationservice.pipeline-selection-service`                                  | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.retire-advocate`                                                       | `application.applicationservice.advocate-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.revert-pipeline-run`                                                   | `application.applicationservice.revert-service`                                              | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.revert-proposal`                                                       | `application.applicationservice.revert-service`                                              | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.run-grounding-workflow`                                                | `application.applicationservice.extraction-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.search-references`                                                     | `application.applicationservice.extraction-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.send-message`                                                          | `application.applicationservice.chat-service`                                                | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.set-approval-policy`                                                   | `application.applicationservice.approval-policy-service`                                     | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.set-claim-verdict`                                                     | `application.applicationservice.claim-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.set-panel`                                                             | `application.applicationservice.advocate-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.split-individual`                                                      | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.start-from-scratch-review`                                             | `application.applicationservice.from-scratch-review-service`                                 | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.submit-claims`                                                         | `application.applicationservice.claim-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.update-advocate`                                                       | `application.applicationservice.advocate-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.update-attribute-definition`                                           | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.update-class`                                                          | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.update-concept-scheme`                                                 | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.update-configuration-section`                                          | `application.applicationservice.admin-service`                                               | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.update-grounding-workflow`                                             | `application.applicationservice.extraction-service`                                          | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.update-individual`                                                     | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.update-pipeline-configuration`                                         | `application.applicationservice.pipeline-registry`                                           | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.update-property-definition`                                            | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.update-taxonomy`                                                       | `application.applicationservice.ontology-service`                                            | `application` | `references` | many-to-many | medium   |
| `api.operation.references.application.applicationservice`              | `api.operation.withdraw-proposal`                                                     | `application.applicationservice.proposal-service`                                            | `application` | `references` | many-to-many | medium   |
| `apm.span.monitors.application.applicationcomponent`                   | `apm.span.embedding-encode-span`                                                      | `application.applicationcomponent.sentence-transformer-embedding-adapter`                    | `application` | `monitors`   | many-to-many | medium   |
| `apm.span.monitors.application.applicationcomponent`                   | `apm.span.llm-completion-span`                                                        | `application.applicationcomponent.anthropic-llm-provider`                                    | `application` | `monitors`   | many-to-many | medium   |
| `apm.span.monitors.application.applicationcomponent`                   | `apm.span.llm-completion-span`                                                        | `application.applicationcomponent.open-ai-llm-provider`                                      | `application` | `monitors`   | many-to-many | medium   |
| `apm.span.monitors.application.applicationcomponent`                   | `apm.span.nlp-process-span`                                                           | `application.applicationcomponent.spa-cy-nlp-processor`                                      | `application` | `monitors`   | many-to-many | medium   |
| `apm.span.monitors.application.applicationcomponent`                   | `apm.span.sync-span`                                                                  | `application.applicationcomponent.duck-db-sync-adapter`                                      | `application` | `monitors`   | many-to-many | medium   |
| `apm.span.monitors.application.applicationcomponent`                   | `apm.span.sync-span`                                                                  | `application.applicationcomponent.s3-sync-adapter`                                           | `application` | `monitors`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.canon-demo-dataset-loader`                          | `data-model.objectschema.concept-scheme-entity`                                              | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.canon-demo-dataset-loader`                          | `data-model.objectschema.ontology-class-entity`                                              | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.canon-demo-dataset-loader`                          | `data-model.objectschema.property-definition-entity`                                         | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.canon-demo-dataset-loader`                          | `data-model.objectschema.taxonomy-entity`                                                    | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement`    | `application.applicationcomponent.canon-demo-dataset-loader`                          | `motivation.requirement.starter-advocates-ship-as-demo-data`                                 | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement`    | `application.applicationcomponent.claim-chat-tools`                                   | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.claims-file-importer`                               | `data-model.objectschema.claims-file-claim`                                                  | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.claims-file-importer`                               | `data-model.objectschema.claims-file-header`                                                 | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.realizes.security.countermeasure`    | `application.applicationcomponent.database-manager`                                   | `security.countermeasure.parameterized-queries-via-orm`                                      | `security`    | `realizes`   | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement`    | `application.applicationcomponent.dr-spec-changes-exporter`                           | `motivation.requirement.new-classes-can-distinguish-from-each-other-in-one-proposal`         | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement`    | `application.applicationcomponent.dr-spec-changes-exporter`                           | `motivation.requirement.new-classes-can-name-each-other-in-one-proposal`                     | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.duck-db-sync-adapter`                               | `data-model.objectschema.change-event-entity`                                                | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.realizes.security.countermeasure`    | `application.applicationcomponent.http-page-fetcher`                                  | `security.countermeasure.connect-time-address-check-for-url-sources`                         | `security`    | `realizes`   | many-to-many | medium   |
| `application.applicationcomponent.realizes.security.countermeasure`    | `application.applicationcomponent.http-page-fetcher`                                  | `security.countermeasure.source-size-limit`                                                  | `security`    | `realizes`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.json-file-config-store`                             | `data-model.objectschema.app-configuration`                                                  | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.realizes.security.countermeasure`    | `application.applicationcomponent.json-file-config-store`                             | `security.countermeasure.secret-safe-configuration`                                          | `security`    | `realizes`   | many-to-many | medium   |
| `application.applicationcomponent.realizes.security.countermeasure`    | `application.applicationcomponent.mcp-server`                                         | `security.countermeasure.loopback-only-mcp-startup`                                          | `security`    | `realizes`   | many-to-many | medium   |
| `application.applicationcomponent.realizes.security.countermeasure`    | `application.applicationcomponent.mcp-server`                                         | `security.countermeasure.mcp-bearer-token-check`                                             | `security`    | `realizes`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.network-x-graph-engine-adapter`                     | `data-model.objectschema.graph-view`                                                         | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement`    | `application.applicationcomponent.ontology-chat-tools`                                | `motivation.requirement.an-agent-finds-a-predicate-by-name-or-definition`                    | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement`    | `application.applicationcomponent.ontology-chat-tools`                                | `motivation.requirement.an-agent-reads-a-classs-attribute-ids-without-the-whole-class`       | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement`    | `application.applicationcomponent.ontology-chat-tools`                                | `motivation.requirement.list-tools-honour-limit-up-to-their-documented-maximum`              | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.owl-interchange-adapter`                            | `data-model.objectschema.concept-scheme-entity`                                              | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.owl-interchange-adapter`                            | `data-model.objectschema.predicate-entity`                                                   | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement`    | `application.applicationcomponent.owl-interchange-adapter`                            | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement`    | `application.applicationcomponent.proposal-chat-tools`                                | `motivation.requirement.a-proposal-operation-never-drops-a-key-silently`                     | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.rdflib-query-engine-adapter`                        | `data-model.objectschema.concept-scheme-entity`                                              | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.rdflib-query-engine-adapter`                        | `data-model.objectschema.ontology-class-entity`                                              | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.rdflib-query-engine-adapter`                        | `data-model.objectschema.taxonomy-entity`                                                    | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.realizes.security.countermeasure`    | `application.applicationcomponent.request-guard`                                      | `security.countermeasure.origin-and-host-request-guard`                                      | `security`    | `realizes`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.s3-sync-adapter`                                    | `data-model.objectschema.change-event-entity`                                                | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.skos-interchange-adapter`                           | `data-model.objectschema.concept-scheme-entity`                                              | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.realizes.security.countermeasure`    | `application.applicationcomponent.source-chat-tools`                                  | `security.countermeasure.source-path-allowlist`                                              | `security`    | `realizes`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-advocate-repository`                         | `data-model.objectschema.advocate`                                                           | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-advocate-repository`                         | `data-model.objectschema.advocate-opinion`                                                   | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-approval-policy-repository`                  | `data-model.objectschema.approval-policy-entity`                                             | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-approval-policy-repository`                  | `data-store.collection.approval-policies`                                                    | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-batch-repository`                            | `data-model.objectschema.batch-entity`                                                       | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-batch-repository`                            | `data-store.collection.batches`                                                              | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-change-proposal-repository`                  | `data-model.objectschema.proposal`                                                           | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-change-proposal-repository`                  | `data-model.objectschema.proposal-decision-entity`                                           | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-change-proposal-repository`                  | `data-model.objectschema.proposal-entity`                                                    | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-change-proposal-repository`                  | `data-model.objectschema.proposal-filter`                                                    | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-change-proposal-repository`                  | `data-model.objectschema.proposed-operation`                                                 | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-change-proposal-repository`                  | `data-store.collection.proposal-decisions`                                                   | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-change-proposal-repository`                  | `data-store.collection.proposal-operations`                                                  | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-change-proposal-repository`                  | `data-store.collection.proposals-table`                                                      | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-change-repository`                           | `data-model.objectschema.change-event`                                                       | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-change-repository`                           | `data-model.objectschema.change-event-entity`                                                | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-change-repository`                           | `data-store.collection.change-events`                                                        | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-claim-repository`                            | `data-model.objectschema.claim-entity`                                                       | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-claim-repository`                            | `data-model.objectschema.claim-note`                                                         | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-claim-repository`                            | `data-model.objectschema.claim-verdict`                                                      | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-claim-repository`                            | `data-store.collection.claim-notes`                                                          | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-claim-repository`                            | `data-store.collection.claim-verdicts`                                                       | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-claim-repository`                            | `data-store.collection.claims`                                                               | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-conversation-repository`                     | `data-model.objectschema.chat-message-entity`                                                | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-conversation-repository`                     | `data-model.objectschema.conversation-entity`                                                | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-conversation-repository`                     | `data-store.collection.chat-conversations`                                                   | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-conversation-repository`                     | `data-store.collection.chat-messages`                                                        | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-entity-source-repository`                    | `data-model.objectschema.entity-source-entity`                                               | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-entity-source-repository`                    | `data-store.collection.entity-sources`                                                       | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-extraction-repository`                       | `data-model.objectschema.extracted-entity`                                                   | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-extraction-repository`                       | `data-model.objectschema.extraction-result`                                                  | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-extraction-repository`                       | `data-store.collection.extraction-results-table`                                             | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-extraction-repository`                       | `data-store.collection.extraction-runs`                                                      | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-extraction-run-repository`                   | `data-model.objectschema.extraction-run`                                                     | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-extraction-run-repository`                   | `data-store.collection.extraction-runs`                                                      | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-individual-vector-index`                     | `data-store.collection.ontology-entities`                                                    | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-interchange-repository`                      | `data-model.objectschema.import-run`                                                         | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-interchange-repository`                      | `data-model.objectschema.import-run-entity`                                                  | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-interchange-repository`                      | `data-model.objectschema.resolution-record`                                                  | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-interchange-repository`                      | `data-store.collection.batch-runs`                                                           | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-interchange-repository`                      | `data-store.collection.import-runs-table`                                                    | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-litmus-repository`                           | `data-model.objectschema.litmus-test`                                                        | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-litmus-repository`                           | `data-store.collection.litmus-attachments`                                                   | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-litmus-repository`                           | `data-store.collection.litmus-examples`                                                      | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-litmus-repository`                           | `data-store.collection.litmus-tests`                                                         | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-model.objectschema.attribute-definition-entity`                                        | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-model.objectschema.concept-scheme-entity`                                              | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-model.objectschema.dataset-entity`                                                     | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-model.objectschema.individual-class`                                                   | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-model.objectschema.individual-entity`                                                  | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-model.objectschema.ontology-class-entity`                                              | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-model.objectschema.ontology-entity`                                                    | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-model.objectschema.predicate-entity`                                                   | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-model.objectschema.property-definition`                                                | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-model.objectschema.property-definition-entity`                                         | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-model.objectschema.relationship-entity`                                                | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-model.objectschema.taxonomy-entity`                                                    | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-store.collection.attribute-definitions`                                                | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-store.collection.datasets`                                                             | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-store.collection.individual-classes-table`                                             | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-store.collection.ontology-entities`                                                    | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-store.collection.predicates`                                                           | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-store.collection.property-definitions-table`                                           | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-ontology-repository`                         | `data-store.collection.relationships`                                                        | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-pipeline-configuration-repository`           | `data-model.objectschema.pipeline-configuration`                                             | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-pipeline-configuration-repository`           | `data-model.objectschema.pipeline-configuration-entity`                                      | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-pipeline-configuration-repository`           | `data-store.collection.pipeline-configurations-table`                                        | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-pipeline-repository`                         | `data-model.objectschema.pipeline-run-entity`                                                | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-pipeline-repository`                         | `data-store.collection.batch-runs`                                                           | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-pipeline-repository`                         | `data-store.collection.claim-triage-runs`                                                    | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-pipeline-repository`                         | `data-store.collection.individual-extraction-runs`                                           | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-pipeline-repository`                         | `data-store.collection.no-op-runs`                                                           | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-pipeline-repository`                         | `data-store.collection.notes-to-claims-runs`                                                 | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-pipeline-repository`                         | `data-store.collection.pipeline-runs`                                                        | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-pipeline-repository`                         | `data-store.collection.schema-extraction-runs`                                               | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-pipeline-repository`                         | `data-store.collection.schema-node-connection-refinement-runs`                               | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-pipeline-repository`                         | `data-store.collection.schema-node-definition-refinement-runs`                               | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-pipeline-repository`                         | `data-store.collection.schema-node-grounding-runs`                                           | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-pipeline-repository`                         | `data-store.collection.schema-relationship-reflection-runs`                                  | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-schema-vector-index`                         | `data-store.collection.ontology-entities`                                                    | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-model.objectschema`    | `application.applicationcomponent.sqlite-source-repository`                           | `data-model.objectschema.source-entity`                                                      | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationcomponent.accesses.data-store.collection`      | `application.applicationcomponent.sqlite-source-repository`                           | `data-store.collection.sources`                                                              | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.advocate-hit-rate`                                   | `data-model.objectschema.advocate-hit-rate`                                                  | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-store.collection`       | `application.applicationfunction.advocate-hit-rate`                                   | `data-store.collection.claims`                                                               | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.advocate-hit-rate`                                   | `motivation.requirement.agent-claims-stay-apart-from-peoples`                                | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.anchored-text-edits`                                 | `data-model.objectschema.text-edit`                                                          | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.anchored-text-edits`                                 | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`                     | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.anchored-text-edits`                                 | `motivation.requirement.an-anchored-edit-applies-to-the-current-text-or-goes-stale`          | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.boilerplate-section-skip`                            | `motivation.requirement.the-boilerplate-skip-reports-a-language-it-doesnt-support`           | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.realizes.business.businessfunction`   | `application.applicationfunction.definition-enrichment`                               | `business.businessfunction.schema-refinement`                                                | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.domain-import-check`                                 | `motivation.requirement.contexts-depend-on-each-other-only-through-public-contracts`         | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.realizes.business.businessfunction`   | `application.applicationfunction.embedding-generation`                                | `business.businessfunction.semantic-search`                                                  | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationfunction.realizes.business.businessfunction`   | `application.applicationfunction.evidence-pack-building`                              | `business.businessfunction.schema-refinement`                                                | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationfunction.realizes.business.businessfunction`   | `application.applicationfunction.grounding-scoring`                                   | `business.businessfunction.schema-refinement`                                                | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.in-use-inspection`                                   | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.individual-extraction-apply`                         | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.individual-pre-review`                               | `data-model.objectschema.pipeline-configuration-entity`                                      | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.individual-pre-review`                               | `data-model.objectschema.pre-review-verdict`                                                 | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.mapping-rule-choices`                                | `data-model.objectschema.mapping-choices`                                                    | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.mapping-rule-effect`                                 | `data-model.objectschema.rule-effect`                                                        | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.mapping-rule-fix-suggestions`                        | `data-model.objectschema.suggested-fix`                                                      | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.mapping-rules-at-risk`                               | `data-model.objectschema.mapping-rules-at-risk`                                              | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.proposal-amendment`                                  | `data-model.objectschema.operation-amendment`                                                | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.proposal-amendment`                                  | `motivation.requirement.a-proposer-amends-its-open-proposal-in-place`                        | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.proposal-amendment`                                  | `motivation.requirement.an-amended-operation-shows-what-it-replaced`                         | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.proposal-document-export`                            | `motivation.requirement.a-proposal-document-names-distinguish-from-classes-by-identifier`    | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.proposal-document-import`                            | `motivation.requirement.a-proposal-document-names-distinguish-from-classes-by-identifier`    | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.proposal-linking`                                    | `data-model.objectschema.proposal-link`                                                      | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.proposal-linking`                                    | `motivation.requirement.proposals-link-to-each-other-through-one-link-model`                 | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.proposal-withdrawal`                                 | `motivation.requirement.a-proposer-withdraws-its-open-proposal`                              | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.reversal-planning`                                   | `data-model.objectschema.change-event-entity`                                                | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.reversal-planning`                                   | `data-model.objectschema.proposal-entity`                                                    | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.reversal-planning`                                   | `data-model.objectschema.proposed-operation`                                                 | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-store.collection`       | `application.applicationfunction.reversal-planning`                                   | `data-store.collection.change-events`                                                        | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-store.collection`       | `application.applicationfunction.reversal-planning`                                   | `data-store.collection.proposals-table`                                                      | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.reversal-planning`                                   | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.reversal-planning`                                   | `motivation.requirement.reversal-restores-deleted-entities-with-their-ids`                   | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.revert-preview`                                      | `data-model.objectschema.change-event-entity`                                                | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-model.objectschema`     | `application.applicationfunction.revert-preview`                                      | `data-model.objectschema.revert-preview-result`                                              | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.accesses.data-store.collection`       | `application.applicationfunction.revert-preview`                                      | `data-store.collection.change-events`                                                        | `data-store`  | `accesses`   | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.revert-preview`                                      | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`                          | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.realizes.business.businessfunction`   | `application.applicationfunction.schema-connection-refinement-apply`                  | `business.businessfunction.schema-refinement`                                                | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationfunction.realizes.business.businessfunction`   | `application.applicationfunction.schema-definition-refinement-apply`                  | `business.businessfunction.schema-refinement`                                                | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationfunction.realizes.business.businessfunction`   | `application.applicationfunction.schema-extraction-apply`                             | `business.businessfunction.schema-refinement`                                                | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationfunction.realizes.business.businessfunction`   | `application.applicationfunction.schema-grounding-apply`                              | `business.businessfunction.schema-refinement`                                                | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationfunction.realizes.business.businessfunction`   | `application.applicationfunction.schema-neighborhood-traversal`                       | `business.businessfunction.schema-refinement`                                                | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`     | `application.applicationfunction.spec-changes-for-a-proposal`                         | `motivation.requirement.one-unexportable-operation-never-blocks-a-dr-spec-export`            | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationinterface.exposes.security.secureresource`     | `application.applicationinterface.mcp-interface`                                      | `security.secureresource.mcp-endpoint`                                                       | `security`    | `exposes`    | many-to-many | medium   |
| `application.applicationinterface.exposes.security.secureresource`     | `application.applicationinterface.rest-api-interface`                                 | `security.secureresource.local-rest-api`                                                     | `security`    | `exposes`    | many-to-many | medium   |
| `application.applicationprocess.realizes.business.businessprocess`     | `application.applicationprocess.advocate-review-pipeline`                             | `business.businessprocess.ask-the-advocates`                                                 | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationprocess.satisfies.motivation.requirement`      | `application.applicationprocess.advocate-review-pipeline`                             | `motivation.requirement.advocates-advise-and-people-decide`                                  | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationprocess.satisfies.motivation.requirement`      | `application.applicationprocess.advocate-review-pipeline`                             | `motivation.requirement.an-advocate-can-state-its-bar-for-oppose`                            | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationprocess.realizes.business.businessprocess`     | `application.applicationprocess.claim-triage-pipeline`                                | `business.businessprocess.triage-claims`                                                     | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationprocess.realizes.business.businessprocess`     | `application.applicationprocess.find-then-type-individual-extraction`                 | `business.businessprocess.extract-a-source-into-a-dataset`                                   | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationprocess.realizes.business.businessprocess`     | `application.applicationprocess.individual-extraction-pipeline`                       | `business.businessprocess.extract-a-source-into-a-dataset`                                   | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationprocess.accesses.data-model.objectschema`      | `application.applicationprocess.litmus-drafting-pipeline`                             | `data-model.objectschema.operation-draft`                                                    | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationprocess.accesses.data-model.objectschema`      | `application.applicationprocess.litmus-drafting-pipeline`                             | `data-model.objectschema.proposal-decision-entity`                                           | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationprocess.satisfies.motivation.requirement`      | `application.applicationprocess.litmus-drafting-pipeline`                             | `motivation.requirement.a-litmus-test-is-kept-only-when-measured-reliable`                   | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationprocess.satisfies.motivation.requirement`      | `application.applicationprocess.litmus-drafting-pipeline`                             | `motivation.requirement.litmus-tests-change-only-through-proposals`                          | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationprocess.accesses.data-model.objectschema`      | `application.applicationprocess.notes-to-claims-pipeline`                             | `data-model.objectschema.claim-entity`                                                       | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationprocess.accesses.data-model.objectschema`      | `application.applicationprocess.notes-to-claims-pipeline`                             | `data-model.objectschema.claim-note`                                                         | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationprocess.accesses.data-model.objectschema`      | `application.applicationprocess.notes-to-claims-pipeline`                             | `data-model.objectschema.proposal-decision-entity`                                           | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationprocess.realizes.business.businessprocess`     | `application.applicationprocess.notes-to-claims-pipeline`                             | `business.businessprocess.triage-claims`                                                     | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationprocess.satisfies.motivation.requirement`      | `application.applicationprocess.notes-to-claims-pipeline`                             | `motivation.requirement.a-claim-never-loses-a-judgment`                                      | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationprocess.satisfies.motivation.requirement`      | `application.applicationprocess.notes-to-claims-pipeline`                             | `motivation.requirement.agent-claims-stay-apart-from-peoples`                                | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationprocess.realizes.business.businessprocess`     | `application.applicationprocess.open-individual-extraction`                           | `business.businessprocess.extract-a-source-into-a-dataset`                                   | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationprocess.realizes.business.businessprocess`     | `application.applicationprocess.open-schema-extraction`                               | `business.businessprocess.extract-a-source-into-a-dataset`                                   | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationprocess.realizes.business.businessprocess`     | `application.applicationprocess.schema-extraction-pipeline`                           | `business.businessprocess.extract-a-source-into-a-dataset`                                   | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationprocess.realizes.business.businessprocess`     | `application.applicationprocess.single-call-individual-extraction`                    | `business.businessprocess.extract-a-source-into-a-dataset`                                   | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.admin-service`                                        | `product.softwarecapability.workspace-administration`                                        | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.advocate-service`                                     | `data-model.objectschema.advocate`                                                           | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.advocate-service`                                     | `data-model.objectschema.advocate-opinion`                                                   | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.advocate-service`                                     | `product.feature.advocate-hit-rate`                                                          | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.advocate-service`                                     | `motivation.requirement.an-opinion-goes-stale-when-its-operation-changes`                    | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.approval-policy-service`                              | `business.businessservice.proposal-adjudication-service`                                     | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.approval-policy-service`                              | `product.feature.approval-policy`                                                            | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.approval-policy-service`                              | `motivation.requirement.an-operation-without-a-probability-never-meets-the-probability-rule` | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.approval-policy-service`                              | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.bundle-export-service`                                | `data-model.objectschema.predicate-entity`                                                   | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.bundle-export-service`                                | `business.businessservice.client-interchange-service`                                        | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.bundle-export-service`                                | `product.feature.export-bundle`                                                              | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.bundle-export-service`                                | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.bundle-export-service`                                | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.bundle-import-service`                                | `data-model.objectschema.predicate-entity`                                                   | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.bundle-import-service`                                | `business.businessservice.client-interchange-service`                                        | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.bundle-import-service`                                | `product.softwarecapability.client-interchange`                                              | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.bundle-import-service`                                | `motivation.requirement.bundle-import-records-its-source-revision`                           | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.bundle-import-service`                                | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.bundle-import-service`                                | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.change-proposal-repository`                           | `data-model.objectschema.operation-count`                                                    | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.change-proposal-repository`                           | `data-model.objectschema.proposal-filter`                                                    | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.change-proposal-repository`                           | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`                      | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.change-proposal-repository`                           | `motivation.requirement.the-proposals-list-filters-in-the-query-and-has-a-summary-form`      | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.change-proposal-repository`                           | `motivation.requirement.unlanded-lists-only-proposals-with-something-to-land`                | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.change-record-port`                                   | `motivation.requirement.every-applied-proposal-is-revertible`                                | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.chat-service`                                         | `business.businessservice.agent-context-service`                                             | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.chat-service`                                         | `product.softwarecapability.chat-assistant`                                                  | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.chat-settings`                                        | `product.softwarecapability.chat-assistant`                                                  | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.chat-tool`                                            | `product.softwarecapability.agent-access-over-mcp`                                           | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.claim-repository`                                     | `product.softwarecapability.claims-triage`                                                   | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.claim-service`                                        | `data-model.objectschema.claim-verdict`                                                      | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.claim-service`                                        | `business.businessservice.proposal-adjudication-service`                                     | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.claim-service`                                        | `product.feature.advocate-concerns-become-claims`                                            | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.claim-service`                                        | `product.feature.advocate-hit-rate`                                                          | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.claim-service`                                        | `product.feature.claim-history`                                                              | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.claim-service`                                        | `product.feature.claims-from-conversations`                                                  | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.claim-service`                                        | `product.feature.import-claims-file`                                                         | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.claim-service`                                        | `product.feature.proposal-review-splits-its-reasons-into-claims`                             | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.claim-service`                                        | `product.feature.proposals-resolve-claims`                                                   | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.claim-service`                                        | `product.softwarecapability.claims-triage`                                                   | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.claim-service`                                        | `motivation.requirement.a-claim-never-loses-a-judgment`                                      | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.claim-service`                                        | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.claim-triage-categories`                              | `product.feature.claims-page`                                                                | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.configuration-store`                                  | `product.softwarecapability.workspace-administration`                                        | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.decision-models`                                      | `product.softwarecapability.decision-models`                                                 | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.demo-dataset-service`                                 | `product.feature.demo-dataset-loader`                                                        | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.drift-import-service`                                 | `business.businessservice.client-interchange-service`                                        | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.drift-import-service`                                 | `product.feature.check-drift`                                                                | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.drift-import-service`                                 | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client`    | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.extraction-repository`                                | `product.softwarecapability.source-extraction`                                               | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.extraction-run-repository`                            | `product.softwarecapability.source-extraction`                                               | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.extraction-service`                                   | `business.businessservice.source-extraction-service`                                         | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.extraction-service`                                   | `product.softwarecapability.source-extraction`                                               | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.extraction-service`                                   | `motivation.requirement.contexts-depend-on-each-other-only-through-public-contracts`         | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.from-scratch-review-service`                          | `business.businessservice.pipeline-benchmarking-service`                                     | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.from-scratch-review-service`                          | `product.feature.from-scratch-baseline-review`                                               | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.graph-analysis-service`                               | `business.businessservice.agent-context-service`                                             | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.graph-analysis-service`                               | `product.softwarecapability.graph-exploration`                                               | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.grounding-adapter-port`                               | `product.softwarecapability.reference-grounding`                                             | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.import-run-service`                                   | `business.businessservice.client-interchange-service`                                        | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.import-run-service`                                   | `product.feature.owl-skos-and-graph-ml-import-and-export`                                    | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.import-run-service`                                   | `product.softwarecapability.client-interchange`                                              | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.import-run-service`                                   | `motivation.requirement.contexts-depend-on-each-other-only-through-public-contracts`         | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.litmus-advice`                                        | `data-model.objectschema.litmus-advice`                                                      | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.litmus-advice`                                        | `product.feature.litmus-test-library`                                                        | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.litmus-advice`                                        | `motivation.requirement.litmus-tests-advise-extraction-and-never-retype`                     | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.litmus-measurement`                                   | `data-model.objectschema.litmus-test`                                                        | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.litmus-measurement`                                   | `product.feature.litmus-test-library`                                                        | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.litmus-measurement`                                   | `motivation.requirement.a-litmus-test-is-kept-only-when-measured-reliable`                   | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.accesses.business.businessobject`      | `application.applicationservice.litmus-service`                                       | `business.businessobject.litmus-test`                                                        | `business`    | `accesses`   | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.litmus-service`                                       | `data-model.objectschema.litmus-test`                                                        | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.litmus-service`                                       | `product.feature.litmus-test-library`                                                        | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.litmus-service`                                       | `motivation.requirement.a-litmus-test-is-kept-only-when-measured-reliable`                   | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.litmus-service`                                       | `motivation.requirement.litmus-tests-change-only-through-proposals`                          | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.metrics-collector`                                    | `product.softwarecapability.workspace-administration`                                        | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.ontology-service`                                     | `business.businessservice.agent-context-service`                                             | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.ontology-service`                                     | `product.softwarecapability.schema-and-data-curation`                                        | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.ontology-service`                                     | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.ontology-service`                                     | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.ontology-service`                                     | `motivation.requirement.relationships-limited-to-allowed-types`                              | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.pipeline-registry`                                    | `product.softwarecapability.pipeline-configuration-and-selection`                            | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.pipeline-run-repository`                              | `product.softwarecapability.pipeline-configuration-and-selection`                            | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.pipeline-selection-service`                           | `product.softwarecapability.pipeline-configuration-and-selection`                            | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.pipeline-selection-service`                           | `motivation.requirement.one-way-to-select-a-pipeline`                                        | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-apply-rules`                                 | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client`    | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-apply-rules`                                 | `motivation.requirement.relationships-limited-to-allowed-types`                              | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.proposal-comparison-service`                          | `business.businessservice.pipeline-benchmarking-service`                                     | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.proposal-comparison-service`                          | `product.feature.compare-two-pipelines`                                                      | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.proposal-service`                                     | `data-model.objectschema.operation-draft`                                                    | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.proposal-service`                                     | `data-model.objectschema.proposal-filter`                                                    | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.proposal-service`                                     | `data-model.objectschema.suggested-fix`                                                      | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.proposal-service`                                     | `business.businessservice.proposal-adjudication-service`                                     | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.proposal-service`                                     | `product.feature.mapping-rules-at-risk`                                                      | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.proposal-service`                                     | `product.feature.proposals-resolve-claims`                                                   | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.proposal-service`                                     | `product.feature.reversal-proposals`                                                         | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.proposal-service`                                     | `product.softwarecapability.proposal-review-and-apply`                                       | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`                     | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.a-proposer-amends-its-open-proposal-in-place`                        | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.a-proposer-withdraws-its-open-proposal`                              | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.a-required-attribute-on-a-new-class-is-additive`                     | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.a-review-only-proposal-is-never-auto-applied`                        | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.an-anchored-edit-applies-to-the-current-text-or-goes-stale`          | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.bundle-import-records-its-source-revision`                           | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client`    | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.new-classes-can-distinguish-from-each-other-in-one-proposal`         | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.new-classes-can-name-each-other-in-one-proposal`                     | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.proposals-link-to-each-other-through-one-link-model`                 | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.reason-codes-for-every-reject`                                       | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.reversal-is-decided-like-any-proposal`                               | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.proposal-service`                                     | `motivation.requirement.reversed-proposal-status`                                            | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.reference-source`                                     | `product.softwarecapability.reference-grounding`                                             | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.revert-service`                                       | `business.businessservice.proposal-adjudication-service`                                     | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.revert-service`                                       | `product.softwarecapability.proposal-review-and-apply`                                       | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.revert-service`                                       | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.revert-service`                                       | `motivation.requirement.every-applied-proposal-is-revertible`                                | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.revert-service`                                       | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`                          | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.review-value-service`                                 | `business.businessservice.pipeline-benchmarking-service`                                     | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.review-value-service`                                 | `product.feature.from-scratch-baseline-review`                                               | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.review-value-service`                                 | `product.feature.review-value`                                                               | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.accesses.business.businessobject`      | `application.applicationservice.review-why-service`                                   | `business.businessobject.litmus-test`                                                        | `business`    | `accesses`   | many-to-many | medium   |
| `application.applicationservice.accesses.data-model.objectschema`      | `application.applicationservice.review-why-service`                                   | `data-model.objectschema.litmus-test`                                                        | `data-model`  | `accesses`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.review-why-service`                                   | `product.feature.capture-the-why-in-review`                                                  | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.review-why-service`                                   | `motivation.requirement.a-reviewers-why-is-proposed-never-applied-at-once`                   | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.review-why-service`                                   | `motivation.requirement.litmus-tests-change-only-through-proposals`                          | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.source-extraction-service`                            | `business.businessservice.source-extraction-service`                                         | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.source-extraction-service`                            | `product.feature.extraction-pre-review`                                                      | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.source-extraction-service`                            | `product.softwarecapability.source-extraction`                                               | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.source-extraction-service`                            | `motivation.requirement.extracted-facts-cite-their-source`                                   | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.source-extraction-service`                            | `motivation.requirement.proposals-record-their-pipeline-and-version`                         | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.source-file-store`                                    | `product.softwarecapability.source-extraction`                                               | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`      | `application.applicationservice.source-file-store`                                    | `motivation.requirement.extracted-facts-cite-their-source`                                   | `motivation`  | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.source-reader`                                        | `product.softwarecapability.source-extraction`                                               | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.source-run-reader`                                    | `product.softwarecapability.source-extraction`                                               | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.source-service`                                       | `business.businessservice.source-extraction-service`                                         | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.feature`              | `application.applicationservice.source-service`                                       | `product.feature.sources-page-and-extract-flow`                                              | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.business.businessservice`     | `application.applicationservice.sssom-export-service`                                 | `business.businessservice.client-interchange-service`                                        | `business`    | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.sssom-export-service`                                 | `product.softwarecapability.client-interchange`                                              | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.sync-target`                                          | `product.softwarecapability.workspace-sync`                                                  | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.versioning-service`                                   | `product.softwarecapability.workspace-sync`                                                  | `product`     | `realizes`   | many-to-many | medium   |
| `application.applicationservice.serves.business.businessprocess`       | `application.applicationservice.versioning-service`                                   | `business.businessprocess.sync-workspace-changes`                                            | `business`    | `serves`     | many-to-many | medium   |
| `application.applicationservice.realizes.product.softwarecapability`   | `application.applicationservice.workspace-context`                                    | `product.softwarecapability.chat-assistant`                                                  | `product`     | `realizes`   | many-to-many | medium   |
| `application.dataobject.realizes.business.businessobject`              | `application.dataobject.starter-advocates`                                            | `business.businessobject.advocate`                                                           | `business`    | `realizes`   | many-to-many | medium   |
| `data-store.accesspattern.serves.application.applicationfunction`      | `data-store.accesspattern.entity-by-parent-range-scan`                                | `application.applicationfunction.sparql-query-function`                                      | `application` | `serves`     | many-to-many | medium   |
| `data-store.accesspattern.serves.application.applicationfunction`      | `data-store.accesspattern.vector-similarity-search`                                   | `application.applicationfunction.embedding-generation`                                       | `application` | `serves`     | many-to-many | medium   |
| `technology.artifact.realizes.application.applicationcomponent`        | `technology.artifact.desktop-shell-binary`                                            | `application.applicationcomponent.desktop-shell`                                             | `application` | `realizes`   | many-to-many | medium   |
| `technology.artifact.realizes.application.applicationcomponent`        | `technology.artifact.local-server-package`                                            | `application.applicationcomponent.local-server`                                              | `application` | `realizes`   | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.alembic`                                                   | `application.applicationcomponent.database-manager`                                          | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.anthropic-sdk`                                             | `application.applicationcomponent.anthropic-chat-model`                                      | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.anthropic-sdk`                                             | `application.applicationcomponent.llm-provider-router`                                       | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.boto3`                                                     | `application.applicationcomponent.s3-sync-adapter`                                           | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.certifi`                                                   | `application.applicationcomponent.cached-reference-source`                                   | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.duck-db`                                                   | `application.applicationcomponent.duck-db-sync-adapter`                                      | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.fast-api`                                                  | `application.applicationcomponent.request-guard`                                             | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.fast-api`                                                  | `application.applicationcomponent.ui-static-route`                                           | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.git`                                                       | `application.applicationcomponent.dr-spec-reader`                                            | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                                     | `application.applicationcomponent.concept-net-reference-source`                              | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                                     | `application.applicationcomponent.dbpedia-reference-source`                                  | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                                     | `application.applicationcomponent.http-page-fetcher`                                         | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                                     | `application.applicationcomponent.open-router-chat-model`                                    | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                                     | `application.applicationcomponent.open-router-llm-provider`                                  | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                                     | `application.applicationcomponent.schema-org-reference-source`                               | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                                     | `application.applicationcomponent.wikidata-reference-source`                                 | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.mcp-python-sdk`                                            | `application.applicationcomponent.mcp-server`                                                | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.network-x`                                                 | `application.applicationcomponent.network-x-graph-engine-adapter`                            | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.open-telemetry-python-sdk`                                 | `application.applicationcomponent.telemetry-lifecycle`                                       | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.openai-sdk`                                                | `application.applicationcomponent.llm-provider-router`                                       | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.pyarrow`                                                   | `application.applicationcomponent.duck-db-sync-adapter`                                      | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.pypdf`                                                     | `application.applicationcomponent.pdf-text-reader`                                           | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.python-multipart`                                          | `application.applicationcomponent.local-source-file-store`                                   | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.python`                                                    | `application.applicationcomponent.local-server`                                              | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.rdflib`                                                    | `application.applicationcomponent.rdflib-query-engine-adapter`                               | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.reference-api-buddy`                                       | `application.applicationcomponent.cached-reference-source`                                   | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.scikit-learn`                                              | `application.applicationcomponent.sklearn-clusterer`                                         | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.sentence-transformers`                                     | `application.applicationcomponent.sentence-transformer-embedding-adapter`                    | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.spa-cy`                                                    | `application.applicationcomponent.sentence-transformer-embedding-adapter`                    | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.spa-cy`                                                    | `application.applicationcomponent.spa-cy-nlp-processor`                                      | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.sqlalchemy`                                                | `application.applicationcomponent.database-manager`                                          | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.sqlalchemy`                                                | `application.applicationcomponent.sqlite-ontology-repository`                                | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.sqlite`                                                    | `application.applicationcomponent.database-manager`                                          | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.system-web-view`                                           | `application.applicationcomponent.desktop-shell`                                             | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.tauri`                                                     | `application.applicationcomponent.desktop-shell`                                             | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.trafilatura`                                               | `application.applicationcomponent.html-reader`                                               | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.uvicorn`                                                   | `application.applicationcomponent.local-server`                                              | `application` | `serves`     | many-to-many | medium   |
| `technology.technologyservice.serves.application.applicationcomponent` | `technology.technologyservice.desktop-application-runtime`                            | `application.applicationcomponent.desktop-shell`                                             | `application` | `serves`     | many-to-many | medium   |
| `technology.technologyservice.serves.application.applicationcomponent` | `technology.technologyservice.desktop-application-runtime`                            | `application.applicationcomponent.local-server`                                              | `application` | `serves`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationprocess`          | `testing.testcasesketch.a-decided-proposals-reasons-become-triaged-claims`            | `application.applicationprocess.claim-triage-pipeline`                                       | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationprocess`          | `testing.testcasesketch.a-forced-re-split-supersedes-judged-claims`                   | `application.applicationprocess.notes-to-claims-pipeline`                                    | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.a-non-english-source-is-reported-not-skipped`                 | `application.applicationfunction.boilerplate-section-skip`                                   | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.a-submitted-proposal-document-comes-back-with-its-decisions`  | `application.applicationfunction.proposal-document-export`                                   | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.a-submitted-proposal-document-comes-back-with-its-decisions`  | `application.applicationfunction.proposal-document-import`                                   | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationprocess`          | `testing.testcasesketch.advocate-concerns-split-into-agent-claims`                    | `application.applicationprocess.notes-to-claims-pipeline`                                    | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationservice`          | `testing.testcasesketch.applying-an-operation-resolves-the-claims-it-names`           | `application.applicationservice.proposal-service`                                            | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.check-problems-carry-suggested-fixes`                         | `application.applicationfunction.mapping-check`                                              | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.check-problems-carry-suggested-fixes`                         | `application.applicationfunction.mapping-rule-choices`                                       | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.hit-rate-counts-an-advocate-versions-judged-claims`           | `application.applicationfunction.advocate-hit-rate`                                          | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.merge-rename-and-split-surface-a-replacement-for-each-rule`   | `application.applicationfunction.mapping-rule-replacement-candidates`                        | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.owning-taxonomy-fix-proposal-is-linked-to-the-blocked-change` | `application.applicationfunction.fix-on-the-owning-taxonomy`                                 | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationservice`          | `testing.testcasesketch.partial-reversal-marks-the-original-reversed`                 | `application.applicationservice.proposal-service`                                            | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.pre-review-verdicts-reach-the-proposal-visibly`               | `application.applicationfunction.individual-pre-review`                                      | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.reversal-restores-a-deleted-entity-with-its-id`               | `application.applicationfunction.reversal-planning`                                          | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.revert-preview-lists-a-later-edit`                            | `application.applicationfunction.revert-preview`                                             | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.rules-at-risk-read`                                           | `application.applicationfunction.mapping-rules-at-risk`                                      | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.seeded-errors-are-built-and-scored-offline`                   | `application.applicationfunction.individual-pre-review`                                      | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationcomponent`        | `testing.testcasesketch.sme-judgment-over-mcp-lands-on-the-existing-claim`            | `application.applicationcomponent.claim-chat-tools`                                          | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.split-witness-fires-on-gate-ds-four-splits`                   | `application.applicationfunction.split-witness`                                              | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.staged-fix-applies-ahead-of-the-change-it-unblocks`           | `application.applicationfunction.staged-mapping-fixes-apply-first`                           | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationcomponent`        | `testing.testcasesketch.suggested-fix-lets-an-orphaning-change-through`               | `application.applicationcomponent.proposal-chat-tools`                                       | `application` | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`         | `testing.testcasesketch.suggested-fix-lets-an-orphaning-change-through`               | `application.applicationfunction.mapping-rule-fix-suggestions`                               | `application` | `tests`      | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.adapter-integration-tests`                                | `application.applicationcomponent.sqlite-change-proposal-repository`                         | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.adapter-integration-tests`                                | `application.applicationcomponent.sqlite-ontology-repository`                                | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.adapter-integration-tests`                                | `application.applicationcomponent.sqlite-pipeline-repository`                                | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.adapter-unit-tests`                                       | `application.applicationcomponent.spa-cy-nlp-processor`                                      | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.advocates`                                                | `application.applicationcomponent.advocate-chat-tools`                                       | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.chat-and-mcp-integration-tests`                           | `application.applicationcomponent.mcp-server`                                                | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`     | `testing.testcoveragetarget.chat-and-mcp-integration-tests`                           | `application.applicationservice.chat-service`                                                | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.domain-unit-tests`                                        | `application.applicationcomponent.claims-file-importer`                                      | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.domain-unit-tests`                                        | `application.applicationcomponent.sqlite-ontology-repository`                                | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationfunction`    | `testing.testcoveragetarget.domain-unit-tests`                                        | `application.applicationfunction.claim-ref-resolution`                                       | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`     | `testing.testcoveragetarget.domain-unit-tests`                                        | `application.applicationservice.claim-triage-categories`                                     | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`     | `testing.testcoveragetarget.domain-unit-tests`                                        | `application.applicationservice.ontology-service`                                            | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`     | `testing.testcoveragetarget.domain-unit-tests`                                        | `application.applicationservice.proposal-service`                                            | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.interchange-integration-tests`                            | `application.applicationcomponent.claims-file-importer`                                      | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.interchange-integration-tests`                            | `application.applicationcomponent.skos-interchange-adapter`                                  | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.interchange-integration-tests`                            | `application.applicationcomponent.sqlite-interchange-repository`                             | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationfunction`    | `testing.testcoveragetarget.interchange-integration-tests`                            | `application.applicationfunction.proposal-document-export`                                   | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationfunction`    | `testing.testcoveragetarget.interchange-integration-tests`                            | `application.applicationfunction.proposal-document-import`                                   | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`     | `testing.testcoveragetarget.interchange-integration-tests`                            | `application.applicationservice.bundle-import-service`                                       | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`     | `testing.testcoveragetarget.pipeline-integration-tests`                               | `application.applicationservice.pipeline-selection-service`                                  | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`     | `testing.testcoveragetarget.pipeline-integration-tests`                               | `application.applicationservice.source-extraction-service`                                   | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`     | `testing.testcoveragetarget.proposal-reversal`                                        | `application.applicationservice.proposal-service`                                            | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.proposal-search-and-short-id`                             | `application.applicationcomponent.sqlite-change-proposal-repository`                         | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`     | `testing.testcoveragetarget.revert-preview`                                           | `application.applicationservice.revert-service`                                              | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.route-integration-tests`                                  | `application.applicationcomponent.sqlite-ontology-repository`                                | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`     | `testing.testcoveragetarget.source-integration-tests`                                 | `application.applicationservice.source-service`                                              | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent`   | `testing.testcoveragetarget.versioning-integration-tests`                             | `application.applicationcomponent.sqlite-change-repository`                                  | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`     | `testing.testcoveragetarget.versioning-integration-tests`                             | `application.applicationservice.claim-service`                                               | `application` | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`     | `testing.testcoveragetarget.versioning-integration-tests`                             | `application.applicationservice.proposal-service`                                            | `application` | `covers`     | many-to-many | medium   |

## Element Reference

### Hexagonal Port-Adapter Wiring {#hexagonal-port-adapter-wiring}

**ID**: `application.applicationcollaboration.hexagonal-port-adapter-wiring`

**Type**: `applicationcollaboration`

Composition root collaboration: app.py wires domain services to infrastructure adapters via dependency injection at startup, implementing the hexagonal architecture pattern

#### Relationships

| Type        | Related Element                                                    | Predicate     | Direction |
| ----------- | ------------------------------------------------------------------ | ------------- | --------- |
| intra-layer | `application.applicationcomponent.background-run-executor`         | `aggregates`  | outbound  |
| intra-layer | `application.applicationcomponent.database-manager`                | `aggregates`  | outbound  |
| intra-layer | `application.applicationcomponent.mcp-server`                      | `aggregates`  | outbound  |
| intra-layer | `application.applicationcomponent.request-guard`                   | `aggregates`  | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-transaction-scope`        | `aggregates`  | outbound  |
| intra-layer | `application.applicationcomponent.telemetry-lifecycle`             | `aggregates`  | outbound  |
| intra-layer | `application.applicationcomponent.ui-static-route`                 | `aggregates`  | outbound  |
| intra-layer | `application.applicationinteraction.domain-event-publication`      | `assigned-to` | outbound  |
| intra-layer | `application.applicationinteraction.external-reference-enrichment` | `assigned-to` | outbound  |
| intra-layer | `application.applicationinteraction.llm-provider-request`          | `assigned-to` | outbound  |
| intra-layer | `application.applicationprocess.alembic-migration-runner`          | `assigned-to` | outbound  |
| intra-layer | `application.applicationprocess.local-server-start-up`             | `assigned-to` | outbound  |
| intra-layer | `application.applicationprocess.reference-data-import-process`     | `assigned-to` | outbound  |
| intra-layer | `application.applicationinterface.rest-api-interface`              | `provides`    | outbound  |

### Advocate Chat Tools {#advocate-chat-tools}

**ID**: `application.applicationcomponent.advocate-chat-tools`

**Type**: `applicationcomponent`

adapters/chat/advocate_tools.py, served in the chat and over MCP: list_advocates (the advocates, or a taxonomy's panel, each with its persona, its stated bar when it has one, and (#2025) its hit rate per persona version from judged claims with the number judged), ask_advocates (checks the advocates asked with AdvocateService.advocates_to_ask and the operations with the run's own check, starts an advocate_review run and returns its run id; allowed on a mirrored taxonomy, since it changes nothing) and get_opinions (a proposal's opinions grouped per operation, stale ones marked with why). PanelSummary gives get_proposal one line per operation on each advocate's latest opinion, and get_run reports how each advocate fared. Defining advocates and setting panels stay in the app.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                     | Predicate     | Direction |
| ----------- | --------------------------------------------------- | ------------- | --------- |
| inter-layer | `testing.testcoveragetarget.advocates`              | `covers`      | inbound   |
| intra-layer | `application.applicationfunction.advocate-hit-rate` | `assigned-to` | outbound  |
| intra-layer | `application.applicationservice.chat-service`       | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.chat-tool`          | `realizes`    | outbound  |
| intra-layer | `application.applicationcomponent.mcp-server`       | `uses`        | inbound   |
| intra-layer | `application.applicationservice.advocate-service`   | `serves`      | inbound   |
| intra-layer | `application.applicationservice.proposal-service`   | `serves`      | inbound   |

### Anthropic Chat Model {#anthropic-chat-model}

**ID**: `application.applicationcomponent.anthropic-chat-model`

**Type**: `applicationcomponent`

ChatModel adapter for Anthropic Claude: streams assistant turns with tool use for the chat service.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                        | Predicate  | Direction |
| ----------- | ------------------------------------------------------ | ---------- | --------- |
| inter-layer | `technology.systemsoftware.anthropic-sdk`              | `serves`   | inbound   |
| intra-layer | `application.applicationservice.chat-model`            | `realizes` | outbound  |
| intra-layer | `application.applicationservice.chat-service`          | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.llm-provider-router` | `uses`     | inbound   |

### Anthropic LLM Provider {#anthropic-llm-provider}

**ID**: `application.applicationcomponent.anthropic-llm-provider`

**Type**: `applicationcomponent`

LLM provider for Anthropic Claude models (Opus, Sonnet, Haiku) — implements the LLMProvider protocol to provide access to Anthropic's API for knowledge extraction and pipeline tasks

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                        | Predicate  | Direction |
| ----------- | ------------------------------------------------------ | ---------- | --------- |
| inter-layer | `apm.span.llm-completion-span`                         | `monitors` | inbound   |
| intra-layer | `application.applicationservice.extraction-service`    | `realizes` | outbound  |
| intra-layer | `application.applicationservice.llmprovider`           | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.llm-provider-router` | `uses`     | inbound   |

### Background Run Executor {#background-run-executor}

**ID**: `application.applicationcomponent.background-run-executor`

**Type**: `applicationcomponent`

Runs pending pipeline runs on background worker threads and records their outcome.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                                      | Predicate     | Direction |
| ----------- | -------------------------------------------------------------------- | ------------- | --------- |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `aggregates`  | inbound   |
| intra-layer | `application.applicationprocess.individual-extraction-pipeline`      | `assigned-to` | outbound  |
| intra-layer | `application.applicationservice.pipeline-run-submitter`              | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service`          | `realizes`    | outbound  |
| intra-layer | `application.applicationcomponent.pipeline-orchestrator-factory`     | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-batch-repository`           | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-pipeline-repository`        | `uses`        | outbound  |
| intra-layer | `application.applicationservice.batch-repository`                    | `serves`      | inbound   |
| intra-layer | `application.applicationservice.llmprovider`                         | `serves`      | inbound   |
| intra-layer | `application.applicationservice.pipeline-selection-service`          | `serves`      | inbound   |

### Cached Reference Source {#cached-reference-source}

**ID**: `application.applicationcomponent.cached-reference-source`

**Type**: `applicationcomponent`

In-process caching HTTP proxy in front of the external reference sources (ConceptNet, DBpedia, Wikidata, schema.org); caches successful upstream responses only (the library does not cache errors) with the cache cap set in the proxy config.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                                 | Predicate  | Direction |
| ----------- | --------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `technology.systemsoftware.certifi`                             | `serves`   | inbound   |
| inter-layer | `technology.systemsoftware.reference-api-buddy`                 | `serves`   | inbound   |
| intra-layer | `application.applicationservice.extraction-service`             | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.concept-net-reference-source` | `uses`     | outbound  |
| intra-layer | `application.applicationcomponent.grounding-adapter`            | `uses`     | inbound   |
| intra-layer | `application.applicationcomponent.local-server`                 | `composes` | inbound   |

### Caching Embedding Service {#caching-embedding-service}

**ID**: `application.applicationcomponent.caching-embedding-service`

**Type**: `applicationcomponent`

EmbeddingService decorator that memoizes single-text embed calls.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.embedding-service`          | `realizes` | outbound  |
| intra-layer | `application.applicationservice.health-checkable-embedding` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`           | `realizes` | outbound  |
| intra-layer | `application.applicationservice.embedding-service`          | `serves`   | inbound   |

### Canon Demo Dataset Loader {#canon-demo-dataset-loader}

**ID**: `application.applicationcomponent.canon-demo-dataset-loader`

**Type**: `applicationcomponent`

Loads a demo dataset on request (DemoDatasetLoader port): a canon slice written through the ontology repository, or bundles imported through the bundle importer with every operation applied, breaking ones included (the dr-spec dataset: c4 then dr_spec). Creates the starter advocates the dataset names that the workspace lacks and seats the panels of the taxonomies the load created (the Senior Ontologist on every one). Existing taxonomies, advocates and panels are left alone; a load that would create nothing is refused as already loaded. The starter advocates are read and checked before anything is written. With a transaction scope a canon load and the advocates each land whole or not at all; a bundle import is not held in one transaction (it would hold SQLite's write lock for a minute), so a bundle that doesn't apply whole stays as its proposal for a person to review, and the load is refused as malformed.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                              | Predicate   | Direction |
| ----------- | ------------------------------------------------------------ | ----------- | --------- |
| inter-layer | `data-model.objectschema.concept-scheme-entity`              | `accesses`  | outbound  |
| inter-layer | `data-model.objectschema.ontology-class-entity`              | `accesses`  | outbound  |
| inter-layer | `data-model.objectschema.property-definition-entity`         | `accesses`  | outbound  |
| inter-layer | `data-model.objectschema.taxonomy-entity`                    | `accesses`  | outbound  |
| inter-layer | `motivation.requirement.starter-advocates-ship-as-demo-data` | `satisfies` | outbound  |
| intra-layer | `application.dataobject.dr-spec-demo-bundles`                | `accesses`  | outbound  |
| intra-layer | `application.dataobject.starter-advocates`                   | `accesses`  | outbound  |
| intra-layer | `application.applicationservice.demo-dataset-loader`         | `realizes`  | outbound  |
| intra-layer | `application.applicationservice.demo-dataset-service`        | `realizes`  | outbound  |
| intra-layer | `application.applicationservice.advocate-service`            | `serves`    | inbound   |
| intra-layer | `application.applicationservice.bundle-import-service`       | `serves`    | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`         | `serves`    | inbound   |

### Cascade Individual Recognizer {#cascade-individual-recognizer}

**ID**: `application.applicationcomponent.cascade-individual-recognizer`

**Type**: `applicationcomponent`

IndividualRecognizer adapter: exact match, then a clear vector winner, then an LLM tiebreak.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                                   | Predicate  | Direction |
| ----------- | ----------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.individual-recognizer`            | `realizes` | outbound  |
| intra-layer | `application.applicationservice.source-extraction-service`        | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-individual-vector-index` | `uses`     | outbound  |
| intra-layer | `application.applicationservice.embedding-service`                | `serves`   | inbound   |
| intra-layer | `application.applicationservice.individual-vector-index`          | `serves`   | inbound   |
| intra-layer | `application.applicationservice.llmprovider`                      | `serves`   | inbound   |

### Change Event Recorder {#change-event-recorder}

**ID**: `application.applicationcomponent.change-event-recorder`

**Type**: `applicationcomponent`

Records domain events to the change audit trail — subscribes to domain events and persists them as change records using a change record port, registered with the event publisher during application startup

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                     | Predicate  | Direction |
| ----------- | --------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.ontology-service`   | `realizes` | outbound  |
| intra-layer | `application.applicationservice.change-record-port` | `serves`   | inbound   |

### Claim Chat Tools {#claim-chat-tools}

**ID**: `application.applicationcomponent.claim-chat-tools`

**Type**: `applicationcomponent`

Chat/MCP tools on a taxonomy's claims: submit_claims (note source maintainer, reviewer or agent; agent names the agent, #2024), list_claims (filtered by state and by proposal, #2022, #2023, #2028), and judge_claim (#2021): sets or clears a claim's verdict through ClaimService.set_verdict with adjudicated_by required, the person who judged it by name; its description says a verdict is a judgment a person gave, never the agent's own.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                                            | Predicate   | Direction |
| ----------- | -------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`        | `satisfies` | outbound  |
| inter-layer | `testing.testcasesketch.sme-judgment-over-mcp-lands-on-the-existing-claim` | `tests`     | inbound   |
| intra-layer | `application.applicationservice.chat-service`                              | `realizes`  | outbound  |
| intra-layer | `application.applicationservice.chat-tool`                                 | `realizes`  | outbound  |
| intra-layer | `application.applicationcomponent.mcp-server`                              | `uses`      | inbound   |
| intra-layer | `application.applicationservice.claim-service`                             | `serves`    | inbound   |

### Claims File Importer {#claims-file-importer}

**ID**: `application.applicationcomponent.claims-file-importer`

**Type**: `applicationcomponent`

domain/interchange/claims_file.py: read_claims_file checks a context-studio-claims file's parsed lines (header first, required fields stripped); import_claims_file stores its claims on the taxonomy the header names through ClaimService (by key, so a re-import replaces), resolving names with EntityRefResolver and keeping unresolved ones as unresolved refs. A line's verdict is recorded unless another adjudicator's verdict is already on the claim, and a verdict already recorded as stated is left alone. scripts/import_claims.py runs it from the command line and names the line of a JSON error.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                            | Predicate     | Direction |
| ----------- | ---------------------------------------------------------- | ------------- | --------- |
| inter-layer | `data-model.objectschema.claims-file-claim`                | `accesses`    | outbound  |
| inter-layer | `data-model.objectschema.claims-file-header`               | `accesses`    | outbound  |
| inter-layer | `testing.testcoveragetarget.domain-unit-tests`             | `covers`      | inbound   |
| inter-layer | `testing.testcoveragetarget.interchange-integration-tests` | `covers`      | inbound   |
| intra-layer | `application.applicationfunction.claim-ref-resolution`     | `assigned-to` | outbound  |
| intra-layer | `application.applicationservice.claim-service`             | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.claim-service`             | `serves`      | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`       | `serves`      | inbound   |

### ConceptNet Reference Source {#conceptnet-reference-source}

**ID**: `application.applicationcomponent.concept-net-reference-source`

**Type**: `applicationcomponent`

Infrastructure adapter fetching semantic relation data from the ConceptNet knowledge graph API for ontology enrichment

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                            | Predicate  | Direction |
| ----------- | ---------------------------------------------------------- | ---------- | --------- |
| inter-layer | `technology.systemsoftware.httpx`                          | `serves`   | inbound   |
| intra-layer | `application.applicationcomponent.cached-reference-source` | `uses`     | inbound   |
| intra-layer | `application.applicationservice.extraction-service`        | `realizes` | outbound  |
| intra-layer | `application.applicationservice.reference-source`          | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.grounding-adapter`       | `uses`     | inbound   |

### Database Manager {#database-manager}

**ID**: `application.applicationcomponent.database-manager`

**Type**: `applicationcomponent`

Creates and manages the local.db and operations.db engines and sessions (WAL, busy_timeout, QueuePool).

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                                      | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `security.countermeasure.parameterized-queries-via-orm`              | `realizes`   | outbound  |
| inter-layer | `technology.systemsoftware.alembic`                                  | `serves`     | inbound   |
| inter-layer | `technology.systemsoftware.sqlalchemy`                               | `serves`     | inbound   |
| inter-layer | `technology.systemsoftware.sqlite`                                   | `serves`     | inbound   |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `aggregates` | inbound   |
| intra-layer | `application.applicationcomponent.local-server`                      | `composes`   | inbound   |

### DBpedia Reference Source {#dbpedia-reference-source}

**ID**: `application.applicationcomponent.dbpedia-reference-source`

**Type**: `applicationcomponent`

Infrastructure adapter fetching entity data from DBpedia SPARQL endpoint for ontology enrichment

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `technology.systemsoftware.httpx`                    | `serves`   | inbound   |
| intra-layer | `application.applicationservice.extraction-service`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.reference-source`    | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.grounding-adapter` | `uses`     | inbound   |

### Decision Model Registry {#decision-model-registry}

**ID**: `application.applicationcomponent.decision-model-registry`

**Type**: `applicationcomponent`

The configured decision-model instances by name (implements the DecisionModels port), with fallbacks.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                                  | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.decision-models`                 | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.llm-decision-model`            | `uses`     | outbound  |
| intra-layer | `application.applicationcomponent.workers-ai-decision-model`     | `uses`     | outbound  |
| intra-layer | `application.applicationcomponent.pipeline-orchestrator-factory` | `uses`     | inbound   |

### Desktop Shell {#desktop-shell}

**ID**: `application.applicationcomponent.desktop-shell`

**Type**: `applicationcomponent`

The Tauri v2 desktop shell (app/src-tauri, bundle id com.tinkermonkey.contextstudio; a debug build has its own, com.tinkermonkey.contextstudio.dev, so its app-data, log and cache folders and single-instance lock are separate, checked by identity.rs). It finds its payload (the bundle's payload/ folder; in a debug build the checkout), starts the local server with stdin piped, shows a bundled splash page, and navigates its window to http://127.0.0.1:&lt;port&gt;/ once the server is healthy, so the UI and API are the same origin. When the server will not start or stops, it shows the splash page again with the reason, the log folder and a Restart button; it never restarts the server by itself. Quitting closes the server's stdin and kills it after 10 s. tauri-plugin-single-instance focuses the running window on a second launch.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                                                                                  |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| documentation | Modules: payload (where the interpreter, server, UI and model are), ready (the CS_READY line), health (poll /api/v1/admin/health, 120 s), server (spawn, stop, leftover server.pid), lib (Tauri wiring, timings in startup-timings.log). Seam for the payload build (#1722): app/payload/\{python/bin/python3, server/desktop_entry.py, ui/, model/\}. |
| type          | internal                                                                                                                                                                                                                                                                                                                                               |

#### Relationships

| Type        | Related Element                                            | Predicate     | Direction |
| ----------- | ---------------------------------------------------------- | ------------- | --------- |
| inter-layer | `technology.artifact.desktop-shell-binary`                 | `realizes`    | inbound   |
| inter-layer | `technology.systemsoftware.system-web-view`                | `serves`      | inbound   |
| inter-layer | `technology.systemsoftware.tauri`                          | `serves`      | inbound   |
| inter-layer | `technology.technologyservice.desktop-application-runtime` | `serves`      | inbound   |
| intra-layer | `application.applicationprocess.local-server-lifecycle`    | `assigned-to` | outbound  |
| intra-layer | `application.applicationcomponent.local-server`            | `uses`        | outbound  |

### DR Claims Importer {#dr-claims-importer}

**ID**: `application.applicationcomponent.dr-claims-importer`

**Type**: `applicationcomponent`

Imports DR claims JSONL into a taxonomy's claims, resolving DR spec ids to entity ids.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.claim-service`       | `realizes` | outbound  |
| intra-layer | `application.applicationservice.claim-service`       | `serves`   | inbound   |
| intra-layer | `application.applicationservice.ontology-repository` | `serves`   | inbound   |

### DR Decisions Exporter {#dr-decisions-exporter}

**ID**: `application.applicationcomponent.dr-decisions-exporter`

**Type**: `applicationcomponent`

The decisions on a reflection-plan proposal, joined to the client's plan by seq.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                           | Predicate  | Direction |
| ----------- | --------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.proposal-service`         | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.interchange-chat-tools` | `uses`     | inbound   |

### DR Predicate Rules {#dr-predicate-rules}

**ID**: `application.applicationcomponent.dr-predicate-rules`

**Type**: `applicationcomponent`

ProposalApplyRules for DR predicates on the dr_spec taxonomy.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                       | Predicate  | Direction |
| ----------- | ----------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.proposal-apply-rules` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`     | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`  | `serves`   | inbound   |

### DR Reflection Plan Importer {#dr-reflection-plan-importer}

**ID**: `application.applicationcomponent.dr-reflection-plan-importer`

**Type**: `applicationcomponent`

Turns a DR reflection plan into one change proposal on the dr_spec taxonomy.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                           | Predicate  | Direction |
| ----------- | --------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.proposal-service`         | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.interchange-chat-tools` | `uses`     | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`      | `serves`   | inbound   |
| intra-layer | `application.applicationservice.proposal-service`         | `serves`   | inbound   |

### DR Relationship Rules {#dr-relationship-rules}

**ID**: `application.applicationcomponent.dr-relationship-rules`

**Type**: `applicationcomponent`

ProposalApplyRules for the DR spec's relationship types.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                       | Predicate  | Direction |
| ----------- | ----------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.proposal-apply-rules` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`     | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`  | `serves`   | inbound   |

### DR Spec Changes Exporter {#dr-spec-changes-exporter}

**ID**: `application.applicationcomponent.dr-spec-changes-exporter`

**Type**: `applicationcomponent`

Exports a decided proposal's applied DR spec changes in the cs-dr-spec-changes/1 format.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                                                      | Predicate     | Direction |
| ----------- | ------------------------------------------------------------------------------------ | ------------- | --------- |
| inter-layer | `motivation.requirement.new-classes-can-distinguish-from-each-other-in-one-proposal` | `satisfies`   | outbound  |
| inter-layer | `motivation.requirement.new-classes-can-name-each-other-in-one-proposal`             | `satisfies`   | outbound  |
| intra-layer | `application.applicationfunction.spec-changes-for-a-proposal`                        | `assigned-to` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                                    | `realizes`    | outbound  |
| intra-layer | `application.applicationcomponent.interchange-chat-tools`                            | `uses`        | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`                                 | `serves`      | inbound   |

### DR Spec Drift Planner {#dr-spec-drift-planner}

**ID**: `application.applicationcomponent.dr-spec-drift-planner`

**Type**: `applicationcomponent`

Plans the drift between a DR spec checkout and the dr_spec taxonomy (DriftPlanner port).

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                       | Predicate  | Direction |
| ----------- | ----------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.drift-import-service` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.drift-planner`        | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.dr-spec-reader`     | `uses`     | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`  | `serves`   | inbound   |

### DR Spec Reader {#dr-spec-reader}

**ID**: `application.applicationcomponent.dr-spec-reader`

**Type**: `applicationcomponent`

Reads a Documentation Robotics spec checkout: manifest, node and relationship schemas, predicate catalog and charter.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                          | Predicate  | Direction |
| ----------- | -------------------------------------------------------- | ---------- | --------- |
| inter-layer | `technology.systemsoftware.git`                          | `serves`   | inbound   |
| intra-layer | `application.applicationcomponent.dr-spec-drift-planner` | `uses`     | inbound   |
| intra-layer | `application.applicationservice.drift-import-service`    | `realizes` | outbound  |

### DuckDB Sync Adapter {#duckdb-sync-adapter}

**ID**: `application.applicationcomponent.duck-db-sync-adapter`

**Type**: `applicationcomponent`

Infrastructure adapter implementing remote sync via DuckDB and Parquet files — provides efficient columnar snapshot-based synchronization

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                     | Predicate  | Direction |
| ----------- | --------------------------------------------------- | ---------- | --------- |
| inter-layer | `apm.span.sync-span`                                | `monitors` | inbound   |
| inter-layer | `data-model.objectschema.change-event-entity`       | `accesses` | outbound  |
| inter-layer | `technology.systemsoftware.duck-db`                 | `serves`   | inbound   |
| inter-layer | `technology.systemsoftware.pyarrow`                 | `serves`   | inbound   |
| intra-layer | `application.applicationservice.sync-target`        | `realizes` | outbound  |
| intra-layer | `application.applicationservice.versioning-service` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.change-repository`  | `serves`   | inbound   |

### GraphML Interchange Adapter {#graphml-interchange-adapter}

**ID**: `application.applicationcomponent.graph-ml-interchange-adapter`

**Type**: `applicationcomponent`

Infrastructure adapter implementing GraphML serialization and deserialization for graph-structured ontology import/export

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                        | Predicate  | Direction |
| ----------- | ------------------------------------------------------ | ---------- | --------- |
| intra-layer | `application.applicationservice.import-run-service`    | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-deserializer` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-serializer`   | `realizes` | outbound  |

### Grounding Adapter {#grounding-adapter}

**ID**: `application.applicationcomponent.grounding-adapter`

**Type**: `applicationcomponent`

Queries external reference sources for grounding candidates (GroundingAdapterPort).

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                                 | Predicate     | Direction |
| ----------- | --------------------------------------------------------------- | ------------- | --------- |
| intra-layer | `application.applicationprocess.schema-node-grounding-pipeline` | `assigned-to` | outbound  |
| intra-layer | `application.applicationservice.extraction-service`             | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.grounding-adapter-port`         | `realizes`    | outbound  |
| intra-layer | `application.applicationcomponent.cached-reference-source`      | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.concept-net-reference-source` | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.dbpedia-reference-source`     | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.schema-org-reference-source`  | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.wikidata-reference-source`    | `uses`        | outbound  |

### HTML Reader {#html-reader}

**ID**: `application.applicationcomponent.html-reader`

**Type**: `applicationcomponent`

SourceReader for HTML: the page's main text without navigation, footers and comments.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `technology.systemsoftware.trafilatura`         | `serves`   | inbound   |
| intra-layer | `application.applicationservice.source-reader`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.source-service` | `realizes` | outbound  |

### HTTP Page Fetcher {#http-page-fetcher}

**ID**: `application.applicationcomponent.http-page-fetcher`

**Type**: `applicationcomponent`

PageFetcher port: fetches one web page for a URL source, following redirects hop by hop, with a size limit. Every hop connects only to a public address (the reference proxy's loopback origin excepted), ignores proxy environment variables, and reports failures without the target's details.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                                      | Predicate  | Direction |
| ----------- | -------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `security.countermeasure.connect-time-address-check-for-url-sources` | `realizes` | outbound  |
| inter-layer | `security.countermeasure.source-size-limit`                          | `realizes` | outbound  |
| inter-layer | `technology.systemsoftware.httpx`                                    | `serves`   | inbound   |
| intra-layer | `application.applicationservice.page-fetcher`                        | `realizes` | outbound  |
| intra-layer | `application.applicationservice.source-service`                      | `realizes` | outbound  |

### In-Process Event Publisher {#in-process-event-publisher}

**ID**: `application.applicationcomponent.in-process-event-publisher`

**Type**: `applicationcomponent`

In-process event publisher using the observer pattern — handlers execute synchronously within the same transaction boundary, implementing the EventPublisher port for local single-process deployments with isolated exception handling to prevent cascade failures

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                     | Predicate  | Direction |
| ----------- | --------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.extraction-service` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`   | `realizes` | outbound  |

### Interchange Chat Tools {#interchange-chat-tools}

**ID**: `application.applicationcomponent.interchange-chat-tools`

**Type**: `applicationcomponent`

Chat/MCP tools for clients: submit a proposal document and read any proposal as one (submit_proposal_document, get_proposal_document); and, until DR moves to the document, submit a DR reflection plan and read spec changes and decisions.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                                | Predicate     | Direction |
| ----------- | -------------------------------------------------------------- | ------------- | --------- |
| intra-layer | `application.applicationfunction.proposal-document-export`     | `assigned-to` | outbound  |
| intra-layer | `application.applicationfunction.proposal-document-import`     | `assigned-to` | outbound  |
| intra-layer | `application.applicationservice.chat-service`                  | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.chat-tool`                     | `realizes`    | outbound  |
| intra-layer | `application.applicationcomponent.dr-decisions-exporter`       | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.dr-reflection-plan-importer` | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.dr-spec-changes-exporter`    | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.mcp-server`                  | `uses`        | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`           | `serves`      | inbound   |

### JSON File Config Store {#json-file-config-store}

**ID**: `application.applicationcomponent.json-file-config-store`

**Type**: `applicationcomponent`

Wraps ConfigurationManager to implement the ConfigurationStore port — converts Pydantic Settings objects to plain dicts for the domain entity, maintaining separation between infrastructure and domain logic

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.app-configuration`          | `accesses` | outbound  |
| inter-layer | `security.countermeasure.secret-safe-configuration`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.admin-service`       | `realizes` | outbound  |
| intra-layer | `application.applicationservice.configuration-store` | `realizes` | outbound  |

### Litmus Chat Tools {#litmus-chat-tools}

**ID**: `application.applicationcomponent.litmus-chat-tools`

**Type**: `applicationcomponent`

adapters/chat/litmus_tools.py, served in the chat and over MCP: list_litmus_tests (a taxonomy's tests, or those attached to one entity) and get_litmus_test (one test with its attachments, each entity named, and its examples). They return what the REST reads return; tests change through propose_changes.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.chat-tool`      | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.mcp-server`   | `uses`     | inbound   |
| intra-layer | `application.applicationservice.litmus-service` | `serves`   | inbound   |

### LLM Decision Model {#llm-decision-model}

**ID**: `application.applicationcomponent.llm-decision-model`

**Type**: `applicationcomponent`

DecisionModel adapter over the LLM provider router, answering yes/no, choice and score questions as JSON.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                            | Predicate  | Direction |
| ----------- | ---------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationcomponent.decision-model-registry` | `uses`     | inbound   |
| intra-layer | `application.applicationservice.decision-model`            | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.llm-provider-router`     | `uses`     | outbound  |
| intra-layer | `application.applicationservice.llmprovider`               | `serves`   | inbound   |

### LLM Provider Router {#llm-provider-router}

**ID**: `application.applicationcomponent.llm-provider-router`

**Type**: `applicationcomponent`

Infrastructure adapter routing LLM completion requests to the appropriate provider — selects between OpenAI, Anthropic and OpenRouter providers based on the model and exposes the available provider list for health checks. With no key configured it is built with no providers: the app starts, and every completion or chat turn refuses with a message naming the llm.\* config fields.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                                  | Predicate     | Direction |
| ----------- | ---------------------------------------------------------------- | ------------- | --------- |
| inter-layer | `technology.systemsoftware.anthropic-sdk`                        | `serves`      | inbound   |
| inter-layer | `technology.systemsoftware.openai-sdk`                           | `serves`      | inbound   |
| intra-layer | `application.applicationcomponent.llm-decision-model`            | `uses`        | inbound   |
| intra-layer | `application.applicationfunction.llm-provider-routing`           | `assigned-to` | outbound  |
| intra-layer | `application.applicationservice.extraction-service`              | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.health-checkable-llm`            | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.llmprovider`                     | `realizes`    | outbound  |
| intra-layer | `application.applicationcomponent.anthropic-chat-model`          | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.anthropic-llm-provider`        | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.open-ai-llm-provider`          | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.open-router-chat-model`        | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.open-router-llm-provider`      | `uses`        | outbound  |
| intra-layer | `application.applicationcomponent.pipeline-orchestrator-factory` | `uses`        | inbound   |
| intra-layer | `application.applicationservice.chat-model`                      | `serves`      | inbound   |
| intra-layer | `application.applicationservice.llmprovider`                     | `serves`      | inbound   |

### Local Reference Repository {#local-reference-repository}

**ID**: `application.applicationcomponent.local-reference-repository`

**Type**: `applicationcomponent`

Repository for offline reference data lookups — reads the reference.db that scripts/import_reference_data.py fills with ConceptNet, DBpedia and schema.org data; no server code uses it, so the server never opens reference.db

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                     | Predicate  | Direction |
| ----------- | --------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.extraction-service` | `realizes` | outbound  |

### Local Server {#local-server}

**ID**: `application.applicationcomponent.local-server`

**Type**: `applicationcomponent`

The FastAPI application as a whole (app.py, the composition root): REST API, MCP endpoint and, in the desktop app, the built UI, all at one origin.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                            | Predicate     | Direction |
| ----------- | ---------------------------------------------------------- | ------------- | --------- |
| inter-layer | `technology.artifact.local-server-package`                 | `realizes`    | inbound   |
| inter-layer | `technology.systemsoftware.python`                         | `serves`      | inbound   |
| inter-layer | `technology.systemsoftware.uvicorn`                        | `serves`      | inbound   |
| inter-layer | `technology.technologyservice.desktop-application-runtime` | `serves`      | inbound   |
| intra-layer | `application.applicationcomponent.desktop-shell`           | `uses`        | inbound   |
| intra-layer | `application.applicationprocess.local-server-start-up`     | `assigned-to` | outbound  |
| intra-layer | `application.applicationcomponent.cached-reference-source` | `composes`    | outbound  |
| intra-layer | `application.applicationcomponent.database-manager`        | `composes`    | outbound  |
| intra-layer | `application.applicationcomponent.mcp-server`              | `composes`    | outbound  |
| intra-layer | `application.applicationcomponent.request-guard`           | `composes`    | outbound  |
| intra-layer | `application.applicationcomponent.ui-static-route`         | `composes`    | outbound  |

### Local Source File Store {#local-source-file-store}

**ID**: `application.applicationcomponent.local-source-file-store`

**Type**: `applicationcomponent`

SourceFileStore port: keeps each source's original file beside the workspace database.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                    | Predicate  | Direction |
| ----------- | -------------------------------------------------- | ---------- | --------- |
| inter-layer | `technology.systemsoftware.python-multipart`       | `serves`   | inbound   |
| intra-layer | `application.applicationservice.source-file-store` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.source-service`    | `realizes` | outbound  |

### Markdown Reader {#markdown-reader}

**ID**: `application.applicationcomponent.markdown-reader`

**Type**: `applicationcomponent`

SourceReader for Markdown, with ATX headings.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.source-reader`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.source-service` | `realizes` | outbound  |

### MCP Server {#mcp-server}

**ID**: `application.applicationcomponent.mcp-server`

**Type**: `applicationcomponent`

ASGI MCP endpoint at /mcp exposing the chat tools to agent clients with a bearer token. Its instructions say when to record claims (#2021): a person states a problem or intent about a taxonomy -&gt; submit_claims (source reviewer, ref conversation:&lt;client&gt;:&lt;date&gt;, their words); the person judges a claim -&gt; judge_claim with their name; list_claims on the entity first; the agent's own observations as source agent, never as a person's verdict. After a proposal is decided, split its reasons and triage them (#2023).

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                                      | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `security.countermeasure.loopback-only-mcp-startup`                  | `realizes`   | outbound  |
| inter-layer | `security.countermeasure.mcp-bearer-token-check`                     | `realizes`   | outbound  |
| inter-layer | `technology.systemsoftware.mcp-python-sdk`                           | `serves`     | inbound   |
| inter-layer | `testing.testcoveragetarget.chat-and-mcp-integration-tests`          | `covers`     | inbound   |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `aggregates` | inbound   |
| intra-layer | `application.applicationcomponent.local-server`                      | `composes`   | inbound   |
| intra-layer | `application.applicationinterface.mcp-interface`                     | `provides`   | outbound  |
| intra-layer | `application.applicationcomponent.advocate-chat-tools`               | `uses`       | outbound  |
| intra-layer | `application.applicationcomponent.claim-chat-tools`                  | `uses`       | outbound  |
| intra-layer | `application.applicationcomponent.interchange-chat-tools`            | `uses`       | outbound  |
| intra-layer | `application.applicationcomponent.litmus-chat-tools`                 | `uses`       | outbound  |
| intra-layer | `application.applicationcomponent.ontology-chat-tools`               | `uses`       | outbound  |
| intra-layer | `application.applicationcomponent.proposal-chat-tools`               | `uses`       | outbound  |
| intra-layer | `application.applicationcomponent.run-chat-tools`                    | `uses`       | outbound  |
| intra-layer | `application.applicationcomponent.source-chat-tools`                 | `uses`       | outbound  |
| intra-layer | `application.applicationservice.chat-tool`                           | `serves`     | inbound   |

### NetworkX Graph Engine Adapter {#networkx-graph-engine-adapter}

**ID**: `application.applicationcomponent.network-x-graph-engine-adapter`

**Type**: `applicationcomponent`

Infrastructure adapter implementing the GraphEngine port using NetworkX DiGraph — supports directed graph construction, shortest/all paths, centrality algorithms (betweenness, pagerank, closeness, degree), community detection, and subgraph extraction

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                            | Predicate     | Direction |
| ----------- | ---------------------------------------------------------- | ------------- | --------- |
| inter-layer | `data-model.objectschema.graph-view`                       | `accesses`    | outbound  |
| inter-layer | `technology.systemsoftware.network-x`                      | `serves`      | inbound   |
| intra-layer | `application.applicationfunction.network-metrics-function` | `assigned-to` | outbound  |
| intra-layer | `application.applicationfunction.sparql-query-function`    | `assigned-to` | outbound  |
| intra-layer | `application.applicationservice.graph-analysis-service`    | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.graph-engine`              | `realizes`    | outbound  |

### No-Op Sync Adapter {#no-op-sync-adapter}

**ID**: `application.applicationcomponent.no-op-sync-adapter`

**Type**: `applicationcomponent`

No-op implementation of the SyncTarget port — used when remote synchronization is not configured, all operations succeed without side effects allowing the versioning system to function normally in single-workspace scenarios

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                     | Predicate  | Direction |
| ----------- | --------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.sync-target`        | `realizes` | outbound  |
| intra-layer | `application.applicationservice.versioning-service` | `realizes` | outbound  |

### Ontology Chat Tools {#ontology-chat-tools}

**ID**: `application.applicationcomponent.ontology-chat-tools`

**Type**: `applicationcomponent`

Read tools over the ontology for chat and MCP: taxonomies, datasets, search, entities, neighbors, paths, predicates.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                                                        | Predicate   | Direction |
| ----------- | -------------------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.an-agent-finds-a-predicate-by-name-or-definition`              | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.an-agent-reads-a-classs-attribute-ids-without-the-whole-class` | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.list-tools-honour-limit-up-to-their-documented-maximum`        | `satisfies` | outbound  |
| intra-layer | `application.applicationcomponent.mcp-server`                                          | `uses`      | inbound   |
| intra-layer | `application.applicationservice.chat-service`                                          | `realizes`  | outbound  |
| intra-layer | `application.applicationservice.chat-tool`                                             | `realizes`  | outbound  |
| intra-layer | `application.applicationservice.embedding-service`                                     | `serves`    | inbound   |
| intra-layer | `application.applicationservice.individual-vector-index`                               | `serves`    | inbound   |
| intra-layer | `application.applicationservice.schema-vector-index`                                   | `serves`    | inbound   |

### Ontology Workspace Context {#ontology-workspace-context}

**ID**: `application.applicationcomponent.ontology-workspace-context`

**Type**: `applicationcomponent`

WorkspaceContext port over the ontology service: renders the page context a chat turn starts from.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                    | Predicate  | Direction |
| ----------- | -------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.chat-service`      | `realizes` | outbound  |
| intra-layer | `application.applicationservice.chat-settings`     | `realizes` | outbound  |
| intra-layer | `application.applicationservice.workspace-context` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`  | `serves`   | inbound   |

### OpenAI LLM Provider {#openai-llm-provider}

**ID**: `application.applicationcomponent.open-ai-llm-provider`

**Type**: `applicationcomponent`

LLM provider for OpenAI models (GPT-4o, GPT-4-turbo, GPT-3.5-turbo) — implements the LLMProvider protocol to provide access to OpenAI's API for knowledge extraction and pipeline tasks

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                        | Predicate  | Direction |
| ----------- | ------------------------------------------------------ | ---------- | --------- |
| inter-layer | `apm.span.llm-completion-span`                         | `monitors` | inbound   |
| intra-layer | `application.applicationcomponent.llm-provider-router` | `uses`     | inbound   |
| intra-layer | `application.applicationservice.extraction-service`    | `realizes` | outbound  |
| intra-layer | `application.applicationservice.llmprovider`           | `realizes` | outbound  |

### OpenRouter Chat Model {#openrouter-chat-model}

**ID**: `application.applicationcomponent.open-router-chat-model`

**Type**: `applicationcomponent`

ChatModel adapter for OpenRouter-hosted models, with tool calls.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| inter-layer | `technology.systemsoftware.httpx`                           | `serves`   | inbound   |
| intra-layer | `application.applicationcomponent.llm-provider-router`      | `uses`     | inbound   |
| intra-layer | `application.applicationservice.chat-model`                 | `realizes` | outbound  |
| intra-layer | `application.applicationservice.chat-service`               | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.open-router-llm-provider` | `uses`     | outbound  |

### OpenRouter LLM Provider {#openrouter-llm-provider}

**ID**: `application.applicationcomponent.open-router-llm-provider`

**Type**: `applicationcomponent`

LLMProvider adapter for the OpenRouter API, used by the provider router for pipeline LLM calls.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                           | Predicate  | Direction |
| ----------- | --------------------------------------------------------- | ---------- | --------- |
| inter-layer | `technology.systemsoftware.httpx`                         | `serves`   | inbound   |
| intra-layer | `application.applicationcomponent.llm-provider-router`    | `uses`     | inbound   |
| intra-layer | `application.applicationcomponent.open-router-chat-model` | `uses`     | inbound   |
| intra-layer | `application.applicationservice.extraction-service`       | `realizes` | outbound  |
| intra-layer | `application.applicationservice.llmprovider`              | `realizes` | outbound  |

### OWL Interchange Adapter {#owl-interchange-adapter}

**ID**: `application.applicationcomponent.owl-interchange-adapter`

**Type**: `applicationcomponent`

Infrastructure adapter implementing OWL (Web Ontology Language) serialization and deserialization for ontology round-trip import/export. A relationship type's owl:ObjectProperty is typed owl:TransitiveProperty, SymmetricProperty, ReflexiveProperty or FunctionalProperty from its predicate, and is owl:inverseOf an undeclared `&lt;type&gt;/inverse` node labelled with the predicate's inverse verb; import reads neither back. A taxonomy-scope export includes the taxonomy's relationship types.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                                           | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `data-model.objectschema.concept-scheme-entity`                           | `accesses`  | outbound  |
| inter-layer | `data-model.objectschema.predicate-entity`                                | `accesses`  | outbound  |
| inter-layer | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics` | `satisfies` | outbound  |
| intra-layer | `application.applicationservice.import-run-service`                       | `realizes`  | outbound  |
| intra-layer | `application.applicationservice.ontology-deserializer`                    | `realizes`  | outbound  |
| intra-layer | `application.applicationservice.ontology-serializer`                      | `realizes`  | outbound  |

### PDF Text Reader {#pdf-text-reader}

**ID**: `application.applicationcomponent.pdf-text-reader`

**Type**: `applicationcomponent`

SourceReader for PDFs: text layer page by page, headings from the outline.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `technology.systemsoftware.pypdf`               | `serves`   | inbound   |
| intra-layer | `application.applicationservice.source-reader`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.source-service` | `realizes` | outbound  |

### Pipeline Orchestrator Factory {#pipeline-orchestrator-factory}

**ID**: `application.applicationcomponent.pipeline-orchestrator-factory`

**Type**: `applicationcomponent`

Builds pipeline orchestrators, their state and run records from the registry's selected implementation and configuration.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationcomponent.background-run-executor`  | `uses`     | inbound   |
| intra-layer | `application.applicationservice.pipeline-selection-service` | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.decision-model-registry`  | `uses`     | outbound  |
| intra-layer | `application.applicationcomponent.llm-provider-router`      | `uses`     | outbound  |
| intra-layer | `application.applicationservice.llmprovider`                | `serves`   | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer` | `serves`   | inbound   |

### Plain Text Reader {#plain-text-reader}

**ID**: `application.applicationcomponent.plain-text-reader`

**Type**: `applicationcomponent`

SourceReader for plain text: one page, no headings.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.source-reader`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.source-service` | `realizes` | outbound  |

### Proposal Chat Tools {#proposal-chat-tools}

**ID**: `application.applicationcomponent.proposal-chat-tools`

**Type**: `applicationcomponent`

Chat/MCP tools to list, read, propose, land proposals and report DR spec drift. propose_changes and amend take, per operation, the claims it resolves (#2022). The proposal tools' descriptions say to split a decided proposal's reasons into claims and triage them (#2023).

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                                          | Predicate     | Direction |
| ----------- | ------------------------------------------------------------------------ | ------------- | --------- |
| inter-layer | `motivation.requirement.a-proposal-operation-never-drops-a-key-silently` | `satisfies`   | outbound  |
| inter-layer | `testing.testcasesketch.suggested-fix-lets-an-orphaning-change-through`  | `tests`       | inbound   |
| intra-layer | `application.applicationcomponent.mcp-server`                            | `uses`        | inbound   |
| intra-layer | `application.applicationfunction.mapping-check`                          | `assigned-to` | outbound  |
| intra-layer | `application.applicationfunction.mapping-in-use-check`                   | `assigned-to` | outbound  |
| intra-layer | `application.applicationfunction.mapping-rule-fix-suggestions`           | `assigned-to` | outbound  |
| intra-layer | `application.applicationfunction.mapping-rule-replacement-candidates`    | `assigned-to` | outbound  |
| intra-layer | `application.applicationservice.chat-service`                            | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.chat-tool`                               | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.advocate-service`                        | `serves`      | inbound   |

### Proposal Document Scripts {#proposal-document-scripts}

**ID**: `application.applicationcomponent.proposal-document-scripts`

**Type**: `applicationcomponent`

scripts/import_proposal_document.py and scripts/export_proposal_document.py: submit a proposal document from a file, and write any proposal as one, against a workspace.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                            | Predicate     | Direction |
| ----------- | ---------------------------------------------------------- | ------------- | --------- |
| intra-layer | `application.applicationfunction.proposal-document-export` | `assigned-to` | outbound  |
| intra-layer | `application.applicationfunction.proposal-document-import` | `assigned-to` | outbound  |

### RDFLib Query Engine Adapter {#rdflib-query-engine-adapter}

**ID**: `application.applicationcomponent.rdflib-query-engine-adapter`

**Type**: `applicationcomponent`

Semantic query engine implementation using RDFLib for RDF/SPARQL operations — provides the SemanticQueryEngine protocol interface via an RDFLib in-memory graph supporting SPARQL queries with validation

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                         | Predicate  | Direction |
| ----------- | ------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.concept-scheme-entity`         | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.ontology-class-entity`         | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.taxonomy-entity`               | `accesses` | outbound  |
| inter-layer | `technology.systemsoftware.rdflib`                      | `serves`   | inbound   |
| intra-layer | `application.applicationservice.graph-analysis-service` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.semantic-query-engine`  | `realizes` | outbound  |

### Request Guard {#request-guard}

**ID**: `application.applicationcomponent.request-guard`

**Type**: `applicationcomponent`

ASGI middleware refusing disallowed Origin and, when loopback-only, Host headers.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                                      | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `security.countermeasure.origin-and-host-request-guard`              | `realizes`   | outbound  |
| inter-layer | `technology.systemsoftware.fast-api`                                 | `serves`     | inbound   |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `aggregates` | inbound   |
| intra-layer | `application.applicationcomponent.local-server`                      | `composes`   | inbound   |

### Run Chat Tools {#run-chat-tools}

**ID**: `application.applicationcomponent.run-chat-tools`

**Type**: `applicationcomponent`

Chat/MCP tools to start refinement runs and read run status.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                               | Predicate  | Direction |
| ----------- | --------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationcomponent.mcp-server` | `uses`     | inbound   |
| intra-layer | `application.applicationservice.chat-service` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.chat-tool`    | `realizes` | outbound  |

### S3 Sync Adapter {#s3-sync-adapter}

**ID**: `application.applicationcomponent.s3-sync-adapter`

**Type**: `applicationcomponent`

Infrastructure adapter implementing remote sync via AWS S3 — pushes and pulls Parquet snapshots for cross-device ontology synchronization

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                     | Predicate  | Direction |
| ----------- | --------------------------------------------------- | ---------- | --------- |
| inter-layer | `apm.span.sync-span`                                | `monitors` | inbound   |
| inter-layer | `data-model.objectschema.change-event-entity`       | `accesses` | outbound  |
| inter-layer | `technology.systemsoftware.boto3`                   | `serves`   | inbound   |
| intra-layer | `application.applicationservice.sync-target`        | `realizes` | outbound  |
| intra-layer | `application.applicationservice.versioning-service` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.change-repository`  | `serves`   | inbound   |

### Schema Org Reference Source {#schema-org-reference-source}

**ID**: `application.applicationcomponent.schema-org-reference-source`

**Type**: `applicationcomponent`

Infrastructure adapter fetching type and property definitions from schema.org vocabulary for ontology enrichment

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `technology.systemsoftware.httpx`                    | `serves`   | inbound   |
| intra-layer | `application.applicationcomponent.grounding-adapter` | `uses`     | inbound   |
| intra-layer | `application.applicationservice.extraction-service`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.reference-source`    | `realizes` | outbound  |

### Sentence Transformer Embedding Adapter {#sentence-transformer-embedding-adapter}

**ID**: `application.applicationcomponent.sentence-transformer-embedding-adapter`

**Type**: `applicationcomponent`

Infrastructure adapter wrapping the sentence-transformers library — provides lazy-loaded semantic embedding generation (all-MiniLM-L12-v2) with sync and async interfaces for single and batch text encoding. With embedding.model_path set (the desktop app's bundled model) it loads the model from that folder instead of downloading it.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                             | Predicate     | Direction |
| ----------- | ----------------------------------------------------------- | ------------- | --------- |
| inter-layer | `apm.span.embedding-encode-span`                            | `monitors`    | inbound   |
| inter-layer | `technology.systemsoftware.sentence-transformers`           | `serves`      | inbound   |
| inter-layer | `technology.systemsoftware.spa-cy`                          | `serves`      | inbound   |
| intra-layer | `application.applicationfunction.embedding-generation`      | `assigned-to` | outbound  |
| intra-layer | `application.applicationservice.embedding-service`          | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.extraction-service`         | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.health-checkable-embedding` | `realizes`    | outbound  |

### Sklearn Clusterer {#sklearn-clusterer}

**ID**: `application.applicationcomponent.sklearn-clusterer`

**Type**: `applicationcomponent`

ClusteringPort adapter backed by scikit-learn, used to group candidate concepts.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                     | Predicate  | Direction |
| ----------- | --------------------------------------------------- | ---------- | --------- |
| inter-layer | `technology.systemsoftware.scikit-learn`            | `serves`   | inbound   |
| intra-layer | `application.applicationservice.clustering-port`    | `realizes` | outbound  |
| intra-layer | `application.applicationservice.extraction-service` | `realizes` | outbound  |

### SKOS Interchange Adapter {#skos-interchange-adapter}

**ID**: `application.applicationcomponent.skos-interchange-adapter`

**Type**: `applicationcomponent`

Infrastructure adapter implementing SKOS (Simple Knowledge Organization System) serialization and deserialization for ontology round-trip import/export in Turtle/RDF format

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                            | Predicate  | Direction |
| ----------- | ---------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.concept-scheme-entity`            | `accesses` | outbound  |
| inter-layer | `testing.testcoveragetarget.interchange-integration-tests` | `covers`   | inbound   |
| intra-layer | `application.applicationservice.import-run-service`        | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-deserializer`     | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-serializer`       | `realizes` | outbound  |

### Source Chat Tools {#source-chat-tools}

**ID**: `application.applicationcomponent.source-chat-tools`

**Type**: `applicationcomponent`

Chat/MCP tools to add, list, read and extract sources.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `security.countermeasure.source-path-allowlist` | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.mcp-server`   | `uses`     | inbound   |
| intra-layer | `application.applicationservice.chat-service`   | `realizes` | outbound  |
| intra-layer | `application.applicationservice.chat-tool`      | `realizes` | outbound  |

### SpaCy NLP Processor {#spacy-nlp-processor}

**ID**: `application.applicationcomponent.spa-cy-nlp-processor`

**Type**: `applicationcomponent`

Infrastructure adapter implementing NLP text processing using spaCy — performs named entity recognition, dependency parsing, and concept extraction

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                       | Predicate  | Direction |
| ----------- | ----------------------------------------------------- | ---------- | --------- |
| inter-layer | `apm.span.nlp-process-span`                           | `monitors` | inbound   |
| inter-layer | `technology.systemsoftware.spa-cy`                    | `serves`   | inbound   |
| inter-layer | `testing.testcoveragetarget.adapter-unit-tests`       | `covers`   | inbound   |
| intra-layer | `application.applicationservice.extraction-service`   | `realizes` | outbound  |
| intra-layer | `application.applicationservice.health-checkable-nlp` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.nlpprocessor`         | `realizes` | outbound  |

### SQLite Advocate Repository {#sqlite-advocate-repository}

**ID**: `application.applicationcomponent.sqlite-advocate-repository`

**Type**: `applicationcomponent`

Stores advocates, their kept persona versions, taxonomy panels and opinions in local.db (adapters/persistence/sqlite/advocate_repo.py: SQLiteAdvocateRepository, SQLiteAdvocateOpinionRepository).

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                   | Predicate  | Direction |
| ----------- | ------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.advocate`                | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.advocate-opinion`        | `accesses` | outbound  |
| intra-layer | `application.applicationservice.advocate-service` | `realizes` | outbound  |

### SQLite Approval Policy Repository {#sqlite-approval-policy-repository}

**ID**: `application.applicationcomponent.sqlite-approval-policy-repository`

**Type**: `applicationcomponent`

ApprovalPolicyRepository over local.db; one row per taxonomy.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.approval-policy-entity`            | `accesses` | outbound  |
| inter-layer | `data-store.collection.approval-policies`                   | `accesses` | outbound  |
| intra-layer | `application.applicationservice.approval-policy-repository` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.approval-policy-service`    | `realizes` | outbound  |

### SQLite Batch Repository {#sqlite-batch-repository}

**ID**: `application.applicationcomponent.sqlite-batch-repository`

**Type**: `applicationcomponent`

BatchRepository over local.db: batches of pipeline runs.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.batch-entity`                      | `accesses` | outbound  |
| inter-layer | `data-store.collection.batches`                             | `accesses` | outbound  |
| intra-layer | `application.applicationcomponent.background-run-executor`  | `uses`     | inbound   |
| intra-layer | `application.applicationservice.batch-repository`           | `realizes` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service` | `realizes` | outbound  |

### SQLite Change Proposal Repository {#sqlite-change-proposal-repository}

**ID**: `application.applicationcomponent.sqlite-change-proposal-repository`

**Type**: `applicationcomponent`

ChangeProposalRepository over local.db: proposals, their operations and decisions. Its list and count queries apply ProposalFilter in SQL, the search text as case-insensitive LIKE on title and rationale per word (wildcards escaped) or a prefix match on the lower-cased id.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.proposal`                          | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.proposal-decision-entity`          | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.proposal-entity`                   | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.proposal-filter`                   | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.proposed-operation`                | `accesses` | outbound  |
| inter-layer | `data-store.collection.proposal-decisions`                  | `accesses` | outbound  |
| inter-layer | `data-store.collection.proposal-operations`                 | `accesses` | outbound  |
| inter-layer | `data-store.collection.proposals-table`                     | `accesses` | outbound  |
| inter-layer | `testing.testcoveragetarget.adapter-integration-tests`      | `covers`   | inbound   |
| inter-layer | `testing.testcoveragetarget.proposal-search-and-short-id`   | `covers`   | inbound   |
| intra-layer | `application.applicationservice.change-proposal-repository` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`           | `realizes` | outbound  |

### SQLite Change Repository {#sqlite-change-repository}

**ID**: `application.applicationcomponent.sqlite-change-repository`

**Type**: `applicationcomponent`

SQLAlchemy-based repository for persisting versioning domain entities — implements the ChangeRepository protocol handling persistence of change events, entity versions, changesets, and proposals to SQLite

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                           | Predicate  | Direction |
| ----------- | --------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.change-event`                    | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.change-event-entity`             | `accesses` | outbound  |
| inter-layer | `data-store.collection.change-events`                     | `accesses` | outbound  |
| inter-layer | `testing.testcoveragetarget.versioning-integration-tests` | `covers`   | inbound   |
| intra-layer | `application.applicationservice.change-record-port`       | `realizes` | outbound  |
| intra-layer | `application.applicationservice.change-repository`        | `realizes` | outbound  |
| intra-layer | `application.applicationservice.versioning-service`       | `realizes` | outbound  |

### SQLite Claim Repository {#sqlite-claim-repository}

**ID**: `application.applicationcomponent.sqlite-claim-repository`

**Type**: `applicationcomponent`

ClaimRepository over local.db's claims table, with claim_notes (each note once) and claim_verdicts (verdict history) (#2028).

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                   | Predicate  | Direction |
| ----------- | ------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.claim-entity`            | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.claim-note`              | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.claim-verdict`           | `accesses` | outbound  |
| inter-layer | `data-store.collection.claim-notes`               | `accesses` | outbound  |
| inter-layer | `data-store.collection.claim-verdicts`            | `accesses` | outbound  |
| inter-layer | `data-store.collection.claims`                    | `accesses` | outbound  |
| intra-layer | `application.applicationservice.claim-repository` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.claim-service`    | `realizes` | outbound  |

### SQLite Conversation Repository {#sqlite-conversation-repository}

**ID**: `application.applicationcomponent.sqlite-conversation-repository`

**Type**: `applicationcomponent`

ConversationRepository: chat conversations and messages in operations.db.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                          | Predicate  | Direction |
| ----------- | -------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.chat-message-entity`            | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.conversation-entity`            | `accesses` | outbound  |
| inter-layer | `data-store.collection.chat-conversations`               | `accesses` | outbound  |
| inter-layer | `data-store.collection.chat-messages`                    | `accesses` | outbound  |
| intra-layer | `application.applicationservice.chat-service`            | `realizes` | outbound  |
| intra-layer | `application.applicationservice.conversation-repository` | `realizes` | outbound  |

### SQLite Entity Source Repository {#sqlite-entity-source-repository}

**ID**: `application.applicationcomponent.sqlite-entity-source-repository`

**Type**: `applicationcomponent`

EntitySourceRepository over local.db: the source passages entities were extracted from.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                           | Predicate  | Direction |
| ----------- | --------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.entity-source-entity`            | `accesses` | outbound  |
| inter-layer | `data-store.collection.entity-sources`                    | `accesses` | outbound  |
| intra-layer | `application.applicationservice.entity-source-repository` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`         | `realizes` | outbound  |

### SQLite Extraction Repository {#sqlite-extraction-repository}

**ID**: `application.applicationcomponent.sqlite-extraction-repository`

**Type**: `applicationcomponent`

SQLAlchemy-based implementation of the ExtractionRepository port — manages persistence of extraction results using SQLAlchemy ORM with full entity and layer execution metadata

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                        | Predicate  | Direction |
| ----------- | ------------------------------------------------------ | ---------- | --------- |
| inter-layer | `data-model.objectschema.extracted-entity`             | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.extraction-result`            | `accesses` | outbound  |
| inter-layer | `data-store.collection.extraction-results-table`       | `accesses` | outbound  |
| inter-layer | `data-store.collection.extraction-runs`                | `accesses` | outbound  |
| intra-layer | `application.applicationservice.extraction-repository` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.extraction-service`    | `realizes` | outbound  |

### SQLite Extraction Run Repository {#sqlite-extraction-run-repository}

**ID**: `application.applicationcomponent.sqlite-extraction-run-repository`

**Type**: `applicationcomponent`

ExtractionRunRepository over local.db.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                            | Predicate  | Direction |
| ----------- | ---------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.extraction-run`                   | `accesses` | outbound  |
| inter-layer | `data-store.collection.extraction-runs`                    | `accesses` | outbound  |
| intra-layer | `application.applicationservice.extraction-run-repository` | `realizes` | outbound  |

### SQLite Individual Vector Index {#sqlite-individual-vector-index}

**ID**: `application.applicationcomponent.sqlite-individual-vector-index`

**Type**: `applicationcomponent`

IndividualVectorIndex port over SQLite vector storage, for recognizing existing individuals.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                                  | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-store.collection.ontology-entities`                        | `accesses` | outbound  |
| intra-layer | `application.applicationcomponent.cascade-individual-recognizer` | `uses`     | inbound   |
| intra-layer | `application.applicationservice.individual-vector-index`         | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`                | `realizes` | outbound  |
| intra-layer | `application.applicationservice.embedding-service`               | `serves`   | inbound   |

### SQLite Interchange Repository {#sqlite-interchange-repository}

**ID**: `application.applicationcomponent.sqlite-interchange-repository`

**Type**: `applicationcomponent`

SQLAlchemy-based repository for interchange domain persistence — implements the ImportRunRepository port handling persistence of ImportRun entities and their change event correlations using SQLite

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                            | Predicate  | Direction |
| ----------- | ---------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.import-run`                       | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.import-run-entity`                | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.resolution-record`                | `accesses` | outbound  |
| inter-layer | `data-store.collection.batch-runs`                         | `accesses` | outbound  |
| inter-layer | `data-store.collection.import-runs-table`                  | `accesses` | outbound  |
| inter-layer | `testing.testcoveragetarget.interchange-integration-tests` | `covers`   | inbound   |
| intra-layer | `application.applicationservice.batch-run-repository`      | `realizes` | outbound  |
| intra-layer | `application.applicationservice.import-run-service`        | `realizes` | outbound  |

### SQLite Litmus Repository {#sqlite-litmus-repository}

**ID**: `application.applicationcomponent.sqlite-litmus-repository`

**Type**: `applicationcomponent`

Stores litmus tests, attachments and examples in local.db (adapters/persistence/sqlite/litmus_repo.py), sharing the ontology's sessions so a proposal apply or a revert changes them in the same transaction.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.litmus-test`           | `accesses` | outbound  |
| inter-layer | `data-store.collection.litmus-attachments`      | `accesses` | outbound  |
| inter-layer | `data-store.collection.litmus-examples`         | `accesses` | outbound  |
| inter-layer | `data-store.collection.litmus-tests`            | `accesses` | outbound  |
| intra-layer | `application.applicationservice.litmus-service` | `realizes` | outbound  |

### SQLite Ontology Repository {#sqlite-ontology-repository}

**ID**: `application.applicationcomponent.sqlite-ontology-repository`

**Type**: `applicationcomponent`

SQLAlchemy-based implementation of the OntologyRepository port — manages persistence of all ontology entities using a unified single-table inheritance pattern with node_type discriminator, enforcing invariants and maintaining referential integrity

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                        | Predicate  | Direction |
| ----------- | ------------------------------------------------------ | ---------- | --------- |
| inter-layer | `data-model.objectschema.attribute-definition-entity`  | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.concept-scheme-entity`        | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.dataset-entity`               | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.individual-class`             | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.individual-entity`            | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.ontology-class-entity`        | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.ontology-entity`              | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.predicate-entity`             | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.property-definition`          | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.property-definition-entity`   | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.relationship-entity`          | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.taxonomy-entity`              | `accesses` | outbound  |
| inter-layer | `data-store.collection.attribute-definitions`          | `accesses` | outbound  |
| inter-layer | `data-store.collection.datasets`                       | `accesses` | outbound  |
| inter-layer | `data-store.collection.individual-classes-table`       | `accesses` | outbound  |
| inter-layer | `data-store.collection.ontology-entities`              | `accesses` | outbound  |
| inter-layer | `data-store.collection.predicates`                     | `accesses` | outbound  |
| inter-layer | `data-store.collection.property-definitions-table`     | `accesses` | outbound  |
| inter-layer | `data-store.collection.relationships`                  | `accesses` | outbound  |
| inter-layer | `technology.systemsoftware.sqlalchemy`                 | `serves`   | inbound   |
| inter-layer | `testing.testcoveragetarget.adapter-integration-tests` | `covers`   | inbound   |
| inter-layer | `testing.testcoveragetarget.domain-unit-tests`         | `covers`   | inbound   |
| inter-layer | `testing.testcoveragetarget.route-integration-tests`   | `covers`   | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`   | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`      | `realizes` | outbound  |

### SQLite Pipeline Configuration Repository {#sqlite-pipeline-configuration-repository}

**ID**: `application.applicationcomponent.sqlite-pipeline-configuration-repository`

**Type**: `applicationcomponent`

User-created pipeline configurations in operations.db.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                         | Predicate  | Direction |
| ----------- | ------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.pipeline-configuration`        | `accesses` | outbound  |
| inter-layer | `data-model.objectschema.pipeline-configuration-entity` | `accesses` | outbound  |
| inter-layer | `data-store.collection.pipeline-configurations-table`   | `accesses` | outbound  |
| intra-layer | `application.applicationservice.pipeline-registry`      | `realizes` | outbound  |

### SQLite Pipeline Repository {#sqlite-pipeline-repository}

**ID**: `application.applicationcomponent.sqlite-pipeline-repository`

**Type**: `applicationcomponent`

PipelineRunRepository over local.db: pipeline runs (one table per pipeline type over batch_runs), their status, candidates and LLM metadata.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                                | Predicate  | Direction |
| ----------- | -------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.pipeline-run-entity`                  | `accesses` | outbound  |
| inter-layer | `data-store.collection.batch-runs`                             | `accesses` | outbound  |
| inter-layer | `data-store.collection.claim-triage-runs`                      | `accesses` | outbound  |
| inter-layer | `data-store.collection.individual-extraction-runs`             | `accesses` | outbound  |
| inter-layer | `data-store.collection.no-op-runs`                             | `accesses` | outbound  |
| inter-layer | `data-store.collection.notes-to-claims-runs`                   | `accesses` | outbound  |
| inter-layer | `data-store.collection.pipeline-runs`                          | `accesses` | outbound  |
| inter-layer | `data-store.collection.schema-extraction-runs`                 | `accesses` | outbound  |
| inter-layer | `data-store.collection.schema-node-connection-refinement-runs` | `accesses` | outbound  |
| inter-layer | `data-store.collection.schema-node-definition-refinement-runs` | `accesses` | outbound  |
| inter-layer | `data-store.collection.schema-node-grounding-runs`             | `accesses` | outbound  |
| inter-layer | `data-store.collection.schema-relationship-reflection-runs`    | `accesses` | outbound  |
| inter-layer | `testing.testcoveragetarget.adapter-integration-tests`         | `covers`   | inbound   |
| intra-layer | `application.applicationcomponent.background-run-executor`     | `uses`     | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-repository`       | `realizes` | outbound  |
| intra-layer | `application.applicationservice.pipeline-run-status-writer`    | `realizes` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service`    | `realizes` | outbound  |
| intra-layer | `application.applicationservice.source-run-reader`             | `realizes` | outbound  |

### SQLite Schema Vector Index {#sqlite-schema-vector-index}

**ID**: `application.applicationcomponent.sqlite-schema-vector-index`

**Type**: `applicationcomponent`

SchemaVectorIndex port: vector index over schema entities (classes, predicates) by definition.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-store.collection.ontology-entities`            | `accesses` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`    | `realizes` | outbound  |
| intra-layer | `application.applicationservice.schema-vector-index` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.clustering-port`     | `serves`   | inbound   |
| intra-layer | `application.applicationservice.embedding-service`   | `serves`   | inbound   |

### SQLite Source Repository {#sqlite-source-repository}

**ID**: `application.applicationcomponent.sqlite-source-repository`

**Type**: `applicationcomponent`

SourceRepository over local.db's sources table.

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                    | Predicate  | Direction |
| ----------- | -------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.source-entity`            | `accesses` | outbound  |
| inter-layer | `data-store.collection.sources`                    | `accesses` | outbound  |
| intra-layer | `application.applicationservice.source-repository` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.source-service`    | `realizes` | outbound  |

### SQLite Transaction Scope {#sqlite-transaction-scope}

**ID**: `application.applicationcomponent.sqlite-transaction-scope`

**Type**: `applicationcomponent`

TransactionScope over repositories sharing one session, so a use case commits or rolls back as a unit.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                                      | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `aggregates` | inbound   |
| intra-layer | `application.applicationservice.transaction-scope`                   | `realizes`   | outbound  |

### System Metrics Collector Adapter {#system-metrics-collector-adapter}

**ID**: `application.applicationcomponent.system-metrics-collector-adapter`

**Type**: `applicationcomponent`

Infrastructure adapter implementing the MetricsCollector port — aggregates health status from LLM providers, NLP pipeline, embedding model, and SQLite database connectivity; tracks service uptime

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.admin-service`              | `realizes` | outbound  |
| intra-layer | `application.applicationservice.metrics-collector`          | `realizes` | outbound  |
| intra-layer | `application.applicationservice.health-checkable-embedding` | `serves`   | inbound   |
| intra-layer | `application.applicationservice.health-checkable-llm`       | `serves`   | inbound   |
| intra-layer | `application.applicationservice.health-checkable-nlp`       | `serves`   | inbound   |

### Telemetry Lifecycle {#telemetry-lifecycle}

**ID**: `application.applicationcomponent.telemetry-lifecycle`

**Type**: `applicationcomponent`

Initializes and shuts down OpenTelemetry tracing and log export for the server.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                                      | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `technology.systemsoftware.open-telemetry-python-sdk`                | `serves`     | inbound   |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `aggregates` | inbound   |

### UI Static Route {#ui-static-route}

**ID**: `application.applicationcomponent.ui-static-route`

**Type**: `applicationcomponent`

Serves the built UI (server.ui_dir, ux/dist) at the server's own address: a 404 for a GET or HEAD outside /api and /mcp becomes the build file it names, or index.html for a client-side route; a missing /assets file stays a 404. Real routes, /docs and /openapi.json keep precedence.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                                      | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `technology.systemsoftware.fast-api`                                 | `serves`     | inbound   |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `aggregates` | inbound   |
| intra-layer | `application.applicationcomponent.local-server`                      | `composes`   | inbound   |

### Wikidata Reference Source {#wikidata-reference-source}

**ID**: `application.applicationcomponent.wikidata-reference-source`

**Type**: `applicationcomponent`

Infrastructure adapter fetching entity data from Wikidata SPARQL endpoint for ontology enrichment

#### Attributes

| Name | Value             |
| ---- | ----------------- |
| type | service-component |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `technology.systemsoftware.httpx`                    | `serves`   | inbound   |
| intra-layer | `application.applicationcomponent.grounding-adapter` | `uses`     | inbound   |
| intra-layer | `application.applicationservice.extraction-service`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.reference-source`    | `realizes` | outbound  |

### Workers AI Decision Model {#workers-ai-decision-model}

**ID**: `application.applicationcomponent.workers-ai-decision-model`

**Type**: `applicationcomponent`

DecisionModel adapter for the Workers AI state-plus-questions API (the Clef decision model).

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | external |

#### Relationships

| Type        | Related Element                                            | Predicate  | Direction |
| ----------- | ---------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationcomponent.decision-model-registry` | `uses`     | inbound   |
| intra-layer | `application.applicationservice.decision-model`            | `realizes` | outbound  |

### Extraction Completed Event {#extraction-completed-event}

**ID**: `application.applicationevent.extraction-completed-event`

**Type**: `applicationevent`

Domain event fired when an entity extraction pipeline run completes successfully. Carries the run's batch_run_id explicitly, so the change event recorder tags the change with it without an ambient context.

#### Attributes

| Name      | Value  |
| --------- | ------ |
| eventType | domain |

#### Relationships

| Type        | Related Element                                           | Predicate  | Direction |
| ----------- | --------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationprocess.background-task-executor` | `triggers` | outbound  |

### Graph Invalidated Event {#graph-invalidated-event}

**ID**: `application.applicationevent.graph-invalidated-event`

**Type**: `applicationevent`

Domain event fired when ontology changes require the in-memory knowledge graph to be rebuilt

#### Attributes

| Name      | Value  |
| --------- | ------ |
| eventType | domain |

#### Relationships

| Type        | Related Element                                           | Predicate  | Direction |
| ----------- | --------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationprocess.background-task-executor` | `triggers` | outbound  |

### Ontology Changed Event {#ontology-changed-event}

**ID**: `application.applicationevent.ontology-changed-event`

**Type**: `applicationevent`

Domain events fired when ontology entities are created, updated, or deleted (TaxonomyCreated, ClassCreated, ClassUpdated, ClassDeleted, ClassMoved, etc.)

#### Attributes

| Name      | Value  |
| --------- | ------ |
| eventType | domain |

#### Relationships

| Type        | Related Element                                           | Predicate  | Direction |
| ----------- | --------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationprocess.background-task-executor` | `triggers` | outbound  |

### Sync Completed Event {#sync-completed-event}

**ID**: `application.applicationevent.sync-completed-event`

**Type**: `applicationevent`

Domain event fired when a remote sync push or pull operation completes

#### Attributes

| Name      | Value  |
| --------- | ------ |
| eventType | domain |

#### Relationships

| Type        | Related Element                                           | Predicate  | Direction |
| ----------- | --------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationprocess.background-task-executor` | `triggers` | outbound  |

### Advocate Hit Rate {#advocate-hit-rate}

**ID**: `application.applicationfunction.advocate-hit-rate`

**Type**: `applicationfunction`

#2025: counts an advocate's judged claims (note source agent, naming the advocate) by verdict validity, per advocate and per persona version, with the number judged; read by list_advocates, the advocates API and the Advocates page.

#### Relationships

| Type        | Related Element                                                             | Predicate     | Direction |
| ----------- | --------------------------------------------------------------------------- | ------------- | --------- |
| inter-layer | `data-model.objectschema.advocate-hit-rate`                                 | `accesses`    | outbound  |
| inter-layer | `data-store.collection.claims`                                              | `accesses`    | outbound  |
| inter-layer | `motivation.requirement.agent-claims-stay-apart-from-peoples`               | `satisfies`   | outbound  |
| inter-layer | `testing.testcasesketch.hit-rate-counts-an-advocate-versions-judged-claims` | `tests`       | inbound   |
| intra-layer | `application.applicationcomponent.advocate-chat-tools`                      | `assigned-to` | inbound   |
| intra-layer | `application.applicationservice.advocate-service`                           | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.claim-service`                              | `serves`      | inbound   |

### Advocate lookup tools {#advocate-lookup-tools}

**ID**: `application.applicationfunction.advocate-lookup-tools`

**Type**: `applicationfunction`

adapters/chat/taxonomy_tools.py (#1782): taxonomy id -&gt; search_entities, get_entity, list_relationships and get_neighbors limited to that taxonomy (TaxonomyScopedTool over the chat's read tools, TaxonomyScope deciding membership): a call about an entity outside it is refused, one may name a scheme, class or relationship type by identifier, and list items naming an entity outside it are left out (outside_taxonomy_left_out counts them). Wired from app.py with the ChatModel port; an advocate gets lookup_rounds rounds (default 4) through the tool loop, and each call is recorded on its opinions. The tools read the taxonomy before the proposal is applied, and the briefing says so.

#### Relationships

| Type        | Related Element                                           | Predicate    | Direction |
| ----------- | --------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationservice.chat-tool`                | `realizes`   | outbound  |
| intra-layer | `application.applicationprocess.advocate-review-pipeline` | `depends-on` | inbound   |

### Anchored text edits {#anchored-text-edits}

**ID**: `application.applicationfunction.anchored-text-edits`

**Type**: `applicationfunction`

apply_text_edits (domain/versioning/text_edits.py) applies an ordered list of anchored edits to a text and names the edit whose anchor is missing or not unique. ProposalService uses it three ways: at propose and amend it resolves an update's edits against the current text into the operation's fields and base (and keeps the edits); at apply it applies them again to the current text and records the text it applied to; and staleness asks whether the anchors still match instead of comparing the field with base.

#### Relationships

| Type        | Related Element                                                                     | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `data-model.objectschema.text-edit`                                                 | `accesses`  | outbound  |
| inter-layer | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`            | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.an-anchored-edit-applies-to-the-current-text-or-goes-stale` | `satisfies` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                                   | `realizes`  | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                                   | `serves`    | inbound   |

### Boilerplate Section Skip {#boilerplate-section-skip}

**ID**: `application.applicationfunction.boilerplate-section-skip`

**Type**: `applicationfunction`

Finds the sections of a source text extraction leaves out: other-language copies and warranty, safety, legal and contact sections. Before it judges any section it checks the whole source is English by its share of English stopwords; a source that isn't is skipped by nothing, and its runs warn that the skip doesn't support its language. It also warns when a long source has too few headings for the skip to see its sections.

#### Relationships

| Type        | Related Element                                                                    | Predicate   | Direction |
| ----------- | ---------------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.the-boilerplate-skip-reports-a-language-it-doesnt-support` | `satisfies` | outbound  |
| inter-layer | `testing.testcasesketch.a-non-english-source-is-reported-not-skipped`              | `tests`     | inbound   |
| intra-layer | `application.applicationservice.source-extraction-service`                         | `realizes`  | outbound  |

### Claim Ref Resolution {#claim-ref-resolution}

**ID**: `application.applicationfunction.claim-ref-resolution`

**Type**: `applicationfunction`

Resolves a claim's entity names (class, scheme, taxonomy or relationship type identifier, or &lt;class identifier&gt;.&lt;attribute identifier&gt;) to entity ids in one taxonomy; names that resolve to nothing are returned as unresolved refs. Moved from notes_to_claims/context.py (EntityRefResolver) to domain/versioning/claim_refs.py so the notes-to-claims pipeline and the claims file importer share it.

#### Relationships

| Type        | Related Element                                           | Predicate     | Direction |
| ----------- | --------------------------------------------------------- | ------------- | --------- |
| inter-layer | `testing.testcoveragetarget.domain-unit-tests`            | `covers`      | inbound   |
| intra-layer | `application.applicationcomponent.claims-file-importer`   | `assigned-to` | inbound   |
| intra-layer | `application.applicationprocess.advocate-review-pipeline` | `depends-on`  | inbound   |
| intra-layer | `application.applicationprocess.notes-to-claims-pipeline` | `depends-on`  | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`      | `serves`      | inbound   |

### Definition Enrichment {#definition-enrichment}

**ID**: `application.applicationfunction.definition-enrichment`

**Type**: `applicationfunction`

Enriches schema-node definitions in the background and proposes them.

#### Relationships

| Type        | Related Element                                                        | Predicate    | Direction |
| ----------- | ---------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `business.businessfunction.schema-refinement`                          | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service`            | `realizes`   | outbound  |
| intra-layer | `application.applicationprocess.schema-definition-refinement-pipeline` | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`                   | `serves`     | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                      | `serves`     | inbound   |

### Domain import check {#domain-import-check}

**ID**: `application.applicationfunction.domain-import-check`

**Type**: `applicationfunction`

scripts/check_domain_imports.py: fails when domain/ imports infrastructure, imports another context's private names or modules, or constructs another context's application service; and when any import sits below the top of a module in domain/, adapters/, utils/, app.py or config.py without being a named deferral in DEFERRED_IMPORTS (heavy packages kept off the start-up path, #1721).

#### Relationships

| Type        | Related Element                                                                      | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------------------------ | ----------- | --------- |
| inter-layer | `motivation.requirement.contexts-depend-on-each-other-only-through-public-contracts` | `satisfies` | outbound  |

### Embedding Generation {#embedding-generation}

**ID**: `application.applicationfunction.embedding-generation`

**Type**: `applicationfunction`

Application function that generates vector embeddings for ontology entities using the SentenceTransformer adapter — stored as float32 BLOBs in local.db

#### Relationships

| Type        | Related Element                                                           | Predicate     | Direction |
| ----------- | ------------------------------------------------------------------------- | ------------- | --------- |
| inter-layer | `business.businessfunction.semantic-search`                               | `realizes`    | outbound  |
| inter-layer | `data-store.accesspattern.vector-similarity-search`                       | `serves`      | inbound   |
| intra-layer | `application.applicationcomponent.sentence-transformer-embedding-adapter` | `assigned-to` | inbound   |
| intra-layer | `application.applicationservice.extraction-service`                       | `realizes`    | outbound  |

### Evidence Pack Building {#evidence-pack-building}

**ID**: `application.applicationfunction.evidence-pack-building`

**Type**: `applicationfunction`

Assembles the evidence (definitions, peers, edges, intent) a decision model sees for a schema question.

#### Relationships

| Type        | Related Element                                                          | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------ | ------------ | --------- |
| inter-layer | `business.businessfunction.schema-refinement`                            | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service`              | `realizes`   | outbound  |
| intra-layer | `application.applicationprocess.advocate-review-pipeline`                | `depends-on` | inbound   |
| intra-layer | `application.applicationprocess.claim-triage-pipeline`                   | `depends-on` | inbound   |
| intra-layer | `application.applicationprocess.schema-relationship-reflection-pipeline` | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`                     | `serves`     | inbound   |

### Fix on the Owning Taxonomy {#fix-on-the-owning-taxonomy}

**ID**: `application.applicationfunction.fix-on-the-owning-taxonomy`

**Type**: `applicationfunction`

ProposalService: for each mapping use on another taxonomy, the open proposal on that taxonomy with an undecided operation that stops the rule (or the settings) naming the entity is the one that must land first (fixed_elsewhere: proposal id, title, status, the fixing seq and its status), computed on every read, no table or column; such a use carries no suggested fixes. propose_rule_fixes takes mapping and mapping_rule fixes for one taxonomy and adds them to the open proposal into_proposal_id names, or the taxonomy's one open proposal (next free seqs); proposes a new one (rationale naming the blocked proposal) when none is open or new_proposal is set; with several open and no choice it refuses with rule_fix_choose_proposal.

#### Relationships

| Type        | Related Element                                                                       | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `testing.testcasesketch.owning-taxonomy-fix-proposal-is-linked-to-the-blocked-change` | `tests`      | inbound   |
| intra-layer | `application.applicationfunction.mapping-in-use-check`                                | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                                     | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                                     | `serves`     | inbound   |

### Grounding Scoring {#grounding-scoring}

**ID**: `application.applicationfunction.grounding-scoring`

**Type**: `applicationfunction`

Scores external grounding candidates for a schema node.

#### Relationships

| Type        | Related Element                                                 | Predicate    | Direction |
| ----------- | --------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `business.businessfunction.schema-refinement`                   | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service`     | `realizes`   | outbound  |
| intra-layer | `application.applicationprocess.schema-node-grounding-pipeline` | `depends-on` | inbound   |

### In-Use Inspection {#in-use-inspection}

**ID**: `application.applicationfunction.in-use-inspection`

**Type**: `applicationfunction`

Finds what blocks deleting or retyping a schema entity (edges, individuals) and checks replacements.

#### Relationships

| Type        | Related Element                                            | Predicate    | Direction |
| ----------- | ---------------------------------------------------------- | ------------ | --------- |
| inter-layer | `motivation.requirement.breaking-changes-never-auto-apply` | `satisfies`  | outbound  |
| intra-layer | `application.applicationservice.proposal-service`          | `realizes`   | outbound  |
| intra-layer | `application.applicationfunction.mapping-in-use-check`     | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`       | `serves`     | inbound   |

### Individual Extraction Apply {#individual-extraction-apply}

**ID**: `application.applicationfunction.individual-extraction-apply`

**Type**: `applicationfunction`

Turns an individual-extraction run's candidates into a change proposal (individuals, classes, relationships, provenance).

#### Relationships

| Type        | Related Element                                            | Predicate   | Direction |
| ----------- | ---------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.individuals-belong-to-one-dataset` | `satisfies` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`          | `realizes`  | outbound  |
| intra-layer | `application.applicationservice.individual-recognizer`     | `serves`    | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`       | `serves`    | inbound   |

### Individual Pre-Review {#individual-pre-review}

**ID**: `application.applicationfunction.individual-pre-review`

**Type**: `applicationfunction`

The pre_review stage (domain/extraction/pre_review.py review_individuals; ExtractionService.review_individuals), called by SingleCallOrchestrator between find_individuals and derive_relationships when the configuration has a pre_review setting \{model, effort, max_tokens\}. One LLM call per section, against the same class catalog in a cached system prompt, given the section's text and its numbered individuals. It asks the split question where the split witness fires and the retype question of every individual, and answers split, retype or unsure per individual. The orchestrator replaces a split individual by its parts and gives a retyped one its new class before relating. An unusable answer keeps its individual as extracted; a failed call keeps the section's individuals and counts them as not reviewed in the run's metadata, never failing the run.

#### Attributes

| Name          | Value                                                                                                                                                                                    |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Input: section text, catalog, individuals. Output: per-individual PreReviewVerdict; the orchestrator replaces a split individual by its parts and a retyped one's class before relating. |

#### Relationships

| Type        | Related Element                                                         | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `data-model.objectschema.pipeline-configuration-entity`                 | `accesses`   | outbound  |
| inter-layer | `data-model.objectschema.pre-review-verdict`                            | `accesses`   | outbound  |
| inter-layer | `testing.testcasesketch.pre-review-verdicts-reach-the-proposal-visibly` | `tests`      | inbound   |
| inter-layer | `testing.testcasesketch.seeded-errors-are-built-and-scored-offline`     | `tests`      | inbound   |
| intra-layer | `application.applicationfunction.split-witness`                         | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.extraction-service`                     | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.source-extraction-service`              | `realizes`   | outbound  |
| intra-layer | `application.applicationfunction.split-witness`                         | `flows-to`   | inbound   |
| intra-layer | `application.applicationprocess.single-call-individual-extraction`      | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.extraction-port`                        | `serves`     | inbound   |
| intra-layer | `application.applicationservice.llmprovider`                            | `serves`     | inbound   |

### LLM Provider Routing {#llm-provider-routing}

**ID**: `application.applicationfunction.llm-provider-routing`

**Type**: `applicationfunction`

Application function that routes LLM requests to the appropriate provider (OpenAI, Anthropic) via the LLMProviderRouter in the llm adapter

#### Relationships

| Type        | Related Element                                        | Predicate     | Direction |
| ----------- | ------------------------------------------------------ | ------------- | --------- |
| intra-layer | `application.applicationcomponent.llm-provider-router` | `assigned-to` | inbound   |

### Mapping Check {#mapping-check}

**ID**: `application.applicationfunction.mapping-check`

**Type**: `applicationfunction`

Reports what is wrong with a stored mapping that proposals did not catch: broken references, guard values no longer allowed, and element rules an earlier unguarded rule for the same class makes unreachable. Each broken reference and disallowed guard value carries suggested_fixes from suggest_fixes (drop the parts that name it, narrow the guard, edit the settings or delete the rule), as ready operations without a seq, to propose on the mapping's source taxonomy.

#### Relationships

| Type        | Related Element                                                | Predicate     | Direction |
| ----------- | -------------------------------------------------------------- | ------------- | --------- |
| inter-layer | `api.operation.check-mapping`                                  | `realizes`    | inbound   |
| inter-layer | `testing.testcasesketch.check-problems-carry-suggested-fixes`  | `tests`       | inbound   |
| intra-layer | `application.applicationcomponent.proposal-chat-tools`         | `assigned-to` | inbound   |
| intra-layer | `application.applicationfunction.mapping-rule-fix-suggestions` | `depends-on`  | outbound  |

### Mapping In-Use Check {#mapping-in-use-check}

**ID**: `application.applicationfunction.mapping-in-use-check`

**Type**: `applicationfunction`

Finds the mapping rules (and mapping settings) that name an entity a proposal operation would remove: a class, predicate, relationship type or attribute delete, or an allowed value a guard tests. Flags them on review as mapping_in_use with the order to fix them (rules on another taxonomy are fixed on the owning taxonomy first), each use nothing in the proposal fixes yet carrying suggested fixes (Mapping Rule Fix Suggestions); apply refuses the operation until none names the entity.

#### Relationships

| Type        | Related Element                                                    | Predicate     | Direction |
| ----------- | ------------------------------------------------------------------ | ------------- | --------- |
| intra-layer | `application.applicationcomponent.proposal-chat-tools`             | `assigned-to` | inbound   |
| intra-layer | `application.applicationfunction.fix-on-the-owning-taxonomy`       | `depends-on`  | inbound   |
| intra-layer | `application.applicationfunction.in-use-inspection`                | `depends-on`  | outbound  |
| intra-layer | `application.applicationfunction.mapping-rule-fix-suggestions`     | `depends-on`  | inbound   |
| intra-layer | `application.applicationfunction.mapping-rules-at-risk`            | `depends-on`  | inbound   |
| intra-layer | `application.applicationfunction.staged-mapping-fixes-apply-first` | `depends-on`  | inbound   |

### Mapping Rule Choices {#mapping-rule-choices}

**ID**: `application.applicationfunction.mapping-rule-choices`

**Type**: `applicationfunction`

MappingService.choices: what each side of a mapping offers a rule, read from the two taxonomies: classes, predicates, relationship types and attributes (with their owner and allowed values), for the rule editor's pickers.

#### Relationships

| Type        | Related Element                                               | Predicate  | Direction |
| ----------- | ------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.get-mapping-choices`                           | `realizes` | inbound   |
| inter-layer | `data-model.objectschema.mapping-choices`                     | `accesses` | outbound  |
| inter-layer | `testing.testcasesketch.check-problems-carry-suggested-fixes` | `tests`    | inbound   |

### Mapping Rule Effect {#mapping-rule-effect}

**ID**: `application.applicationfunction.mapping-rule-effect`

**Type**: `applicationfunction`

rule_scope (domain/mapping/effect.py, pure) reads what a rule's params match in its source taxonomy's data: an element rule the individuals of its source class that pass its guard, a derived rule the individuals of its via classes, a containment rule the relationships of its relationship type, an identity, fold or relationship rule the relationships whose type uses its predicate. ProposalService counts them and takes a sample (up to 5) for each rule update a suggested fix makes, as RuleEffect; an entity the proposal creates matches nothing yet (names_new).

#### Relationships

| Type        | Related Element                                                       | Predicate    | Direction |
| ----------- | --------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `data-model.objectschema.rule-effect`                                 | `accesses`   | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                     | `realizes`   | outbound  |
| intra-layer | `application.applicationfunction.mapping-rule-replacement-candidates` | `depends-on` | inbound   |

### Mapping Rule Fix Suggestions {#mapping-rule-fix-suggestions}

**ID**: `application.applicationfunction.mapping-rule-fix-suggestions`

**Type**: `applicationfunction`

suggest_fixes (domain/mapping/fixes.py, pure): for one mapping use (a rule or a mapping's settings naming what a change removes), the edits that would stop it naming it, as whole mapping_rule or mapping operations, the ones that keep most of the rule first: retarget_rule (the delete names a successor), narrow_guard (only allowed values go), drop_parts (an optional guard, setter or list id goes), edit_settings, delete_rule (always). Each fix is checked with check_params / check_settings and must name nothing the change removes (a deleted class's attributes included). ProposalService.mapping_uses attaches them to each unfixed MappingUse with the seq each takes: the highest free seq ahead of the change (after the create of a successor it names), else the next after the proposal's last; a rule of another taxonomy gets no seq and no $ref successor.

#### Relationships

| Type        | Related Element                                                         | Predicate     | Direction |
| ----------- | ----------------------------------------------------------------------- | ------------- | --------- |
| inter-layer | `data-model.objectschema.suggested-fix`                                 | `accesses`    | outbound  |
| inter-layer | `testing.testcasesketch.suggested-fix-lets-an-orphaning-change-through` | `tests`       | inbound   |
| intra-layer | `application.applicationcomponent.proposal-chat-tools`                  | `assigned-to` | inbound   |
| intra-layer | `application.applicationfunction.mapping-check`                         | `depends-on`  | inbound   |
| intra-layer | `application.applicationfunction.mapping-in-use-check`                  | `depends-on`  | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                       | `realizes`    | outbound  |
| intra-layer | `application.applicationfunction.mapping-rule-replacement-candidates`   | `depends-on`  | inbound   |

### Mapping Rule Replacement Candidates {#mapping-rule-replacement-candidates}

**ID**: `application.applicationfunction.mapping-rule-replacement-candidates`

**Type**: `applicationfunction`

ProposalService gathers, for each pending class, predicate or relationship-type delete a mapping rule names, the entities that could take its place: the successor it names (proposed_replacement_id, an id or a $ref), a class's parent class, and entities of the same kind on the proposal's taxonomy with the same identifier or title (existing, or created by the proposal). Each candidate substitutes the deleted entity (and, for a class, each of its attributes by the candidate's same-identifier attribute). suggest_fixes turns each into its own retarget_rule (or edit_settings) fix with its basis (successor, parent, same_name); candidates that give the same params are offered once, the first basis kept. A rule of another taxonomy gets no candidate that names a $ref.

#### Relationships

| Type        | Related Element                                                                     | Predicate     | Direction |
| ----------- | ----------------------------------------------------------------------------------- | ------------- | --------- |
| inter-layer | `testing.testcasesketch.merge-rename-and-split-surface-a-replacement-for-each-rule` | `tests`       | inbound   |
| intra-layer | `application.applicationcomponent.proposal-chat-tools`                              | `assigned-to` | inbound   |
| intra-layer | `application.applicationfunction.mapping-rule-effect`                               | `depends-on`  | outbound  |
| intra-layer | `application.applicationfunction.mapping-rule-fix-suggestions`                      | `depends-on`  | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                                   | `realizes`    | outbound  |

### Mapping Rules At Risk {#mapping-rules-at-risk}

**ID**: `application.applicationfunction.mapping-rules-at-risk`

**Type**: `applicationfunction`

ProposalService.mapping_rules_at_risk: the open proposals whose pending or failed operations would orphan one of a mapping's rules or its settings. It takes the entities the mapping names (mapping_rule_refs, plus the class or relationship type that owns a named attribute), lists the open proposals with an undecided operation on one of them (ProposalFilter.target_ids), and keeps the mapping_uses of those proposals that are this mapping's, each with its proposal and operation and whether another operation of that proposal already fixes it.

#### Relationships

| Type        | Related Element                                        | Predicate    | Direction |
| ----------- | ------------------------------------------------------ | ------------ | --------- |
| inter-layer | `api.operation.get-mapping-rules-at-risk`              | `realizes`   | inbound   |
| inter-layer | `data-model.objectschema.mapping-rules-at-risk`        | `accesses`   | outbound  |
| inter-layer | `testing.testcasesketch.rules-at-risk-read`            | `tests`      | inbound   |
| intra-layer | `application.applicationfunction.mapping-in-use-check` | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`      | `realizes`   | outbound  |

### Network Metrics Function {#network-metrics-function}

**ID**: `application.applicationfunction.network-metrics-function`

**Type**: `applicationfunction`

Application function that computes graph network metrics (centrality, density, clustering) using NetworkX within the Graph Analysis bounded context

#### Relationships

| Type        | Related Element                                                   | Predicate     | Direction |
| ----------- | ----------------------------------------------------------------- | ------------- | --------- |
| intra-layer | `application.applicationcomponent.network-x-graph-engine-adapter` | `assigned-to` | inbound   |
| intra-layer | `application.applicationservice.graph-analysis-service`           | `realizes`    | outbound  |

### Proposal amendment {#proposal-amendment}

**ID**: `application.applicationfunction.proposal-amendment`

**Type**: `applicationfunction`

ProposalService.amend: replaces, adds and removes pending operations of an open proposal by seq in one call, validating and scoping them as propose does (dry_run too), keeping each replaced version in amendments; then the approval policy runs over what changed, as on propose.

#### Relationships

| Type        | Related Element                                                       | Predicate   | Direction |
| ----------- | --------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `data-model.objectschema.operation-amendment`                         | `accesses`  | outbound  |
| inter-layer | `motivation.requirement.a-proposer-amends-its-open-proposal-in-place` | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.an-amended-operation-shows-what-it-replaced`  | `satisfies` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                     | `realizes`  | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                     | `serves`    | inbound   |

### Proposal Document Export {#proposal-document-export}

**ID**: `application.applicationfunction.proposal-document-export`

**Type**: `applicationfunction`

export_document: any proposal as a context-studio-proposal document, each operation naming its target and the entities its fields point at by identifier, with its decision (status, reason, the reviewer's edits, what an applied create made, decided_at, decided_by); operations of a kind the document doesn't carry are listed under skipped.

#### Relationships

| Type        | Related Element                                                                           | Predicate     | Direction |
| ----------- | ----------------------------------------------------------------------------------------- | ------------- | --------- |
| inter-layer | `api.operation.get-proposal-document`                                                     | `realizes`    | inbound   |
| inter-layer | `motivation.requirement.a-proposal-document-names-distinguish-from-classes-by-identifier` | `satisfies`   | outbound  |
| inter-layer | `testing.testcasesketch.a-submitted-proposal-document-comes-back-with-its-decisions`      | `tests`       | inbound   |
| inter-layer | `testing.testcoveragetarget.interchange-integration-tests`                                | `covers`      | inbound   |
| intra-layer | `application.applicationcomponent.interchange-chat-tools`                                 | `assigned-to` | inbound   |
| intra-layer | `application.applicationcomponent.proposal-document-scripts`                              | `assigned-to` | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`                                      | `serves`      | inbound   |

### Proposal Document Import {#proposal-document-import}

**ID**: `application.applicationfunction.proposal-document-import`

**Type**: `applicationfunction`

read_document and import_document: check a context-studio-proposal document, resolve every name to the taxonomy's entities (or to ones created earlier in the document), and propose its operations as one change proposal through ProposalService. Reports every problem at once as ProposalDocumentError and stores nothing; an exported document's decisions are ignored.

#### Relationships

| Type        | Related Element                                                                           | Predicate     | Direction |
| ----------- | ----------------------------------------------------------------------------------------- | ------------- | --------- |
| inter-layer | `api.operation.import-proposal-document`                                                  | `realizes`    | inbound   |
| inter-layer | `motivation.requirement.a-proposal-document-names-distinguish-from-classes-by-identifier` | `satisfies`   | outbound  |
| inter-layer | `testing.testcasesketch.a-submitted-proposal-document-comes-back-with-its-decisions`      | `tests`       | inbound   |
| inter-layer | `testing.testcoveragetarget.interchange-integration-tests`                                | `covers`      | inbound   |
| intra-layer | `application.applicationcomponent.interchange-chat-tools`                                 | `assigned-to` | inbound   |
| intra-layer | `application.applicationcomponent.proposal-document-scripts`                              | `assigned-to` | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`                                      | `serves`      | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                                         | `serves`      | inbound   |

### Proposal linking {#proposal-linking}

**ID**: `application.applicationfunction.proposal-linking`

**Type**: `applicationfunction`

Records and reads proposal links (supersedes, reverses) for a proposal, both directions; #1667's reversal planning records its reverses link here.

#### Relationships

| Type        | Related Element                                                              | Predicate    | Direction |
| ----------- | ---------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `data-model.objectschema.proposal-link`                                      | `accesses`   | outbound  |
| inter-layer | `motivation.requirement.proposals-link-to-each-other-through-one-link-model` | `satisfies`  | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                            | `realizes`   | outbound  |
| intra-layer | `application.applicationfunction.proposal-withdrawal`                        | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                            | `serves`     | inbound   |

### Proposal withdrawal {#proposal-withdrawal}

**ID**: `application.applicationfunction.proposal-withdrawal`

**Type**: `applicationfunction`

ProposalService.withdraw: on an open proposal, rolls back what it applied (the revert path: RevertService, decisions superseded), marks its undecided operations withdrawn, sets the proposal withdrawn, and records a supersedes link from the proposal named as its replacement, if any. Refused when the rollback conflicts, with the blockers.

#### Relationships

| Type        | Related Element                                                 | Predicate    | Direction |
| ----------- | --------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `motivation.requirement.a-proposer-withdraws-its-open-proposal` | `satisfies`  | outbound  |
| intra-layer | `application.applicationfunction.proposal-linking`              | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`               | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.proposal-service`               | `serves`     | inbound   |

### Reversal Planning {#reversal-planning}

**ID**: `application.applicationfunction.reversal-planning`

**Type**: `applicationfunction`

Plans the reversal of a landed proposal from its run's change events, newest first: create to delete, update to update with fields = previous_state (base = current values, so staleness is detected), move fields to move, delete to a restore create that keeps the snapshot's id, relationship side effects to delete plus create; wires $refs between the planned operations (domain/versioning/reversal.py).

#### Attributes

| Name          | Value                                                                                                         |
| ------------- | ------------------------------------------------------------------------------------------------------------- |
| documentation | PR 10. Owned by ProposalService.propose_reversal; refuses while an open reversal of the same proposal exists. |

#### Relationships

| Type        | Related Element                                                             | Predicate   | Direction |
| ----------- | --------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.propose-reversal`                                            | `realizes`  | inbound   |
| inter-layer | `data-model.objectschema.change-event-entity`                               | `accesses`  | outbound  |
| inter-layer | `data-model.objectschema.proposal-entity`                                   | `accesses`  | outbound  |
| inter-layer | `data-model.objectschema.proposed-operation`                                | `accesses`  | outbound  |
| inter-layer | `data-store.collection.change-events`                                       | `accesses`  | outbound  |
| inter-layer | `data-store.collection.proposals-table`                                     | `accesses`  | outbound  |
| inter-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal` | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.reversal-restores-deleted-entities-with-their-ids`  | `satisfies` | outbound  |
| inter-layer | `testing.testcasesketch.reversal-restores-a-deleted-entity-with-its-id`     | `tests`     | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                           | `realizes`  | outbound  |
| intra-layer | `application.applicationservice.change-repository`                          | `serves`    | inbound   |

### Revert Preview {#revert-preview}

**ID**: `application.applicationfunction.revert-preview`

**Type**: `applicationfunction`

Lists the fields an in-place revert would overwrite: for each update event of the run, the fields whose current value differs from the event's new_state (edited since the apply). Read-only; no transaction.

#### Attributes

| Name          | Value                         |
| ------------- | ----------------------------- |
| documentation | PR 9. Lives on RevertService. |

#### Relationships

| Type        | Related Element                                                     | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.preview-revert`                                      | `realizes`  | inbound   |
| inter-layer | `data-model.objectschema.change-event-entity`                       | `accesses`  | outbound  |
| inter-layer | `data-model.objectschema.revert-preview-result`                     | `accesses`  | outbound  |
| inter-layer | `data-store.collection.change-events`                               | `accesses`  | outbound  |
| inter-layer | `motivation.requirement.in-place-revert-warns-of-overwritten-edits` | `satisfies` | outbound  |
| inter-layer | `testing.testcasesketch.revert-preview-lists-a-later-edit`          | `tests`     | inbound   |
| intra-layer | `application.applicationservice.revert-service`                     | `realizes`  | outbound  |
| intra-layer | `application.applicationservice.change-repository`                  | `serves`    | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`                | `serves`    | inbound   |

### Schema Connection Refinement Apply {#schema-connection-refinement-apply}

**ID**: `application.applicationfunction.schema-connection-refinement-apply`

**Type**: `applicationfunction`

Applies a connection-refinement run's connections as a proposal.

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `business.businessfunction.schema-refinement`        | `realizes` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`    | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-repository` | `serves`   | inbound   |

### Schema Definition Refinement Apply {#schema-definition-refinement-apply}

**ID**: `application.applicationfunction.schema-definition-refinement-apply`

**Type**: `applicationfunction`

Applies a definition-refinement run's definitions as a proposal.

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `business.businessfunction.schema-refinement`        | `realizes` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`    | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-repository` | `serves`   | inbound   |

### Schema Extraction Apply {#schema-extraction-apply}

**ID**: `application.applicationfunction.schema-extraction-apply`

**Type**: `applicationfunction`

Turns a schema-extraction run's candidates into a change proposal.

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `business.businessfunction.schema-refinement`        | `realizes` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`    | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-repository` | `serves`   | inbound   |

### Schema Grounding Apply {#schema-grounding-apply}

**ID**: `application.applicationfunction.schema-grounding-apply`

**Type**: `applicationfunction`

Applies a grounding run's chosen external references as a proposal.

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `business.businessfunction.schema-refinement`        | `realizes` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`    | `realizes` | outbound  |
| intra-layer | `application.applicationservice.ontology-repository` | `serves`   | inbound   |

### Schema Neighborhood Traversal {#schema-neighborhood-traversal}

**ID**: `application.applicationfunction.schema-neighborhood-traversal`

**Type**: `applicationfunction`

Collects a class's or property's neighborhood and extraction usage for refinement prompts.

#### Relationships

| Type        | Related Element                                                        | Predicate    | Direction |
| ----------- | ---------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `business.businessfunction.schema-refinement`                          | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service`            | `realizes`   | outbound  |
| intra-layer | `application.applicationprocess.notes-to-claims-pipeline`              | `depends-on` | inbound   |
| intra-layer | `application.applicationprocess.schema-connection-refinement-pipeline` | `depends-on` | inbound   |
| intra-layer | `application.applicationprocess.schema-definition-refinement-pipeline` | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.extraction-usage-repository`           | `serves`     | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`                   | `serves`     | inbound   |

### SPARQL Query Function {#sparql-query-function}

**ID**: `application.applicationfunction.sparql-query-function`

**Type**: `applicationfunction`

Application function that executes SPARQL queries over the in-memory graph constructed by RDFLib in the Graph Analysis bounded context

#### Relationships

| Type        | Related Element                                                   | Predicate     | Direction |
| ----------- | ----------------------------------------------------------------- | ------------- | --------- |
| inter-layer | `data-store.accesspattern.entity-by-parent-range-scan`            | `serves`      | inbound   |
| intra-layer | `application.applicationcomponent.network-x-graph-engine-adapter` | `assigned-to` | inbound   |
| intra-layer | `application.applicationservice.graph-analysis-service`           | `realizes`    | outbound  |

### Spec changes for a proposal {#spec-changes-for-a-proposal}

**ID**: `application.applicationfunction.spec-changes-for-a-proposal`

**Type**: `applicationfunction`

spec_changes_for: a decided proposal's applied operations as a cs-dr-spec-changes/1 document; what can't export is listed under skipped with why.

#### Relationships

| Type        | Related Element                                                                   | Predicate     | Direction |
| ----------- | --------------------------------------------------------------------------------- | ------------- | --------- |
| inter-layer | `motivation.requirement.one-unexportable-operation-never-blocks-a-dr-spec-export` | `satisfies`   | outbound  |
| intra-layer | `application.applicationcomponent.dr-spec-changes-exporter`                       | `assigned-to` | inbound   |

### Split Witness {#split-witness}

**ID**: `application.applicationfunction.split-witness`

**Type**: `applicationfunction`

Deterministic and free: marks the extracted titles the split question applies to (a list separator such as a comma, 'and', '&' or '/' between noun phrases, or several part or model numbers). It catches all 4 of Gate D's splits and fires on 10-20% of single_call's recorded benchmark titles, most of them legitimately compound goals and outcomes, so it is a precondition for asking, never a verdict.

#### Relationships

| Type        | Related Element                                                     | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `testing.testcasesketch.split-witness-fires-on-gate-ds-four-splits` | `tests`      | inbound   |
| intra-layer | `application.applicationfunction.individual-pre-review`             | `depends-on` | inbound   |
| intra-layer | `application.applicationfunction.individual-pre-review`             | `flows-to`   | outbound  |

### Staged Mapping Fixes Apply First {#staged-mapping-fixes-apply-first}

**ID**: `application.applicationfunction.staged-mapping-fixes-apply-first`

**Type**: `applicationfunction`

ProposalService apply ordering: operations apply in seq order, except that a chosen mapping-rule fix whose seq comes after the change it unblocks (none was free ahead of it) runs just ahead of that change. A fix that names a create made after the change runs after that create, and the change waits just after the fix. Seqs never move (clients such as DR join decisions to their plans by seq); the change applied without its fix is still refused.

#### Relationships

| Type        | Related Element                                                             | Predicate    | Direction |
| ----------- | --------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `testing.testcasesketch.staged-fix-applies-ahead-of-the-change-it-unblocks` | `tests`      | inbound   |
| intra-layer | `application.applicationfunction.mapping-in-use-check`                      | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                           | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                           | `serves`     | inbound   |

### Tool Loop {#tool-loop}

**ID**: `application.applicationfunction.tool-loop`

**Type**: `applicationfunction`

domain/chat/tool_loop.py: one turn of a tool-calling model over a fixed set of tools (model -&gt; tools -&gt; model until it answers without tools or uses up its rounds), storing nothing itself: messages go to a Transcript as they complete. Every tool call is answered, even one cut off, over the limit or interrupted, so the history stays valid. The chat assistant runs it over its stored conversation (ConversationTranscript); advocate review over an in-memory transcript (InMemoryTranscript).

#### Relationships

| Type        | Related Element                                           | Predicate    | Direction |
| ----------- | --------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationservice.chat-service`             | `realizes`   | outbound  |
| intra-layer | `application.applicationprocess.advocate-review-pipeline` | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.chat-model`               | `serves`     | inbound   |
| intra-layer | `application.applicationservice.chat-tool`                | `serves`     | inbound   |

### Domain Event Publication {#domain-event-publication}

**ID**: `application.applicationinteraction.domain-event-publication`

**Type**: `applicationinteraction`

In-process event publication pattern: domain services publish events via the EventPublisher port, the In-Process Event Publisher delivers them synchronously to registered handlers

#### Attributes

| Name    | Value             |
| ------- | ----------------- |
| pattern | publish-subscribe |

#### Relationships

| Type        | Related Element                                                      | Predicate     | Direction |
| ----------- | -------------------------------------------------------------------- | ------------- | --------- |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `assigned-to` | inbound   |

### External Reference Enrichment {#external-reference-enrichment}

**ID**: `application.applicationinteraction.external-reference-enrichment`

**Type**: `applicationinteraction`

Fire-and-forget interaction pattern where extraction enrichment requests are dispatched to multiple external reference sources concurrently

#### Attributes

| Name    | Value           |
| ------- | --------------- |
| pattern | fire-and-forget |

#### Relationships

| Type        | Related Element                                                      | Predicate     | Direction |
| ----------- | -------------------------------------------------------------------- | ------------- | --------- |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `assigned-to` | inbound   |

### LLM Provider Request {#llm-provider-request}

**ID**: `application.applicationinteraction.llm-provider-request`

**Type**: `applicationinteraction`

Request-reply interaction pattern between the Pipeline Service and LLM providers (OpenAI, Anthropic) routed through the LLM Provider Router

#### Attributes

| Name    | Value         |
| ------- | ------------- |
| pattern | request-reply |

#### Relationships

| Type        | Related Element                                                      | Predicate     | Direction |
| ----------- | -------------------------------------------------------------------- | ------------- | --------- |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `assigned-to` | inbound   |

### MCP Interface {#mcp-interface}

**ID**: `application.applicationinterface.mcp-interface`

**Type**: `applicationinterface`

The /mcp streamable-HTTP endpoint through which agent clients reach the chat, proposal, source, run, claim and interchange tools.

#### Attributes

| Name     | Value |
| -------- | ----- |
| protocol | HTTP  |

#### Relationships

| Type        | Related Element                               | Predicate  | Direction |
| ----------- | --------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.mcp-endpoint`                  | `uses`     | inbound   |
| inter-layer | `security.secureresource.mcp-endpoint`        | `exposes`  | outbound  |
| intra-layer | `application.applicationcomponent.mcp-server` | `provides` | inbound   |

### REST API Interface {#rest-api-interface}

**ID**: `application.applicationinterface.rest-api-interface`

**Type**: `applicationinterface`

HTTP REST interface exposed by FastAPI, providing all routes for ontology management, graph analysis, extraction, versioning, pipeline, and admin operations

#### Attributes

| Name          | Value |
| ------------- | ----- |
| interfaceType | api   |
| protocol      | HTTP  |

#### Relationships

| Type        | Related Element                                                      | Predicate     | Direction |
| ----------- | -------------------------------------------------------------------- | ------------- | --------- |
| inter-layer | `security.secureresource.local-rest-api`                             | `exposes`     | outbound  |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `provides`    | inbound   |
| intra-layer | `application.applicationservice.ontology-service`                    | `assigned-to` | outbound  |

### Advocate Review Pipeline {#advocate-review-pipeline}

**ID**: `application.applicationprocess.advocate-review-pipeline`

**Type**: `applicationprocess`

The advocate_review pipeline type (domain/pipelines/advocate_review/): input \{proposal_id, advocate_ids?, seqs?, taxonomy_id?, split_claims?\}; one item per advocate, defaulting to the taxonomy's panel and the proposal's pending operations. A briefing is built once without an LLM (BriefingBuilder: the taxonomy summary, the proposal, and per operation its change, an evidence pack and the schema neighbourhood). With the ChatModel port and the taxonomy's lookup tools wired (app.py) and lookup_rounds above 0, each advocate answers in a turn of the tool loop (advise_with_lookups), looking the taxonomy up for at most lookup_rounds rounds, every lookup recorded on its opinions; otherwise, or for a model no chat provider serves, with one JSON call through LLMProvider and no tools (advise(), a function other orchestrators can call). Its persona is the system prompt (system_prompt(): name, constituent, perspective, and its stated bar for oppose and concern only when it has one, so a persona with no bar is prompted exactly as before) and the model comes from its configuration_ref or the run's configuration (default Claude Sonnet 5.5). Malformed answers are dropped with a warning; a failed advocate records nothing and is named in the run's output; cited names are resolved to taxonomy ids. Opinions are recorded with the run id and the advocate's version and digest, with tokens, timing and lookup counts per advocate in the run's llm_metadata. When asked (#2024), it ends by splitting the run's oppose and concern opinions into claims and triaging them.

#### Relationships

| Type        | Related Element                                                   | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `business.businessprocess.ask-the-advocates`                      | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.advocates-advise-and-people-decide`       | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.an-advocate-can-state-its-bar-for-oppose` | `satisfies`  | outbound  |
| intra-layer | `application.applicationfunction.advocate-lookup-tools`           | `depends-on` | outbound  |
| intra-layer | `application.applicationfunction.claim-ref-resolution`            | `depends-on` | outbound  |
| intra-layer | `application.applicationfunction.evidence-pack-building`          | `depends-on` | outbound  |
| intra-layer | `application.applicationfunction.tool-loop`                       | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service`       | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.advocate-service`                 | `serves`     | inbound   |
| intra-layer | `application.applicationservice.chat-model`                       | `serves`     | inbound   |
| intra-layer | `application.applicationservice.claim-service`                    | `serves`     | inbound   |
| intra-layer | `application.applicationservice.llmprovider`                      | `serves`     | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`              | `serves`     | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer`       | `serves`     | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                 | `serves`     | inbound   |

### Alembic Migration Runner {#alembic-migration-runner}

**ID**: `application.applicationprocess.alembic-migration-runner`

**Type**: `applicationprocess`

Database schema migration process managed by Alembic. The desktop entry point runs it before serving (adapters/persistence/sqlite/migrate.py upgrade_to_head): each database that is behind is copied to &lt;name&gt;.pre-&lt;revision&gt;.bak first (once per revision, through SQLite's backup API), then upgraded to head; a database already at head is left alone. Started from source (python app.py), the server never migrates: require_head checks local.db and operations.db against head and the server exits naming python scripts/run_migrations.py &lt;local\|operations&gt; upgrade head when one is missing or behind (a revision from a newer branch is let through with a warning). Every op.create_index and op.drop_index in the migrations carries if_not_exists / if_exists, so a database whose indexes got ahead of its revision still upgrades; tests/unit/test_migration_index_operations.py keeps it so. When a request hits a missing table or column, the engines note the SQLite error (schema_errors.py) and the SchemaErrorExplainer middleware answers its 500 with the cause and the upgrade commands. scripts/run_migrations.py runs the same migrations by hand: it resolves both databases from the config the app loads (CONFIG_PATH, else local-server/config.json; relative paths relative to local-server/), from any working directory, unless --local-db-url or --operations-db-url is given.

#### Relationships

| Type        | Related Element                                                      | Predicate     | Direction |
| ----------- | -------------------------------------------------------------------- | ------------- | --------- |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `assigned-to` | inbound   |
| intra-layer | `application.applicationprocess.local-server-start-up`               | `flows-to`    | inbound   |

### Background Task Executor {#background-task-executor}

**ID**: `application.applicationprocess.background-task-executor`

**Type**: `applicationprocess`

Asynchronous background task executor that processes long-running operations (graph builds, extraction runs, sync operations) off the request thread

#### Relationships

| Type        | Related Element                                           | Predicate  | Direction |
| ----------- | --------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationevent.extraction-completed-event` | `triggers` | inbound   |
| intra-layer | `application.applicationevent.graph-invalidated-event`    | `triggers` | inbound   |
| intra-layer | `application.applicationevent.ontology-changed-event`     | `triggers` | inbound   |
| intra-layer | `application.applicationevent.sync-completed-event`       | `triggers` | inbound   |
| intra-layer | `application.applicationservice.configuration-store`      | `serves`   | inbound   |
| intra-layer | `application.applicationservice.metrics-collector`        | `serves`   | inbound   |

### Claim Triage Pipeline {#claim-triage-pipeline}

**ID**: `application.applicationprocess.claim-triage-pipeline`

**Type**: `applicationprocess`

Triages a taxonomy's claims with decision-model questions and saves each claim's answers. The categories it triages into come from the run's configuration; the default configuration carries a neutral category set (DEFAULT_CATEGORIES). scripts/bench_triage.py takes --categories, and uses DR's vocabulary (tests/integration/fixtures/dr_triage/categories.json) for the dr_spec taxonomy.

#### Relationships

| Type        | Related Element                                                            | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `business.businessprocess.triage-claims`                                   | `realizes`   | outbound  |
| inter-layer | `testing.testcasesketch.a-decided-proposals-reasons-become-triaged-claims` | `tests`      | inbound   |
| intra-layer | `application.applicationfunction.evidence-pack-building`                   | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service`                | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.claim-service`                             | `serves`     | inbound   |
| intra-layer | `application.applicationservice.decision-model`                            | `serves`     | inbound   |
| intra-layer | `application.applicationservice.decision-models`                           | `serves`     | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`                       | `serves`     | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer`                | `serves`     | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                          | `serves`     | inbound   |

### Find-Then-Type Individual Extraction {#find-then-type-individual-extraction}

**ID**: `application.applicationprocess.find-then-type-individual-extraction`

**Type**: `applicationprocess`

Individual extraction that finds mentions first, then types them against the full cached class catalog.

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| inter-layer | `business.businessprocess.extract-a-source-into-a-dataset`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.source-extraction-service`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.extraction-port`            | `serves`   | inbound   |

### Individual Extraction Pipeline {#individual-extraction-pipeline}

**ID**: `application.applicationprocess.individual-extraction-pipeline`

**Type**: `applicationprocess`

Default individual-extraction orchestration: mentions, typing against the taxonomy, recognition, proposal.

#### Relationships

| Type        | Related Element                                             | Predicate     | Direction |
| ----------- | ----------------------------------------------------------- | ------------- | --------- |
| inter-layer | `business.businessprocess.extract-a-source-into-a-dataset`  | `realizes`    | outbound  |
| intra-layer | `application.applicationcomponent.background-run-executor`  | `assigned-to` | inbound   |
| intra-layer | `application.applicationservice.pipeline-selection-service` | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.source-extraction-service`  | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.extraction-port`            | `serves`      | inbound   |
| intra-layer | `application.applicationservice.llmprovider`                | `serves`      | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer` | `serves`      | inbound   |

### Litmus Drafting Pipeline {#litmus-drafting-pipeline}

**ID**: `application.applicationprocess.litmus-drafting-pipeline`

**Type**: `applicationprocess`

The litmus_drafting pipeline type (domain/pipelines/litmus_drafting/): input \{taxonomy_id, max_pairs?, exclude_dataset_ids?\}. Finds confusable class pairs in the taxonomy: first those the reviewed gold says were mixed up (a person applied an extracted individual with another class than proposed, ranked by how often), then sibling classes (same concept scheme and parent) whose embeddings are close, ranked by cosine. A pair a non-retired test already sits on both classes of is skipped, and so is one with too few gold passages on either side. For each pair (one item each) an LLM drafts one yes/no question from both classes' definitions, distinguish-from notes, evidence signals and a few gold passages of each, saying which class a yes means. The draft is measured against held-out gold passages of both classes with the litmus decision model and keep rule (LitmusMeasurement.measure_draft, nothing recorded). The drafts the keep rule would keep are proposed as one review-only proposal on the taxonomy: per test its create, two attachments (toward the class a yes means, away from the other) and its measured gold examples (origin gold), with the agreement in the rationale. Tests advise only; the proposed tests start as drafts. The run's result lists every pair with its source, draft, agreement and outcome, and the LLM and decision-model cost.

#### Relationships

| Type        | Related Element                                                            | Predicate   | Direction |
| ----------- | -------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `data-model.objectschema.operation-draft`                                  | `accesses`  | outbound  |
| inter-layer | `data-model.objectschema.proposal-decision-entity`                         | `accesses`  | outbound  |
| inter-layer | `motivation.requirement.a-litmus-test-is-kept-only-when-measured-reliable` | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.litmus-tests-change-only-through-proposals`        | `satisfies` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service`                | `realizes`  | outbound  |
| intra-layer | `application.applicationservice.litmus-measurement`                        | `serves`    | inbound   |
| intra-layer | `application.applicationservice.litmus-service`                            | `serves`    | inbound   |
| intra-layer | `application.applicationservice.llmprovider`                               | `serves`    | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`                       | `serves`    | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer`                | `serves`    | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                          | `serves`    | inbound   |

### Local Server Lifecycle {#local-server-lifecycle}

**ID**: `application.applicationprocess.local-server-lifecycle`

**Type**: `applicationprocess`

What the desktop shell does with the server process, in order: stop a leftover server named in server.pid (only if its command line has desktop_entry.py); spawn python -I -B desktop_entry.py with --data-dir, --log-dir, --ui-dir, optional --model-dir and --exit-on-stdin-eof, stdin and stdout piped, stderr to server-stderr.log; read the CS_READY line; poll /api/v1/admin/health for up to 120 s; navigate the window to http://127.0.0.1:&lt;port&gt;/. A server that exits or never gets healthy leads to the error page; Restart repeats the sequence. On quit the shell closes stdin, waits up to 10 s, then kills. kill -9 of the shell closes stdin, so the server stops by itself.

#### Attributes

| Name          | Value                                                                                                                                                                                 |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Trigger: the app launches or the user presses Restart. Result: the window shows the UI, or the error page with the log folder. Timings per phase are appended to startup-timings.log. |

#### Relationships

| Type        | Related Element                                        | Predicate     | Direction |
| ----------- | ------------------------------------------------------ | ------------- | --------- |
| intra-layer | `application.applicationcomponent.desktop-shell`       | `assigned-to` | inbound   |
| intra-layer | `application.applicationprocess.local-server-start-up` | `flows-to`    | outbound  |

### Local Server Start-Up {#local-server-start-up}

**ID**: `application.applicationprocess.local-server-start-up`

**Type**: `applicationprocess`

Desktop start-up (desktop_entry.py, run by the shell as python -I -B desktop_entry.py --data-dir D --log-dir L --model-dir M --ui-dir U \[--exit-on-stdin-eof\]): sets SSL_CERT_FILE to certifi's bundle unless set, makes the data and log folders (0700), writes config.json with every database in the data folder on first run (0600) and points embedding.model_path at the bundled model and server.ui_dir at the bundled UI each run, sets the log folder, upgrades local.db and operations.db to head (backing an existing one up first), then imports the app and serves it. serve() binds 127.0.0.1 and ::1 itself (server.port, else 8765; a free port when taken), passes the sockets to uvicorn, writes runtime.json and prints CS_READY once listening, and stops when stdin closes if asked.

#### Attributes

| Name          | Value                                                                                                                                                                                                                         |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Steps: configure_tls; make_folders; chdir to the data folder and set CONFIG_PATH; prepare_config; set_log_dir; upgrade_databases; import app; serve. Result: the server listening with nothing written inside its own folder. |

#### Relationships

| Type        | Related Element                                                      | Predicate     | Direction |
| ----------- | -------------------------------------------------------------------- | ------------- | --------- |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `assigned-to` | inbound   |
| intra-layer | `application.applicationcomponent.local-server`                      | `assigned-to` | inbound   |
| intra-layer | `application.applicationprocess.local-server-lifecycle`              | `flows-to`    | inbound   |
| intra-layer | `application.applicationprocess.alembic-migration-runner`            | `flows-to`    | outbound  |

### No-Op Pipeline {#no-op-pipeline}

**ID**: `application.applicationprocess.no-op-pipeline`

**Type**: `applicationprocess`

A pipeline that does nothing, registered for exercising the run lifecycle.

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationservice.pipeline-selection-service` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.llmprovider`                | `serves`   | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer` | `serves`   | inbound   |

### Notes To Claims Pipeline {#notes-to-claims-pipeline}

**ID**: `application.applicationprocess.notes-to-claims-pipeline`

**Type**: `applicationprocess`

Splits notes into claims against the taxonomy and stores them. Entity names resolve through claim ref resolution; category hints come from the run's configuration, whose default is the neutral category set. Scope proposal_id reads a proposal's op:&lt;operation id&gt; notes, decision:&lt;decision id&gt; reasons and (#2024) its advocates' oppose and concern opinions as opinion:&lt;opinion id&gt; notes (source agent, naming the advocate and persona version; affected ids the cited ids plus the operation's target; proposed change the suggested change). Each note is stored once (#2028). A re-split supersedes the claims it no longer produces instead of deleting them (#2028).

#### Relationships

| Type        | Related Element                                                     | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `data-model.objectschema.claim-entity`                              | `accesses`   | outbound  |
| inter-layer | `data-model.objectschema.claim-note`                                | `accesses`   | outbound  |
| inter-layer | `data-model.objectschema.proposal-decision-entity`                  | `accesses`   | outbound  |
| inter-layer | `business.businessprocess.triage-claims`                            | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.a-claim-never-loses-a-judgment`             | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.agent-claims-stay-apart-from-peoples`       | `satisfies`  | outbound  |
| inter-layer | `testing.testcasesketch.a-forced-re-split-supersedes-judged-claims` | `tests`      | inbound   |
| inter-layer | `testing.testcasesketch.advocate-concerns-split-into-agent-claims`  | `tests`      | inbound   |
| intra-layer | `application.applicationfunction.claim-ref-resolution`              | `depends-on` | outbound  |
| intra-layer | `application.applicationfunction.schema-neighborhood-traversal`     | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service`         | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.claim-service`                      | `serves`     | inbound   |
| intra-layer | `application.applicationservice.llmprovider`                        | `serves`     | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`                | `serves`     | inbound   |
| intra-layer | `application.applicationservice.opinion-service`                    | `serves`     | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer`         | `serves`     | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                   | `serves`     | inbound   |

### Open Individual Extraction {#open-individual-extraction}

**ID**: `application.applicationprocess.open-individual-extraction`

**Type**: `applicationprocess`

spaCy-driven open individual extraction (open_v1) without a fixed catalog.

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| inter-layer | `business.businessprocess.extract-a-source-into-a-dataset`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.source-extraction-service`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.embedding-service`          | `serves`   | inbound   |
| intra-layer | `application.applicationservice.llmprovider`                | `serves`   | inbound   |
| intra-layer | `application.applicationservice.nlpprocessor`               | `serves`   | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`        | `serves`   | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer` | `serves`   | inbound   |
| intra-layer | `application.applicationservice.schema-vector-index`        | `serves`   | inbound   |

### Open Schema Extraction {#open-schema-extraction}

**ID**: `application.applicationprocess.open-schema-extraction`

**Type**: `applicationprocess`

spaCy-driven open schema extraction (open_v1).

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| inter-layer | `business.businessprocess.extract-a-source-into-a-dataset`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.source-extraction-service`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.clustering-port`            | `serves`   | inbound   |
| intra-layer | `application.applicationservice.embedding-service`          | `serves`   | inbound   |
| intra-layer | `application.applicationservice.llmprovider`                | `serves`   | inbound   |
| intra-layer | `application.applicationservice.nlpprocessor`               | `serves`   | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer` | `serves`   | inbound   |
| intra-layer | `application.applicationservice.reference-source`           | `serves`   | inbound   |

### Reference Data Import Process {#reference-data-import-process}

**ID**: `application.applicationprocess.reference-data-import-process`

**Type**: `applicationprocess`

Batch import process for loading external reference data from ConceptNet, DBpedia, schema.org into reference.db

#### Relationships

| Type        | Related Element                                                      | Predicate     | Direction |
| ----------- | -------------------------------------------------------------------- | ------------- | --------- |
| intra-layer | `application.applicationcollaboration.hexagonal-port-adapter-wiring` | `assigned-to` | inbound   |

### Schema Connection Refinement Pipeline {#schema-connection-refinement-pipeline}

**ID**: `application.applicationprocess.schema-connection-refinement-pipeline`

**Type**: `applicationprocess`

Proposes missing or better connections between schema nodes.

#### Relationships

| Type        | Related Element                                                 | Predicate    | Direction |
| ----------- | --------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationfunction.schema-neighborhood-traversal` | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service`     | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.llmprovider`                    | `serves`     | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer`     | `serves`     | inbound   |

### Schema Definition Refinement Pipeline {#schema-definition-refinement-pipeline}

**ID**: `application.applicationprocess.schema-definition-refinement-pipeline`

**Type**: `applicationprocess`

Proposes improved definitions for schema nodes from their neighborhood and enrichment.

#### Relationships

| Type        | Related Element                                                 | Predicate    | Direction |
| ----------- | --------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationfunction.definition-enrichment`         | `depends-on` | outbound  |
| intra-layer | `application.applicationfunction.schema-neighborhood-traversal` | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service`     | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.llmprovider`                    | `serves`     | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`            | `serves`     | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer`     | `serves`     | inbound   |

### Schema Extraction Pipeline {#schema-extraction-pipeline}

**ID**: `application.applicationprocess.schema-extraction-pipeline`

**Type**: `applicationprocess`

Extracts candidate classes, attributes, property definitions and connections from text, with disambiguation and placement.

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| inter-layer | `business.businessprocess.extract-a-source-into-a-dataset`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service` | `realizes` | outbound  |
| intra-layer | `application.applicationservice.source-extraction-service`  | `realizes` | outbound  |
| intra-layer | `application.applicationservice.llmprovider`                | `serves`   | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`        | `serves`   | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer` | `serves`   | inbound   |

### Schema Node Grounding Pipeline {#schema-node-grounding-pipeline}

**ID**: `application.applicationprocess.schema-node-grounding-pipeline`

**Type**: `applicationprocess`

Grounds schema nodes in external references (Wikidata, DBpedia, ConceptNet, schema.org) and scores candidates.

#### Relationships

| Type        | Related Element                                             | Predicate     | Direction |
| ----------- | ----------------------------------------------------------- | ------------- | --------- |
| intra-layer | `application.applicationcomponent.grounding-adapter`        | `assigned-to` | inbound   |
| intra-layer | `application.applicationfunction.grounding-scoring`         | `depends-on`  | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service` | `realizes`    | outbound  |
| intra-layer | `application.applicationservice.grounding-adapter-port`     | `serves`      | inbound   |
| intra-layer | `application.applicationservice.llmprovider`                | `serves`      | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`        | `serves`      | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer` | `serves`      | inbound   |

### Schema Relationship Reflection Pipeline {#schema-relationship-reflection-pipeline}

**ID**: `application.applicationprocess.schema-relationship-reflection-pipeline`

**Type**: `applicationprocess`

Asks the decision model sorting questions about relationship types and proposes the planned changes.

#### Relationships

| Type        | Related Element                                             | Predicate    | Direction |
| ----------- | ----------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationfunction.evidence-pack-building`    | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service` | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.decision-model`             | `serves`     | inbound   |
| intra-layer | `application.applicationservice.decision-models`            | `serves`     | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`        | `serves`     | inbound   |
| intra-layer | `application.applicationservice.pipeline-run-status-writer` | `serves`     | inbound   |
| intra-layer | `application.applicationservice.proposal-service`           | `serves`     | inbound   |

### Single-Call Individual Extraction {#single-call-individual-extraction}

**ID**: `application.applicationprocess.single-call-individual-extraction`

**Type**: `applicationprocess`

Individual extraction in one LLM call over the source and catalog (the default implementation), then find_then_type's per-chunk relate step with the predicates each subject class allows, on the configuration's model (Opus 5.5). The relate step was kept over one call for individuals and relationships together (R1) on 2026-12-04 (#1970).

#### Relationships

| Type        | Related Element                                             | Predicate    | Direction |
| ----------- | ----------------------------------------------------------- | ------------ | --------- |
| inter-layer | `business.businessprocess.extract-a-source-into-a-dataset`  | `realizes`   | outbound  |
| intra-layer | `application.applicationfunction.individual-pre-review`     | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service` | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.source-extraction-service`  | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.extraction-port`            | `serves`     | inbound   |
| intra-layer | `application.applicationservice.litmus-advice`              | `serves`     | inbound   |

### Admin Service {#admin-service}

**ID**: `application.applicationservice.admin-service`

**Type**: `applicationservice`

Domain service for system administration — aggregates health checks from metrics, embedding, NLP, and LLM components; manages application configuration sections; tracks background task lifecycle

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                     | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.get-background-task`                                 | `references` | inbound   |
| inter-layer | `api.operation.get-configuration`                                   | `references` | inbound   |
| inter-layer | `api.operation.get-database-health`                                 | `references` | inbound   |
| inter-layer | `api.operation.get-embedding-health`                                | `references` | inbound   |
| inter-layer | `api.operation.get-mcp-connection-details`                          | `references` | inbound   |
| inter-layer | `api.operation.get-nlp-health`                                      | `references` | inbound   |
| inter-layer | `api.operation.get-service-metrics`                                 | `references` | inbound   |
| inter-layer | `api.operation.get-stats-trends`                                    | `references` | inbound   |
| inter-layer | `api.operation.get-system-health`                                   | `references` | inbound   |
| inter-layer | `api.operation.get-tasks-health`                                    | `references` | inbound   |
| inter-layer | `api.operation.list-background-tasks`                               | `references` | inbound   |
| inter-layer | `api.operation.reset-configuration`                                 | `references` | inbound   |
| inter-layer | `api.operation.update-configuration-section`                        | `references` | inbound   |
| inter-layer | `product.softwarecapability.workspace-administration`               | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.json-file-config-store`           | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.system-metrics-collector-adapter` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.configuration-store`                | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.metrics-collector`                  | `depends-on` | outbound  |

### Advocate Service {#advocate-service}

**ID**: `application.applicationservice.advocate-service`

**Type**: `applicationservice`

domain/advocacy/: AdvocateService creates, updates and retires advocates (each edit bumps its version and digest, and each version of the persona is kept), sets a taxonomy's panel, and says which advocates a review asks (advocates_to_ask: those named, or the panel; refused when there is nobody to ask, shared by the REST route and the advocate_review pipeline); OpinionService (opinions.py) records opinions and reads a proposal's or an operation's opinions, each with why it is stale against the proposal's operations and the advocate's current version.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                           | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.ask-advocates`                                             | `references` | inbound   |
| inter-layer | `api.operation.create-advocate`                                           | `references` | inbound   |
| inter-layer | `api.operation.get-advocate`                                              | `references` | inbound   |
| inter-layer | `api.operation.get-panel`                                                 | `references` | inbound   |
| inter-layer | `api.operation.list-advocates`                                            | `references` | inbound   |
| inter-layer | `api.operation.list-proposal-opinions`                                    | `references` | inbound   |
| inter-layer | `api.operation.retire-advocate`                                           | `references` | inbound   |
| inter-layer | `api.operation.set-panel`                                                 | `references` | inbound   |
| inter-layer | `api.operation.update-advocate`                                           | `references` | inbound   |
| inter-layer | `data-model.objectschema.advocate`                                        | `accesses`   | outbound  |
| inter-layer | `data-model.objectschema.advocate-opinion`                                | `accesses`   | outbound  |
| inter-layer | `product.feature.advocate-hit-rate`                                       | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.an-opinion-goes-stale-when-its-operation-changes` | `satisfies`  | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-advocate-repository`             | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.advocate-hit-rate`                       | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.advocate-chat-tools`                    | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.canon-demo-dataset-loader`              | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.proposal-chat-tools`                    | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.advocate-review-pipeline`                 | `serves`     | outbound  |

### ApprovalPolicyRepository {#approvalpolicyrepository}

**ID**: `application.applicationservice.approval-policy-repository`

**Type**: `applicationservice`

Hexagonal port: each taxonomy's approval policy (at most one per taxonomy).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                      | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.sqlite-approval-policy-repository` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.approval-policy-service`             | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                    | `depends-on` | inbound   |

### Approval Policy Service {#approval-policy-service}

**ID**: `application.applicationservice.approval-policy-service`

**Type**: `applicationservice`

Reads and sets a taxonomy's approval policy: which proposal operations auto-apply.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                                              | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.get-approval-policy`                                                          | `references` | inbound   |
| inter-layer | `api.operation.set-approval-policy`                                                          | `references` | inbound   |
| inter-layer | `business.businessservice.proposal-adjudication-service`                                     | `realizes`   | outbound  |
| inter-layer | `product.feature.approval-policy`                                                            | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.an-operation-without-a-probability-never-meets-the-probability-rule` | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `satisfies`  | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-approval-policy-repository`                         | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.approval-policy-repository`                                  | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`                                         | `depends-on` | outbound  |

### BatchRepository {#batchrepository}

**ID**: `application.applicationservice.batch-repository`

**Type**: `applicationservice`

Hexagonal port: persists and retrieves pipeline batch entities.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                            | Predicate  | Direction |
| ----------- | ---------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationcomponent.sqlite-batch-repository` | `realizes` | inbound   |
| intra-layer | `application.applicationcomponent.background-run-executor` | `serves`   | outbound  |

### BatchRunRepository {#batchrunrepository}

**ID**: `application.applicationservice.batch-run-repository`

**Type**: `applicationservice`

Hexagonal port: persists and queries batch runs (import and extraction).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                  | Predicate    | Direction |
| ----------- | ---------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.sqlite-interchange-repository` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.import-run-service`              | `depends-on` | inbound   |

### Bundle Export Service {#bundle-export-service}

**ID**: `application.applicationservice.bundle-export-service`

**Type**: `applicationservice`

Exports one taxonomy as a Context Studio bundle (v3), with the mappings it owns; each predicate entry lists its inverse and its four OWL characteristics. Exports list no previous identifiers and no revision.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                           | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.export-bundle`                                             | `references` | inbound   |
| inter-layer | `data-model.objectschema.predicate-entity`                                | `accesses`   | outbound  |
| inter-layer | `business.businessservice.client-interchange-service`                     | `realizes`   | outbound  |
| inter-layer | `product.feature.export-bundle`                                           | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.bundle-renames-re-import-as-updates`              | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics` | `satisfies`  | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`                      | `depends-on` | outbound  |

### Bundle Import Service {#bundle-import-service}

**ID**: `application.applicationservice.bundle-import-service`

**Type**: `applicationservice`

Plans a Context Studio bundle (v3, with its mappings; v0 to v2 still import) against the workspace and proposes it as one change proposal; a re-import proposes only what changed. A predicate entry's inverse and OWL characteristics are set only when the entry carries them. A class, attribute, relationship type or predicate is matched on its identifier, then on its previous_identifiers, so a rename plans an update (and a move) rather than a delete and a create. The bundle's revision is recorded on the proposal. A dry run validates the whole import, a new taxonomy included, and writes nothing. With apply it applies every non-breaking operation; with apply_breaking too, the breaking ones (a demo dataset loading a taxonomy it creates, where a required attribute created with its class can break nothing).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                           | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.import-bundle`                                             | `references` | inbound   |
| inter-layer | `data-model.objectschema.predicate-entity`                                | `accesses`   | outbound  |
| inter-layer | `business.businessservice.client-interchange-service`                     | `realizes`   | outbound  |
| inter-layer | `product.softwarecapability.client-interchange`                           | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.bundle-import-records-its-source-revision`        | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.bundle-renames-re-import-as-updates`              | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics` | `satisfies`  | outbound  |
| inter-layer | `testing.testcoveragetarget.interchange-integration-tests`                | `covers`     | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`                      | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.transaction-scope`                        | `depends-on` | outbound  |
| intra-layer | `application.applicationcomponent.canon-demo-dataset-loader`              | `serves`     | outbound  |

### ChangeProposalRepository {#changeproposalrepository}

**ID**: `application.applicationservice.change-proposal-repository`

**Type**: `applicationservice`

Port for storing and querying change proposals. The list and count queries share one filter, ProposalFilter (taxonomy, status, source, landed with nothing-to-land left out, implementation, dataset, source, pipeline type, and the search text: words in the title or rationale or the start of the id); operation_tallies counts operations by op, kind, status and scope without loading them.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                                         | Predicate    | Direction |
| ----------- | --------------------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `data-model.objectschema.operation-count`                                               | `accesses`   | outbound  |
| inter-layer | `data-model.objectschema.proposal-filter`                                               | `accesses`   | outbound  |
| inter-layer | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`                 | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.the-proposals-list-filters-in-the-query-and-has-a-summary-form` | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.unlanded-lists-only-proposals-with-something-to-land`           | `satisfies`  | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-change-proposal-repository`                    | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                                       | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.source-extraction-service`                              | `depends-on` | inbound   |

### ChangeRecordPort {#changerecordport}

**ID**: `application.applicationservice.change-record-port`

**Type**: `applicationservice`

Hexagonal port: records change events to the audit trail.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                               | Predicate   | Direction |
| ----------- | ------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.every-applied-proposal-is-revertible` | `satisfies` | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-change-repository`   | `realizes`  | inbound   |
| intra-layer | `application.applicationcomponent.change-event-recorder`      | `serves`    | outbound  |

### ChangeRepository {#changerepository}

**ID**: `application.applicationservice.change-repository`

**Type**: `applicationservice`

Hexagonal port: persists and queries change events.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                             | Predicate    | Direction |
| ----------- | ----------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.sqlite-change-repository` | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.duck-db-sync-adapter`     | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.s3-sync-adapter`          | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.reversal-planning`         | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.revert-preview`            | `serves`     | outbound  |
| intra-layer | `application.applicationservice.revert-service`             | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.versioning-service`         | `depends-on` | inbound   |

### ChatModel {#chatmodel}

**ID**: `application.applicationservice.chat-model`

**Type**: `applicationservice`

Hexagonal port: a streaming, tool-calling chat model.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                           | Predicate    | Direction |
| ----------- | --------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.anthropic-chat-model`   | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.open-router-chat-model` | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.llm-provider-router`    | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.tool-loop`               | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.advocate-review-pipeline` | `serves`     | outbound  |
| intra-layer | `application.applicationservice.chat-service`             | `depends-on` | inbound   |

### Chat Service {#chat-service}

**ID**: `application.applicationservice.chat-service`

**Type**: `applicationservice`

Runs chat conversations: each user turn is one run of the tool loop over the stored conversation (ConversationTranscript stores each message as it completes), answering tool calls a killed turn left dangling first.

#### Attributes

| Name        | Value        |
| ----------- | ------------ |
| serviceType | asynchronous |

#### Relationships

| Type        | Related Element                                                   | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.create-conversation`                               | `references` | inbound   |
| inter-layer | `api.operation.delete-conversation`                               | `references` | inbound   |
| inter-layer | `api.operation.get-chat-status`                                   | `references` | inbound   |
| inter-layer | `api.operation.get-conversation`                                  | `references` | inbound   |
| inter-layer | `api.operation.list-conversations`                                | `references` | inbound   |
| inter-layer | `api.operation.send-message`                                      | `references` | inbound   |
| inter-layer | `business.businessservice.agent-context-service`                  | `realizes`   | outbound  |
| inter-layer | `product.softwarecapability.chat-assistant`                       | `realizes`   | outbound  |
| inter-layer | `testing.testcoveragetarget.chat-and-mcp-integration-tests`       | `covers`     | inbound   |
| intra-layer | `application.applicationcomponent.advocate-chat-tools`            | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.anthropic-chat-model`           | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.claim-chat-tools`               | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.interchange-chat-tools`         | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.ontology-chat-tools`            | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.ontology-workspace-context`     | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.open-router-chat-model`         | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.proposal-chat-tools`            | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.run-chat-tools`                 | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.source-chat-tools`              | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-conversation-repository` | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.tool-loop`                       | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.chat-model`                       | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.chat-settings`                    | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.chat-tool`                        | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.conversation-repository`          | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.workspace-context`                | `depends-on` | outbound  |

### ChatSettings {#chatsettings}

**ID**: `application.applicationservice.chat-settings`

**Type**: `applicationservice`

Hexagonal port: chat configuration, read on every turn so changes apply at once.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                               | Predicate    | Direction |
| ----------- | ------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.chat-assistant`                   | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.ontology-workspace-context` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.chat-service`                 | `depends-on` | inbound   |

### ChatTool {#chattool}

**ID**: `application.applicationservice.chat-tool`

**Type**: `applicationservice`

Hexagonal port: a tool the assistant or an MCP agent can call; it reads the workspace or proposes changes a person reviews. The one tool registry behind chat and MCP.

#### Attributes

| Name        | Value        |
| ----------- | ------------ |
| serviceType | asynchronous |

#### Relationships

| Type        | Related Element                                           | Predicate    | Direction |
| ----------- | --------------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.agent-access-over-mcp`        | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.advocate-chat-tools`    | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.claim-chat-tools`       | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.interchange-chat-tools` | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.litmus-chat-tools`      | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.ontology-chat-tools`    | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.proposal-chat-tools`    | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.run-chat-tools`         | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.source-chat-tools`      | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.advocate-lookup-tools`   | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.chat-service`             | `depends-on` | inbound   |
| intra-layer | `application.applicationcomponent.mcp-server`             | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.tool-loop`               | `serves`     | outbound  |

### ClaimRepository {#claimrepository}

**ID**: `application.applicationservice.claim-repository`

**Type**: `applicationservice`

Hexagonal port: a taxonomy's claims.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                            | Predicate    | Direction |
| ----------- | ---------------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.claims-triage`                 | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-claim-repository` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.claim-service`             | `depends-on` | inbound   |

### Claim Service {#claim-service}

**ID**: `application.applicationservice.claim-service`

**Type**: `applicationservice`

A taxonomy's claims: submit by key, triage, verdicts, export. Each claim reads a state derived from its record: open (untriaged), triaged, judged, resolved (an operation naming it applied), not a defect (judged works as designed, judgment call or out of scope) or superseded; lists filter by state (default: still needing attention) and by the proposal a claim's note came from (#2022, #2023, #2028). A changed or cleared verdict keeps the earlier one in the claim's verdict history (#2028); a re-split supersedes the claims it no longer produces instead of deleting them, deleting only those never triaged or judged (#2028). A note's text is stored once (#2028). Marks claims resolved when the operation naming them applies (#2022), records a person's agree on a claim from their own decision reason (#2023), and gives advocate hit rates from judged claims (#2025).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                     | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.agree-with-claim`                                    | `references` | inbound   |
| inter-layer | `api.operation.clear-claim-verdict`                                 | `references` | inbound   |
| inter-layer | `api.operation.export-claims`                                       | `references` | inbound   |
| inter-layer | `api.operation.get-claim`                                           | `references` | inbound   |
| inter-layer | `api.operation.list-claims`                                         | `references` | inbound   |
| inter-layer | `api.operation.set-claim-verdict`                                   | `references` | inbound   |
| inter-layer | `api.operation.submit-claims`                                       | `references` | inbound   |
| inter-layer | `data-model.objectschema.claim-verdict`                             | `accesses`   | outbound  |
| inter-layer | `business.businessservice.proposal-adjudication-service`            | `realizes`   | outbound  |
| inter-layer | `product.feature.advocate-concerns-become-claims`                   | `realizes`   | outbound  |
| inter-layer | `product.feature.advocate-hit-rate`                                 | `realizes`   | outbound  |
| inter-layer | `product.feature.claim-history`                                     | `realizes`   | outbound  |
| inter-layer | `product.feature.claims-from-conversations`                         | `realizes`   | outbound  |
| inter-layer | `product.feature.import-claims-file`                                | `realizes`   | outbound  |
| inter-layer | `product.feature.proposal-review-splits-its-reasons-into-claims`    | `realizes`   | outbound  |
| inter-layer | `product.feature.proposals-resolve-claims`                          | `realizes`   | outbound  |
| inter-layer | `product.softwarecapability.claims-triage`                          | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.a-claim-never-loses-a-judgment`             | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment` | `satisfies`  | outbound  |
| inter-layer | `testing.testcoveragetarget.versioning-integration-tests`           | `covers`     | inbound   |
| intra-layer | `application.applicationcomponent.claims-file-importer`             | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.dr-claims-importer`               | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-claim-repository`          | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.claim-repository`                   | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`                | `depends-on` | outbound  |
| intra-layer | `application.applicationcomponent.claim-chat-tools`                 | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.claims-file-importer`             | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.dr-claims-importer`               | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.advocate-hit-rate`                 | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.advocate-review-pipeline`           | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.claim-triage-pipeline`              | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.notes-to-claims-pipeline`           | `serves`     | outbound  |
| intra-layer | `application.applicationservice.claim-triage-categories`            | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                   | `depends-on` | inbound   |

### Claim Triage Categories {#claim-triage-categories}

**ID**: `application.applicationservice.claim-triage-categories`

**Type**: `applicationservice`

The categories a claim's verdict may take, as its triage was configured: the categories of the configuration version its triage run was pinned to; for an untriaged claim, or one triaged without a run (imported), those of the run behind the taxonomy's most recently triaged claim; else the default triage configuration's. A configuration that lists none takes the default set, as the orchestrator does.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                             | Predicate    | Direction |
| ----------- | ----------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.get-claim-categories`                        | `references` | inbound   |
| inter-layer | `product.feature.claims-page`                               | `realizes`   | outbound  |
| inter-layer | `testing.testcoveragetarget.domain-unit-tests`              | `covers`     | inbound   |
| intra-layer | `application.applicationservice.claim-service`              | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.pipeline-run-repository`    | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service` | `depends-on` | outbound  |

### ClusteringPort {#clusteringport}

**ID**: `application.applicationservice.clustering-port`

**Type**: `applicationservice`

Hexagonal port: clusters embedding vectors.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                               | Predicate  | Direction |
| ----------- | ------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationcomponent.sklearn-clusterer`          | `realizes` | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-schema-vector-index` | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.open-schema-extraction`       | `serves`   | outbound  |

### ConfigurationStore {#configurationstore}

**ID**: `application.applicationservice.configuration-store`

**Type**: `applicationservice`

Hexagonal port: persists and retrieves application configuration.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                           | Predicate    | Direction |
| ----------- | --------------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.workspace-administration`     | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.json-file-config-store` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.admin-service`            | `depends-on` | inbound   |
| intra-layer | `application.applicationprocess.background-task-executor` | `serves`     | outbound  |

### ConversationRepository {#conversationrepository}

**ID**: `application.applicationservice.conversation-repository`

**Type**: `applicationservice`

Hexagonal port: stores chat conversations and their messages.

#### Attributes

| Name        | Value        |
| ----------- | ------------ |
| serviceType | asynchronous |

#### Relationships

| Type        | Related Element                                                   | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.sqlite-conversation-repository` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.chat-service`                     | `depends-on` | inbound   |

### DecisionModel {#decisionmodel}

**ID**: `application.applicationservice.decision-model`

**Type**: `applicationservice`

Hexagonal port: one configured decision-model instance (choice, score, yes/no probabilities).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                          | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------ | ------------ | --------- |
| intra-layer | `application.applicationcomponent.llm-decision-model`                    | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.workers-ai-decision-model`             | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.claim-triage-pipeline`                   | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.schema-relationship-reflection-pipeline` | `serves`     | outbound  |
| intra-layer | `application.applicationservice.litmus-advice`                           | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.litmus-measurement`                      | `depends-on` | inbound   |

### DecisionModels {#decisionmodels}

**ID**: `application.applicationservice.decision-models`

**Type**: `applicationservice`

Hexagonal port: looks up configured decision-model instances.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                          | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------------ | ---------- | --------- |
| inter-layer | `product.softwarecapability.decision-models`                             | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.decision-model-registry`               | `realizes` | inbound   |
| intra-layer | `application.applicationprocess.claim-triage-pipeline`                   | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.schema-relationship-reflection-pipeline` | `serves`   | outbound  |

### DemoDatasetLoader {#demodatasetloader}

**ID**: `application.applicationservice.demo-dataset-loader`

**Type**: `applicationservice`

Hexagonal port: discovers and loads pre-curated demo datasets.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                              | Predicate    | Direction |
| ----------- | ------------------------------------------------------------ | ------------ | --------- |
| intra-layer | `application.applicationcomponent.canon-demo-dataset-loader` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.demo-dataset-service`        | `depends-on` | inbound   |

### Demo Dataset Service {#demo-dataset-service}

**ID**: `application.applicationservice.demo-dataset-service`

**Type**: `applicationservice`

Lists and loads demo datasets through the DemoDatasetLoader port.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                              | Predicate    | Direction |
| ----------- | ------------------------------------------------------------ | ------------ | --------- |
| inter-layer | `api.operation.list-demo-datasets`                           | `references` | inbound   |
| inter-layer | `api.operation.load-demo-dataset`                            | `references` | inbound   |
| inter-layer | `product.feature.demo-dataset-loader`                        | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.canon-demo-dataset-loader` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.demo-dataset-loader`         | `depends-on` | outbound  |

### Drift Import Service {#drift-import-service}

**ID**: `application.applicationservice.drift-import-service`

**Type**: `applicationservice`

Reports or proposes the drift between a client's spec (DR) and its taxonomy.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                                           | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.dr-spec-drift`                                                             | `references` | inbound   |
| inter-layer | `business.businessservice.client-interchange-service`                                     | `realizes`   | outbound  |
| inter-layer | `product.feature.check-drift`                                                             | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client` | `satisfies`  | outbound  |
| intra-layer | `application.applicationcomponent.dr-spec-drift-planner`                                  | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.dr-spec-reader`                                         | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.drift-planner`                                            | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`                                         | `depends-on` | outbound  |

### DriftPlanner {#driftplanner}

**ID**: `application.applicationservice.drift-planner`

**Type**: `applicationservice`

Hexagonal port: compares one kind of client source (the DR spec) with the taxonomy that mirrors it.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                          | Predicate    | Direction |
| ----------- | -------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.dr-spec-drift-planner` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.drift-import-service`    | `depends-on` | inbound   |

### EmbeddingService {#embeddingservice}

**ID**: `application.applicationservice.embedding-service`

**Type**: `applicationservice`

Hexagonal port: embeds text into vector space.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                           | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.caching-embedding-service`              | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.sentence-transformer-embedding-adapter` | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.caching-embedding-service`              | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.cascade-individual-recognizer`          | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.ontology-chat-tools`                    | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-individual-vector-index`         | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-schema-vector-index`             | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.open-individual-extraction`               | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.open-schema-extraction`                   | `serves`     | outbound  |
| intra-layer | `application.applicationservice.extraction-service`                       | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.ontology-service`                         | `depends-on` | inbound   |

### EntitySourceRepository {#entitysourcerepository}

**ID**: `application.applicationservice.entity-source-repository`

**Type**: `applicationservice`

Hexagonal port: the source passages behind applied entities.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                    | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------ | ------------ | --------- |
| intra-layer | `application.applicationcomponent.sqlite-entity-source-repository` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                  | `depends-on` | inbound   |

### ExtractionPort {#extractionport}

**ID**: `application.applicationservice.extraction-port`

**Type**: `applicationservice`

Hexagonal port: what the pipelines context needs from the extraction context (extract_triples); decouples the individual-extraction orchestrator from ExtractionService, which satisfies it structurally.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                       | Predicate | Direction |
| ----------- | --------------------------------------------------------------------- | --------- | --------- |
| intra-layer | `application.applicationfunction.individual-pre-review`               | `serves`  | outbound  |
| intra-layer | `application.applicationprocess.find-then-type-individual-extraction` | `serves`  | outbound  |
| intra-layer | `application.applicationprocess.individual-extraction-pipeline`       | `serves`  | outbound  |
| intra-layer | `application.applicationprocess.single-call-individual-extraction`    | `serves`  | outbound  |

### ExtractionRepository {#extractionrepository}

**ID**: `application.applicationservice.extraction-repository`

**Type**: `applicationservice`

Hexagonal port: persistence of extraction results.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                 | Predicate    | Direction |
| ----------- | --------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.source-extraction`                  | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-extraction-repository` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.extraction-service`             | `depends-on` | inbound   |

### ExtractionRunRepository {#extractionrunrepository}

**ID**: `application.applicationservice.extraction-run-repository`

**Type**: `applicationservice`

Hexagonal port: persistence of extraction runs.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                     | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.source-extraction`                      | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-extraction-run-repository` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.extraction-service`                 | `depends-on` | inbound   |

### Extraction Service {#extraction-service}

**ID**: `application.applicationservice.extraction-service`

**Type**: `applicationservice`

Domain service orchestrating four-layer knowledge extraction pipeline (KG context, LLM, NLP, reference enrichment) — coordinates layer execution, recovers from failures, deduplicates entities by label similarity, and persists results

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                                      | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------------------ | ------------ | --------- |
| inter-layer | `api.operation.analyze-text`                                                         | `references` | inbound   |
| inter-layer | `api.operation.create-grounding-workflow`                                            | `references` | inbound   |
| inter-layer | `api.operation.delete-grounding-workflow`                                            | `references` | inbound   |
| inter-layer | `api.operation.enrich-from-references`                                               | `references` | inbound   |
| inter-layer | `api.operation.extract-entities`                                                     | `references` | inbound   |
| inter-layer | `api.operation.get-grounding-workflow`                                               | `references` | inbound   |
| inter-layer | `api.operation.get-reference-relations`                                              | `references` | inbound   |
| inter-layer | `api.operation.get-reference-status`                                                 | `references` | inbound   |
| inter-layer | `api.operation.list-grounding-workflows`                                             | `references` | inbound   |
| inter-layer | `api.operation.list-workflow-runs`                                                   | `references` | inbound   |
| inter-layer | `api.operation.run-grounding-workflow`                                               | `references` | inbound   |
| inter-layer | `api.operation.search-references`                                                    | `references` | inbound   |
| inter-layer | `api.operation.update-grounding-workflow`                                            | `references` | inbound   |
| inter-layer | `business.businessservice.source-extraction-service`                                 | `realizes`   | outbound  |
| inter-layer | `product.softwarecapability.source-extraction`                                       | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.contexts-depend-on-each-other-only-through-public-contracts` | `satisfies`  | outbound  |
| intra-layer | `application.applicationcomponent.anthropic-llm-provider`                            | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.cached-reference-source`                           | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.concept-net-reference-source`                      | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.dbpedia-reference-source`                          | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.grounding-adapter`                                 | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.in-process-event-publisher`                        | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.llm-provider-router`                               | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.local-reference-repository`                        | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.open-ai-llm-provider`                              | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.open-router-llm-provider`                          | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.schema-org-reference-source`                       | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.sentence-transformer-embedding-adapter`            | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.sklearn-clusterer`                                 | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.spa-cy-nlp-processor`                              | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-extraction-repository`                      | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.wikidata-reference-source`                         | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.embedding-generation`                               | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.individual-pre-review`                              | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.embedding-service`                                   | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.extraction-repository`                               | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.extraction-run-repository`                           | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.graph-analysis-service`                              | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.individual-recognizer`                               | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.individual-vector-index`                             | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.llmprovider`                                         | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.nlpprocessor`                                        | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`                                 | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`                                    | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.reference-source`                                    | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.schema-vector-index`                                 | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.graph-analysis-service`                              | `flows-to`   | outbound  |
| intra-layer | `application.applicationservice.ontology-service`                                    | `depends-on` | inbound   |

### ExtractionUsageRepository {#extractionusagerepository}

**ID**: `application.applicationservice.extraction-usage-repository`

**Type**: `applicationservice`

Hexagonal port: extraction usage examples for an entity. No adapter implements it today; the traversal treats it as optional.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                 | Predicate | Direction |
| ----------- | --------------------------------------------------------------- | --------- | --------- |
| intra-layer | `application.applicationfunction.schema-neighborhood-traversal` | `serves`  | outbound  |

### From Scratch Review Service {#from-scratch-review-service}

**ID**: `application.applicationservice.from-scratch-review-service`

**Type**: `applicationservice`

Starts a from-scratch review of a ready source in a dataset: an individual-extraction proposal of the source with no operations, origin implementation from_scratch, a person deciding all of it; resumes the open one of the same source and dataset instead of starting another.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                          | Predicate    | Direction |
| ----------- | -------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.start-from-scratch-review`                | `references` | inbound   |
| inter-layer | `business.businessservice.pipeline-benchmarking-service` | `realizes`   | outbound  |
| inter-layer | `product.feature.from-scratch-baseline-review`           | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`     | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`        | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.source-repository`       | `depends-on` | outbound  |

### Graph Analysis Service {#graph-analysis-service}

**ID**: `application.applicationservice.graph-analysis-service`

**Type**: `applicationservice`

Read-only domain service for knowledge graph analytics — builds in-memory NetworkX and RDFLib graphs with lazy stale-flag invalidation; supports shortest path, centrality, community detection, subgraph extraction, and SPARQL queries

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                   | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.build-graph`                                       | `references` | inbound   |
| inter-layer | `api.operation.check-cycle`                                       | `references` | inbound   |
| inter-layer | `api.operation.execute-sparql`                                    | `references` | inbound   |
| inter-layer | `api.operation.get-all-paths`                                     | `references` | inbound   |
| inter-layer | `api.operation.get-centrality`                                    | `references` | inbound   |
| inter-layer | `api.operation.get-communities`                                   | `references` | inbound   |
| inter-layer | `api.operation.get-degree-distribution`                           | `references` | inbound   |
| inter-layer | `api.operation.get-graph-metrics`                                 | `references` | inbound   |
| inter-layer | `api.operation.get-graph-view`                                    | `references` | inbound   |
| inter-layer | `api.operation.get-neighbors`                                     | `references` | inbound   |
| inter-layer | `api.operation.get-rdf-triple-count`                              | `references` | inbound   |
| inter-layer | `api.operation.get-rdf-triples`                                   | `references` | inbound   |
| inter-layer | `api.operation.get-shortest-path`                                 | `references` | inbound   |
| inter-layer | `api.operation.get-subgraph-by-depth`                             | `references` | inbound   |
| inter-layer | `api.operation.get-subgraph`                                      | `references` | inbound   |
| inter-layer | `business.businessservice.agent-context-service`                  | `realizes`   | outbound  |
| inter-layer | `product.softwarecapability.graph-exploration`                    | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.network-x-graph-engine-adapter` | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.rdflib-query-engine-adapter`    | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.network-metrics-function`        | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.sparql-query-function`           | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.extraction-service`               | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.extraction-service`               | `flows-to`   | inbound   |
| intra-layer | `application.applicationservice.graph-engine`                     | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`              | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`                 | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.semantic-query-engine`            | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`                 | `depends-on` | inbound   |

### GraphEngine {#graphengine}

**ID**: `application.applicationservice.graph-engine`

**Type**: `applicationservice`

Hexagonal port: in-memory graph operations (shortest path, centrality, community detection).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                   | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.network-x-graph-engine-adapter` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.graph-analysis-service`           | `depends-on` | inbound   |

### GroundingAdapterPort {#groundingadapterport}

**ID**: `application.applicationservice.grounding-adapter-port`

**Type**: `applicationservice`

Hexagonal port: external knowledge-source adapter used by the grounding orchestrator.

#### Attributes

| Name        | Value        |
| ----------- | ------------ |
| serviceType | asynchronous |

#### Relationships

| Type        | Related Element                                                 | Predicate  | Direction |
| ----------- | --------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `product.softwarecapability.reference-grounding`                | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.grounding-adapter`            | `realizes` | inbound   |
| intra-layer | `application.applicationprocess.schema-node-grounding-pipeline` | `serves`   | outbound  |

### HealthCheckableEmbedding {#healthcheckableembedding}

**ID**: `application.applicationservice.health-checkable-embedding`

**Type**: `applicationservice`

Hexagonal port: narrow health check for embedding components.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                           | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationcomponent.caching-embedding-service`              | `realizes` | inbound   |
| intra-layer | `application.applicationcomponent.sentence-transformer-embedding-adapter` | `realizes` | inbound   |
| intra-layer | `application.applicationcomponent.system-metrics-collector-adapter`       | `serves`   | outbound  |

### HealthCheckableLLM {#healthcheckablellm}

**ID**: `application.applicationservice.health-checkable-llm`

**Type**: `applicationservice`

Hexagonal port: narrow health check for LLM components.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                     | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationcomponent.llm-provider-router`              | `realizes` | inbound   |
| intra-layer | `application.applicationcomponent.system-metrics-collector-adapter` | `serves`   | outbound  |

### HealthCheckableNLP {#healthcheckablenlp}

**ID**: `application.applicationservice.health-checkable-nlp`

**Type**: `applicationservice`

Hexagonal port: narrow health check for NLP components.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                     | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationcomponent.spa-cy-nlp-processor`             | `realizes` | inbound   |
| intra-layer | `application.applicationcomponent.system-metrics-collector-adapter` | `serves`   | outbound  |

### Import Run Service {#import-run-service}

**ID**: `application.applicationservice.import-run-service`

**Type**: `applicationservice`

Domain service managing import run lifecycle for SKOS/OWL/GraphML interchange — creates runs in PENDING state and transitions them to COMMITTED/FAILED/ROLLED_BACK. The batch-run correlation context it owns is set with set_batch_run_context (the backward-compatible set_import_run_context is gone).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                                      | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------------------ | ------------ | --------- |
| inter-layer | `api.operation.export-ontology`                                                      | `references` | inbound   |
| inter-layer | `api.operation.get-import-run`                                                       | `references` | inbound   |
| inter-layer | `api.operation.get-run-change-events`                                                | `references` | inbound   |
| inter-layer | `api.operation.import-ontology`                                                      | `references` | inbound   |
| inter-layer | `api.operation.list-import-runs`                                                     | `references` | inbound   |
| inter-layer | `business.businessservice.client-interchange-service`                                | `realizes`   | outbound  |
| inter-layer | `product.feature.owl-skos-and-graph-ml-import-and-export`                            | `realizes`   | outbound  |
| inter-layer | `product.softwarecapability.client-interchange`                                      | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.contexts-depend-on-each-other-only-through-public-contracts` | `satisfies`  | outbound  |
| intra-layer | `application.applicationcomponent.graph-ml-interchange-adapter`                      | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.owl-interchange-adapter`                           | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.skos-interchange-adapter`                          | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-interchange-repository`                     | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.batch-run-repository`                                | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`                                    | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.versioning-service`                                  | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.versioning-service`                                  | `flows-to`   | outbound  |
| intra-layer | `application.applicationservice.ontology-service`                                    | `depends-on` | inbound   |

### IndividualRecognizer {#individualrecognizer}

**ID**: `application.applicationservice.individual-recognizer`

**Type**: `applicationservice`

Hexagonal port: resolves an extracted individual mention to an existing graph node.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                  | Predicate    | Direction |
| ----------- | ---------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.cascade-individual-recognizer` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.extraction-service`              | `depends-on` | inbound   |
| intra-layer | `application.applicationfunction.individual-extraction-apply`    | `serves`     | outbound  |

### IndividualVectorIndex {#individualvectorindex}

**ID**: `application.applicationservice.individual-vector-index`

**Type**: `applicationservice`

Hexagonal port: semantic vector search over existing graph individuals.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                   | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.sqlite-individual-vector-index` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.extraction-service`               | `depends-on` | inbound   |
| intra-layer | `application.applicationcomponent.cascade-individual-recognizer`  | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.ontology-chat-tools`            | `serves`     | outbound  |
| intra-layer | `application.applicationservice.ontology-service`                 | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.revert-service`                   | `depends-on` | inbound   |

### Litmus Advice {#litmus-advice}

**ID**: `application.applicationservice.litmus-advice`

**Type**: `applicationservice`

domain/litmus/advice.py: LitmusAdvisor asks, for each typed individual, the kept litmus tests attached to its class or a sibling class (same parent, or both top-level in one concept scheme) in one decision-model call (litmus.decision_model), its passage as the state. Each answer (p_yes of 0.5 or more is a yes) points toward or away from the classes the test is attached to; the class the tests point to most, when it is not the typed class and scores above it, is the suggestion. A failed call leaves that individual without advice and never fails the run.

#### Attributes

| Name        | Value        |
| ----------- | ------------ |
| serviceType | asynchronous |

#### Relationships

| Type        | Related Element                                                          | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------ | ------------ | --------- |
| inter-layer | `data-model.objectschema.litmus-advice`                                  | `accesses`   | outbound  |
| inter-layer | `product.feature.litmus-test-library`                                    | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.litmus-tests-advise-extraction-and-never-retype` | `satisfies`  | outbound  |
| intra-layer | `application.applicationservice.decision-model`                          | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.litmus-service`                          | `depends-on` | outbound  |
| intra-layer | `application.applicationprocess.single-call-individual-extraction`       | `serves`     | outbound  |

### Litmus Measurement {#litmus-measurement}

**ID**: `application.applicationservice.litmus-measurement`

**Type**: `applicationservice`

domain/litmus/measurement.py: LitmusMeasurement answers a litmus test against each of its examples with a decision model (the snippet is the state, the question a yes/no question; yes is p_yes ≥ 0.5), in parallel, and records the agreement and example count on the test through LitmusService. The keep rule (litmus.keep_agreement, default 0.85, on at least litmus.keep_min_examples, default 10, from config.json) makes it kept, else draft; a retired test stays retired. Refuses a test with no examples. Advisory: it retypes nothing.

#### Attributes

| Name        | Value        |
| ----------- | ------------ |
| serviceType | asynchronous |

#### Relationships

| Type        | Related Element                                                            | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.measure-litmus-test`                                        | `references` | inbound   |
| inter-layer | `data-model.objectschema.litmus-test`                                      | `accesses`   | outbound  |
| inter-layer | `product.feature.litmus-test-library`                                      | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.a-litmus-test-is-kept-only-when-measured-reliable` | `satisfies`  | outbound  |
| intra-layer | `application.applicationservice.decision-model`                            | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.litmus-service`                            | `depends-on` | outbound  |
| intra-layer | `application.applicationprocess.litmus-drafting-pipeline`                  | `serves`     | outbound  |

### Litmus Service {#litmus-service}

**ID**: `application.applicationservice.litmus-service`

**Type**: `applicationservice`

domain/litmus/: LitmusService creates, updates and deletes litmus tests, their attachments and examples (a test's delete takes its attachments and examples first, each recorded), checks that a test's taxonomy exists and an attachment's entity is of its kind and in that taxonomy (a class or predicate of it, an individual or relationship of its data), and publishes an event per write for the change recorder. Proposals apply litmus operations through it; reads list a taxonomy's tests or those attached to an entity.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                            | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.get-litmus-test`                                            | `references` | inbound   |
| inter-layer | `api.operation.list-litmus-tests`                                          | `references` | inbound   |
| inter-layer | `business.businessobject.litmus-test`                                      | `accesses`   | outbound  |
| inter-layer | `data-model.objectschema.litmus-test`                                      | `accesses`   | outbound  |
| inter-layer | `product.feature.litmus-test-library`                                      | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.a-litmus-test-is-kept-only-when-measured-reliable` | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.litmus-tests-change-only-through-proposals`        | `satisfies`  | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-litmus-repository`                | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.litmus-advice`                             | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.litmus-measurement`                        | `depends-on` | inbound   |
| intra-layer | `application.applicationcomponent.litmus-chat-tools`                       | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.litmus-drafting-pipeline`                  | `serves`     | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                          | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.review-why-service`                        | `depends-on` | inbound   |

### LLMProvider {#llmprovider}

**ID**: `application.applicationservice.llmprovider`

**Type**: `applicationservice`

Hexagonal port: LLM completion and model introspection.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                        | Predicate    | Direction |
| ----------- | ---------------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.anthropic-llm-provider`              | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.llm-provider-router`                 | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.open-ai-llm-provider`                | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.open-router-llm-provider`            | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.extraction-service`                    | `depends-on` | inbound   |
| intra-layer | `application.applicationcomponent.background-run-executor`             | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.cascade-individual-recognizer`       | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.llm-decision-model`                  | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.llm-provider-router`                 | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.pipeline-orchestrator-factory`       | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.individual-pre-review`                | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.advocate-review-pipeline`              | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.individual-extraction-pipeline`        | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.litmus-drafting-pipeline`              | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.no-op-pipeline`                        | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.notes-to-claims-pipeline`              | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.open-individual-extraction`            | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.open-schema-extraction`                | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.schema-connection-refinement-pipeline` | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.schema-definition-refinement-pipeline` | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.schema-extraction-pipeline`            | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.schema-node-grounding-pipeline`        | `serves`     | outbound  |

### MetricsCollector {#metricscollector}

**ID**: `application.applicationservice.metrics-collector`

**Type**: `applicationservice`

Hexagonal port: collects system health metrics.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                     | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.workspace-administration`               | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.system-metrics-collector-adapter` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.admin-service`                      | `depends-on` | inbound   |
| intra-layer | `application.applicationprocess.background-task-executor`           | `serves`     | outbound  |

### NLPProcessor {#nlpprocessor}

**ID**: `application.applicationservice.nlpprocessor`

**Type**: `applicationservice`

Hexagonal port: natural language processing (entities, tokens, noun chunks).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                             | Predicate    | Direction |
| ----------- | ----------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.spa-cy-nlp-processor`     | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.extraction-service`         | `depends-on` | inbound   |
| intra-layer | `application.applicationprocess.open-individual-extraction` | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.open-schema-extraction`     | `serves`     | outbound  |

### OntologyDeserializer {#ontologydeserializer}

**ID**: `application.applicationservice.ontology-deserializer`

**Type**: `applicationservice`

Hexagonal port: imports ontology data from a format (OWL, SKOS, GraphML).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                 | Predicate  | Direction |
| ----------- | --------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationcomponent.graph-ml-interchange-adapter` | `realizes` | inbound   |
| intra-layer | `application.applicationcomponent.owl-interchange-adapter`      | `realizes` | inbound   |
| intra-layer | `application.applicationcomponent.skos-interchange-adapter`     | `realizes` | inbound   |

### OntologyRepository {#ontologyrepository}

**ID**: `application.applicationservice.ontology-repository`

**Type**: `applicationservice`

Hexagonal port: persists and retrieves ontology entities (taxonomies, schemes, classes, relationship types, datasets, individuals).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                          | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------ | ------------ | --------- |
| intra-layer | `application.applicationcomponent.sqlite-ontology-repository`            | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.approval-policy-service`                 | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.bundle-export-service`                   | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.bundle-import-service`                   | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.claim-service`                           | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.extraction-service`                      | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.from-scratch-review-service`             | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.graph-analysis-service`                  | `depends-on` | inbound   |
| intra-layer | `application.applicationcomponent.canon-demo-dataset-loader`             | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.claims-file-importer`                  | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.dr-claims-importer`                    | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.dr-predicate-rules`                    | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.dr-reflection-plan-importer`           | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.dr-relationship-rules`                 | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.dr-spec-changes-exporter`              | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.dr-spec-drift-planner`                 | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.interchange-chat-tools`                | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.claim-ref-resolution`                   | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.definition-enrichment`                  | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.evidence-pack-building`                 | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.in-use-inspection`                      | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.individual-extraction-apply`            | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.proposal-document-export`               | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.proposal-document-import`               | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.revert-preview`                         | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.schema-connection-refinement-apply`     | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.schema-definition-refinement-apply`     | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.schema-extraction-apply`                | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.schema-grounding-apply`                 | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.schema-neighborhood-traversal`          | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.advocate-review-pipeline`                | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.claim-triage-pipeline`                   | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.litmus-drafting-pipeline`                | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.notes-to-claims-pipeline`                | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.open-individual-extraction`              | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.schema-definition-refinement-pipeline`   | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.schema-extraction-pipeline`              | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.schema-node-grounding-pipeline`          | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.schema-relationship-reflection-pipeline` | `serves`     | outbound  |
| intra-layer | `application.applicationservice.ontology-service`                        | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.proposal-comparison-service`             | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                        | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.revert-service`                          | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.source-extraction-service`               | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.source-service`                          | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.sssom-export-service`                    | `depends-on` | inbound   |

### OntologySerializer {#ontologyserializer}

**ID**: `application.applicationservice.ontology-serializer`

**Type**: `applicationservice`

Hexagonal port: exports ontology data in a format (OWL, SKOS, GraphML).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                 | Predicate  | Direction |
| ----------- | --------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `application.applicationcomponent.graph-ml-interchange-adapter` | `realizes` | inbound   |
| intra-layer | `application.applicationcomponent.owl-interchange-adapter`      | `realizes` | inbound   |
| intra-layer | `application.applicationcomponent.skos-interchange-adapter`     | `realizes` | inbound   |

### Ontology Service {#ontology-service}

**ID**: `application.applicationservice.ontology-service`

**Type**: `applicationservice`

Core domain service managing the full ontology lifecycle — create/read/update/delete for taxonomies, concept schemes, classes, individuals, property definitions and predicates (a predicate's inverse and OWL characteristics included); a class's, attribute's or predicate's identifier changes by update with the same checks as a create (an attribute's stored values on individuals or relationships follow the rename); generates embeddings and publishes domain events

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                    | Predicate     | Direction |
| ----------- | ------------------------------------------------------------------ | ------------- | --------- |
| inter-layer | `api.operation.add-parent-class-to-individual`                     | `references`  | inbound   |
| inter-layer | `api.operation.create-attribute-definition`                        | `references`  | inbound   |
| inter-layer | `api.operation.create-class`                                       | `references`  | inbound   |
| inter-layer | `api.operation.create-concept-scheme`                              | `references`  | inbound   |
| inter-layer | `api.operation.create-dataset`                                     | `references`  | inbound   |
| inter-layer | `api.operation.create-individual`                                  | `references`  | inbound   |
| inter-layer | `api.operation.create-property-definition`                         | `references`  | inbound   |
| inter-layer | `api.operation.create-relationship`                                | `references`  | inbound   |
| inter-layer | `api.operation.create-taxonomy`                                    | `references`  | inbound   |
| inter-layer | `api.operation.delete-attribute-definition`                        | `references`  | inbound   |
| inter-layer | `api.operation.delete-class`                                       | `references`  | inbound   |
| inter-layer | `api.operation.delete-concept-scheme`                              | `references`  | inbound   |
| inter-layer | `api.operation.delete-dataset`                                     | `references`  | inbound   |
| inter-layer | `api.operation.delete-individual`                                  | `references`  | inbound   |
| inter-layer | `api.operation.delete-property-definition`                         | `references`  | inbound   |
| inter-layer | `api.operation.delete-relationship`                                | `references`  | inbound   |
| inter-layer | `api.operation.delete-taxonomy`                                    | `references`  | inbound   |
| inter-layer | `api.operation.get-attribute-definition`                           | `references`  | inbound   |
| inter-layer | `api.operation.get-class`                                          | `references`  | inbound   |
| inter-layer | `api.operation.get-class-sources`                                  | `references`  | inbound   |
| inter-layer | `api.operation.get-concept-scheme`                                 | `references`  | inbound   |
| inter-layer | `api.operation.get-individual-inherited-properties`                | `references`  | inbound   |
| inter-layer | `api.operation.get-individual`                                     | `references`  | inbound   |
| inter-layer | `api.operation.get-individual-sources`                             | `references`  | inbound   |
| inter-layer | `api.operation.get-property-definition`                            | `references`  | inbound   |
| inter-layer | `api.operation.get-publish-diff-stats`                             | `references`  | inbound   |
| inter-layer | `api.operation.get-relationship`                                   | `references`  | inbound   |
| inter-layer | `api.operation.get-relationship-sources`                           | `references`  | inbound   |
| inter-layer | `api.operation.get-scheme-class-counts`                            | `references`  | inbound   |
| inter-layer | `api.operation.get-taxonomy`                                       | `references`  | inbound   |
| inter-layer | `api.operation.get-taxonomy-scheme-counts`                         | `references`  | inbound   |
| inter-layer | `api.operation.list-class-attribute-definitions`                   | `references`  | inbound   |
| inter-layer | `api.operation.list-classes`                                       | `references`  | inbound   |
| inter-layer | `api.operation.list-concept-schemes`                               | `references`  | inbound   |
| inter-layer | `api.operation.list-datasets`                                      | `references`  | inbound   |
| inter-layer | `api.operation.list-edge-attributes`                               | `references`  | inbound   |
| inter-layer | `api.operation.list-individuals`                                   | `references`  | inbound   |
| inter-layer | `api.operation.list-predicates-by-ids`                             | `references`  | inbound   |
| inter-layer | `api.operation.list-property-definitions`                          | `references`  | inbound   |
| inter-layer | `api.operation.list-relationships`                                 | `references`  | inbound   |
| inter-layer | `api.operation.list-taxonomies`                                    | `references`  | inbound   |
| inter-layer | `api.operation.list-taxonomy-classes`                              | `references`  | inbound   |
| inter-layer | `api.operation.list-taxonomy-predicates`                           | `references`  | inbound   |
| inter-layer | `api.operation.move-class`                                         | `references`  | inbound   |
| inter-layer | `api.operation.publish-taxonomy`                                   | `references`  | inbound   |
| inter-layer | `api.operation.remove-parent-class-from-individual`                | `references`  | inbound   |
| inter-layer | `api.operation.reorder-individual-classes`                         | `references`  | inbound   |
| inter-layer | `api.operation.update-attribute-definition`                        | `references`  | inbound   |
| inter-layer | `api.operation.update-class`                                       | `references`  | inbound   |
| inter-layer | `api.operation.update-concept-scheme`                              | `references`  | inbound   |
| inter-layer | `api.operation.update-individual`                                  | `references`  | inbound   |
| inter-layer | `api.operation.update-property-definition`                         | `references`  | inbound   |
| inter-layer | `api.operation.update-taxonomy`                                    | `references`  | inbound   |
| inter-layer | `business.businessservice.agent-context-service`                   | `realizes`    | outbound  |
| inter-layer | `product.softwarecapability.schema-and-data-curation`              | `realizes`    | outbound  |
| inter-layer | `motivation.requirement.bundle-renames-re-import-as-updates`       | `satisfies`   | outbound  |
| inter-layer | `motivation.requirement.individuals-belong-to-one-dataset`         | `satisfies`   | outbound  |
| inter-layer | `motivation.requirement.relationships-limited-to-allowed-types`    | `satisfies`   | outbound  |
| inter-layer | `testing.testcoveragetarget.domain-unit-tests`                     | `covers`      | inbound   |
| intra-layer | `application.applicationcomponent.caching-embedding-service`       | `realizes`    | inbound   |
| intra-layer | `application.applicationcomponent.change-event-recorder`           | `realizes`    | inbound   |
| intra-layer | `application.applicationcomponent.in-process-event-publisher`      | `realizes`    | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-entity-source-repository` | `realizes`    | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-individual-vector-index`  | `realizes`    | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-ontology-repository`      | `realizes`    | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-schema-vector-index`      | `realizes`    | inbound   |
| intra-layer | `application.applicationinterface.rest-api-interface`              | `assigned-to` | inbound   |
| intra-layer | `application.applicationservice.drift-import-service`              | `depends-on`  | inbound   |
| intra-layer | `application.applicationservice.extraction-service`                | `depends-on`  | inbound   |
| intra-layer | `application.applicationservice.graph-analysis-service`            | `depends-on`  | inbound   |
| intra-layer | `application.applicationservice.import-run-service`                | `depends-on`  | inbound   |
| intra-layer | `application.applicationservice.embedding-service`                 | `depends-on`  | outbound  |
| intra-layer | `application.applicationservice.extraction-service`                | `depends-on`  | outbound  |
| intra-layer | `application.applicationservice.graph-analysis-service`            | `depends-on`  | outbound  |
| intra-layer | `application.applicationservice.import-run-service`                | `depends-on`  | outbound  |
| intra-layer | `application.applicationservice.individual-vector-index`           | `depends-on`  | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`               | `depends-on`  | outbound  |
| intra-layer | `application.applicationservice.schema-vector-index`               | `depends-on`  | outbound  |
| intra-layer | `application.applicationservice.transaction-scope`                 | `depends-on`  | outbound  |
| intra-layer | `application.applicationservice.versioning-service`                | `depends-on`  | outbound  |
| intra-layer | `application.applicationservice.versioning-service`                | `flows-to`    | outbound  |
| intra-layer | `application.applicationcomponent.ontology-workspace-context`      | `serves`      | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                  | `depends-on`  | inbound   |
| intra-layer | `application.applicationservice.versioning-service`                | `depends-on`  | inbound   |

### Opinion Service {#opinion-service}

**ID**: `application.applicationservice.opinion-service`

**Type**: `applicationservice`

Records advocates' opinions on proposals and reads them back, marking each stale when its operation was amended or withdrawn, the proposal changed, or its advocate was edited since.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                           | Predicate | Direction |
| ----------- | --------------------------------------------------------- | --------- | --------- |
| intra-layer | `application.applicationprocess.notes-to-claims-pipeline` | `serves`  | outbound  |

### PageFetcher {#pagefetcher}

**ID**: `application.applicationservice.page-fetcher`

**Type**: `applicationservice`

Hexagonal port: fetches one web page (http or https; no links followed).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                      | Predicate    | Direction |
| ----------- | ---------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.http-page-fetcher` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.source-service`      | `depends-on` | inbound   |

### Pipeline Registry {#pipeline-registry}

**ID**: `application.applicationservice.pipeline-registry`

**Type**: `applicationservice`

Registered pipeline types, their implementations and configuration versions; owns the defaults.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                             | Predicate    | Direction |
| ----------- | --------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.create-pipeline-configuration`                               | `references` | inbound   |
| inter-layer | `api.operation.delete-pipeline-configuration`                               | `references` | inbound   |
| inter-layer | `api.operation.get-pipeline-configuration`                                  | `references` | inbound   |
| inter-layer | `api.operation.list-implementations`                                        | `references` | inbound   |
| inter-layer | `api.operation.list-pipeline-configurations`                                | `references` | inbound   |
| inter-layer | `api.operation.list-pipeline-types`                                         | `references` | inbound   |
| inter-layer | `api.operation.update-pipeline-configuration`                               | `references` | inbound   |
| inter-layer | `product.softwarecapability.pipeline-configuration-and-selection`           | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-pipeline-configuration-repository` | `realizes`   | inbound   |

### PipelineRunRepository {#pipelinerunrepository}

**ID**: `application.applicationservice.pipeline-run-repository`

**Type**: `applicationservice`

Hexagonal port: persists and retrieves pipeline run entities.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                   | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.pipeline-configuration-and-selection` | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-pipeline-repository`     | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.claim-triage-categories`          | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.review-value-service`             | `depends-on` | inbound   |

### PipelineRunStatusWriter {#pipelinerunstatuswriter}

**ID**: `application.applicationservice.pipeline-run-status-writer`

**Type**: `applicationservice`

Hexagonal port: writes pipeline run status; the narrow interface orchestrators use.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                          | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------------ | ---------- | --------- |
| intra-layer | `application.applicationcomponent.sqlite-pipeline-repository`            | `realizes` | inbound   |
| intra-layer | `application.applicationcomponent.pipeline-orchestrator-factory`         | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.advocate-review-pipeline`                | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.claim-triage-pipeline`                   | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.individual-extraction-pipeline`          | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.litmus-drafting-pipeline`                | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.no-op-pipeline`                          | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.notes-to-claims-pipeline`                | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.open-individual-extraction`              | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.open-schema-extraction`                  | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.schema-connection-refinement-pipeline`   | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.schema-definition-refinement-pipeline`   | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.schema-extraction-pipeline`              | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.schema-node-grounding-pipeline`          | `serves`   | outbound  |
| intra-layer | `application.applicationprocess.schema-relationship-reflection-pipeline` | `serves`   | outbound  |

### PipelineRunSubmitter {#pipelinerunsubmitter}

**ID**: `application.applicationservice.pipeline-run-submitter`

**Type**: `applicationservice`

Hexagonal port: queues a pipeline run to execute in the background.

#### Attributes

| Name        | Value        |
| ----------- | ------------ |
| serviceType | asynchronous |

#### Relationships

| Type        | Related Element                                            | Predicate    | Direction |
| ----------- | ---------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.background-run-executor` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.source-extraction-service` | `depends-on` | inbound   |

### Pipeline Selection Service {#pipeline-selection-service}

**ID**: `application.applicationservice.pipeline-selection-service`

**Type**: `applicationservice`

Resolves a requested pipeline (type, implementation, configuration) to what runs, the one way to select a pipeline.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                          | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------ | ------------ | --------- |
| inter-layer | `api.operation.cancel-batch-runs`                                        | `references` | inbound   |
| inter-layer | `api.operation.cancel-pipeline-run`                                      | `references` | inbound   |
| inter-layer | `api.operation.create-batch`                                             | `references` | inbound   |
| inter-layer | `api.operation.enqueue-batch-runs`                                       | `references` | inbound   |
| inter-layer | `api.operation.execute-pipeline`                                         | `references` | inbound   |
| inter-layer | `api.operation.get-batch`                                                | `references` | inbound   |
| inter-layer | `api.operation.get-individual-extraction-candidates`                     | `references` | inbound   |
| inter-layer | `api.operation.get-pipeline-candidates-generic`                          | `references` | inbound   |
| inter-layer | `api.operation.get-pipeline-executions`                                  | `references` | inbound   |
| inter-layer | `api.operation.get-pipeline-run-change-events`                           | `references` | inbound   |
| inter-layer | `api.operation.get-pipeline-run`                                         | `references` | inbound   |
| inter-layer | `api.operation.get-schema-extraction-candidates`                         | `references` | inbound   |
| inter-layer | `api.operation.get-schema-grounding-candidates`                          | `references` | inbound   |
| inter-layer | `api.operation.get-schema-refinement-candidates`                         | `references` | inbound   |
| inter-layer | `api.operation.resume-batch-runs`                                        | `references` | inbound   |
| inter-layer | `product.softwarecapability.pipeline-configuration-and-selection`        | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.one-way-to-select-a-pipeline`                    | `satisfies`  | outbound  |
| inter-layer | `testing.testcoveragetarget.pipeline-integration-tests`                  | `covers`     | inbound   |
| intra-layer | `application.applicationcomponent.background-run-executor`               | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.pipeline-orchestrator-factory`         | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-batch-repository`               | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-pipeline-repository`            | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.definition-enrichment`                  | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.evidence-pack-building`                 | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.grounding-scoring`                      | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.schema-neighborhood-traversal`          | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.advocate-review-pipeline`                | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.claim-triage-pipeline`                   | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.find-then-type-individual-extraction`    | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.individual-extraction-pipeline`          | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.litmus-drafting-pipeline`                | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.no-op-pipeline`                          | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.notes-to-claims-pipeline`                | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.open-individual-extraction`              | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.open-schema-extraction`                  | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.schema-connection-refinement-pipeline`   | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.schema-definition-refinement-pipeline`   | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.schema-extraction-pipeline`              | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.schema-node-grounding-pipeline`          | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.schema-relationship-reflection-pipeline` | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.single-call-individual-extraction`       | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.claim-triage-categories`                 | `depends-on` | inbound   |
| intra-layer | `application.applicationcomponent.background-run-executor`               | `serves`     | outbound  |
| intra-layer | `application.applicationservice.source-extraction-service`               | `depends-on` | inbound   |

### ProposalApplyRules {#proposalapplyrules}

**ID**: `application.applicationservice.proposal-apply-rules`

**Type**: `applicationservice`

Hexagonal port: rules some property definitions or predicates are under (e.g. the DR spec's relationship types and predicates), checked when a proposal applies.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                                           | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client` | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.relationships-limited-to-allowed-types`                           | `satisfies`  | outbound  |
| intra-layer | `application.applicationcomponent.dr-predicate-rules`                                     | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.dr-relationship-rules`                                  | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.proposal-service`                                         | `depends-on` | inbound   |

### Proposal Comparison Service {#proposal-comparison-service}

**ID**: `application.applicationservice.proposal-comparison-service`

**Type**: `applicationservice`

Compares two pipelines' proposals for one source: pairs their individual creates and decides each pair once for both.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                          | Predicate    | Direction |
| ----------- | -------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.accept-rest-of-comparison`                | `references` | inbound   |
| inter-layer | `api.operation.compare-proposals`                        | `references` | inbound   |
| inter-layer | `api.operation.decide-comparison-pair`                   | `references` | inbound   |
| inter-layer | `business.businessservice.pipeline-benchmarking-service` | `realizes`   | outbound  |
| inter-layer | `product.feature.compare-two-pipelines`                  | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`     | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`        | `depends-on` | outbound  |

### Proposal Service {#proposal-service}

**ID**: `application.applicationservice.proposal-service`

**Type**: `applicationservice`

Change proposals: create, decide, apply, reject (always with a reason code), reopen, land and read operations; applies them under a run with approval rules. Predicate create and update operations take the inverse (validated, clearable) and the OWL characteristics. Update operations may set the identifier of a class, attribute, relationship type or predicate (a predicate rename is checked against the taxonomy's catalog). A proposal records the source revision it was proposed from. Proposes the reversal of a landed proposal (one open reversal at a time), applies its restore creates with the snapshot's ids, and marks the original reversed when the reversal lands, recording how many of its changes were reversed. An operation may name the claims it resolves (checked to be claims of the proposal's taxonomy); when it applies, those claims read resolved (#2022).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                                           | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.add-proposal-operations`                                                   | `references` | inbound   |
| inter-layer | `api.operation.amend-proposal`                                                            | `references` | inbound   |
| inter-layer | `api.operation.apply-pipeline-run`                                                        | `references` | inbound   |
| inter-layer | `api.operation.apply-proposal`                                                            | `references` | inbound   |
| inter-layer | `api.operation.clear-proposal-landed`                                                     | `references` | inbound   |
| inter-layer | `api.operation.create-proposal`                                                           | `references` | inbound   |
| inter-layer | `api.operation.export-gold`                                                               | `references` | inbound   |
| inter-layer | `api.operation.get-proposal-decisions`                                                    | `references` | inbound   |
| inter-layer | `api.operation.get-proposal-document`                                                     | `references` | inbound   |
| inter-layer | `api.operation.get-proposal`                                                              | `references` | inbound   |
| inter-layer | `api.operation.import-proposal-document`                                                  | `references` | inbound   |
| inter-layer | `api.operation.list-gold`                                                                 | `references` | inbound   |
| inter-layer | `api.operation.list-proposals`                                                            | `references` | inbound   |
| inter-layer | `api.operation.mark-proposal-landed`                                                      | `references` | inbound   |
| inter-layer | `api.operation.propose-reversal`                                                          | `references` | inbound   |
| inter-layer | `api.operation.propose-rule-fixes`                                                        | `references` | inbound   |
| inter-layer | `api.operation.reject-proposal`                                                           | `references` | inbound   |
| inter-layer | `api.operation.reopen-operations`                                                         | `references` | inbound   |
| inter-layer | `api.operation.split-individual`                                                          | `references` | inbound   |
| inter-layer | `api.operation.withdraw-proposal`                                                         | `references` | inbound   |
| inter-layer | `data-model.objectschema.operation-draft`                                                 | `accesses`   | outbound  |
| inter-layer | `data-model.objectschema.proposal-filter`                                                 | `accesses`   | outbound  |
| inter-layer | `data-model.objectschema.suggested-fix`                                                   | `accesses`   | outbound  |
| inter-layer | `business.businessservice.proposal-adjudication-service`                                  | `realizes`   | outbound  |
| inter-layer | `product.feature.mapping-rules-at-risk`                                                   | `realizes`   | outbound  |
| inter-layer | `product.feature.proposals-resolve-claims`                                                | `realizes`   | outbound  |
| inter-layer | `product.feature.reversal-proposals`                                                      | `realizes`   | outbound  |
| inter-layer | `product.softwarecapability.proposal-review-and-apply`                                    | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`                  | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.a-proposer-amends-its-open-proposal-in-place`                     | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.a-proposer-withdraws-its-open-proposal`                           | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.a-required-attribute-on-a-new-class-is-additive`                  | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.a-review-only-proposal-is-never-auto-applied`                     | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.an-anchored-edit-applies-to-the-current-text-or-goes-stale`       | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.bundle-import-records-its-source-revision`                        | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.bundle-renames-re-import-as-updates`                              | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`               | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client` | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.new-classes-can-distinguish-from-each-other-in-one-proposal`      | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.new-classes-can-name-each-other-in-one-proposal`                  | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                 | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.proposals-link-to-each-other-through-one-link-model`              | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.reason-codes-for-every-reject`                                    | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.reversal-is-decided-like-any-proposal`                            | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.reversed-proposal-status`                                         | `satisfies`  | outbound  |
| inter-layer | `testing.testcasesketch.applying-an-operation-resolves-the-claims-it-names`               | `tests`      | inbound   |
| inter-layer | `testing.testcasesketch.partial-reversal-marks-the-original-reversed`                     | `tests`      | inbound   |
| inter-layer | `testing.testcoveragetarget.domain-unit-tests`                                            | `covers`     | inbound   |
| inter-layer | `testing.testcoveragetarget.proposal-reversal`                                            | `covers`     | inbound   |
| inter-layer | `testing.testcoveragetarget.versioning-integration-tests`                                 | `covers`     | inbound   |
| intra-layer | `application.applicationcomponent.dr-decisions-exporter`                                  | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.dr-predicate-rules`                                     | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.dr-reflection-plan-importer`                            | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.dr-relationship-rules`                                  | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.dr-spec-changes-exporter`                               | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-change-proposal-repository`                      | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.anchored-text-edits`                                     | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.fix-on-the-owning-taxonomy`                              | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.in-use-inspection`                                       | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.individual-extraction-apply`                             | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.mapping-rule-effect`                                     | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.mapping-rule-fix-suggestions`                            | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.mapping-rule-replacement-candidates`                     | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.mapping-rules-at-risk`                                   | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.proposal-amendment`                                      | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.proposal-linking`                                        | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.proposal-withdrawal`                                     | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.reversal-planning`                                       | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.schema-connection-refinement-apply`                      | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.schema-definition-refinement-apply`                      | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.schema-extraction-apply`                                 | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.schema-grounding-apply`                                  | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.staged-mapping-fixes-apply-first`                        | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.from-scratch-review-service`                              | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.proposal-comparison-service`                              | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.approval-policy-repository`                               | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.change-proposal-repository`                               | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.claim-service`                                            | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.entity-source-repository`                                 | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.litmus-service`                                           | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`                                      | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`                                         | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.proposal-apply-rules`                                     | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.source-repository`                                        | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.transaction-scope`                                        | `depends-on` | outbound  |
| intra-layer | `application.applicationcomponent.advocate-chat-tools`                                    | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.dr-reflection-plan-importer`                            | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.anchored-text-edits`                                     | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.definition-enrichment`                                   | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.fix-on-the-owning-taxonomy`                              | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.proposal-amendment`                                      | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.proposal-document-import`                                | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.proposal-linking`                                        | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.proposal-withdrawal`                                     | `serves`     | outbound  |
| intra-layer | `application.applicationfunction.staged-mapping-fixes-apply-first`                        | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.advocate-review-pipeline`                                 | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.claim-triage-pipeline`                                    | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.litmus-drafting-pipeline`                                 | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.notes-to-claims-pipeline`                                 | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.schema-relationship-reflection-pipeline`                  | `serves`     | outbound  |
| intra-layer | `application.applicationservice.review-value-service`                                     | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.review-why-service`                                       | `depends-on` | inbound   |

### ReferenceSource {#referencesource}

**ID**: `application.applicationservice.reference-source`

**Type**: `applicationservice`

Hexagonal port: an external reference knowledge source (search, relations, availability).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                 | Predicate    | Direction |
| ----------- | --------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.reference-grounding`                | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.concept-net-reference-source` | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.dbpedia-reference-source`     | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.schema-org-reference-source`  | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.wikidata-reference-source`    | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.extraction-service`             | `depends-on` | inbound   |
| intra-layer | `application.applicationprocess.open-schema-extraction`         | `serves`     | outbound  |

### Revert Service {#revert-service}

**ID**: `application.applicationservice.revert-service`

**Type**: `applicationservice`

Reverts everything a run or proposal applied, from its change events (a rename gets its old identifier back, an attribute's stored values with it); previews the later edits an in-place revert would overwrite (fields whose current value differs from the event's new_state).

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                     | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.preview-revert`                                      | `references` | inbound   |
| inter-layer | `api.operation.revert-pipeline-run`                                 | `references` | inbound   |
| inter-layer | `api.operation.revert-proposal`                                     | `references` | inbound   |
| inter-layer | `business.businessservice.proposal-adjudication-service`            | `realizes`   | outbound  |
| inter-layer | `product.softwarecapability.proposal-review-and-apply`              | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.bundle-renames-re-import-as-updates`        | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.every-applied-proposal-is-revertible`       | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.in-place-revert-warns-of-overwritten-edits` | `satisfies`  | outbound  |
| inter-layer | `testing.testcoveragetarget.revert-preview`                         | `covers`     | inbound   |
| intra-layer | `application.applicationfunction.revert-preview`                    | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.change-repository`                  | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.individual-vector-index`            | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`                | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.schema-vector-index`                | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.transaction-scope`                  | `depends-on` | outbound  |

### Review Value Service {#review-value-service}

**ID**: `application.applicationservice.review-value-service`

**Type**: `applicationservice`

Aggregates people's decisions on individual extraction proposals by origin (implementation, configuration, version, model): reviews, kept, class changed, rejected, added, review time per kept element, run cost per document, rejection reasons. The from-scratch origin is the baseline: its row is flagged and kept out of the pipeline totals. Totals only.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                          | Predicate    | Direction |
| ----------- | -------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.get-review-value`                         | `references` | inbound   |
| inter-layer | `business.businessservice.pipeline-benchmarking-service` | `realizes`   | outbound  |
| inter-layer | `product.feature.from-scratch-baseline-review`           | `realizes`   | outbound  |
| inter-layer | `product.feature.review-value`                           | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.pipeline-run-repository` | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`        | `depends-on` | outbound  |

### Review Why Service {#review-why-service}

**ID**: `application.applicationservice.review-why-service`

**Type**: `applicationservice`

domain/versioning/review_why.py: ReviewWhyService.propose_why reads an individual create's proposed class, picks the litmus tests between it and the class it should have been (with none or a new entity, the tests on the proposed class; retired tests and tests whose polarities disagree left out), reads each one's expected answer from its polarities, and proposes the examples (the individual's evidence quotes, else its title) or a draft test with its attachments and example, review_only, on the class's taxonomy. A drafted test is named from the class titles (risk_not_assessment, is_assessment) with a number when taken; a second why on the same classes joins the open why proposal that drafts that test (amend) instead of drafting another.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                            | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.propose-review-why`                                         | `references` | inbound   |
| inter-layer | `business.businessobject.litmus-test`                                      | `accesses`   | outbound  |
| inter-layer | `data-model.objectschema.litmus-test`                                      | `accesses`   | outbound  |
| inter-layer | `product.feature.capture-the-why-in-review`                                | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.a-reviewers-why-is-proposed-never-applied-at-once` | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.litmus-tests-change-only-through-proposals`        | `satisfies`  | outbound  |
| intra-layer | `application.applicationservice.litmus-service`                            | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.proposal-service`                          | `depends-on` | outbound  |

### SchemaVectorIndex {#schemavectorindex}

**ID**: `application.applicationservice.schema-vector-index`

**Type**: `applicationservice`

Hexagonal port: semantic vector search over existing schema entities.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                               | Predicate    | Direction |
| ----------- | ------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.sqlite-schema-vector-index` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.extraction-service`           | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.ontology-service`             | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.revert-service`               | `depends-on` | inbound   |
| intra-layer | `application.applicationcomponent.ontology-chat-tools`        | `serves`     | outbound  |
| intra-layer | `application.applicationprocess.open-individual-extraction`   | `serves`     | outbound  |

### SemanticQueryEngine {#semanticqueryengine}

**ID**: `application.applicationservice.semantic-query-engine`

**Type**: `applicationservice`

Hexagonal port: RDF/SPARQL operations on ontology knowledge.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                                | Predicate    | Direction |
| ----------- | -------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.rdflib-query-engine-adapter` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.graph-analysis-service`        | `depends-on` | inbound   |

### Source Extraction Service {#source-extraction-service}

**ID**: `application.applicationservice.source-extraction-service`

**Type**: `applicationservice`

Extracts a ready source into proposals in the background, and reports each source's last extraction.

#### Attributes

| Name        | Value        |
| ----------- | ------------ |
| serviceType | asynchronous |

#### Relationships

| Type        | Related Element                                                       | Predicate    | Direction |
| ----------- | --------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.extract-source`                                        | `references` | inbound   |
| inter-layer | `business.businessservice.source-extraction-service`                  | `realizes`   | outbound  |
| inter-layer | `product.feature.extraction-pre-review`                               | `realizes`   | outbound  |
| inter-layer | `product.softwarecapability.source-extraction`                        | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.extracted-facts-cite-their-source`            | `satisfies`  | outbound  |
| inter-layer | `motivation.requirement.proposals-record-their-pipeline-and-version`  | `satisfies`  | outbound  |
| inter-layer | `testing.testcoveragetarget.pipeline-integration-tests`               | `covers`     | inbound   |
| intra-layer | `application.applicationcomponent.cascade-individual-recognizer`      | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.boilerplate-section-skip`            | `realizes`   | inbound   |
| intra-layer | `application.applicationfunction.individual-pre-review`               | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.find-then-type-individual-extraction` | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.individual-extraction-pipeline`       | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.open-individual-extraction`           | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.open-schema-extraction`               | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.schema-extraction-pipeline`           | `realizes`   | inbound   |
| intra-layer | `application.applicationprocess.single-call-individual-extraction`    | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.change-proposal-repository`           | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`                  | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.pipeline-run-submitter`               | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.pipeline-selection-service`           | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.source-repository`                    | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.source-run-reader`                    | `depends-on` | outbound  |

### SourceFileStore {#sourcefilestore}

**ID**: `application.applicationservice.source-file-store`

**Type**: `applicationservice`

Hexagonal port: keeps a source's original file beside the workspace databases.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                            | Predicate    | Direction |
| ----------- | ---------------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.source-extraction`             | `realizes`   | outbound  |
| inter-layer | `motivation.requirement.extracted-facts-cite-their-source` | `satisfies`  | outbound  |
| intra-layer | `application.applicationcomponent.local-source-file-store` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.source-service`            | `depends-on` | inbound   |

### SourceReader {#sourcereader}

**ID**: `application.applicationservice.source-reader`

**Type**: `applicationservice`

Hexagonal port: reads one format's text with its page and heading offsets.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                      | Predicate    | Direction |
| ----------- | ---------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.source-extraction`       | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.html-reader`       | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.markdown-reader`   | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.pdf-text-reader`   | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.plain-text-reader` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.source-service`      | `depends-on` | inbound   |

### SourceRepository {#sourcerepository}

**ID**: `application.applicationservice.source-repository`

**Type**: `applicationservice`

Hexagonal port: stores sources (files, web pages and text) that extraction reads.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                              | Predicate    | Direction |
| ----------- | ------------------------------------------------------------ | ------------ | --------- |
| intra-layer | `application.applicationcomponent.sqlite-source-repository`  | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.from-scratch-review-service` | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.proposal-service`            | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.source-extraction-service`   | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.source-service`              | `depends-on` | inbound   |

### SourceRunReader {#sourcerunreader}

**ID**: `application.applicationservice.source-run-reader`

**Type**: `applicationservice`

Hexagonal port: finds the extraction runs on sources.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                               | Predicate    | Direction |
| ----------- | ------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.source-extraction`                | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.sqlite-pipeline-repository` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.source-extraction-service`    | `depends-on` | inbound   |

### Source Service {#source-service}

**ID**: `application.applicationservice.source-service`

**Type**: `applicationservice`

Adds, reads, lists and removes sources (files, web pages, text) of a taxonomy's dataset, with their text and headings.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                             | Predicate    | Direction |
| ----------- | ----------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.add-source`                                  | `references` | inbound   |
| inter-layer | `api.operation.get-source`                                  | `references` | inbound   |
| inter-layer | `api.operation.get-source-text`                             | `references` | inbound   |
| inter-layer | `api.operation.list-sources`                                | `references` | inbound   |
| inter-layer | `api.operation.remove-source`                               | `references` | inbound   |
| inter-layer | `business.businessservice.source-extraction-service`        | `realizes`   | outbound  |
| inter-layer | `product.feature.sources-page-and-extract-flow`             | `realizes`   | outbound  |
| inter-layer | `testing.testcoveragetarget.source-integration-tests`       | `covers`     | inbound   |
| intra-layer | `application.applicationcomponent.html-reader`              | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.http-page-fetcher`        | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.local-source-file-store`  | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.markdown-reader`          | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.pdf-text-reader`          | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.plain-text-reader`        | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-source-repository` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.ontology-repository`        | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.page-fetcher`               | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.source-file-store`          | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.source-reader`              | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.source-repository`          | `depends-on` | outbound  |

### SSSOM Export Service {#sssom-export-service}

**ID**: `application.applicationservice.sssom-export-service`

**Type**: `applicationservice`

Exports a mapping's term-level rules (element rules without a guard, and identity rules) as SSSOM TSV.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                       | Predicate    | Direction |
| ----------- | ----------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.export-mapping-sssom`                  | `references` | inbound   |
| inter-layer | `business.businessservice.client-interchange-service` | `realizes`   | outbound  |
| inter-layer | `product.softwarecapability.client-interchange`       | `realizes`   | outbound  |
| intra-layer | `application.applicationservice.ontology-repository`  | `depends-on` | outbound  |

### SyncTarget {#synctarget}

**ID**: `application.applicationservice.sync-target`

**Type**: `applicationservice`

Hexagonal port: remote synchronization of change events.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                         | Predicate    | Direction |
| ----------- | ------------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.workspace-sync`             | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.duck-db-sync-adapter` | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.no-op-sync-adapter`   | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.s3-sync-adapter`      | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.versioning-service`     | `depends-on` | inbound   |

### TransactionScope {#transactionscope}

**ID**: `application.applicationservice.transaction-scope`

**Type**: `applicationservice`

Hexagonal port: runs several repository writes as one unit, all kept or none.

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                             | Predicate    | Direction |
| ----------- | ----------------------------------------------------------- | ------------ | --------- |
| intra-layer | `application.applicationcomponent.sqlite-transaction-scope` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.bundle-import-service`      | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.ontology-service`           | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.proposal-service`           | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.revert-service`             | `depends-on` | inbound   |

### Versioning Service {#versioning-service}

**ID**: `application.applicationservice.versioning-service`

**Type**: `applicationservice`

Unified domain service for change history, changeset lifecycle (WORKING→STAGED→PROPOSED→APPROVED→MERGED), conflict detection and resolution, proposal workflow, and remote sync push/pull

#### Attributes

| Name        | Value       |
| ----------- | ----------- |
| serviceType | synchronous |

#### Relationships

| Type        | Related Element                                             | Predicate    | Direction |
| ----------- | ----------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.get-change-history-all`                      | `references` | inbound   |
| inter-layer | `api.operation.get-change-history-by-entity`                | `references` | inbound   |
| inter-layer | `api.operation.get-sync-status`                             | `references` | inbound   |
| inter-layer | `api.operation.pull-changes`                                | `references` | inbound   |
| inter-layer | `api.operation.push-changes`                                | `references` | inbound   |
| inter-layer | `product.softwarecapability.workspace-sync`                 | `realizes`   | outbound  |
| inter-layer | `business.businessprocess.sync-workspace-changes`           | `serves`     | outbound  |
| intra-layer | `application.applicationcomponent.duck-db-sync-adapter`     | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.no-op-sync-adapter`       | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.s3-sync-adapter`          | `realizes`   | inbound   |
| intra-layer | `application.applicationcomponent.sqlite-change-repository` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.import-run-service`         | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.import-run-service`         | `flows-to`   | inbound   |
| intra-layer | `application.applicationservice.ontology-service`           | `depends-on` | inbound   |
| intra-layer | `application.applicationservice.ontology-service`           | `flows-to`   | inbound   |
| intra-layer | `application.applicationservice.change-repository`          | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.ontology-service`           | `depends-on` | outbound  |
| intra-layer | `application.applicationservice.sync-target`                | `depends-on` | outbound  |

### WorkspaceContext {#workspacecontext}

**ID**: `application.applicationservice.workspace-context`

**Type**: `applicationservice`

Hexagonal port: describes the workspace and the viewed page to the chat model.

#### Attributes

| Name        | Value        |
| ----------- | ------------ |
| serviceType | asynchronous |

#### Relationships

| Type        | Related Element                                               | Predicate    | Direction |
| ----------- | ------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `product.softwarecapability.chat-assistant`                   | `realizes`   | outbound  |
| intra-layer | `application.applicationcomponent.ontology-workspace-context` | `realizes`   | inbound   |
| intra-layer | `application.applicationservice.chat-service`                 | `depends-on` | inbound   |

### DR Spec Demo Bundles {#dr-spec-demo-bundles}

**ID**: `application.dataobject.dr-spec-demo-bundles`

**Type**: `dataobject`

datafiles/c4.bundle.json and dr_spec.bundle.json: the DR spec taxonomy (and the C4 taxonomy its mapping reads it as), schema only, exported with scripts/export_bundle.py --schema-only; refreshed by the command in datafiles/README.md.

#### Relationships

| Type        | Related Element                                              | Predicate  | Direction |
| ----------- | ------------------------------------------------------------ | ---------- | --------- |
| intra-layer | `application.applicationcomponent.canon-demo-dataset-loader` | `accesses` | inbound   |

### Starter Advocates {#starter-advocates}

**ID**: `application.dataobject.starter-advocates`

**Type**: `dataobject`

datafiles/starter_advocates.json: the five starter advocates' personas (name, constituent, perspective, and an optional stated_bar the loader accepts; the shipped data sets none), worded for the advocate_review briefing.

#### Relationships

| Type        | Related Element                                              | Predicate  | Direction |
| ----------- | ------------------------------------------------------------ | ---------- | --------- |
| inter-layer | `business.businessobject.advocate`                           | `realizes` | outbound  |
| intra-layer | `application.applicationcomponent.canon-demo-dataset-loader` | `accesses` | inbound   |

---

Generated: 2026-12-07T20:19:03.587Z | Model Version: 0.1.0
