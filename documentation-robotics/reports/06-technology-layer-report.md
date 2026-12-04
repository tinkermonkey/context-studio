# Technology

[← Back to README](../README.md)

Infrastructure, platforms, systems, and technology components.

## Report Index

- [Layer Introduction](#layer-introduction)
- [Intra-Layer Relationships](#intra-layer-relationships)
- [Inter-Layer Dependencies](#inter-layer-dependencies)
- [Inter-Layer Relationships Table](#inter-layer-relationships-table)
- [Element Reference](#element-reference)

## Layer Introduction

| Metric                    | Count |
| ------------------------- | ----- |
| Elements                  | 59    |
| Intra-Layer Relationships | 62    |
| Inter-Layer Relationships | 81    |
| Inbound Relationships     | 21    |
| Outbound Relationships    | 60    |

**Cross-Layer References**:

- **Upstream layers**: [APM](./12-apm-layer-report.md), [Testing](./13-testing-layer-report.md), [UX](./10-ux-layer-report.md)
- **Downstream layers**: [Application](./05-application-layer-report.md), [Motivation](./01-motivation-layer-report.md), [Product](./03-product-layer-report.md), [Security](./04-security-layer-report.md)

## Intra-Layer Relationships

*This layer has >30 elements. Summary table shown instead of diagram.*

| Element                                                             | Type                      | Relationships |
| ------------------------------------------------------------------- | ------------------------- | ------------- |
| `technology.artifact.bundled-python-runtime`                        | `artifact`                | 3             |
| `technology.artifact.desktop-app-bundle`                            | `artifact`                | 4             |
| `technology.artifact.desktop-config-file`                           | `artifact`                | 1             |
| `technology.artifact.desktop-runtime-payload`                       | `artifact`                | 10            |
| `technology.artifact.desktop-shell-binary`                          | `artifact`                | 3             |
| `technology.artifact.embedding-model-files`                         | `artifact`                | 2             |
| `technology.artifact.local-server-package`                          | `artifact`                | 2             |
| `technology.artifact.runtime-discovery-file`                        | `artifact`                | 1             |
| `technology.artifact.runtime-requirements`                          | `artifact`                | 2             |
| `technology.artifact.runtime-site-packages`                         | `artifact`                | 9             |
| `technology.artifact.ui-build`                                      | `artifact`                | 2             |
| `technology.communicationnetwork.localhost-lan`                     | `communicationnetwork`    | 1             |
| `technology.node.local-workstation`                                 | `node`                    | 8             |
| `technology.systemsoftware.alembic`                                 | `systemsoftware`          | 3             |
| `technology.systemsoftware.anthropic-sdk`                           | `systemsoftware`          | 1             |
| `technology.systemsoftware.axios`                                   | `systemsoftware`          | 0             |
| `technology.systemsoftware.boto3`                                   | `systemsoftware`          | 1             |
| `technology.systemsoftware.certifi`                                 | `systemsoftware`          | 0             |
| `technology.systemsoftware.duck-db`                                 | `systemsoftware`          | 2             |
| `technology.systemsoftware.fast-api`                                | `systemsoftware`          | 4             |
| `technology.systemsoftware.git`                                     | `systemsoftware`          | 0             |
| `technology.systemsoftware.heimdall-ui`                             | `systemsoftware`          | 0             |
| `technology.systemsoftware.httpx`                                   | `systemsoftware`          | 1             |
| `technology.systemsoftware.mcp-python-sdk`                          | `systemsoftware`          | 0             |
| `technology.systemsoftware.network-x`                               | `systemsoftware`          | 1             |
| `technology.systemsoftware.open-telemetry-python-sdk`               | `systemsoftware`          | 0             |
| `technology.systemsoftware.open-telemetry-web-sdk`                  | `systemsoftware`          | 0             |
| `technology.systemsoftware.openai-sdk`                              | `systemsoftware`          | 1             |
| `technology.systemsoftware.pyarrow`                                 | `systemsoftware`          | 1             |
| `technology.systemsoftware.pydantic`                                | `systemsoftware`          | 1             |
| `technology.systemsoftware.pypdf`                                   | `systemsoftware`          | 0             |
| `technology.systemsoftware.python`                                  | `systemsoftware`          | 15            |
| `technology.systemsoftware.python-multipart`                        | `systemsoftware`          | 0             |
| `technology.systemsoftware.rdflib`                                  | `systemsoftware`          | 1             |
| `technology.systemsoftware.react`                                   | `systemsoftware`          | 3             |
| `technology.systemsoftware.reference-api-buddy`                     | `systemsoftware`          | 0             |
| `technology.systemsoftware.scikit-learn`                            | `systemsoftware`          | 0             |
| `technology.systemsoftware.sentence-transformers`                   | `systemsoftware`          | 3             |
| `technology.systemsoftware.spa-cy`                                  | `systemsoftware`          | 2             |
| `technology.systemsoftware.sqlalchemy`                              | `systemsoftware`          | 3             |
| `technology.systemsoftware.sqlite`                                  | `systemsoftware`          | 0             |
| `technology.systemsoftware.system-web-view`                         | `systemsoftware`          | 2             |
| `technology.systemsoftware.tailwind-css`                            | `systemsoftware`          | 1             |
| `technology.systemsoftware.tan-stack-form`                          | `systemsoftware`          | 0             |
| `technology.systemsoftware.tan-stack-query`                         | `systemsoftware`          | 1             |
| `technology.systemsoftware.tan-stack-router`                        | `systemsoftware`          | 1             |
| `technology.systemsoftware.tan-stack-table`                         | `systemsoftware`          | 0             |
| `technology.systemsoftware.tauri`                                   | `systemsoftware`          | 3             |
| `technology.systemsoftware.trafilatura`                             | `systemsoftware`          | 0             |
| `technology.systemsoftware.uvicorn`                                 | `systemsoftware`          | 3             |
| `technology.systemsoftware.vite`                                    | `systemsoftware`          | 2             |
| `technology.systemsoftware.zustand`                                 | `systemsoftware`          | 0             |
| `technology.technologycollaboration.external-knowledge-integration` | `technologycollaboration` | 1             |
| `technology.technologyevent.rate-limit-threshold-event`             | `technologyevent`         | 2             |
| `technology.technologyinteraction.s3-sync-via-boto3`                | `technologyinteraction`   | 3             |
| `technology.technologyinterface.local-server-loopback-port`         | `technologyinterface`     | 3             |
| `technology.technologyprocess.build-desktop-payload`                | `technologyprocess`       | 2             |
| `technology.technologyprocess.build-desktop-release`                | `technologyprocess`       | 4             |
| `technology.technologyservice.desktop-application-runtime`          | `technologyservice`       | 5             |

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
  apm --> technology
  technology --> application
  technology --> motivation
  technology --> product
  technology --> security
  testing --> technology
  ux --> technology
  class technology current
```

## Inter-Layer Relationships Table

| Relationship ID                                                        | Source Node                                                                  | Dest Node                                                                 | Dest Layer    | Predicate    | Cardinality  | Strength |
| ---------------------------------------------------------------------- | ---------------------------------------------------------------------------- | ------------------------------------------------------------------------- | ------------- | ------------ | ------------ | -------- |
| `apm.instrumentationconfig.monitors.technology.systemsoftware`         | `apm.instrumentationconfig.fast-api-sqlalchemy-httpx-instrumentation`        | `technology.systemsoftware.fast-api`                                      | `technology`  | `monitors`   | many-to-many | medium   |
| `apm.instrumentationconfig.monitors.technology.systemsoftware`         | `apm.instrumentationconfig.fast-api-sqlalchemy-httpx-instrumentation`        | `technology.systemsoftware.httpx`                                         | `technology`  | `monitors`   | many-to-many | medium   |
| `apm.instrumentationconfig.monitors.technology.systemsoftware`         | `apm.instrumentationconfig.fast-api-sqlalchemy-httpx-instrumentation`        | `technology.systemsoftware.sqlalchemy`                                    | `technology`  | `monitors`   | many-to-many | medium   |
| `technology.artifact.satisfies.motivation.requirement`                 | `technology.artifact.desktop-runtime-payload`                                | `motivation.requirement.desktop-app-bundles-its-own-runtime`              | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.artifact.realizes.application.applicationcomponent`        | `technology.artifact.desktop-shell-binary`                                   | `application.applicationcomponent.desktop-shell`                          | `application` | `realizes`   | many-to-many | medium   |
| `technology.artifact.realizes.application.applicationcomponent`        | `technology.artifact.local-server-package`                                   | `application.applicationcomponent.local-server`                           | `application` | `realizes`   | many-to-many | medium   |
| `technology.node.satisfies.motivation.constraint`                      | `technology.node.local-workstation`                                          | `motivation.constraint.mac-os-on-apple-silicon-first`                     | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.alembic`                                          | `application.applicationcomponent.database-manager`                       | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`            | `technology.systemsoftware.anthropic-sdk`                                    | `motivation.constraint.external-llm-provider-required`                    | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.anthropic-sdk`                                    | `application.applicationcomponent.anthropic-chat-model`                   | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.anthropic-sdk`                                    | `application.applicationcomponent.llm-provider-router`                    | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.boto3`                                            | `application.applicationcomponent.s3-sync-adapter`                        | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.certifi`                                          | `application.applicationcomponent.cached-reference-source`                | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.duck-db`                                          | `application.applicationcomponent.duck-db-sync-adapter`                   | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.fast-api`                                         | `application.applicationcomponent.request-guard`                          | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.fast-api`                                         | `application.applicationcomponent.ui-static-route`                        | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.git`                                              | `application.applicationcomponent.dr-spec-reader`                         | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                            | `application.applicationcomponent.concept-net-reference-source`           | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                            | `application.applicationcomponent.dbpedia-reference-source`               | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                            | `application.applicationcomponent.http-page-fetcher`                      | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                            | `application.applicationcomponent.open-router-chat-model`                 | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                            | `application.applicationcomponent.open-router-llm-provider`               | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                            | `application.applicationcomponent.schema-org-reference-source`            | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.httpx`                                            | `application.applicationcomponent.wikidata-reference-source`              | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.mcp-python-sdk`                                   | `application.applicationcomponent.mcp-server`                             | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.network-x`                                        | `application.applicationcomponent.network-x-graph-engine-adapter`         | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.open-telemetry-python-sdk`                        | `application.applicationcomponent.telemetry-lifecycle`                    | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`            | `technology.systemsoftware.openai-sdk`                                       | `motivation.constraint.external-llm-provider-required`                    | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.openai-sdk`                                       | `application.applicationcomponent.llm-provider-router`                    | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.pyarrow`                                          | `application.applicationcomponent.duck-db-sync-adapter`                   | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.pypdf`                                            | `application.applicationcomponent.pdf-text-reader`                        | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.python-multipart`                                 | `application.applicationcomponent.local-source-file-store`                | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`            | `technology.systemsoftware.python`                                           | `motivation.constraint.python-and-nodejs-runtime-versions`                | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.python`                                           | `application.applicationcomponent.local-server`                           | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.rdflib`                                           | `application.applicationcomponent.rdflib-query-engine-adapter`            | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`            | `technology.systemsoftware.reference-api-buddy`                              | `motivation.constraint.external-reference-source-rate-limits`             | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.reference-api-buddy`                              | `application.applicationcomponent.cached-reference-source`                | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.scikit-learn`                                     | `application.applicationcomponent.sklearn-clusterer`                      | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.sentence-transformers`                            | `application.applicationcomponent.sentence-transformer-embedding-adapter` | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.spa-cy`                                           | `application.applicationcomponent.sentence-transformer-embedding-adapter` | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.spa-cy`                                           | `application.applicationcomponent.spa-cy-nlp-processor`                   | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.realizes.security.countermeasure`           | `technology.systemsoftware.sqlalchemy`                                       | `security.countermeasure.parameterized-queries-via-orm`                   | `security`    | `realizes`   | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.sqlalchemy`                                       | `application.applicationcomponent.database-manager`                       | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.sqlalchemy`                                       | `application.applicationcomponent.sqlite-ontology-repository`             | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`            | `technology.systemsoftware.sqlite`                                           | `motivation.constraint.sqlite-only-persistence`                           | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.sqlite`                                           | `application.applicationcomponent.database-manager`                       | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`            | `technology.systemsoftware.system-web-view`                                  | `motivation.constraint.mac-os-on-apple-silicon-first`                     | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.system-web-view`                                  | `application.applicationcomponent.desktop-shell`                          | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`            | `technology.systemsoftware.tauri`                                            | `motivation.constraint.mac-os-on-apple-silicon-first`                     | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.tauri`                                            | `application.applicationcomponent.desktop-shell`                          | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.trafilatura`                                      | `application.applicationcomponent.html-reader`                            | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`            | `technology.systemsoftware.uvicorn`                                          | `motivation.constraint.loopback-only-deployment`                          | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.serves.application.applicationcomponent`    | `technology.systemsoftware.uvicorn`                                          | `application.applicationcomponent.local-server`                           | `application` | `serves`     | many-to-many | medium   |
| `technology.systemsoftware.realizes.security.countermeasure`           | `technology.systemsoftware.vite`                                             | `security.countermeasure.vite-dev-server-loopback-binding`                | `security`    | `realizes`   | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`            | `technology.systemsoftware.vite`                                             | `motivation.constraint.python-and-nodejs-runtime-versions`                | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.technologyprocess.satisfies.motivation.requirement`        | `technology.technologyprocess.build-desktop-payload`                         | `motivation.requirement.desktop-app-bundles-its-own-runtime`              | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.technologyprocess.satisfies.motivation.requirement`        | `technology.technologyprocess.build-desktop-release`                         | `motivation.requirement.desktop-app-bundles-its-own-runtime`              | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.technologyprocess.satisfies.motivation.requirement`        | `technology.technologyprocess.build-desktop-release`                         | `motivation.requirement.desktop-size-and-start-up-budget`                 | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.technologyservice.realizes.motivation.goal`                | `technology.technologyservice.desktop-application-runtime`                   | `motivation.goal.packaged-desktop-application`                            | `motivation`  | `realizes`   | many-to-many | medium   |
| `technology.technologyservice.realizes.product.softwarecapability`     | `technology.technologyservice.desktop-application-runtime`                   | `product.softwarecapability.desktop-application-packaging`                | `product`     | `realizes`   | many-to-many | medium   |
| `technology.technologyservice.satisfies.motivation.requirement`        | `technology.technologyservice.desktop-application-runtime`                   | `motivation.requirement.desktop-size-and-start-up-budget`                 | `motivation`  | `satisfies`  | many-to-many | medium   |
| `technology.technologyservice.serves.application.applicationcomponent` | `technology.technologyservice.desktop-application-runtime`                   | `application.applicationcomponent.desktop-shell`                          | `application` | `serves`     | many-to-many | medium   |
| `technology.technologyservice.serves.application.applicationcomponent` | `technology.technologyservice.desktop-application-runtime`                   | `application.applicationcomponent.local-server`                           | `application` | `serves`     | many-to-many | medium   |
| `testing.environmentfactor.references.technology.systemsoftware`       | `testing.environmentfactor.pinned-embedding-model-in-the-hugging-face-cache` | `technology.systemsoftware.sentence-transformers`                         | `technology`  | `references` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.app-shell-view`                                                     | `technology.systemsoftware.axios`                                         | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.app-shell-view`                                                     | `technology.systemsoftware.heimdall-ui`                                   | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.app-shell-view`                                                     | `technology.systemsoftware.open-telemetry-web-sdk`                        | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.app-shell-view`                                                     | `technology.systemsoftware.react`                                         | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.app-shell-view`                                                     | `technology.systemsoftware.tan-stack-query`                               | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.app-shell-view`                                                     | `technology.systemsoftware.tan-stack-router`                              | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.app-shell-view`                                                     | `technology.systemsoftware.zustand`                                       | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.class-drawer`                                                       | `technology.systemsoftware.tan-stack-form`                                | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.command-palette`                                                    | `technology.systemsoftware.heimdall-ui`                                   | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.grounding-workflow-drawer`                                          | `technology.systemsoftware.tan-stack-form`                                | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.individual-drawer`                                                  | `technology.systemsoftware.tan-stack-form`                                | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.individuals-view`                                                   | `technology.systemsoftware.tan-stack-table`                               | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.property-drawer`                                                    | `technology.systemsoftware.tan-stack-form`                                | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.relationship-drawer`                                                | `technology.systemsoftware.tan-stack-form`                                | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.scheme-drawer`                                                      | `technology.systemsoftware.tan-stack-form`                                | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.taxonomy-drawer`                                                    | `technology.systemsoftware.tan-stack-form`                                | `technology`  | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`                         | `ux.view.wide-diff-overlay`                                                  | `technology.systemsoftware.heimdall-ui`                                   | `technology`  | `depends-on` | many-to-many | medium   |

## Element Reference

### Bundled Python Runtime {#bundled-python-runtime}

**ID**: `technology.artifact.bundled-python-runtime`

**Type**: `artifact`

payload/python: a relocatable standalone CPython 3.14 (python-build-standalone, pinned and checked by digest), run as python -I -B so no user environment or site-packages leaks in.

#### Attributes

| Name         | Value   |
| ------------ | ------- |
| artifactType | archive |

#### Relationships

| Type        | Related Element                               | Predicate    | Direction |
| ----------- | --------------------------------------------- | ------------ | --------- |
| intra-layer | `technology.systemsoftware.python`            | `realizes`   | outbound  |
| intra-layer | `technology.artifact.desktop-runtime-payload` | `composes`   | inbound   |
| intra-layer | `technology.artifact.runtime-site-packages`   | `depends-on` | inbound   |

### Desktop App Bundle {#desktop-app-bundle}

**ID**: `technology.artifact.desktop-app-bundle`

**Type**: `artifact`

The release Context Studio.app (bundle identifier com.tinkermonkey.contextstudio) and its DMG under app/src-tauri/target/release/bundle/, ad-hoc signed; no in-app updater. Contents/MacOS holds the shell and Contents/Resources/payload the runtime payload. A debug build has its own identifier, com.tinkermonkey.contextstudio.dev, and so its own app-data, log, cache and WebKit folders.

#### Attributes

| Name         | Value   |
| ------------ | ------- |
| artifactType | archive |

#### Relationships

| Type        | Related Element                                      | Predicate    | Direction |
| ----------- | ---------------------------------------------------- | ------------ | --------- |
| intra-layer | `technology.artifact.desktop-shell-binary`           | `composes`   | outbound  |
| intra-layer | `technology.artifact.desktop-runtime-payload`        | `depends-on` | outbound  |
| intra-layer | `technology.node.local-workstation`                  | `composes`   | inbound   |
| intra-layer | `technology.technologyprocess.build-desktop-release` | `accesses`   | inbound   |

### Desktop Config File {#desktop-config-file}

**ID**: `technology.artifact.desktop-config-file`

**Type**: `artifact`

config.json in the app-data folder, written with defaults on first run (file mode 0600, folder 0700): the paths of the databases in the same folder. Every start sets embedding.model_path and server.ui_dir to the bundle's folders. It holds the LLM keys entered in Settings and the MCP token, so the desktop build keeps no secret anywhere else.

#### Attributes

| Name         | Value         |
| ------------ | ------------- |
| artifactType | configuration |

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| intra-layer | `technology.node.local-workstation` | `composes` | inbound   |

### Desktop Runtime Payload {#desktop-runtime-payload}

**ID**: `technology.artifact.desktop-runtime-payload`

**Type**: `artifact`

app/payload/ (git-ignored): python/, server/, ui/ and model/, about 1.6 GB, which the desktop shell bundles as a Tauri resource and starts with python -I -B server/desktop_entry.py --ui-dir ui --model-dir model. Built by app/build_payload.sh; app/check_payload.py runs it as the shell does.

#### Attributes

| Name         | Value   |
| ------------ | ------- |
| artifactType | archive |

#### Relationships

| Type        | Related Element                                              | Predicate    | Direction |
| ----------- | ------------------------------------------------------------ | ------------ | --------- |
| inter-layer | `motivation.requirement.desktop-app-bundles-its-own-runtime` | `satisfies`  | outbound  |
| intra-layer | `technology.artifact.desktop-app-bundle`                     | `depends-on` | inbound   |
| intra-layer | `technology.artifact.bundled-python-runtime`                 | `composes`   | outbound  |
| intra-layer | `technology.artifact.embedding-model-files`                  | `composes`   | outbound  |
| intra-layer | `technology.artifact.local-server-package`                   | `composes`   | outbound  |
| intra-layer | `technology.artifact.runtime-site-packages`                  | `composes`   | outbound  |
| intra-layer | `technology.artifact.ui-build`                               | `composes`   | outbound  |
| intra-layer | `technology.artifact.runtime-requirements`                   | `depends-on` | outbound  |
| intra-layer | `technology.artifact.desktop-shell-binary`                   | `depends-on` | inbound   |
| intra-layer | `technology.technologyprocess.build-desktop-payload`         | `accesses`   | inbound   |
| intra-layer | `technology.technologyprocess.build-desktop-release`         | `accesses`   | inbound   |

### Desktop Shell Binary {#desktop-shell-binary}

**ID**: `technology.artifact.desktop-shell-binary`

**Type**: `artifact`

The compiled Tauri shell (app/src-tauri) for aarch64-apple-darwin, in Contents/MacOS.

#### Attributes

| Name         | Value |
| ------------ | ----- |
| artifactType | file  |

#### Relationships

| Type        | Related Element                                      | Predicate    | Direction |
| ----------- | ---------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationcomponent.desktop-shell`     | `realizes`   | outbound  |
| intra-layer | `technology.artifact.desktop-app-bundle`             | `composes`   | inbound   |
| intra-layer | `technology.artifact.desktop-runtime-payload`        | `depends-on` | outbound  |
| intra-layer | `technology.technologyprocess.build-desktop-release` | `accesses`   | inbound   |

### Embedding Model Files {#embedding-model-files}

**ID**: `technology.artifact.embedding-model-files`

**Type**: `artifact`

payload/model: the sentence-transformers/all-MiniLM-L12-v2 model, loaded from disk through embedding.model_path and never downloaded, so embeddings work with no network.

#### Attributes

| Name         | Value |
| ------------ | ----- |
| artifactType | file  |

#### Relationships

| Type        | Related Element                                   | Predicate  | Direction |
| ----------- | ------------------------------------------------- | ---------- | --------- |
| intra-layer | `technology.artifact.desktop-runtime-payload`     | `composes` | inbound   |
| intra-layer | `technology.systemsoftware.sentence-transformers` | `accesses` | inbound   |

### Local Server Package {#local-server-package}

**ID**: `technology.artifact.local-server-package`

**Type**: `artifact`

payload/server: local-server's runtime code (domain, adapters, app.py, desktop_entry.py), its Alembic migrations, pipeline configs and data files, compiled to bytecode.

#### Attributes

| Name         | Value   |
| ------------ | ------- |
| artifactType | archive |

#### Relationships

| Type        | Related Element                                 | Predicate    | Direction |
| ----------- | ----------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationcomponent.local-server` | `realizes`   | outbound  |
| intra-layer | `technology.artifact.desktop-runtime-payload`   | `composes`   | inbound   |
| intra-layer | `technology.artifact.runtime-site-packages`     | `depends-on` | outbound  |

### Runtime Discovery File {#runtime-discovery-file}

**ID**: `technology.artifact.runtime-discovery-file`

**Type**: `artifact`

runtime.json in the app-data folder while the app runs: the server's URL, its MCP URL, the port and the pid; never the token. External agents (Claude Code, DR, House) read it when the preferred port was taken.

#### Attributes

| Name         | Value         |
| ------------ | ------------- |
| artifactType | configuration |

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| intra-layer | `technology.node.local-workstation` | `composes` | inbound   |

### Runtime Requirements {#runtime-requirements}

**ID**: `technology.artifact.runtime-requirements`

**Type**: `artifact`

local-server/requirements-runtime.txt: requirements.txt without the benchmark-only packages (arxiv, datasets, langgraph) and the mypy extra; tests/unit/test_requirements_runtime.py keeps it in step.

#### Attributes

| Name         | Value         |
| ------------ | ------------- |
| artifactType | configuration |

#### Relationships

| Type        | Related Element                                      | Predicate    | Direction |
| ----------- | ---------------------------------------------------- | ------------ | --------- |
| intra-layer | `technology.artifact.desktop-runtime-payload`        | `depends-on` | inbound   |
| intra-layer | `technology.technologyprocess.build-desktop-payload` | `accesses`   | inbound   |

### Runtime Site Packages {#runtime-site-packages}

**ID**: `technology.artifact.runtime-site-packages`

**Type**: `artifact`

The packages of requirements-runtime.txt installed into payload/python, with bytecode compiled at build time. torch is most of its size.

#### Attributes

| Name         | Value   |
| ------------ | ------- |
| artifactType | library |

#### Relationships

| Type        | Related Element                                   | Predicate    | Direction |
| ----------- | ------------------------------------------------- | ------------ | --------- |
| intra-layer | `technology.artifact.desktop-runtime-payload`     | `composes`   | inbound   |
| intra-layer | `technology.artifact.local-server-package`        | `depends-on` | inbound   |
| intra-layer | `technology.artifact.bundled-python-runtime`      | `depends-on` | outbound  |
| intra-layer | `technology.systemsoftware.alembic`               | `realizes`   | outbound  |
| intra-layer | `technology.systemsoftware.fast-api`              | `realizes`   | outbound  |
| intra-layer | `technology.systemsoftware.sentence-transformers` | `realizes`   | outbound  |
| intra-layer | `technology.systemsoftware.spa-cy`                | `realizes`   | outbound  |
| intra-layer | `technology.systemsoftware.sqlalchemy`            | `realizes`   | outbound  |
| intra-layer | `technology.systemsoftware.uvicorn`               | `realizes`   | outbound  |

### UI Build {#ui-build}

**ID**: `technology.artifact.ui-build`

**Type**: `artifact`

payload/ui: the production build of /ux (npm run build:desktop, API calls relative to the page's own address), served by the local server at /. No Vite dev server ships.

#### Attributes

| Name         | Value   |
| ------------ | ------- |
| artifactType | archive |

#### Relationships

| Type        | Related Element                               | Predicate  | Direction |
| ----------- | --------------------------------------------- | ---------- | --------- |
| intra-layer | `technology.artifact.desktop-runtime-payload` | `composes` | inbound   |
| intra-layer | `technology.systemsoftware.fast-api`          | `accesses` | inbound   |

### Localhost LAN {#localhost-lan}

**ID**: `technology.communicationnetwork.localhost-lan`

**Type**: `communicationnetwork`

The local loopback network the UI and agent clients reach the back end over: http://127.0.0.1:&lt;port&gt;. The desktop app also listens on ::1 so a client that resolves localhost to IPv6 first reaches it (#1692); nothing listens on a LAN address.

#### Attributes

| Name          | Value                                               |
| ------------- | --------------------------------------------------- |
| documentation | Localhost communication between UX and local-server |
| networkType   | lan                                                 |

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| intra-layer | `technology.node.local-workstation` | `connects` | outbound  |

### Local Workstation {#local-workstation}

**ID**: `technology.node.local-workstation`

**Type**: `node`

The user's own machine as the deployment target: today it runs the FastAPI back end, the Vite dev server and a browser from ./dev.sh; with the desktop app (macOS on Apple Silicon first) it runs the installed Context Studio.app, whose shell starts the back end, and keeps the workspace databases and config.json in the app-data folder.

#### Attributes

| Name     | Value      |
| -------- | ---------- |
| nodeType | bare-metal |

#### Relationships

| Type        | Related Element                                             | Predicate   | Direction |
| ----------- | ----------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.constraint.mac-os-on-apple-silicon-first`       | `satisfies` | outbound  |
| intra-layer | `technology.communicationnetwork.localhost-lan`             | `connects`  | inbound   |
| intra-layer | `technology.artifact.desktop-app-bundle`                    | `composes`  | outbound  |
| intra-layer | `technology.artifact.desktop-config-file`                   | `composes`  | outbound  |
| intra-layer | `technology.artifact.runtime-discovery-file`                | `composes`  | outbound  |
| intra-layer | `technology.systemsoftware.system-web-view`                 | `composes`  | outbound  |
| intra-layer | `technology.systemsoftware.tauri`                           | `composes`  | outbound  |
| intra-layer | `technology.technologyinterface.local-server-loopback-port` | `composes`  | outbound  |
| intra-layer | `technology.technologyservice.desktop-application-runtime`  | `serves`    | inbound   |

### Alembic {#alembic}

**ID**: `technology.systemsoftware.alembic`

**Type**: `systemsoftware`

Database schema migration tool for SQLite — autogenerates migration scripts from SQLAlchemy ORM models for local.db and operations.db

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                     | Predicate    | Direction |
| ----------- | --------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationcomponent.database-manager` | `serves`     | outbound  |
| intra-layer | `technology.artifact.runtime-site-packages`         | `realizes`   | inbound   |
| intra-layer | `technology.systemsoftware.python`                  | `depends-on` | outbound  |
| intra-layer | `technology.systemsoftware.sqlalchemy`              | `depends-on` | outbound  |

### anthropic-sdk {#anthropic-sdk}

**ID**: `technology.systemsoftware.anthropic-sdk`

**Type**: `systemsoftware`

Official Anthropic Python client library used by the Anthropic LLM provider adapter to call Claude models.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                         | Predicate    | Direction |
| ----------- | ------------------------------------------------------- | ------------ | --------- |
| inter-layer | `motivation.constraint.external-llm-provider-required`  | `satisfies`  | outbound  |
| inter-layer | `application.applicationcomponent.anthropic-chat-model` | `serves`     | outbound  |
| inter-layer | `application.applicationcomponent.llm-provider-router`  | `serves`     | outbound  |
| intra-layer | `technology.systemsoftware.python`                      | `depends-on` | outbound  |

### Axios {#axios}

**ID**: `technology.systemsoftware.axios`

**Type**: `systemsoftware`

Promise-based HTTP client used by the type-safe API layer for communicating with the FastAPI backend

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element          | Predicate    | Direction |
| ----------- | ------------------------ | ------------ | --------- |
| inter-layer | `ux.view.app-shell-view` | `depends-on` | inbound   |

### boto3 {#boto3}

**ID**: `technology.systemsoftware.boto3`

**Type**: `systemsoftware`

AWS SDK for Python. Used by the S3 sync adapter to push and pull DuckDB snapshot files to remote storage.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                    | Predicate    | Direction |
| ----------- | -------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationcomponent.s3-sync-adapter` | `serves`     | outbound  |
| intra-layer | `technology.systemsoftware.python`                 | `depends-on` | outbound  |

### certifi {#certifi}

**ID**: `technology.systemsoftware.certifi`

**Type**: `systemsoftware`

Mozilla's CA bundle as a Python package; desktop_entry.py points SSL_CERT_FILE at it so the reference proxy's urllib verifies HTTPS under a bundled interpreter (#1509).

#### Attributes

| Name         | Value   |
| ------------ | ------- |
| softwareType | library |

#### Relationships

| Type        | Related Element                                            | Predicate | Direction |
| ----------- | ---------------------------------------------------------- | --------- | --------- |
| inter-layer | `application.applicationcomponent.cached-reference-source` | `serves`  | outbound  |

### DuckDB {#duckdb}

**ID**: `technology.systemsoftware.duck-db`

**Type**: `systemsoftware`

In-process analytical SQL engine used by DuckDBSyncAdapter for serializing the local knowledge graph to Parquet format for remote sync

#### Attributes

| Name         | Value |
| ------------ | ----- |
| softwareType | dbms  |

#### Relationships

| Type        | Related Element                                         | Predicate    | Direction |
| ----------- | ------------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationcomponent.duck-db-sync-adapter` | `serves`     | outbound  |
| intra-layer | `technology.systemsoftware.python`                      | `depends-on` | outbound  |
| intra-layer | `technology.systemsoftware.pyarrow`                     | `depends-on` | inbound   |

### FastAPI {#fastapi}

**ID**: `technology.systemsoftware.fast-api`

**Type**: `systemsoftware`

Python HTTP API framework — provides route declarations, dependency injection, and automatic OpenAPI spec generation for the backend

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                                       | Predicate    | Direction |
| ----------- | --------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `apm.instrumentationconfig.fast-api-sqlalchemy-httpx-instrumentation` | `monitors`   | inbound   |
| inter-layer | `application.applicationcomponent.request-guard`                      | `serves`     | outbound  |
| inter-layer | `application.applicationcomponent.ui-static-route`                    | `serves`     | outbound  |
| intra-layer | `technology.artifact.runtime-site-packages`                           | `realizes`   | inbound   |
| intra-layer | `technology.artifact.ui-build`                                        | `accesses`   | outbound  |
| intra-layer | `technology.systemsoftware.python`                                    | `depends-on` | outbound  |
| intra-layer | `technology.systemsoftware.uvicorn`                                   | `depends-on` | inbound   |

### git {#git}

**ID**: `technology.systemsoftware.git`

**Type**: `systemsoftware`

Git CLI, launched by the DR spec reader to read the spec checkout's source revision.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                   | Predicate | Direction |
| ----------- | ------------------------------------------------- | --------- | --------- |
| inter-layer | `application.applicationcomponent.dr-spec-reader` | `serves`  | outbound  |

### Heimdall UI {#heimdall-ui}

**ID**: `technology.systemsoftware.heimdall-ui`

**Type**: `systemsoftware`

@tinkermonkey/heimdall-ui design system: shell, navigation, inputs, overlays, data display, graph and chat components for the UX.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                  |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | @tinkermonkey/heimdall-ui 0.14.0 (Heimdall main), installed from github:tinkermonkey/heimdall and pinned by commit in ux/package-lock.json. ESM only, one module per source file; dropdown panels (RowMenu, Select, FilterDropdown, EntityPicker) render in a portal on document.body. |
| softwareType  | middleware                                                                                                                                                                                                                                                                             |

#### Relationships

| Type        | Related Element             | Predicate    | Direction |
| ----------- | --------------------------- | ------------ | --------- |
| inter-layer | `ux.view.app-shell-view`    | `depends-on` | inbound   |
| inter-layer | `ux.view.command-palette`   | `depends-on` | inbound   |
| inter-layer | `ux.view.wide-diff-overlay` | `depends-on` | inbound   |

### httpx {#httpx}

**ID**: `technology.systemsoftware.httpx`

**Type**: `systemsoftware`

Async-capable HTTP client for Python. Used by the reference adapter and test infrastructure for making HTTP requests to external APIs and the FastAPI test client.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                                       | Predicate    | Direction |
| ----------- | --------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `apm.instrumentationconfig.fast-api-sqlalchemy-httpx-instrumentation` | `monitors`   | inbound   |
| inter-layer | `application.applicationcomponent.concept-net-reference-source`       | `serves`     | outbound  |
| inter-layer | `application.applicationcomponent.dbpedia-reference-source`           | `serves`     | outbound  |
| inter-layer | `application.applicationcomponent.http-page-fetcher`                  | `serves`     | outbound  |
| inter-layer | `application.applicationcomponent.open-router-chat-model`             | `serves`     | outbound  |
| inter-layer | `application.applicationcomponent.open-router-llm-provider`           | `serves`     | outbound  |
| inter-layer | `application.applicationcomponent.schema-org-reference-source`        | `serves`     | outbound  |
| inter-layer | `application.applicationcomponent.wikidata-reference-source`          | `serves`     | outbound  |
| intra-layer | `technology.systemsoftware.python`                                    | `depends-on` | outbound  |

### MCP Python SDK {#mcp-python-sdk}

**ID**: `technology.systemsoftware.mcp-python-sdk`

**Type**: `systemsoftware`

Model Context Protocol server SDK (mcp) behind the /mcp endpoint.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                               | Predicate | Direction |
| ----------- | --------------------------------------------- | --------- | --------- |
| inter-layer | `application.applicationcomponent.mcp-server` | `serves`  | outbound  |

### NetworkX {#networkx}

**ID**: `technology.systemsoftware.network-x`

**Type**: `systemsoftware`

Python graph library (v3.1+) used by NetworkXGraphEngine adapter — provides directed graph construction, shortest path, centrality, and community detection algorithms

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                                   | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationcomponent.network-x-graph-engine-adapter` | `serves`     | outbound  |
| intra-layer | `technology.systemsoftware.python`                                | `depends-on` | outbound  |

### OpenTelemetry Python SDK {#opentelemetry-python-sdk}

**ID**: `technology.systemsoftware.open-telemetry-python-sdk`

**Type**: `systemsoftware`

OpenTelemetry API/SDK, OTLP exporters and FastAPI/SQLAlchemy/httpx instrumentation for server traces and logs.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                        | Predicate | Direction |
| ----------- | ------------------------------------------------------ | --------- | --------- |
| inter-layer | `application.applicationcomponent.telemetry-lifecycle` | `serves`  | outbound  |

### OpenTelemetry Web SDK {#opentelemetry-web-sdk}

**ID**: `technology.systemsoftware.open-telemetry-web-sdk`

**Type**: `systemsoftware`

Browser tracing (sdk-trace-web, OTLP HTTP exporter) for the UX.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element          | Predicate    | Direction |
| ----------- | ------------------------ | ------------ | --------- |
| inter-layer | `ux.view.app-shell-view` | `depends-on` | inbound   |

### openai-sdk {#openai-sdk}

**ID**: `technology.systemsoftware.openai-sdk`

**Type**: `systemsoftware`

Official OpenAI Python client library used by the OpenAI LLM provider adapter to call GPT models.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                        | Predicate    | Direction |
| ----------- | ------------------------------------------------------ | ------------ | --------- |
| inter-layer | `motivation.constraint.external-llm-provider-required` | `satisfies`  | outbound  |
| inter-layer | `application.applicationcomponent.llm-provider-router` | `serves`     | outbound  |
| intra-layer | `technology.systemsoftware.python`                     | `depends-on` | outbound  |

### pyarrow {#pyarrow}

**ID**: `technology.systemsoftware.pyarrow`

**Type**: `systemsoftware`

Apache Arrow columnar data format library used for Parquet file serialization in DuckDB-based remote sync operations

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                         | Predicate    | Direction |
| ----------- | ------------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationcomponent.duck-db-sync-adapter` | `serves`     | outbound  |
| intra-layer | `technology.systemsoftware.duck-db`                     | `depends-on` | outbound  |

### Pydantic {#pydantic}

**ID**: `technology.systemsoftware.pydantic`

**Type**: `systemsoftware`

Data validation library used exclusively in the adapter/web layer — Pydantic schemas define request and response shapes for all FastAPI routes

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                    | Predicate    | Direction |
| ----------- | ---------------------------------- | ------------ | --------- |
| intra-layer | `technology.systemsoftware.python` | `depends-on` | outbound  |

### pypdf {#pypdf}

**ID**: `technology.systemsoftware.pypdf`

**Type**: `systemsoftware`

PDF text extraction for PDF sources.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                    | Predicate | Direction |
| ----------- | -------------------------------------------------- | --------- | --------- |
| inter-layer | `application.applicationcomponent.pdf-text-reader` | `serves`  | outbound  |

### Python {#python}

**ID**: `technology.systemsoftware.python`

**Type**: `systemsoftware`

Backend runtime for local-server: Python 3.14 (#1648), the version pinned in local-server/.python-version. In development local-server/.venv is built from that pinned interpreter (dev.sh uses uv, else python3.14 on PATH, and refuses a venv on another version, #1926); in the desktop app a standalone CPython 3.14 bundled in the app, run isolated (python -I).

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                            | Predicate    | Direction |
| ----------- | ---------------------------------------------------------- | ------------ | --------- |
| inter-layer | `motivation.constraint.python-and-nodejs-runtime-versions` | `satisfies`  | outbound  |
| inter-layer | `application.applicationcomponent.local-server`            | `serves`     | outbound  |
| intra-layer | `technology.artifact.bundled-python-runtime`               | `realizes`   | inbound   |
| intra-layer | `technology.systemsoftware.alembic`                        | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.anthropic-sdk`                  | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.boto3`                          | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.duck-db`                        | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.fast-api`                       | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.httpx`                          | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.network-x`                      | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.openai-sdk`                     | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.pydantic`                       | `depends-on` | inbound   |
| intra-layer | `technology.technologyservice.desktop-application-runtime` | `realizes`   | outbound  |
| intra-layer | `technology.systemsoftware.rdflib`                         | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.sentence-transformers`          | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.spa-cy`                         | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.sqlalchemy`                     | `depends-on` | inbound   |

### python-multipart {#python-multipart}

**ID**: `technology.systemsoftware.python-multipart`

**Type**: `systemsoftware`

Python library providing multipart form data parsing, enabling FastAPI file upload endpoints for ontology import operations

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                            | Predicate | Direction |
| ----------- | ---------------------------------------------------------- | --------- | --------- |
| inter-layer | `application.applicationcomponent.local-source-file-store` | `serves`  | outbound  |

### RDFLib {#rdflib}

**ID**: `technology.systemsoftware.rdflib`

**Type**: `systemsoftware`

Python RDF library used by the graph adapter for RDF graph construction, SPARQL query execution, and ontology triple management

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                                | Predicate    | Direction |
| ----------- | -------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationcomponent.rdflib-query-engine-adapter` | `serves`     | outbound  |
| intra-layer | `technology.systemsoftware.python`                             | `depends-on` | outbound  |

### React {#react}

**ID**: `technology.systemsoftware.react`

**Type**: `systemsoftware`

JavaScript UI library (v19.1) powering the Context Studio front-end — all UX components are React functional components with hooks

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                              | Predicate    | Direction |
| ----------- | -------------------------------------------- | ------------ | --------- |
| inter-layer | `ux.view.app-shell-view`                     | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.tan-stack-query`  | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.tan-stack-router` | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.vite`             | `depends-on` | inbound   |

### reference-api-buddy {#reference-api-buddy}

**ID**: `technology.systemsoftware.reference-api-buddy`

**Type**: `systemsoftware`

Caching HTTP proxy library behind the in-process reference proxy, pinned at 0.5.2. Does not cache upstream errors, passes upstream statuses through, completes a throttled request's in-flight entry, and takes its cache-entry cap from cache.max_cache_entries; the proxy adapter carries no workarounds for these.

#### Attributes

| Name         | Value |
| ------------ | ----- |
| softwareType | cache |

#### Relationships

| Type        | Related Element                                               | Predicate   | Direction |
| ----------- | ------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.constraint.external-reference-source-rate-limits` | `satisfies` | outbound  |
| inter-layer | `application.applicationcomponent.cached-reference-source`    | `serves`    | outbound  |

### scikit-learn {#scikit-learn}

**ID**: `technology.systemsoftware.scikit-learn`

**Type**: `systemsoftware`

Clustering and similarity utilities for the clusterer and embedding adapters.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                      | Predicate | Direction |
| ----------- | ---------------------------------------------------- | --------- | --------- |
| inter-layer | `application.applicationcomponent.sklearn-clusterer` | `serves`  | outbound  |

### sentence-transformers {#sentence-transformers}

**ID**: `technology.systemsoftware.sentence-transformers`

**Type**: `systemsoftware`

Python library providing pre-trained SentenceTransformer models — used by SentenceTransformerEmbedding adapter to generate semantic vector embeddings (default: all-MiniLM-L12-v2)

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                                              | Predicate    | Direction |
| ----------- | ---------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationcomponent.sentence-transformer-embedding-adapter`    | `serves`     | outbound  |
| inter-layer | `testing.environmentfactor.pinned-embedding-model-in-the-hugging-face-cache` | `references` | inbound   |
| intra-layer | `technology.artifact.runtime-site-packages`                                  | `realizes`   | inbound   |
| intra-layer | `technology.artifact.embedding-model-files`                                  | `accesses`   | outbound  |
| intra-layer | `technology.systemsoftware.python`                                           | `depends-on` | outbound  |

### spaCy {#spacy}

**ID**: `technology.systemsoftware.spa-cy`

**Type**: `systemsoftware`

Industrial-strength NLP library used by SpacyProcessor adapter for tokenization, named entity recognition, and linguistic feature extraction

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                                           | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationcomponent.sentence-transformer-embedding-adapter` | `serves`     | outbound  |
| inter-layer | `application.applicationcomponent.spa-cy-nlp-processor`                   | `serves`     | outbound  |
| intra-layer | `technology.artifact.runtime-site-packages`                               | `realizes`   | inbound   |
| intra-layer | `technology.systemsoftware.python`                                        | `depends-on` | outbound  |

### SQLAlchemy {#sqlalchemy}

**ID**: `technology.systemsoftware.sqlalchemy`

**Type**: `systemsoftware`

Python ORM and SQL toolkit (v2.0+) used for all SQLite persistence — models, repositories, and connection management in local-server

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                                       | Predicate    | Direction |
| ----------- | --------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `apm.instrumentationconfig.fast-api-sqlalchemy-httpx-instrumentation` | `monitors`   | inbound   |
| inter-layer | `security.countermeasure.parameterized-queries-via-orm`               | `realizes`   | outbound  |
| inter-layer | `application.applicationcomponent.database-manager`                   | `serves`     | outbound  |
| inter-layer | `application.applicationcomponent.sqlite-ontology-repository`         | `serves`     | outbound  |
| intra-layer | `technology.artifact.runtime-site-packages`                           | `realizes`   | inbound   |
| intra-layer | `technology.systemsoftware.alembic`                                   | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.python`                                    | `depends-on` | outbound  |

### SQLite {#sqlite}

**ID**: `technology.systemsoftware.sqlite`

**Type**: `systemsoftware`

Embedded database engine for local.db, operations.db and the reference proxy's cache (reference.db is configured but nothing opens it). No vector extension: embeddings are BLOB columns searched by brute-force cosine in numpy. In the desktop app, the SQLite built into the bundled CPython.

#### Attributes

| Name         | Value |
| ------------ | ----- |
| softwareType | dbms  |

#### Relationships

| Type        | Related Element                                     | Predicate   | Direction |
| ----------- | --------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.constraint.sqlite-only-persistence`     | `satisfies` | outbound  |
| inter-layer | `application.applicationcomponent.database-manager` | `serves`    | outbound  |

### System WebView {#system-webview}

**ID**: `technology.systemsoftware.system-web-view`

**Type**: `systemsoftware`

The platform webview Tauri renders into: WKWebView on macOS. It loads a bundled splash page, then the UI the local server serves at http://127.0.0.1:&lt;port&gt;/.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                       | Predicate    | Direction |
| ----------- | ----------------------------------------------------- | ------------ | --------- |
| inter-layer | `motivation.constraint.mac-os-on-apple-silicon-first` | `satisfies`  | outbound  |
| inter-layer | `application.applicationcomponent.desktop-shell`      | `serves`     | outbound  |
| intra-layer | `technology.node.local-workstation`                   | `composes`   | inbound   |
| intra-layer | `technology.systemsoftware.tauri`                     | `depends-on` | inbound   |

### Tailwind CSS {#tailwind-css}

**ID**: `technology.systemsoftware.tailwind-css`

**Type**: `systemsoftware`

Utility-first CSS framework (v4.1) used for all frontend styling in the React UX

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                  | Predicate    | Direction |
| ----------- | -------------------------------- | ------------ | --------- |
| intra-layer | `technology.systemsoftware.vite` | `depends-on` | outbound  |

### TanStack Form {#tanstack-form}

**ID**: `technology.systemsoftware.tan-stack-form`

**Type**: `systemsoftware`

TanStack Form library used for type-safe form state management in Context Studio UX components

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                     | Predicate    | Direction |
| ----------- | ----------------------------------- | ------------ | --------- |
| inter-layer | `ux.view.class-drawer`              | `depends-on` | inbound   |
| inter-layer | `ux.view.grounding-workflow-drawer` | `depends-on` | inbound   |
| inter-layer | `ux.view.individual-drawer`         | `depends-on` | inbound   |
| inter-layer | `ux.view.property-drawer`           | `depends-on` | inbound   |
| inter-layer | `ux.view.relationship-drawer`       | `depends-on` | inbound   |
| inter-layer | `ux.view.scheme-drawer`             | `depends-on` | inbound   |
| inter-layer | `ux.view.taxonomy-drawer`           | `depends-on` | inbound   |

### TanStack Query {#tanstack-query}

**ID**: `technology.systemsoftware.tan-stack-query`

**Type**: `systemsoftware`

Server-state management library (v5.83) for the React UX — handles API data fetching, caching, and synchronization

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                   | Predicate    | Direction |
| ----------- | --------------------------------- | ------------ | --------- |
| inter-layer | `ux.view.app-shell-view`          | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.react` | `depends-on` | outbound  |

### TanStack Router {#tanstack-router}

**ID**: `technology.systemsoftware.tan-stack-router`

**Type**: `systemsoftware`

Type-safe file-based router (v1.116) for the React UX — manages all client-side navigation routes

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                   | Predicate    | Direction |
| ----------- | --------------------------------- | ------------ | --------- |
| inter-layer | `ux.view.app-shell-view`          | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.react` | `depends-on` | outbound  |

### TanStack Table {#tanstack-table}

**ID**: `technology.systemsoftware.tan-stack-table`

**Type**: `systemsoftware`

TanStack Table (formerly React Table) used for building data-intensive tables with sorting, filtering, and pagination in the Context Studio UX

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element            | Predicate    | Direction |
| ----------- | -------------------------- | ------------ | --------- |
| inter-layer | `ux.view.individuals-view` | `depends-on` | inbound   |

### Tauri {#tauri}

**ID**: `technology.systemsoftware.tauri`

**Type**: `systemsoftware`

Tauri v2 desktop framework (Rust): owns the app window and its system webview, the bundle, and code signing of the shell. The shell built on it starts and supervises the local server.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                            | Predicate    | Direction |
| ----------- | ---------------------------------------------------------- | ------------ | --------- |
| inter-layer | `motivation.constraint.mac-os-on-apple-silicon-first`      | `satisfies`  | outbound  |
| inter-layer | `application.applicationcomponent.desktop-shell`           | `serves`     | outbound  |
| intra-layer | `technology.node.local-workstation`                        | `composes`   | inbound   |
| intra-layer | `technology.systemsoftware.system-web-view`                | `depends-on` | outbound  |
| intra-layer | `technology.technologyservice.desktop-application-runtime` | `realizes`   | outbound  |

### trafilatura {#trafilatura}

**ID**: `technology.systemsoftware.trafilatura`

**Type**: `systemsoftware`

Main-text extraction from HTML pages for web sources.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                | Predicate | Direction |
| ----------- | ---------------------------------------------- | --------- | --------- |
| inter-layer | `application.applicationcomponent.html-reader` | `serves`  | outbound  |

### uvicorn {#uvicorn}

**ID**: `technology.systemsoftware.uvicorn`

**Type**: `systemsoftware`

ASGI server that serves the FastAPI application. Configured with standard extras for websocket and HTTP/2 support.

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                             | Predicate    | Direction |
| ----------- | ----------------------------------------------------------- | ------------ | --------- |
| inter-layer | `motivation.constraint.loopback-only-deployment`            | `satisfies`  | outbound  |
| inter-layer | `application.applicationcomponent.local-server`             | `serves`     | outbound  |
| intra-layer | `technology.artifact.runtime-site-packages`                 | `realizes`   | inbound   |
| intra-layer | `technology.systemsoftware.fast-api`                        | `depends-on` | outbound  |
| intra-layer | `technology.technologyinterface.local-server-loopback-port` | `provides`   | outbound  |

### Vite {#vite}

**ID**: `technology.systemsoftware.vite`

**Type**: `systemsoftware`

Frontend build tool (v6.2) for the React UX — handles TypeScript compilation, hot module replacement, and production bundling

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element                                            | Predicate    | Direction |
| ----------- | ---------------------------------------------------------- | ------------ | --------- |
| inter-layer | `security.countermeasure.vite-dev-server-loopback-binding` | `realizes`   | outbound  |
| inter-layer | `motivation.constraint.python-and-nodejs-runtime-versions` | `satisfies`  | outbound  |
| intra-layer | `technology.systemsoftware.tailwind-css`                   | `depends-on` | inbound   |
| intra-layer | `technology.systemsoftware.react`                          | `depends-on` | outbound  |

### Zustand {#zustand}

**ID**: `technology.systemsoftware.zustand`

**Type**: `systemsoftware`

Zustand lightweight state management library used for complex UI state in Context Studio React components

#### Attributes

| Name         | Value      |
| ------------ | ---------- |
| softwareType | middleware |

#### Relationships

| Type        | Related Element          | Predicate    | Direction |
| ----------- | ------------------------ | ------------ | --------- |
| inter-layer | `ux.view.app-shell-view` | `depends-on` | inbound   |

### External Knowledge Integration {#external-knowledge-integration}

**ID**: `technology.technologycollaboration.external-knowledge-integration`

**Type**: `technologycollaboration`

Technology collaboration between the reference adapter and external knowledge sources (ConceptNet, DBpedia, Wikidata, schema.org) coordinated by the reference adapter

#### Relationships

| Type        | Related Element                                      | Predicate     | Direction |
| ----------- | ---------------------------------------------------- | ------------- | --------- |
| intra-layer | `technology.technologyinteraction.s3-sync-via-boto3` | `assigned-to` | outbound  |

### Rate Limit Threshold Event {#rate-limit-threshold-event}

**ID**: `technology.technologyevent.rate-limit-threshold-event`

**Type**: `technologyevent`

Technology event fired when per-source request rate approaches the configured limit in config.json for external reference adapters (ConceptNet, DBpedia, Wikidata, schema.org)

#### Attributes

| Name          | Value                                                        |
| ------------- | ------------------------------------------------------------ |
| documentation | Per-source rate limit enforcement event in reference adapter |
| eventType     | threshold-breach                                             |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| intra-layer | `technology.technologyinteraction.s3-sync-via-boto3` | `triggers` | outbound  |
| intra-layer | `technology.technologyinteraction.s3-sync-via-boto3` | `triggers` | inbound   |

### S3 Sync via boto3 {#s3-sync-via-boto3}

**ID**: `technology.technologyinteraction.s3-sync-via-boto3`

**Type**: `technologyinteraction`

Technology interaction in which the sync adapter serializes the local knowledge graph to Parquet format and uploads to S3 using boto3

#### Relationships

| Type        | Related Element                                                     | Predicate     | Direction |
| ----------- | ------------------------------------------------------------------- | ------------- | --------- |
| intra-layer | `technology.technologycollaboration.external-knowledge-integration` | `assigned-to` | inbound   |
| intra-layer | `technology.technologyevent.rate-limit-threshold-event`             | `triggers`    | inbound   |
| intra-layer | `technology.technologyevent.rate-limit-threshold-event`             | `triggers`    | outbound  |

### Local Server Loopback Port {#local-server-loopback-port}

**ID**: `technology.technologyinterface.local-server-loopback-port`

**Type**: `technologyinterface`

The server's listening endpoint: 127.0.0.1 and ::1 (IPV6_V6ONLY) on one port, bound by the server itself (utils/loopback.py) and passed to uvicorn. 8765 in the desktop app, with a free port the OS picks when it is taken; 8000 in dev (python app.py), where a taken port is an error. Never a LAN or wildcard address.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                                                         |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Announced once listening as one stdout line, CS_READY \{"port": N\}, and written to runtime.json in the data folder (URL, MCP URL, pid; no token), removed on exit. If ::1 cannot be bound the server logs that and serves IPv4 only. --exit-on-stdin-eof stops the server when stdin closes. |
| protocol      | http                                                                                                                                                                                                                                                                                          |

#### Relationships

| Type        | Related Element                                            | Predicate     | Direction |
| ----------- | ---------------------------------------------------------- | ------------- | --------- |
| intra-layer | `technology.node.local-workstation`                        | `composes`    | inbound   |
| intra-layer | `technology.systemsoftware.uvicorn`                        | `provides`    | inbound   |
| intra-layer | `technology.technologyservice.desktop-application-runtime` | `assigned-to` | outbound  |

### Build Desktop Payload {#build-desktop-payload}

**ID**: `technology.technologyprocess.build-desktop-payload`

**Type**: `technologyprocess`

app/build_payload.sh: unpacks the pinned python-build-standalone interpreter (digest checked), installs requirements-runtime.txt into it, copies the server's runtime code, builds the same-origin UI (npm run build:desktop), downloads the embedding model to a plain folder, strips what the app never runs and compiles bytecode. Apple silicon macOS only.

#### Relationships

| Type        | Related Element                                              | Predicate   | Direction |
| ----------- | ------------------------------------------------------------ | ----------- | --------- |
| inter-layer | `motivation.requirement.desktop-app-bundles-its-own-runtime` | `satisfies` | outbound  |
| intra-layer | `technology.artifact.desktop-runtime-payload`                | `accesses`  | outbound  |
| intra-layer | `technology.artifact.runtime-requirements`                   | `accesses`  | outbound  |

### Build Desktop Release {#build-desktop-release}

**ID**: `technology.technologyprocess.build-desktop-release`

**Type**: `technologyprocess`

app/build_release.sh: builds the payload, ad-hoc signs every Mach-O file in it, runs tauri build --bundles app,dmg (which signs the app over them), verifies codesign --deep --strict and prints the app and DMG sizes (no size limit; the sizes are watched on each release). Developer ID signing and notarization are not built.

#### Relationships

| Type        | Related Element                                              | Predicate   | Direction |
| ----------- | ------------------------------------------------------------ | ----------- | --------- |
| inter-layer | `motivation.requirement.desktop-app-bundles-its-own-runtime` | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.desktop-size-and-start-up-budget`    | `satisfies` | outbound  |
| intra-layer | `technology.artifact.desktop-app-bundle`                     | `accesses`  | outbound  |
| intra-layer | `technology.artifact.desktop-runtime-payload`                | `accesses`  | outbound  |
| intra-layer | `technology.artifact.desktop-shell-binary`                   | `accesses`  | outbound  |
| intra-layer | `technology.technologyservice.desktop-application-runtime`   | `realizes`  | outbound  |

### Desktop Application Runtime {#desktop-application-runtime}

**ID**: `technology.technologyservice.desktop-application-runtime`

**Type**: `technologyservice`

What the installed app offers the workstation: one process tree (the Tauri shell and the local server it supervises) that runs Context Studio with no ./dev.sh, no Vite dev server and no system Python.

#### Attributes

| Name        | Value   |
| ----------- | ------- |
| serviceType | compute |

#### Relationships

| Type        | Related Element                                             | Predicate     | Direction |
| ----------- | ----------------------------------------------------------- | ------------- | --------- |
| inter-layer | `motivation.goal.packaged-desktop-application`              | `realizes`    | outbound  |
| inter-layer | `product.softwarecapability.desktop-application-packaging`  | `realizes`    | outbound  |
| inter-layer | `motivation.requirement.desktop-size-and-start-up-budget`   | `satisfies`   | outbound  |
| inter-layer | `application.applicationcomponent.desktop-shell`            | `serves`      | outbound  |
| inter-layer | `application.applicationcomponent.local-server`             | `serves`      | outbound  |
| intra-layer | `technology.systemsoftware.python`                          | `realizes`    | inbound   |
| intra-layer | `technology.systemsoftware.tauri`                           | `realizes`    | inbound   |
| intra-layer | `technology.technologyinterface.local-server-loopback-port` | `assigned-to` | inbound   |
| intra-layer | `technology.technologyprocess.build-desktop-release`        | `realizes`    | inbound   |
| intra-layer | `technology.node.local-workstation`                         | `serves`      | outbound  |

---

Generated: 2026-12-04T23:32:25.726Z | Model Version: 0.1.0
