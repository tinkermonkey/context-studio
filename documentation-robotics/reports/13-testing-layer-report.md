# Testing

[← Back to README](../README.md)

Test strategies, test cases, test data, and test coverage.

## Report Index

- [Layer Introduction](#layer-introduction)
- [Intra-Layer Relationships](#intra-layer-relationships)
- [Inter-Layer Dependencies](#inter-layer-dependencies)
- [Inter-Layer Relationships Table](#inter-layer-relationships-table)
- [Element Reference](#element-reference)

## Layer Introduction

| Metric                    | Count |
| ------------------------- | ----- |
| Elements                  | 103   |
| Intra-Layer Relationships | 62    |
| Inter-Layer Relationships | 220   |
| Inbound Relationships     | 0     |
| Outbound Relationships    | 220   |

**Cross-Layer References**:

- **Downstream layers**: [API](./07-api-layer-report.md), [Application](./05-application-layer-report.md), [Business](./02-business-layer-report.md), [Data Model](./08-data-model-layer-report.md), [Data Store](./09-data-store-layer-report.md), [Motivation](./01-motivation-layer-report.md), [Navigation](./11-navigation-layer-report.md), [Product](./03-product-layer-report.md), [Security](./04-security-layer-report.md), [UX](./10-ux-layer-report.md)

## Intra-Layer Relationships

*This layer has >30 elements. Summary table shown instead of diagram.*

| Element                                                                                            | Type                  | Relationships |
| -------------------------------------------------------------------------------------------------- | --------------------- | ------------- |
| `testing.coverageexclusion.llm-api-live-call-tests`                                                | `coverageexclusion`   | 1             |
| `testing.coveragegap.s3-sync-e2e-coverage`                                                         | `coveragegap`         | 1             |
| `testing.coveragerequirement.domain-unit-test-coverage`                                            | `coveragerequirement` | 1             |
| `testing.coveragerequirement.e2e-test-coverage`                                                    | `coveragerequirement` | 1             |
| `testing.coveragerequirement.route-integration-test-coverage`                                      | `coveragerequirement` | 1             |
| `testing.inputspacepartition.entity-node-type-discriminator`                                       | `inputspacepartition` | 1             |
| `testing.outcomecategory.entity-creation-success`                                                  | `outcomecategory`     | 1             |
| `testing.outcomecategory.validation-error`                                                         | `outcomecategory`     | 1             |
| `testing.testcasesketch.a-decided-proposals-reasons-become-triaged-claims`                         | `testcasesketch`      | 0             |
| `testing.testcasesketch.a-delete-leaves-the-deleted-entitys-queries-alone`                         | `testcasesketch`      | 1             |
| `testing.testcasesketch.a-forced-re-split-supersedes-judged-claims`                                | `testcasesketch`      | 0             |
| `testing.testcasesketch.a-non-english-source-is-reported-not-skipped`                              | `testcasesketch`      | 0             |
| `testing.testcasesketch.a-second-open-reversal-is-refused`                                         | `testcasesketch`      | 1             |
| `testing.testcasesketch.a-submitted-proposal-document-comes-back-with-its-decisions`               | `testcasesketch`      | 1             |
| `testing.testcasesketch.a-why-lands-as-a-proposal-for-review`                                      | `testcasesketch`      | 0             |
| `testing.testcasesketch.advocate-concerns-split-into-agent-claims`                                 | `testcasesketch`      | 0             |
| `testing.testcasesketch.an-edited-end-names-an-element-by-its-ref`                                 | `testcasesketch`      | 0             |
| `testing.testcasesketch.applying-an-operation-resolves-the-claims-it-names`                        | `testcasesketch`      | 0             |
| `testing.testcasesketch.attribute-removal-lists-the-rules-it-would-break`                          | `testcasesketch`      | 0             |
| `testing.testcasesketch.benchmark-replay-runs-offline-with-the-fake-embedding`                     | `testcasesketch`      | 1             |
| `testing.testcasesketch.blocked-change-offers-rule-fixes-in-review`                                | `testcasesketch`      | 0             |
| `testing.testcasesketch.bulk-is-hidden-on-gold-checks`                                             | `testcasesketch`      | 1             |
| `testing.testcasesketch.check-problems-carry-suggested-fixes`                                      | `testcasesketch`      | 0             |
| `testing.testcasesketch.ctrlk-opens-and-closes-the-command-palette`                                | `testcasesketch`      | 1             |
| `testing.testcasesketch.delete-drawer-lists-the-rules-a-delete-would-break`                        | `testcasesketch`      | 0             |
| `testing.testcasesketch.end-search-finds-a-pending-element-and-reverse-swaps-the-ends`             | `testcasesketch`      | 0             |
| `testing.testcasesketch.esc-closes-the-wide-diff-and-returns-focus`                                | `testcasesketch`      | 1             |
| `testing.testcasesketch.fix-a-failed-apply-from-the-results`                                       | `testcasesketch`      | 0             |
| `testing.testcasesketch.fix-a-rule-before-proposing-a-delete`                                      | `testcasesketch`      | 0             |
| `testing.testcasesketch.fix-a-rule-before-removing-an-allowed-value`                               | `testcasesketch`      | 0             |
| `testing.testcasesketch.flag-a-rule-at-risk-on-the-mapping-page`                                   | `testcasesketch`      | 1             |
| `testing.testcasesketch.focus-mode-covers-the-window-and-escape-leaves`                            | `testcasesketch`      | 1             |
| `testing.testcasesketch.folded-list-keeps-jk-and-ax-working`                                       | `testcasesketch`      | 1             |
| `testing.testcasesketch.gold-marking-writes-one-apply-per-row`                                     | `testcasesketch`      | 1             |
| `testing.testcasesketch.gold-notes-show-for-a-spurious-candidate`                                  | `testcasesketch`      | 0             |
| `testing.testcasesketch.gold-page-labels-the-spurious-candidates-check`                            | `testcasesketch`      | 0             |
| `testing.testcasesketch.hit-rate-counts-an-advocate-versions-judged-claims`                        | `testcasesketch`      | 0             |
| `testing.testcasesketch.keep-current-rejects-an-update`                                            | `testcasesketch`      | 1             |
| `testing.testcasesketch.landed-proposal-offers-the-reversal`                                       | `testcasesketch`      | 1             |
| `testing.testcasesketch.litmus-operations-read-by-question-direction-and-snippet`                  | `testcasesketch`      | 0             |
| `testing.testcasesketch.mapping-apply-failure-offers-its-fix-and-retry`                            | `testcasesketch`      | 0             |
| `testing.testcasesketch.merge-rename-and-split-surface-a-replacement-for-each-rule`                | `testcasesketch`      | 0             |
| `testing.testcasesketch.not-an-element-opens-the-reason-step`                                      | `testcasesketch`      | 0             |
| `testing.testcasesketch.owning-taxonomy-fix-proposal-is-linked-to-the-blocked-change`              | `testcasesketch`      | 0             |
| `testing.testcasesketch.partial-reversal-marks-the-original-reversed`                              | `testcasesketch`      | 1             |
| `testing.testcasesketch.pre-review-verdicts-reach-the-proposal-visibly`                            | `testcasesketch`      | 1             |
| `testing.testcasesketch.proposal-list-searches-and-copies-short-ids`                               | `testcasesketch`      | 1             |
| `testing.testcasesketch.propose-a-rule-fix-from-the-mapping-page`                                  | `testcasesketch`      | 0             |
| `testing.testcasesketch.retry-a-mapping-in-use-failure-once-its-rule-is-fixed`                     | `testcasesketch`      | 0             |
| `testing.testcasesketch.reversal-restores-a-deleted-entity-with-its-id`                            | `testcasesketch`      | 1             |
| `testing.testcasesketch.revert-preview-lists-a-later-edit`                                         | `testcasesketch`      | 1             |
| `testing.testcasesketch.review-route-redirects-to-proposal-detail`                                 | `testcasesketch`      | 1             |
| `testing.testcasesketch.rule-editor-builds-each-kinds-params`                                      | `testcasesketch`      | 0             |
| `testing.testcasesketch.rule-of-another-taxonomy-offers-a-proposal-there`                          | `testcasesketch`      | 0             |
| `testing.testcasesketch.rules-at-risk-read`                                                        | `testcasesketch`      | 1             |
| `testing.testcasesketch.seeded-errors-are-built-and-scored-offline`                                | `testcasesketch`      | 1             |
| `testing.testcasesketch.short-id-route-opens-the-one-matching-proposal`                            | `testcasesketch`      | 1             |
| `testing.testcasesketch.sme-judgment-over-mcp-lands-on-the-existing-claim`                         | `testcasesketch`      | 0             |
| `testing.testcasesketch.split-witness-fires-on-gate-ds-four-splits`                                | `testcasesketch`      | 1             |
| `testing.testcasesketch.spurious-candidates-check-is-told-by-its-candidates`                       | `testcasesketch`      | 0             |
| `testing.testcasesketch.staged-fix-applies-ahead-of-the-change-it-unblocks`                        | `testcasesketch`      | 0             |
| `testing.testcasesketch.start-the-fix-on-the-owning-taxonomy`                                      | `testcasesketch`      | 0             |
| `testing.testcasesketch.suggested-fix-lets-an-orphaning-change-through`                            | `testcasesketch`      | 0             |
| `testing.testcasesketch.unblock-a-delete-from-review`                                              | `testcasesketch`      | 0             |
| `testing.testcasesketch.url-sources-refuse-private-addresses`                                      | `testcasesketch`      | 0             |
| `testing.testcasesketch.vite-config-does-not-open-the-dev-server-or-preview-to-the-network-mode-s` | `testcasesketch`      | 0             |
| `testing.testcasesketch.warn-when-the-proposal-already-changes-the-rule`                           | `testcasesketch`      | 1             |
| `testing.testcasesketch.why-proposes-from-the-inspector`                                           | `testcasesketch`      | 0             |
| `testing.testcoveragemodel.context-studio-backend-test-coverage-model`                             | `testcoveragemodel`   | 22            |
| `testing.testcoveragemodel.context-studio-ux-test-coverage-model`                                  | `testcoveragemodel`   | 9             |
| `testing.testcoveragetarget.adapter-integration-tests`                                             | `testcoveragetarget`  | 1             |
| `testing.testcoveragetarget.adapter-unit-tests`                                                    | `testcoveragetarget`  | 1             |
| `testing.testcoveragetarget.admin-health`                                                          | `testcoveragetarget`  | 1             |
| `testing.testcoveragetarget.advocates`                                                             | `testcoveragetarget`  | 0             |
| `testing.testcoveragetarget.anchored-text-edits`                                                   | `testcoveragetarget`  | 0             |
| `testing.testcoveragetarget.chat-and-mcp-integration-tests`                                        | `testcoveragetarget`  | 1             |
| `testing.testcoveragetarget.domain-unit-tests`                                                     | `testcoveragetarget`  | 2             |
| `testing.testcoveragetarget.e2e-test-suite`                                                        | `testcoveragetarget`  | 2             |
| `testing.testcoveragetarget.extraction-pipeline`                                                   | `testcoveragetarget`  | 4             |
| `testing.testcoveragetarget.graph-analysis`                                                        | `testcoveragetarget`  | 1             |
| `testing.testcoveragetarget.interchange-integration-tests`                                         | `testcoveragetarget`  | 2             |
| `testing.testcoveragetarget.llm-pipeline-execution`                                                | `testcoveragetarget`  | 2             |
| `testing.testcoveragetarget.mapping-pages`                                                         | `testcoveragetarget`  | 4             |
| `testing.testcoveragetarget.one-review-page`                                                       | `testcoveragetarget`  | 5             |
| `testing.testcoveragetarget.ontology-crud`                                                         | `testcoveragetarget`  | 3             |
| `testing.testcoveragetarget.pane-rails`                                                            | `testcoveragetarget`  | 2             |
| `testing.testcoveragetarget.performance-test-suite`                                                | `testcoveragetarget`  | 1             |
| `testing.testcoveragetarget.pipeline-integration-tests`                                            | `testcoveragetarget`  | 2             |
| `testing.testcoveragetarget.playwright-e2e-tests`                                                  | `testcoveragetarget`  | 2             |
| `testing.testcoveragetarget.proposal-amend-withdraw-and-links`                                     | `testcoveragetarget`  | 0             |
| `testing.testcoveragetarget.proposal-reversal`                                                     | `testcoveragetarget`  | 4             |
| `testing.testcoveragetarget.proposal-search-and-short-id`                                          | `testcoveragetarget`  | 1             |
| `testing.testcoveragetarget.reject-reason-codes`                                                   | `testcoveragetarget`  | 2             |
| `testing.testcoveragetarget.revert-and-reversal-ui`                                                | `testcoveragetarget`  | 2             |
| `testing.testcoveragetarget.revert-preview`                                                        | `testcoveragetarget`  | 2             |
| `testing.testcoveragetarget.route-integration-tests`                                               | `testcoveragetarget`  | 2             |
| `testing.testcoveragetarget.source-integration-tests`                                              | `testcoveragetarget`  | 1             |
| `testing.testcoveragetarget.ux-api-client-tests`                                                   | `testcoveragetarget`  | 2             |
| `testing.testcoveragetarget.ux-component-tests`                                                    | `testcoveragetarget`  | 3             |
| `testing.testcoveragetarget.ux-route-tests`                                                        | `testcoveragetarget`  | 1             |
| `testing.testcoveragetarget.versioning-integration-tests`                                          | `testcoveragetarget`  | 1             |
| `testing.testcoveragetarget.versioning-workflow`                                                   | `testcoveragetarget`  | 2             |
| `testing.testcoveragetarget.wide-diff-overlay`                                                     | `testcoveragetarget`  | 2             |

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
  testing --> api
  testing --> application
  testing --> business
  testing --> data_model
  testing --> data_store
  testing --> motivation
  testing --> navigation
  testing --> product
  testing --> security
  testing --> ux
  class testing current
```

## Inter-Layer Relationships Table

| Relationship ID                                                      | Source Node                                                                                        | Dest Node                                                                          | Dest Layer    | Predicate   | Cardinality  | Strength |
| -------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- | ------------- | ----------- | ------------ | -------- |
| `testing.testcasesketch.tests.api.operation`                         | `testing.testcasesketch.a-decided-proposals-reasons-become-triaged-claims`                         | `api.operation.agree-with-claim`                                                   | `api`         | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationprocess`        | `testing.testcasesketch.a-decided-proposals-reasons-become-triaged-claims`                         | `application.applicationprocess.claim-triage-pipeline`                             | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.a-decided-proposals-reasons-become-triaged-claims`                         | `product.feature.proposal-review-splits-its-reasons-into-claims`                   | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                               | `testing.testcasesketch.a-delete-leaves-the-deleted-entitys-queries-alone`                         | `ux.view.class-drawer`                                                             | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                               | `testing.testcasesketch.a-delete-leaves-the-deleted-entitys-queries-alone`                         | `ux.view.property-drawer`                                                          | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.a-forced-re-split-supersedes-judged-claims`                                | `motivation.requirement.a-claim-never-loses-a-judgment`                            | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.application.applicationprocess`        | `testing.testcasesketch.a-forced-re-split-supersedes-judged-claims`                                | `application.applicationprocess.notes-to-claims-pipeline`                          | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.a-forced-re-split-supersedes-judged-claims`                                | `product.feature.claim-history`                                                    | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.a-non-english-source-is-reported-not-skipped`                              | `motivation.requirement.the-boilerplate-skip-reports-a-language-it-doesnt-support` | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.a-non-english-source-is-reported-not-skipped`                              | `application.applicationfunction.boilerplate-section-skip`                         | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.a-second-open-reversal-is-refused`                                         | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`        | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.api.operation`                         | `testing.testcasesketch.a-second-open-reversal-is-refused`                                         | `api.operation.propose-reversal`                                                   | `api`         | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.api.operation`                         | `testing.testcasesketch.a-submitted-proposal-document-comes-back-with-its-decisions`               | `api.operation.get-proposal-document`                                              | `api`         | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.api.operation`                         | `testing.testcasesketch.a-submitted-proposal-document-comes-back-with-its-decisions`               | `api.operation.import-proposal-document`                                           | `api`         | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.a-submitted-proposal-document-comes-back-with-its-decisions`               | `application.applicationfunction.proposal-document-export`                         | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.a-submitted-proposal-document-comes-back-with-its-decisions`               | `application.applicationfunction.proposal-document-import`                         | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.api.operation`                         | `testing.testcasesketch.a-why-lands-as-a-proposal-for-review`                                      | `api.operation.propose-review-why`                                                 | `api`         | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.advocate-concerns-split-into-agent-claims`                                 | `motivation.requirement.agent-claims-stay-apart-from-peoples`                      | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.application.applicationprocess`        | `testing.testcasesketch.advocate-concerns-split-into-agent-claims`                                 | `application.applicationprocess.notes-to-claims-pipeline`                          | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.advocate-concerns-split-into-agent-claims`                                 | `product.feature.advocate-concerns-become-claims`                                  | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.api.operation`                         | `testing.testcasesketch.an-edited-end-names-an-element-by-its-ref`                                 | `api.operation.apply-proposal`                                                     | `api`         | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationservice`        | `testing.testcasesketch.applying-an-operation-resolves-the-claims-it-names`                        | `application.applicationservice.proposal-service`                                  | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.applying-an-operation-resolves-the-claims-it-names`                        | `product.feature.proposals-resolve-claims`                                         | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.attribute-removal-lists-the-rules-it-would-break`                          | `product.feature.warn-before-removing-an-attribute-or-allowed-value`               | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`                            | `testing.testcasesketch.attribute-removal-lists-the-rules-it-would-break`                          | `ux.subview.attribute-removals`                                                    | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                               | `testing.testcasesketch.attribute-removal-lists-the-rules-it-would-break`                          | `ux.view.propose-delete-drawer`                                                    | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.business.businessservice`              | `testing.testcasesketch.benchmark-replay-runs-offline-with-the-fake-embedding`                     | `business.businessservice.pipeline-benchmarking-service`                           | `business`    | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.blocked-change-offers-rule-fixes-in-review`                                | `product.feature.fix-blocked-rules-from-review`                                    | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`                            | `testing.testcasesketch.blocked-change-offers-rule-fixes-in-review`                                | `ux.subview.blocked-change-fixes`                                                  | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.bulk-is-hidden-on-gold-checks`                                             | `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks`       | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.ux.actioncomponent`                    | `testing.testcasesketch.bulk-is-hidden-on-gold-checks`                                             | `ux.actioncomponent.bulk-select`                                                   | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`                            | `testing.testcasesketch.bulk-is-hidden-on-gold-checks`                                             | `ux.subview.review-elements-pane`                                                  | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.check-problems-carry-suggested-fixes`                                      | `application.applicationfunction.mapping-check`                                    | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.check-problems-carry-suggested-fixes`                                      | `application.applicationfunction.mapping-rule-choices`                             | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                               | `testing.testcasesketch.ctrlk-opens-and-closes-the-command-palette`                                | `ux.view.command-palette`                                                          | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.delete-drawer-lists-the-rules-a-delete-would-break`                        | `product.feature.warn-before-proposing-a-delete`                                   | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                               | `testing.testcasesketch.delete-drawer-lists-the-rules-a-delete-would-break`                        | `ux.view.propose-delete-drawer`                                                    | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.actioncomponent`                    | `testing.testcasesketch.end-search-finds-a-pending-element-and-reverse-swaps-the-ends`             | `ux.actioncomponent.reverse-relationship-button`                                   | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`                            | `testing.testcasesketch.end-search-finds-a-pending-element-and-reverse-swaps-the-ends`             | `ux.subview.review-inspector`                                                      | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.esc-closes-the-wide-diff-and-returns-focus`                                | `motivation.requirement.wide-side-by-side-diff`                                    | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.ux.view`                               | `testing.testcasesketch.esc-closes-the-wide-diff-and-returns-focus`                                | `ux.view.wide-diff-overlay`                                                        | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.fix-a-failed-apply-from-the-results`                                       | `product.feature.apply-failures-point-to-the-fix`                                  | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.fix-a-rule-before-proposing-a-delete`                                      | `product.feature.warn-before-proposing-a-delete`                                   | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.fix-a-rule-before-removing-an-allowed-value`                               | `product.feature.warn-before-removing-an-attribute-or-allowed-value`               | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`                            | `testing.testcasesketch.fix-a-rule-before-removing-an-allowed-value`                               | `ux.subview.attribute-removals`                                                    | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.flag-a-rule-at-risk-on-the-mapping-page`                                   | `product.feature.mapping-rules-at-risk`                                            | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`                            | `testing.testcasesketch.flag-a-rule-at-risk-on-the-mapping-page`                                   | `ux.subview.mapping-rules`                                                         | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                               | `testing.testcasesketch.flag-a-rule-at-risk-on-the-mapping-page`                                   | `ux.view.mapping-detail-view`                                                      | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.focus-mode-covers-the-window-and-escape-leaves`                            | `motivation.requirement.review-columns-go-full-screen-together`                    | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.ux.actioncomponent`                    | `testing.testcasesketch.focus-mode-covers-the-window-and-escape-leaves`                            | `ux.actioncomponent.review-focus-toggle`                                           | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.folded-list-keeps-jk-and-ax-working`                                       | `motivation.requirement.focus-by-folding-panes-to-rails`                           | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.ux.librarycomponent`                   | `testing.testcasesketch.folded-list-keeps-jk-and-ax-working`                                       | `ux.librarycomponent.pane-rail`                                                    | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.gold-marking-writes-one-apply-per-row`                                     | `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each`           | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.ux.actioncomponent`                    | `testing.testcasesketch.gold-marking-writes-one-apply-per-row`                                     | `ux.actioncomponent.gold-mark-correct`                                             | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.gold-notes-show-for-a-spurious-candidate`                                  | `product.feature.gold-mode`                                                        | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.gold-page-labels-the-spurious-candidates-check`                            | `product.feature.gold-mode`                                                        | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.hit-rate-counts-an-advocate-versions-judged-claims`                        | `application.applicationfunction.advocate-hit-rate`                                | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.hit-rate-counts-an-advocate-versions-judged-claims`                        | `product.feature.advocate-hit-rate`                                                | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.keep-current-rejects-an-update`                                            | `motivation.requirement.reason-codes-for-every-reject`                             | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.api.operation`                         | `testing.testcasesketch.keep-current-rejects-an-update`                                            | `api.operation.reject-proposal`                                                    | `api`         | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.landed-proposal-offers-the-reversal`                                       | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`        | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.ux.actioncomponent`                    | `testing.testcasesketch.landed-proposal-offers-the-reversal`                                       | `ux.actioncomponent.revert-control`                                                | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`                            | `testing.testcasesketch.litmus-operations-read-by-question-direction-and-snippet`                  | `ux.subview.litmus-operation`                                                      | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.mapping-apply-failure-offers-its-fix-and-retry`                            | `product.feature.apply-failures-point-to-the-fix`                                  | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`                            | `testing.testcasesketch.mapping-apply-failure-offers-its-fix-and-retry`                            | `ux.subview.mapping-apply-failure`                                                 | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.merge-rename-and-split-surface-a-replacement-for-each-rule`                | `application.applicationfunction.mapping-rule-replacement-candidates`              | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.merge-rename-and-split-surface-a-replacement-for-each-rule`                | `product.feature.mapping-rule-replacement-suggestions`                             | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.actioncomponent`                    | `testing.testcasesketch.not-an-element-opens-the-reason-step`                                      | `ux.actioncomponent.not-an-element-button`                                         | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`                            | `testing.testcasesketch.not-an-element-opens-the-reason-step`                                      | `ux.subview.review-inspector`                                                      | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.owning-taxonomy-fix-proposal-is-linked-to-the-blocked-change`              | `application.applicationfunction.fix-on-the-owning-taxonomy`                       | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.owning-taxonomy-fix-proposal-is-linked-to-the-blocked-change`              | `product.feature.fix-rules-on-the-owning-taxonomy`                                 | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.partial-reversal-marks-the-original-reversed`                              | `motivation.requirement.reversal-is-decided-like-any-proposal`                     | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.partial-reversal-marks-the-original-reversed`                              | `motivation.requirement.reversed-proposal-status`                                  | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.application.applicationservice`        | `testing.testcasesketch.partial-reversal-marks-the-original-reversed`                              | `application.applicationservice.proposal-service`                                  | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.pre-review-verdicts-reach-the-proposal-visibly`                            | `application.applicationfunction.individual-pre-review`                            | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.proposal-list-searches-and-copies-short-ids`                               | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`            | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.ux.actioncomponent`                    | `testing.testcasesketch.proposal-list-searches-and-copies-short-ids`                               | `ux.actioncomponent.proposal-short-id`                                             | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                               | `testing.testcasesketch.proposal-list-searches-and-copies-short-ids`                               | `ux.view.proposals-view`                                                           | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.propose-a-rule-fix-from-the-mapping-page`                                  | `product.feature.propose-mapping-rule-changes`                                     | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.retry-a-mapping-in-use-failure-once-its-rule-is-fixed`                     | `product.feature.apply-failures-point-to-the-fix`                                  | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.reversal-restores-a-deleted-entity-with-its-id`                            | `motivation.requirement.reversal-restores-deleted-entities-with-their-ids`         | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.reversal-restores-a-deleted-entity-with-its-id`                            | `application.applicationfunction.reversal-planning`                                | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.revert-preview-lists-a-later-edit`                                         | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`                | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.api.operation`                         | `testing.testcasesketch.revert-preview-lists-a-later-edit`                                         | `api.operation.preview-revert`                                                     | `api`         | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.revert-preview-lists-a-later-edit`                                         | `application.applicationfunction.revert-preview`                                   | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.navigation.route`                      | `testing.testcasesketch.review-route-redirects-to-proposal-detail`                                 | `navigation.route.proposal-review-route`                                           | `navigation`  | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.rule-editor-builds-each-kinds-params`                                      | `product.feature.propose-mapping-rule-changes`                                     | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.rule-of-another-taxonomy-offers-a-proposal-there`                          | `product.feature.fix-rules-on-the-owning-taxonomy`                                 | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`                            | `testing.testcasesketch.rule-of-another-taxonomy-offers-a-proposal-there`                          | `ux.subview.blocked-change-fixes`                                                  | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.api.operation`                         | `testing.testcasesketch.rules-at-risk-read`                                                        | `api.operation.get-mapping-rules-at-risk`                                          | `api`         | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.rules-at-risk-read`                                                        | `application.applicationfunction.mapping-rules-at-risk`                            | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.rules-at-risk-read`                                                        | `product.feature.mapping-rules-at-risk`                                            | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.seeded-errors-are-built-and-scored-offline`                                | `motivation.requirement.pre-review-is-adopted-only-by-a-rule-set-in-advance`       | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.seeded-errors-are-built-and-scored-offline`                                | `application.applicationfunction.individual-pre-review`                            | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.short-id-route-opens-the-one-matching-proposal`                            | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`            | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.navigation.route`                      | `testing.testcasesketch.short-id-route-opens-the-one-matching-proposal`                            | `navigation.route.proposal-detail-route`                                           | `navigation`  | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`                            | `testing.testcasesketch.short-id-route-opens-the-one-matching-proposal`                            | `ux.subview.proposal-id-resolver`                                                  | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.sme-judgment-over-mcp-lands-on-the-existing-claim`                         | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.application.applicationcomponent`      | `testing.testcasesketch.sme-judgment-over-mcp-lands-on-the-existing-claim`                         | `application.applicationcomponent.claim-chat-tools`                                | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.sme-judgment-over-mcp-lands-on-the-existing-claim`                         | `product.feature.claims-from-conversations`                                        | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.split-witness-fires-on-gate-ds-four-splits`                                | `application.applicationfunction.split-witness`                                    | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.spurious-candidates-check-is-told-by-its-candidates`                       | `product.feature.gold-mode`                                                        | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.staged-fix-applies-ahead-of-the-change-it-unblocks`                        | `application.applicationfunction.staged-mapping-fixes-apply-first`                 | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.staged-fix-applies-ahead-of-the-change-it-unblocks`                        | `product.feature.fix-blocked-rules-from-review`                                    | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.start-the-fix-on-the-owning-taxonomy`                                      | `product.feature.fix-rules-on-the-owning-taxonomy`                                 | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationcomponent`      | `testing.testcasesketch.suggested-fix-lets-an-orphaning-change-through`                            | `application.applicationcomponent.proposal-chat-tools`                             | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.application.applicationfunction`       | `testing.testcasesketch.suggested-fix-lets-an-orphaning-change-through`                            | `application.applicationfunction.mapping-rule-fix-suggestions`                     | `application` | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.suggested-fix-lets-an-orphaning-change-through`                            | `product.feature.suggested-mapping-rule-fixes`                                     | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.unblock-a-delete-from-review`                                              | `product.feature.fix-blocked-rules-from-review`                                    | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.url-sources-refuse-private-addresses`                                      | `motivation.requirement.url-sources-refuse-private-network-addresses`              | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.security.countermeasure`               | `testing.testcasesketch.url-sources-refuse-private-addresses`                                      | `security.countermeasure.connect-time-address-check-for-url-sources`               | `security`    | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`            | `testing.testcasesketch.vite-config-does-not-open-the-dev-server-or-preview-to-the-network-mode-s` | `motivation.requirement.dev-server-not-reachable-from-the-lan`                     | `motivation`  | `satisfies` | many-to-many | high     |
| `testing.testcasesketch.tests.security.countermeasure`               | `testing.testcasesketch.vite-config-does-not-open-the-dev-server-or-preview-to-the-network-mode-s` | `security.countermeasure.vite-dev-server-loopback-binding`                         | `security`    | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.product.feature`                       | `testing.testcasesketch.warn-when-the-proposal-already-changes-the-rule`                           | `product.feature.propose-mapping-rule-changes`                                     | `product`     | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                               | `testing.testcasesketch.warn-when-the-proposal-already-changes-the-rule`                           | `ux.view.propose-mapping-change-drawer`                                            | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`                            | `testing.testcasesketch.why-proposes-from-the-inspector`                                           | `ux.subview.capture-why`                                                           | `ux`          | `tests`     | many-to-many | medium   |
| `testing.testcoveragemodel.covers.ux.uxapplication`                  | `testing.testcoveragemodel.context-studio-ux-test-coverage-model`                                  | `ux.uxapplication.context-studio-spa`                                              | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.adapter-integration-tests`                                             | `application.applicationcomponent.sqlite-change-proposal-repository`               | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.adapter-integration-tests`                                             | `application.applicationcomponent.sqlite-ontology-repository`                      | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.adapter-integration-tests`                                             | `application.applicationcomponent.sqlite-pipeline-repository`                      | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.adapter-unit-tests`                                                    | `application.applicationcomponent.spa-cy-nlp-processor`                            | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.admin-health`                                                          | `ux.view.settings-view`                                                            | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.advocates`                                                             | `api.operation.ask-advocates`                                                      | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.advocates`                                                             | `api.operation.create-advocate`                                                    | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.advocates`                                                             | `api.operation.get-advocate`                                                       | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.advocates`                                                             | `api.operation.get-panel`                                                          | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.advocates`                                                             | `api.operation.list-advocates`                                                     | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.advocates`                                                             | `api.operation.list-proposal-opinions`                                             | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.advocates`                                                             | `api.operation.retire-advocate`                                                    | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.advocates`                                                             | `api.operation.set-panel`                                                          | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.advocates`                                                             | `api.operation.update-advocate`                                                    | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.advocates`                                                             | `application.applicationcomponent.advocate-chat-tools`                             | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.advocates`                                                             | `ux.subview.advocate-panel`                                                        | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.advocates`                                                             | `ux.subview.opinion-chips`                                                         | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.advocates`                                                             | `ux.subview.opinion-list`                                                          | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.advocates`                                                             | `ux.subview.review-inspector`                                                      | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.advocates`                                                             | `ux.subview.taxonomy-panel-editor`                                                 | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.advocates`                                                             | `ux.view.advocates-view`                                                           | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.anchored-text-edits`                                                   | `api.operation.amend-proposal`                                                     | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.anchored-text-edits`                                                   | `api.operation.apply-proposal`                                                     | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.anchored-text-edits`                                                   | `api.operation.create-proposal`                                                    | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.anchored-text-edits`                                                   | `ux.subview.review-inspector`                                                      | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.chat-and-mcp-integration-tests`                                        | `application.applicationcomponent.mcp-server`                                      | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`   | `testing.testcoveragetarget.chat-and-mcp-integration-tests`                                        | `application.applicationservice.chat-service`                                      | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.domain-unit-tests`                                                     | `application.applicationcomponent.claims-file-importer`                            | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.domain-unit-tests`                                                     | `application.applicationcomponent.sqlite-ontology-repository`                      | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationfunction`  | `testing.testcoveragetarget.domain-unit-tests`                                                     | `application.applicationfunction.claim-ref-resolution`                             | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`   | `testing.testcoveragetarget.domain-unit-tests`                                                     | `application.applicationservice.claim-triage-categories`                           | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`   | `testing.testcoveragetarget.domain-unit-tests`                                                     | `application.applicationservice.ontology-service`                                  | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`   | `testing.testcoveragetarget.domain-unit-tests`                                                     | `application.applicationservice.proposal-service`                                  | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.business.businessprocess`         | `testing.testcoveragetarget.domain-unit-tests`                                                     | `business.businessprocess.adjudicate-a-proposal`                                   | `business`    | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.data-store.collection`            | `testing.testcoveragetarget.e2e-test-suite`                                                        | `data-store.collection.ontology-entities`                                          | `data-store`  | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.extraction-pipeline`                                                   | `ux.view.pipelines-view`                                                           | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.graph-analysis`                                                        | `ux.view.graph-view`                                                               | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.interchange-integration-tests`                                         | `application.applicationcomponent.claims-file-importer`                            | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.interchange-integration-tests`                                         | `application.applicationcomponent.skos-interchange-adapter`                        | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.interchange-integration-tests`                                         | `application.applicationcomponent.sqlite-interchange-repository`                   | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationfunction`  | `testing.testcoveragetarget.interchange-integration-tests`                                         | `application.applicationfunction.proposal-document-export`                         | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationfunction`  | `testing.testcoveragetarget.interchange-integration-tests`                                         | `application.applicationfunction.proposal-document-import`                         | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`   | `testing.testcoveragetarget.interchange-integration-tests`                                         | `application.applicationservice.bundle-import-service`                             | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.business.businessprocess`         | `testing.testcoveragetarget.interchange-integration-tests`                                         | `business.businessprocess.client-round-trip`                                       | `business`    | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.llm-pipeline-execution`                                                | `ux.view.pipeline-runs-view`                                                       | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.navigation.route`                 | `testing.testcoveragetarget.mapping-pages`                                                         | `navigation.route.mapping-detail-route`                                            | `navigation`  | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.product.feature`                  | `testing.testcoveragetarget.mapping-pages`                                                         | `product.feature.mapping-pages`                                                    | `product`     | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.product.feature`                  | `testing.testcoveragetarget.mapping-pages`                                                         | `product.feature.mapping-rules-at-risk`                                            | `product`     | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.mapping-pages`                                                         | `ux.subview.attribute-removals`                                                    | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.mapping-pages`                                                         | `ux.subview.mapping-rule-line`                                                     | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.mapping-pages`                                                         | `ux.subview.mapping-rules`                                                         | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.mapping-pages`                                                         | `ux.subview.mapping-used-by`                                                       | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.mapping-pages`                                                         | `ux.subview.operation-rule`                                                        | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.mapping-pages`                                                         | `ux.view.mapping-detail-view`                                                      | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.mapping-pages`                                                         | `ux.view.propose-delete-drawer`                                                    | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.mapping-pages`                                                         | `ux.view.propose-mapping-change-drawer`                                            | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.navigation.route`                 | `testing.testcoveragetarget.one-review-page`                                                       | `navigation.route.proposal-review-route`                                           | `navigation`  | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.product.feature`                  | `testing.testcoveragetarget.one-review-page`                                                       | `product.feature.proposal-review-page`                                             | `product`     | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.one-review-page`                                                       | `ux.subview.capture-why`                                                           | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.one-review-page`                                                       | `ux.subview.review-elements-pane`                                                  | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.one-review-page`                                                       | `ux.subview.review-inspector`                                                      | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.one-review-page`                                                       | `ux.view.proposal-detail-view`                                                     | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.librarycomponent`              | `testing.testcoveragetarget.pane-rails`                                                            | `ux.librarycomponent.pane-rail`                                                    | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.pane-rails`                                                            | `ux.view.proposal-detail-view`                                                     | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.data-store.collection`            | `testing.testcoveragetarget.performance-test-suite`                                                | `data-store.collection.ontology-entities`                                          | `data-store`  | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`   | `testing.testcoveragetarget.pipeline-integration-tests`                                            | `application.applicationservice.pipeline-selection-service`                        | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`   | `testing.testcoveragetarget.pipeline-integration-tests`                                            | `application.applicationservice.source-extraction-service`                         | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.business.businessprocess`         | `testing.testcoveragetarget.pipeline-integration-tests`                                            | `business.businessprocess.extract-a-source-into-a-dataset`                         | `business`    | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.playwright-e2e-tests`                                                  | `ux.view.classes-view`                                                             | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.playwright-e2e-tests`                                                  | `ux.view.graph-view`                                                               | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.playwright-e2e-tests`                                                  | `ux.view.proposals-view`                                                           | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.proposal-amend-withdraw-and-links`                                     | `api.operation.amend-proposal`                                                     | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.proposal-amend-withdraw-and-links`                                     | `api.operation.withdraw-proposal`                                                  | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.proposal-reversal`                                                     | `api.operation.propose-reversal`                                                   | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`   | `testing.testcoveragetarget.proposal-reversal`                                                     | `application.applicationservice.proposal-service`                                  | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.data-store.collection`            | `testing.testcoveragetarget.proposal-reversal`                                                     | `data-store.collection.proposals-table`                                            | `data-store`  | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.product.feature`                  | `testing.testcoveragetarget.proposal-reversal`                                                     | `product.feature.reversal-proposals`                                               | `product`     | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.proposal-search-and-short-id`                                          | `api.operation.list-proposals`                                                     | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.proposal-search-and-short-id`                                          | `application.applicationcomponent.sqlite-change-proposal-repository`               | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.reject-reason-codes`                                                   | `api.operation.reject-proposal`                                                    | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.data-model.objectschema`          | `testing.testcoveragetarget.reject-reason-codes`                                                   | `data-model.objectschema.proposal-decision-entity`                                 | `data-model`  | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.revert-and-reversal-ui`                                                | `ux.view.propose-reversal-dialog`                                                  | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.revert-and-reversal-ui`                                                | `ux.view.revert-proposal-dialog`                                                   | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.revert-preview`                                                        | `api.operation.preview-revert`                                                     | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`   | `testing.testcoveragetarget.revert-preview`                                                        | `application.applicationservice.revert-service`                                    | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.api.operation`                    | `testing.testcoveragetarget.route-integration-tests`                                               | `api.operation.get-claim-categories`                                               | `api`         | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.route-integration-tests`                                               | `application.applicationcomponent.sqlite-ontology-repository`                      | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.business.businessprocess`         | `testing.testcoveragetarget.route-integration-tests`                                               | `business.businessprocess.adjudicate-a-proposal`                                   | `business`    | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`   | `testing.testcoveragetarget.source-integration-tests`                                              | `application.applicationservice.source-service`                                    | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.business.businessprocess`         | `testing.testcoveragetarget.source-integration-tests`                                              | `business.businessprocess.extract-a-source-into-a-dataset`                         | `business`    | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.librarycomponent`              | `testing.testcoveragetarget.ux-component-tests`                                                    | `ux.librarycomponent.app-ui-primitives`                                            | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`                       | `testing.testcoveragetarget.ux-component-tests`                                                    | `ux.subview.proposal-id-resolver`                                                  | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.ux-component-tests`                                                    | `ux.view.proposal-detail-view`                                                     | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.ux-component-tests`                                                    | `ux.view.run-detail-drawer`                                                        | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.ux-route-tests`                                                        | `ux.view.dashboard-view`                                                           | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.ux-route-tests`                                                        | `ux.view.individuals-view`                                                         | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationcomponent` | `testing.testcoveragetarget.versioning-integration-tests`                                          | `application.applicationcomponent.sqlite-change-repository`                        | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`   | `testing.testcoveragetarget.versioning-integration-tests`                                          | `application.applicationservice.claim-service`                                     | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.application.applicationservice`   | `testing.testcoveragetarget.versioning-integration-tests`                                          | `application.applicationservice.proposal-service`                                  | `application` | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.business.businessprocess`         | `testing.testcoveragetarget.versioning-integration-tests`                                          | `business.businessprocess.adjudicate-a-proposal`                                   | `business`    | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.versioning-workflow`                                                   | `ux.view.datasets-view`                                                            | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.librarycomponent`              | `testing.testcoveragetarget.wide-diff-overlay`                                                     | `ux.librarycomponent.side-by-side-diff`                                            | `ux`          | `covers`    | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`                          | `testing.testcoveragetarget.wide-diff-overlay`                                                     | `ux.view.wide-diff-overlay`                                                        | `ux`          | `covers`    | many-to-many | medium   |

## Element Reference

### LLM API Live Call Tests {#llm-api-live-call-tests}

**ID**: `testing.coverageexclusion.llm-api-live-call-tests`

**Type**: `coverageexclusion`

Tests requiring live Anthropic API calls are excluded from the CI test suite to avoid costs and flakiness; they replay recorded cassettes instead

#### Attributes

| Name         | Value                                                                              |
| ------------ | ---------------------------------------------------------------------------------- |
| approvedBy   | team                                                                               |
| description  | Live LLM API tests excluded from automated CI                                      |
| reason       | External dependency on paid LLM APIs makes these tests unreliable and costly in CI |
| riskAccepted | true                                                                               |

#### Relationships

| Type        | Related Element                                     | Predicate    | Direction |
| ----------- | --------------------------------------------------- | ------------ | --------- |
| intra-layer | `testing.testcoveragetarget.llm-pipeline-execution` | `references` | outbound  |

### S3 Sync E2E Coverage {#s3-sync-e2e-coverage}

**ID**: `testing.coveragegap.s3-sync-e2e-coverage`

**Type**: `coveragegap`

Coverage gap: S3 sync operations are not covered by automated E2E tests due to external AWS dependency — manual verification required

#### Attributes

| Name                 | Value                                                        |
| -------------------- | ------------------------------------------------------------ |
| affectedRequirements | s3-sync-workflow                                             |
| description          | S3 sync E2E testing requires AWS credentials and live bucket |
| remediationStatus    | deferred                                                     |
| severity             | medium                                                       |

#### Relationships

| Type        | Related Element                                  | Predicate    | Direction |
| ----------- | ------------------------------------------------ | ------------ | --------- |
| intra-layer | `testing.testcoveragetarget.versioning-workflow` | `references` | outbound  |

### Domain Unit Test Coverage {#domain-unit-test-coverage}

**ID**: `testing.coveragerequirement.domain-unit-test-coverage`

**Type**: `coveragerequirement`

Coverage requirement for domain layer pure unit tests: all domain entities, services, and value objects must be tested with fake port implementations

#### Attributes

| Name             | Value          |
| ---------------- | -------------- |
| coverageCriteria | all-partitions |
| priority         | critical       |

#### Relationships

| Type        | Related Element                                | Predicate  | Direction |
| ----------- | ---------------------------------------------- | ---------- | --------- |
| intra-layer | `testing.testcoveragetarget.domain-unit-tests` | `composes` | inbound   |

### E2E Test Coverage {#e2e-test-coverage}

**ID**: `testing.coveragerequirement.e2e-test-coverage`

**Type**: `coveragerequirement`

Coverage requirement for end-to-end workflow tests: key multi-bounded-context flows (extraction, versioning, pipeline) must be covered

#### Attributes

| Name             | Value         |
| ---------------- | ------------- |
| coverageCriteria | path-coverage |
| priority         | high          |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| intra-layer | `testing.testcoveragetarget.e2e-test-suite` | `composes` | inbound   |

### Route Integration Test Coverage {#route-integration-test-coverage}

**ID**: `testing.coveragerequirement.route-integration-test-coverage`

**Type**: `coveragerequirement`

Coverage requirement for FastAPI route integration tests: all CRUD endpoints must be tested with real SQLite DB, covering success and error paths

#### Attributes

| Name             | Value       |
| ---------------- | ----------- |
| coverageCriteria | each-choice |
| priority         | high        |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| intra-layer | `testing.testcoveragetarget.route-integration-tests` | `composes` | inbound   |

### Entity node_type Discriminator {#entity-node-type-discriminator}

**ID**: `testing.inputspacepartition.entity-node-type-discriminator`

**Type**: `inputspacepartition`

Input space partition for node_type discriminator: covers Taxonomy, ConceptScheme, Class (valid), and invalid/empty values — maps to unified ontology_entities table in local.db

#### Attributes

| Name         | Value                                                                 |
| ------------ | --------------------------------------------------------------------- |
| description  | node_type discriminator partition for unified ontology_entities table |
| presenceRule | required                                                              |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |

### Entity Creation Success {#entity-creation-success}

**ID**: `testing.outcomecategory.entity-creation-success`

**Type**: `outcomecategory`

Expected outcome category: entity created with correct node_type, title, and parent assignment, returned with UUID

#### Attributes

| Name        | Value                                    |
| ----------- | ---------------------------------------- |
| description | Entity successfully created and returned |
| outcomeType | success                                  |

#### Relationships

| Type        | Related Element                            | Predicate  | Direction |
| ----------- | ------------------------------------------ | ---------- | --------- |
| intra-layer | `testing.testcoveragetarget.ontology-crud` | `composes` | inbound   |

### Validation Error {#validation-error}

**ID**: `testing.outcomecategory.validation-error`

**Type**: `outcomecategory`

Expected outcome for invalid inputs: missing required fields, duplicate titles, or invalid node_type values

#### Attributes

| Name        | Value                                             |
| ----------- | ------------------------------------------------- |
| description | Validation failure with descriptive error message |
| outcomeType | validation-error                                  |

#### Relationships

| Type        | Related Element                            | Predicate  | Direction |
| ----------- | ------------------------------------------ | ---------- | --------- |
| intra-layer | `testing.testcoveragetarget.ontology-crud` | `composes` | inbound   |

### A decided proposal's reasons become triaged claims {#a-decided-proposal-s-reasons-become-triaged-claims}

**ID**: `testing.testcasesketch.a-decided-proposals-reasons-become-triaged-claims`

**Type**: `testcasesketch`

#2023 over MCP with a decided proposal: notes_to_claims with scope proposal_id then claim_triage stores triaged claims from its op notes and decision reasons; a claim from the reviewer's own reason has no verdict until agree is called.

#### Attributes

| Name                 | Value       |
| -------------------- | ----------- |
| implementationFormat | automated   |
| status               | implemented |

#### Relationships

| Type        | Related Element                                                  | Predicate | Direction |
| ----------- | ---------------------------------------------------------------- | --------- | --------- |
| inter-layer | `api.operation.agree-with-claim`                                 | `tests`   | outbound  |
| inter-layer | `application.applicationprocess.claim-triage-pipeline`           | `tests`   | outbound  |
| inter-layer | `product.feature.proposal-review-splits-its-reasons-into-claims` | `tests`   | outbound  |

### A delete leaves the deleted entity's queries alone {#a-delete-leaves-the-deleted-entity-s-queries-alone}

**ID**: `testing.testcasesketch.a-delete-leaves-the-deleted-entitys-queries-alone`

**Type**: `testcasesketch`

Regression (#1823): after a successful useDeleteProperty or useDeleteClass, the other property's edge attributes and the other class's attribute definitions are fetched again and the deleted one's are not, so a drawer still showing it logs no 404.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                  | Predicate  | Direction |
| ----------- | ------------------------------------------------ | ---------- | --------- |
| inter-layer | `ux.view.class-drawer`                           | `tests`    | outbound  |
| inter-layer | `ux.view.property-drawer`                        | `tests`    | outbound  |
| intra-layer | `testing.testcoveragetarget.ux-api-client-tests` | `composes` | inbound   |

### A forced re-split supersedes judged claims {#a-forced-re-split-supersedes-judged-claims}

**ID**: `testing.testcasesketch.a-forced-re-split-supersedes-judged-claims`

**Type**: `testcasesketch`

#2028: a note split into three claims, one judged; a forced re-split that produces two keeps the judged one as superseded with its verdict; changing a verdict keeps the earlier one in history; the note text is stored once; the export carries state, history and supersession.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                                           | Predicate   | Direction |
| ----------- | --------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.a-claim-never-loses-a-judgment`   | `satisfies` | outbound  |
| inter-layer | `application.applicationprocess.notes-to-claims-pipeline` | `tests`     | outbound  |
| inter-layer | `product.feature.claim-history`                           | `tests`     | outbound  |

### A non-English source is reported, not skipped {#a-non-english-source-is-reported-not-skipped}

**ID**: `testing.testcasesketch.a-non-english-source-is-reported-not-skipped`

**Type**: `testcasesketch`

Regression case for #1791: a French, Spanish, German, Italian or Japanese source skips no sections and gets the unsupported-language warning; the English benchmark documents and a trilingual install sheet are still judged English and skipped as before.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                                                    | Predicate   | Direction |
| ----------- | ---------------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.the-boilerplate-skip-reports-a-language-it-doesnt-support` | `satisfies` | outbound  |
| inter-layer | `application.applicationfunction.boilerplate-section-skip`                         | `tests`     | outbound  |

### A Second Open Reversal Is Refused {#a-second-open-reversal-is-refused}

**ID**: `testing.testcasesketch.a-second-open-reversal-is-refused`

**Type**: `testcasesketch`

With a reversal of a landed proposal still open, POST /reversal again returns 409 and creates nothing.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                                                             | Predicate   | Direction |
| ----------- | --------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal` | `satisfies` | outbound  |
| inter-layer | `api.operation.propose-reversal`                                            | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.proposal-reversal`                              | `composes`  | inbound   |

### A submitted proposal document comes back with its decisions {#a-submitted-proposal-document-comes-back-with-its-decisions}

**ID**: `testing.testcasesketch.a-submitted-proposal-document-comes-back-with-its-decisions`

**Type**: `testcasesketch`

tests/integration/interchange/test_proposal_document.py: a document submitted, decided and exported comes back with every operation's decision, edits and replacement; malformed documents and unresolved names are refused with every problem, nothing stored.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element                                            | Predicate  | Direction |
| ----------- | ---------------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.get-proposal-document`                      | `tests`    | outbound  |
| inter-layer | `api.operation.import-proposal-document`                   | `tests`    | outbound  |
| inter-layer | `application.applicationfunction.proposal-document-export` | `tests`    | outbound  |
| inter-layer | `application.applicationfunction.proposal-document-import` | `tests`    | outbound  |
| intra-layer | `testing.testcoveragetarget.interchange-integration-tests` | `composes` | inbound   |

### A why lands as a proposal for review {#a-why-lands-as-a-proposal-for-review}

**ID**: `testing.testcasesketch.a-why-lands-as-a-proposal-for-review`

**Type**: `testcasesketch`

Route and service tests: another class gives an example to each test between the two classes with the answer its polarities call for; with none, a draft test with toward and away attachments and a yes example; none or new entity says no to the proposed class's tests; never auto-applied; refusals are 422.

#### Attributes

| Name   | Value |
| ------ | ----- |
| status | draft |

#### Relationships

| Type        | Related Element                    | Predicate | Direction |
| ----------- | ---------------------------------- | --------- | --------- |
| inter-layer | `api.operation.propose-review-why` | `tests`   | outbound  |

### Advocate concerns split into agent claims {#advocate-concerns-split-into-agent-claims}

**ID**: `testing.testcasesketch.advocate-concerns-split-into-agent-claims`

**Type**: `testcasesketch`

#2024: an advocate review with oppose, concern and support opinions; the split makes claims only from oppose and concern, with source agent naming the advocate and version, affected ids the cited ids plus the target when the splitter names none; the triage runs after it; amending the operation leaves the claims in place. Built in tests/integration/pipelines/test_advocate_concerns_become_claims.py, tests/unit/domain/pipelines/test_notes_to_claims.py (TestAdvocateConcerns) and tests/integration/mcp/test_mcp_claim_tools.py.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                               | Predicate   | Direction |
| ----------- | ------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.agent-claims-stay-apart-from-peoples` | `satisfies` | outbound  |
| inter-layer | `application.applicationprocess.notes-to-claims-pipeline`     | `tests`     | outbound  |
| inter-layer | `product.feature.advocate-concerns-become-claims`             | `tests`     | outbound  |

### An Edited End Names An Element By Its Ref {#an-edited-end-names-an-element-by-its-ref}

**ID**: `testing.testcasesketch.an-edited-end-names-an-element-by-its-ref`

**Type**: `testcasesketch`

A relationship create accepted with an end changed to another element of the proposal, named by its $ref: it fails unresolved_ref until that element applies, then applies with the end resolved and records the ref in applied_fields.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                | Predicate | Direction |
| ----------- | ------------------------------ | --------- | --------- |
| inter-layer | `api.operation.apply-proposal` | `tests`   | outbound  |

### Applying an operation resolves the claims it names {#applying-an-operation-resolves-the-claims-it-names}

**ID**: `testing.testcasesketch.applying-an-operation-resolves-the-claims-it-names`

**Type**: `testcasesketch`

#2022: a proposal whose operation names two claims; applying it marks both resolved with the operation named; rejecting or withdrawing another leaves its claims open; list_claims filters by state resolved.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                                   | Predicate | Direction |
| ----------- | ------------------------------------------------- | --------- | --------- |
| inter-layer | `application.applicationservice.proposal-service` | `tests`   | outbound  |
| inter-layer | `product.feature.proposals-resolve-claims`        | `tests`   | outbound  |

### Attribute removal lists the rules it would break {#attribute-removal-lists-the-rules-it-would-break}

**ID**: `testing.testcasesketch.attribute-removal-lists-the-rules-it-would-break`

**Type**: `testcasesketch`

Vitest: removing an attribute or an allowed value a mapping rule names opens the Propose delete drawer with the dry run of an attribute delete or update at seq 1 and its rule fixes; a chosen fix goes into the proposal; an attribute no rule names is removed directly after a confirm.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element                                                      | Predicate | Direction |
| ----------- | -------------------------------------------------------------------- | --------- | --------- |
| inter-layer | `product.feature.warn-before-removing-an-attribute-or-allowed-value` | `tests`   | outbound  |
| inter-layer | `ux.subview.attribute-removals`                                      | `tests`   | outbound  |
| inter-layer | `ux.view.propose-delete-drawer`                                      | `tests`   | outbound  |

### Benchmark replay runs offline with the fake embedding {#benchmark-replay-runs-offline-with-the-fake-embedding}

**ID**: `testing.testcasesketch.benchmark-replay-runs-offline-with-the-fake-embedding`

**Type**: `testcasesketch`

The benchmark ontology built with embedding_model=None embeds with the hash-based fake, so the replay tests whose prompts don't depend on the schema index (find-then-type, single call, stale cassette) run with no model and no network; only the two-pass recordings need the pinned model.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                          | Predicate  | Direction |
| ----------- | -------------------------------------------------------- | ---------- | --------- |
| inter-layer | `business.businessservice.pipeline-benchmarking-service` | `tests`    | outbound  |
| intra-layer | `testing.testcoveragetarget.pipeline-integration-tests`  | `composes` | inbound   |

### Blocked change offers rule fixes in review {#blocked-change-offers-rule-fixes-in-review}

**ID**: `testing.testcasesketch.blocked-change-offers-rule-fixes-in-review`

**Type**: `testcasesketch`

Vitest: BlockedChangeFixes renders Remove rule, Edit rule and one Point at per retarget with basis and effect, none pre-selected; Remove amends the proposal with the fix at its seq; a fixed use shows its seq; another taxonomy's rule shows only a note.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element                                 | Predicate | Direction |
| ----------- | ----------------------------------------------- | --------- | --------- |
| inter-layer | `product.feature.fix-blocked-rules-from-review` | `tests`   | outbound  |
| inter-layer | `ux.subview.blocked-change-fixes`               | `tests`   | outbound  |

### Bulk Is Hidden on Gold Checks {#bulk-is-hidden-on-gold-checks}

**ID**: `testing.testcasesketch.bulk-is-hidden-on-gold-checks`

**Type**: `testcasesketch`

Select and the extraction bulk bar render on an extraction proposal; on a gold-check proposal Select ▾ and Reject selected are absent and the bar offers Mark N correct instead.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                                                              | Predicate   | Direction |
| ----------- | ---------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks` | `satisfies` | outbound  |
| inter-layer | `ux.actioncomponent.bulk-select`                                             | `tests`     | outbound  |
| inter-layer | `ux.subview.review-elements-pane`                                            | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.one-review-page`                                 | `composes`  | inbound   |

### Check problems carry suggested fixes {#check-problems-carry-suggested-fixes}

**ID**: `testing.testcasesketch.check-problems-carry-suggested-fixes`

**Type**: `testcasesketch`

Over REST: a rule naming a deleted class gets suggested_fixes on GET /check (drop parts or delete); a guard value no longer allowed gets a narrow_guard fix; GET /choices lists both sides' classes, predicates, relationship types and attributes.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                        | Predicate | Direction |
| ----------- | ------------------------------------------------------ | --------- | --------- |
| inter-layer | `application.applicationfunction.mapping-check`        | `tests`   | outbound  |
| inter-layer | `application.applicationfunction.mapping-rule-choices` | `tests`   | outbound  |

### Ctrl+K opens and closes the command palette {#ctrl-k-opens-and-closes-the-command-palette}

**ID**: `testing.testcasesketch.ctrlk-opens-and-closes-the-command-palette`

**Type**: `testcasesketch`

E2E Test Case 12 and a useKeyboardShortcut unit test: a meta shortcut also fires on Ctrl, the modifier on Linux and Windows, so Ctrl+K opens the palette with its input focused and Ctrl+K again closes it.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                   | Predicate  | Direction |
| ----------- | ------------------------------------------------- | ---------- | --------- |
| inter-layer | `ux.view.command-palette`                         | `tests`    | outbound  |
| intra-layer | `testing.testcoveragetarget.playwright-e2e-tests` | `composes` | inbound   |

### Delete drawer lists the rules a delete would break {#delete-drawer-lists-the-rules-a-delete-would-break}

**ID**: `testing.testcasesketch.delete-drawer-lists-the-rules-a-delete-would-break`

**Type**: `testcasesketch`

Vitest: the class and property drawers open the Propose delete drawer when mapping rules name the entity (direct delete otherwise); the drawer shows each rule with its fixes from the dry run, a chosen fix shows the rule fixed and can be undone, and Propose delete creates the proposal with the delete and the chosen fixes at their suggested seqs.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element                                  | Predicate | Direction |
| ----------- | ------------------------------------------------ | --------- | --------- |
| inter-layer | `product.feature.warn-before-proposing-a-delete` | `tests`   | outbound  |
| inter-layer | `ux.view.propose-delete-drawer`                  | `tests`   | outbound  |

### End Search Finds A Pending Element And Reverse Swaps The Ends {#end-search-finds-a-pending-element-and-reverse-swaps-the-ends}

**ID**: `testing.testcasesketch.end-search-finds-a-pending-element-and-reverse-swaps-the-ends`

**Type**: `testcasesketch`

On a fresh extraction (nothing applied, an empty dataset), a relationship's source search lists this proposal's awaiting elements, the pick waits for that element to apply, and Reverse swaps the ends, offering the predicates the reversed direction allows.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                  | Predicate | Direction |
| ----------- | ------------------------------------------------ | --------- | --------- |
| inter-layer | `ux.actioncomponent.reverse-relationship-button` | `tests`   | outbound  |
| inter-layer | `ux.subview.review-inspector`                    | `tests`   | outbound  |

### Esc Closes the Wide Diff and Returns Focus {#esc-closes-the-wide-diff-and-returns-focus}

**ID**: `testing.testcasesketch.esc-closes-the-wide-diff-and-returns-focus`

**Type**: `testcasesketch`

Open the wide diff with W, step fields with the arrows, press Esc: the overlay closes, &diff= leaves the URL and focus returns to the row it was opened from.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                                 | Predicate   | Direction |
| ----------- | ----------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.wide-side-by-side-diff` | `satisfies` | outbound  |
| inter-layer | `ux.view.wide-diff-overlay`                     | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.wide-diff-overlay`  | `composes`  | inbound   |

### Fix a failed apply from the results {#fix-a-failed-apply-from-the-results}

**ID**: `testing.testcasesketch.fix-a-failed-apply-from-the-results`

**Type**: `testcasesketch`

Playwright: apply a delete a mapping rule names, see it fail in the apply results with the rule and its fixes, remove the rule from there, retry with its fix, and see both applied.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                   | Predicate | Direction |
| ----------- | ------------------------------------------------- | --------- | --------- |
| inter-layer | `product.feature.apply-failures-point-to-the-fix` | `tests`   | outbound  |

### Fix a rule before proposing a delete {#fix-a-rule-before-proposing-a-delete}

**ID**: `testing.testcasesketch.fix-a-rule-before-proposing-a-delete`

**Type**: `testcasesketch`

E2E: deleting a class a mapping rule names, from its drawer, opens the Propose delete drawer; picking Remove rule and proposing creates a proposal whose review shows the rule fixed, and applying it applies the fix and the delete.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element                                  | Predicate | Direction |
| ----------- | ------------------------------------------------ | --------- | --------- |
| inter-layer | `product.feature.warn-before-proposing-a-delete` | `tests`   | outbound  |

### Fix a rule before removing an allowed value {#fix-a-rule-before-removing-an-allowed-value}

**ID**: `testing.testcasesketch.fix-a-rule-before-removing-an-allowed-value`

**Type**: `testcasesketch`

E2E: removing an allowed value a mapping rule's guard tests, from the class drawer, opens the Propose delete drawer; picking a fix and proposing creates one proposal with the value removal and the fix.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element                                                      | Predicate | Direction |
| ----------- | -------------------------------------------------------------------- | --------- | --------- |
| inter-layer | `product.feature.warn-before-removing-an-attribute-or-allowed-value` | `tests`   | outbound  |
| inter-layer | `ux.subview.attribute-removals`                                      | `tests`   | outbound  |

### Flag a rule at risk on the mapping page {#flag-a-rule-at-risk-on-the-mapping-page}

**ID**: `testing.testcasesketch.flag-a-rule-at-risk-on-the-mapping-page`

**Type**: `testcasesketch`

E2E: a pending delete of a class a rule names flags that rule on its mapping page, links to the proposal, and Propose a change opens the drawer with that proposal picked.

#### Attributes

| Name   | Value       |
| ------ | ----------- |
| status | implemented |

#### Relationships

| Type        | Related Element                            | Predicate  | Direction |
| ----------- | ------------------------------------------ | ---------- | --------- |
| inter-layer | `product.feature.mapping-rules-at-risk`    | `tests`    | outbound  |
| inter-layer | `ux.subview.mapping-rules`                 | `tests`    | outbound  |
| inter-layer | `ux.view.mapping-detail-view`              | `tests`    | outbound  |
| intra-layer | `testing.testcoveragetarget.mapping-pages` | `composes` | inbound   |

### Focus Mode Covers the Window and Escape Leaves {#focus-mode-covers-the-window-and-escape-leaves}

**ID**: `testing.testcasesketch.focus-mode-covers-the-window-and-escape-leaves`

**Type**: `testcasesketch`

The Focus toggle (and F) puts the review in focus mode (class, aria-pressed); Escape leaves it; a confirmation or the add form keeps Escape for itself.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                                                 | Predicate   | Direction |
| ----------- | --------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.review-columns-go-full-screen-together` | `satisfies` | outbound  |
| inter-layer | `ux.actioncomponent.review-focus-toggle`                        | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.one-review-page`                    | `composes`  | inbound   |

### Folded List Keeps J/K and A/X Working {#folded-list-keeps-j-k-and-a-x-working}

**ID**: `testing.testcasesketch.folded-list-keeps-jk-and-ax-working`

**Type**: `testcasesketch`

With the list folded to a rail, J/K move the selection (the notch follows) and A/X decide the selected operation.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                                          | Predicate   | Direction |
| ----------- | -------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.focus-by-folding-panes-to-rails` | `satisfies` | outbound  |
| inter-layer | `ux.librarycomponent.pane-rail`                          | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.pane-rails`                  | `composes`  | inbound   |

### Gold Marking Writes One Apply per Row {#gold-marking-writes-one-apply-per-row}

**ID**: `testing.testcasesketch.gold-marking-writes-one-apply-per-row`

**Type**: `testcasesketch`

Checking rows on a gold check and pressing Mark N correct sends one apply per row, each with that row's operation id and review time; Select ▾ and Reject selected are absent.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                                                          | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------------ | ----------- | --------- |
| inter-layer | `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each` | `satisfies` | outbound  |
| inter-layer | `ux.actioncomponent.gold-mark-correct`                                   | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.one-review-page`                             | `composes`  | inbound   |

### Gold Notes Show for a Spurious Candidate {#gold-notes-show-for-a-spurious-candidate}

**ID**: `testing.testcasesketch.gold-notes-show-for-a-spurious-candidate`

**Type**: `testcasesketch`

In gold mode the inspector shows an operation's note (its run count) for an element not in gold, a spurious candidate, and not for one in gold.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element             | Predicate | Direction |
| ----------- | --------------------------- | --------- | --------- |
| inter-layer | `product.feature.gold-mode` | `tests`   | outbound  |

### Gold Page Labels the Spurious Candidates Check {#gold-page-labels-the-spurious-candidates-check}

**ID**: `testing.testcasesketch.gold-page-labels-the-spurious-candidates-check`

**Type**: `testcasesketch`

The Gold page tells a check of the spurious candidates from the gold check of the same document with a 'spurious candidates' chip.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element             | Predicate | Direction |
| ----------- | --------------------------- | --------- | --------- |
| inter-layer | `product.feature.gold-mode` | `tests`   | outbound  |

### Hit rate counts an advocate version's judged claims {#hit-rate-counts-an-advocate-version-s-judged-claims}

**ID**: `testing.testcasesketch.hit-rate-counts-an-advocate-versions-judged-claims`

**Type**: `testcasesketch`

#2025: an advocate's agent claims judged under two persona versions: counts by validity and the judged number per version and overall; a re-judged claim counts once, a cleared verdict and unjudged claims don't count.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                     | Predicate | Direction |
| ----------- | --------------------------------------------------- | --------- | --------- |
| inter-layer | `application.applicationfunction.advocate-hit-rate` | `tests`   | outbound  |
| inter-layer | `product.feature.advocate-hit-rate`                 | `tests`   | outbound  |

### Keep Current Rejects an Update {#keep-current-rejects-an-update}

**ID**: `testing.testcasesketch.keep-current-rejects-an-update`

**Type**: `testcasesketch`

Reject an update operation with reason keep_current; the operation and its decision record the code; the request is refused for an unknown code.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                                        | Predicate   | Direction |
| ----------- | ------------------------------------------------------ | ----------- | --------- |
| inter-layer | `motivation.requirement.reason-codes-for-every-reject` | `satisfies` | outbound  |
| inter-layer | `api.operation.reject-proposal`                        | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.reject-reason-codes`       | `composes`  | inbound   |

### Landed Proposal Offers the Reversal {#landed-proposal-offers-the-reversal}

**ID**: `testing.testcasesketch.landed-proposal-offers-the-reversal`

**Type**: `testcasesketch`

On a landed proposal the Revert control reads 'Propose the reversal…'; confirming creates the reversal and both headers link each other.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                                                             | Predicate   | Direction |
| ----------- | --------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal` | `satisfies` | outbound  |
| inter-layer | `ux.actioncomponent.revert-control`                                         | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.revert-and-reversal-ui`                         | `composes`  | inbound   |

### Litmus operations read by question, direction and snippet {#litmus-operations-read-by-question-direction-and-snippet}

**ID**: `testing.testcasesketch.litmus-operations-read-by-question-direction-and-snippet`

**Type**: `testcasesketch`

A why proposal's draft test, its two attachments and its example render on the review page as the question, 'toward X' / 'away from Y' and the snippet with yes/no and reason, never as raw kinds or ids; an attachment to an existing test reads by the test's looked-up question.

#### Attributes

| Name   | Value       |
| ------ | ----------- |
| status | implemented |

#### Relationships

| Type        | Related Element               | Predicate | Direction |
| ----------- | ----------------------------- | --------- | --------- |
| inter-layer | `ux.subview.litmus-operation` | `tests`   | outbound  |

### Mapping apply failure offers its fix and retry {#mapping-apply-failure-offers-its-fix-and-retry}

**ID**: `testing.testcasesketch.mapping-apply-failure-offers-its-fix-and-retry`

**Type**: `testcasesketch`

Vitest: MappingApplyFailure shows the rule fixes while a rule still names the entity, Retry with its fixes (fix ids and the change) when staged operations fix every rule, and Retry once nothing names it; a rule of another taxonomy links to that taxonomy and the mapping.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                   | Predicate | Direction |
| ----------- | ------------------------------------------------- | --------- | --------- |
| inter-layer | `product.feature.apply-failures-point-to-the-fix` | `tests`   | outbound  |
| inter-layer | `ux.subview.mapping-apply-failure`                | `tests`   | outbound  |

### Merge rename and split surface a replacement for each rule {#merge-rename-and-split-surface-a-replacement-for-each-rule}

**ID**: `testing.testcasesketch.merge-rename-and-split-surface-a-replacement-for-each-rule`

**Type**: `testcasesketch`

Domain: a class delete naming a successor, with a parent and a same-named class on the taxonomy, gives three retarget fixes with bases successor, parent and same_name, each with its effect (the individuals the rule would match); a delete naming nothing still offers parent and same_name; duplicate candidates are offered once. Route/MCP: the proposal read carries basis and effect on each fix.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element                                                       | Predicate | Direction |
| ----------- | --------------------------------------------------------------------- | --------- | --------- |
| inter-layer | `application.applicationfunction.mapping-rule-replacement-candidates` | `tests`   | outbound  |
| inter-layer | `product.feature.mapping-rule-replacement-suggestions`                | `tests`   | outbound  |

### Not An Element Opens The Reason Step {#not-an-element-opens-the-reason-step}

**ID**: `testing.testcasesketch.not-an-element-opens-the-reason-step`

**Type**: `testcasesketch`

Pressing Not an element (or X) on an awaiting element highlights the reasons with a prompt and focuses the first reason; in gold mode with an empty note it focuses the note and shows the Write why message. Nothing is sent until a reason is picked.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                            | Predicate | Direction |
| ----------- | ------------------------------------------ | --------- | --------- |
| inter-layer | `ux.actioncomponent.not-an-element-button` | `tests`   | outbound  |
| inter-layer | `ux.subview.review-inspector`              | `tests`   | outbound  |

### Owning taxonomy fix proposal is linked to the blocked change {#owning-taxonomy-fix-proposal-is-linked-to-the-blocked-change}

**ID**: `testing.testcasesketch.owning-taxonomy-fix-proposal-is-linked-to-the-blocked-change`

**Type**: `testcasesketch`

pytest: a delete blocked by a rule of another taxonomy shows fixed_elsewhere once an open proposal there fixes the rule (and no suggested fixes); propose_rule_fixes creates a proposal naming the blocked one, or adds to the open one; once it is applied the use is gone and the delete applies.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                              | Predicate | Direction |
| ----------- | ------------------------------------------------------------ | --------- | --------- |
| inter-layer | `application.applicationfunction.fix-on-the-owning-taxonomy` | `tests`   | outbound  |
| inter-layer | `product.feature.fix-rules-on-the-owning-taxonomy`           | `tests`   | outbound  |

### Partial Reversal Marks the Original Reversed {#partial-reversal-marks-the-original-reversed}

**ID**: `testing.testcasesketch.partial-reversal-marks-the-original-reversed`

**Type**: `testcasesketch`

Accept 38 of a 41-operation reversal and land it; the original's status is reversed and its response reports 38 of 41 changes reversed.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                                                | Predicate   | Direction |
| ----------- | -------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.reversal-is-decided-like-any-proposal` | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.reversed-proposal-status`              | `satisfies` | outbound  |
| inter-layer | `application.applicationservice.proposal-service`              | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.proposal-reversal`                 | `composes`  | inbound   |

### Pre-review verdicts reach the proposal visibly {#pre-review-verdicts-reach-the-proposal-visibly}

**ID**: `testing.testcasesketch.pre-review-verdicts-reach-the-proposal-visibly`

**Type**: `testcasesketch`

Unit, fake extraction service (TestPreReview in test_single_call_orchestrator.py): with no or a disabled pre_review setting nothing is reviewed; with one, a retype changes the individual's class and a split replaces it by its parts before relating, unsure changes nothing, the counts and tokens reach the run's metadata; a failed review keeps the individuals and the run.

#### Attributes

| Name   | Value |
| ------ | ----- |
| status | draft |

#### Relationships

| Type        | Related Element                                         | Predicate  | Direction |
| ----------- | ------------------------------------------------------- | ---------- | --------- |
| inter-layer | `application.applicationfunction.individual-pre-review` | `tests`    | outbound  |
| intra-layer | `testing.testcoveragetarget.extraction-pipeline`        | `composes` | inbound   |

### Proposal list searches and copies short ids {#proposal-list-searches-and-copies-short-ids}

**ID**: `testing.testcasesketch.proposal-list-searches-and-copies-short-ids`

**Type**: `testcasesketch`

ProposalsListPage.test.tsx: typing in the search box searches the list with q once typing pauses, and each row shows a short id that copies.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element                                                         | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id` | `satisfies` | outbound  |
| inter-layer | `ux.actioncomponent.proposal-short-id`                                  | `tests`     | outbound  |
| inter-layer | `ux.view.proposals-view`                                                | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.ux-component-tests`                         | `composes`  | inbound   |

### Propose a rule fix from the mapping page {#propose-a-rule-fix-from-the-mapping-page}

**ID**: `testing.testcasesketch.propose-a-rule-fix-from-the-mapping-page`

**Type**: `testcasesketch`

E2E: open a mapping with a broken rule, apply a suggested fix into a new proposal, and land on its review with the mapping_rule operation; a 'Used by mapping rules' link scrolls to the rule.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                | Predicate | Direction |
| ----------- | ---------------------------------------------- | --------- | --------- |
| inter-layer | `product.feature.propose-mapping-rule-changes` | `tests`   | outbound  |

### Retry a mapping in use failure once its rule is fixed {#retry-a-mapping-in-use-failure-once-its-rule-is-fixed}

**ID**: `testing.testcasesketch.retry-a-mapping-in-use-failure-once-its-rule-is-fixed`

**Type**: `testcasesketch`

pytest: a delete refused with mapping_in_use carries no mapping_in_use once the rule is fixed outside the proposal, and applying it again succeeds; a fix staged at a later seq applied together with the failed change runs first.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                   | Predicate | Direction |
| ----------- | ------------------------------------------------- | --------- | --------- |
| inter-layer | `product.feature.apply-failures-point-to-the-fix` | `tests`   | outbound  |

### Reversal Restores a Deleted Entity with Its Id {#reversal-restores-a-deleted-entity-with-its-id}

**ID**: `testing.testcasesketch.reversal-restores-a-deleted-entity-with-its-id`

**Type**: `testcasesketch`

Land a proposal that deletes a class; propose and apply its reversal; the class exists again with its old id and its snapshot's fields.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                                                            | Predicate   | Direction |
| ----------- | -------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.reversal-restores-deleted-entities-with-their-ids` | `satisfies` | outbound  |
| inter-layer | `application.applicationfunction.reversal-planning`                        | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.proposal-reversal`                             | `composes`  | inbound   |

### Revert Preview Lists a Later Edit {#revert-preview-lists-a-later-edit}

**ID**: `testing.testcasesketch.revert-preview-lists-a-later-edit`

**Type**: `testcasesketch`

Apply an update, edit the same field afterwards, then GET the revert preview: the field is listed with the applied and the current value.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                                                     | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.in-place-revert-warns-of-overwritten-edits` | `satisfies` | outbound  |
| inter-layer | `api.operation.preview-revert`                                      | `tests`     | outbound  |
| inter-layer | `application.applicationfunction.revert-preview`                    | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.revert-preview`                         | `composes`  | inbound   |

### Review Route Redirects to Proposal Detail {#review-route-redirects-to-proposal-detail}

**ID**: `testing.testcasesketch.review-route-redirects-to-proposal-detail`

**Type**: `testcasesketch`

/app/proposals/$id/review?selected=x and /app/proposals/$id?op=x land on /app/proposals/$id?selected=x.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | draft     |

#### Relationships

| Type        | Related Element                              | Predicate  | Direction |
| ----------- | -------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.proposal-review-route`     | `tests`    | outbound  |
| intra-layer | `testing.testcoveragetarget.one-review-page` | `composes` | inbound   |

### Rule editor builds each kind's params {#rule-editor-builds-each-kind-s-params}

**ID**: `testing.testcasesketch.rule-editor-builds-each-kinds-params`

**Type**: `testcasesketch`

Vitest: the rule editor renders each rule kind's fields with pickers scoped to the right side and returns params the server's check_params accepts; the drawer adds the operation to an open proposal (amend) or starts one.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                | Predicate | Direction |
| ----------- | ---------------------------------------------- | --------- | --------- |
| inter-layer | `product.feature.propose-mapping-rule-changes` | `tests`   | outbound  |

### Rule of another taxonomy offers a proposal there {#rule-of-another-taxonomy-offers-a-proposal-there}

**ID**: `testing.testcasesketch.rule-of-another-taxonomy-offers-a-proposal-there`

**Type**: `testcasesketch`

Vitest: BlockedChangeFixes offers a rule of another taxonomy's fixes as Start a proposal on &lt;taxonomy&gt;; names the one open proposal there the fix joins; with several open asks which one (or a new proposal) before any fix is enabled; calls propose rule fixes with the blocked proposal and the choice; and shows the proposal that must land first with its state when fixed_elsewhere is set.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                    | Predicate | Direction |
| ----------- | -------------------------------------------------- | --------- | --------- |
| inter-layer | `product.feature.fix-rules-on-the-owning-taxonomy` | `tests`   | outbound  |
| inter-layer | `ux.subview.blocked-change-fixes`                  | `tests`   | outbound  |

### Rules at risk read {#rules-at-risk-read}

**ID**: `testing.testcasesketch.rules-at-risk-read`

**Type**: `testcasesketch`

pytest: a pending class delete and an allowed-value removal in open proposals flag the rules that name them, on this mapping only; a decided operation, a closed proposal and another mapping's rules are left out; a proposal that already fixes the rule marks fixed_by_seq; 404 for an unknown mapping.

#### Attributes

| Name   | Value       |
| ------ | ----------- |
| status | implemented |

#### Relationships

| Type        | Related Element                                         | Predicate  | Direction |
| ----------- | ------------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.get-mapping-rules-at-risk`               | `tests`    | outbound  |
| inter-layer | `application.applicationfunction.mapping-rules-at-risk` | `tests`    | outbound  |
| inter-layer | `product.feature.mapping-rules-at-risk`                 | `tests`    | outbound  |
| intra-layer | `testing.testcoveragetarget.mapping-pages`              | `composes` | inbound   |

### Seeded errors are built and scored offline {#seeded-errors-are-built-and-scored-offline}

**ID**: `testing.testcasesketch.seeded-errors-are-built-and-scored-offline`

**Type**: `testcasesketch`

Unit, fake stage: the seeded-error builder merges gold pairs and retypes gold elements by stratum, and the scorer counts recovered, changed wrongly and missed seeds and false changes on the untouched controls, with Wilson intervals. No model call.

#### Attributes

| Name   | Value |
| ------ | ----- |
| status | draft |

#### Relationships

| Type        | Related Element                                                              | Predicate   | Direction |
| ----------- | ---------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.pre-review-is-adopted-only-by-a-rule-set-in-advance` | `satisfies` | outbound  |
| inter-layer | `application.applicationfunction.individual-pre-review`                      | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.extraction-pipeline`                             | `composes`  | inbound   |

### Short id route opens the one matching proposal {#short-id-route-opens-the-one-matching-proposal}

**ID**: `testing.testcasesketch.short-id-route-opens-the-one-matching-proposal`

**Type**: `testcasesketch`

ProposalIdResolver.test.tsx: /app/proposals/&lt;short id&gt; redirects to the one proposal whose id starts with it, keeping the selection; several matches are listed; none says the proposal was not found.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element                                                         | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id` | `satisfies` | outbound  |
| inter-layer | `navigation.route.proposal-detail-route`                                | `tests`     | outbound  |
| inter-layer | `ux.subview.proposal-id-resolver`                                       | `tests`     | outbound  |
| intra-layer | `testing.testcoveragetarget.ux-component-tests`                         | `composes`  | inbound   |

### SME judgment over MCP lands on the existing claim {#sme-judgment-over-mcp-lands-on-the-existing-claim}

**ID**: `testing.testcasesketch.sme-judgment-over-mcp-lands-on-the-existing-claim`

**Type**: `testcasesketch`

#2021 over MCP: submit_claims records an SME's stated problem (source reviewer, ref conversation:claude-code:&lt;date&gt;); list_claims finds it; judge_claim records their verdict with their name on that claim; judge_claim without adjudicated_by is refused.

#### Attributes

| Name   | Value       |
| ------ | ----------- |
| status | implemented |

#### Relationships

| Type        | Related Element                                                     | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment` | `satisfies` | outbound  |
| inter-layer | `application.applicationcomponent.claim-chat-tools`                 | `tests`     | outbound  |
| inter-layer | `product.feature.claims-from-conversations`                         | `tests`     | outbound  |

### Split witness fires on Gate D's four splits {#split-witness-fires-on-gate-d-s-four-splits}

**ID**: `testing.testcasesketch.split-witness-fires-on-gate-ds-four-splits`

**Type**: `testcasesketch`

Unit: the split witness marks 'Torx T20, T25', 'Copper water supply kits WX8X2, WX8X3, WX8X4', 'Straight and Phillips blade screwdriver' and 'Compression nut and ferrule', and its fire rate on single_call's recorded benchmark titles is reported.

#### Attributes

| Name   | Value |
| ------ | ----- |
| status | draft |

#### Relationships

| Type        | Related Element                                  | Predicate  | Direction |
| ----------- | ------------------------------------------------ | ---------- | --------- |
| inter-layer | `application.applicationfunction.split-witness`  | `tests`    | outbound  |
| intra-layer | `testing.testcoveragetarget.extraction-pipeline` | `composes` | inbound   |

### Spurious Candidates Check Is Told by Its Candidates {#spurious-candidates-check-is-told-by-its-candidates}

**ID**: `testing.testcasesketch.spurious-candidates-check-is-told-by-its-candidates`

**Type**: `testcasesketch`

goldCheckOf marks a gold check as a check of the spurious candidates when its metadata holds candidates.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element             | Predicate | Direction |
| ----------- | --------------------------- | --------- | --------- |
| inter-layer | `product.feature.gold-mode` | `tests`   | outbound  |

### Staged fix applies ahead of the change it unblocks {#staged-fix-applies-ahead-of-the-change-it-unblocks}

**ID**: `testing.testcasesketch.staged-fix-applies-ahead-of-the-change-it-unblocks`

**Type**: `testcasesketch`

pytest: a delete with two blocking rules, one fix staged below it and one above (no free seq): applying all three goes through; a fix not chosen leaves the delete refused; a late fix runs ahead of its change, not after the change that follows it; a fix naming a later create runs after that create, the change after the fix.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element                                                    | Predicate | Direction |
| ----------- | ------------------------------------------------------------------ | --------- | --------- |
| inter-layer | `application.applicationfunction.staged-mapping-fixes-apply-first` | `tests`   | outbound  |
| inter-layer | `product.feature.fix-blocked-rules-from-review`                    | `tests`   | outbound  |

### Start the fix on the owning taxonomy {#start-the-fix-on-the-owning-taxonomy}

**ID**: `testing.testcasesketch.start-the-fix-on-the-owning-taxonomy`

**Type**: `testcasesketch`

Playwright: a delete blocked by a rule of another taxonomy, start a proposal there from the review, see the blocked delete name it as must land first, apply it, and see the delete apply.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                    | Predicate | Direction |
| ----------- | -------------------------------------------------- | --------- | --------- |
| inter-layer | `product.feature.fix-rules-on-the-owning-taxonomy` | `tests`   | outbound  |

### Suggested fix lets an orphaning change through {#suggested-fix-lets-an-orphaning-change-through}

**ID**: `testing.testcasesketch.suggested-fix-lets-an-orphaning-change-through`

**Type**: `testcasesketch`

Over REST: a proposal deletes a class a mapping rule names, with a replacement; the proposal read lists a retarget fix; adding it as is through /amend lets the delete apply and the rule ends up naming the new class. Also: a suggested fix lets an allowed-value removal through; another taxonomy's fixes are proposed there first; get_proposal returns the same fixes.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                                | Predicate | Direction |
| ----------- | -------------------------------------------------------------- | --------- | --------- |
| inter-layer | `application.applicationcomponent.proposal-chat-tools`         | `tests`   | outbound  |
| inter-layer | `application.applicationfunction.mapping-rule-fix-suggestions` | `tests`   | outbound  |
| inter-layer | `product.feature.suggested-mapping-rule-fixes`                 | `tests`   | outbound  |

### Unblock a delete from review {#unblock-a-delete-from-review}

**ID**: `testing.testcasesketch.unblock-a-delete-from-review`

**Type**: `testcasesketch`

E2E: a proposal deletes a class a mapping rule names; on review the reviewer picks Remove rule, the use shows fixed by its seq, and applying the proposal applies the fix and the delete.

#### Attributes

| Name   | Value     |
| ------ | --------- |
| status | automated |

#### Relationships

| Type        | Related Element                                 | Predicate | Direction |
| ----------- | ----------------------------------------------- | --------- | --------- |
| inter-layer | `product.feature.fix-blocked-rules-from-review` | `tests`   | outbound  |

### URL sources refuse private addresses {#url-sources-refuse-private-addresses}

**ID**: `testing.testcasesketch.url-sources-refuse-private-addresses`

**Type**: `testcasesketch`

A direct private URL, a hostname resolving to 127.0.0.1, a redirect to a private address and a rebinding name are all refused without a connection; the reference proxy's origin and allow_private_urls are the only exceptions.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                                       | Predicate   | Direction |
| ----------- | --------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.url-sources-refuse-private-network-addresses` | `satisfies` | outbound  |
| inter-layer | `security.countermeasure.connect-time-address-check-for-url-sources`  | `tests`     | outbound  |

### vite.config &gt; does not open the dev server or preview to the network (mode %s) {#vite-config-does-not-open-the-dev-server-or-preview-to-the-network-mode-s}

**ID**: `testing.testcasesketch.vite-config-does-not-open-the-dev-server-or-preview-to-the-network-mode-s`

**Type**: `testcasesketch`

vite.config.ts resolves with no server.host or preview.host (so Vite's localhost default applies) in the development, e2e and production modes.

#### Attributes

| Name                 | Value     |
| -------------------- | --------- |
| implementationFormat | automated |
| status               | automated |

#### Relationships

| Type        | Related Element                                                | Predicate   | Direction |
| ----------- | -------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.dev-server-not-reachable-from-the-lan` | `satisfies` | outbound  |
| inter-layer | `security.countermeasure.vite-dev-server-loopback-binding`     | `tests`     | outbound  |

### Warn when the proposal already changes the rule {#warn-when-the-proposal-already-changes-the-rule}

**ID**: `testing.testcasesketch.warn-when-the-proposal-already-changes-the-rule`

**Type**: `testcasesketch`

Vitest for the check (existingRuleChange) and E2E: picking an open proposal that already changes the rule shows the warning with that change; Edit that change instead replaces its operation; Submit is held until the person chooses.

#### Attributes

| Name   | Value       |
| ------ | ----------- |
| status | implemented |

#### Relationships

| Type        | Related Element                                | Predicate  | Direction |
| ----------- | ---------------------------------------------- | ---------- | --------- |
| inter-layer | `product.feature.propose-mapping-rule-changes` | `tests`    | outbound  |
| inter-layer | `ux.view.propose-mapping-change-drawer`        | `tests`    | outbound  |
| intra-layer | `testing.testcoveragetarget.mapping-pages`     | `composes` | inbound   |

### Why? proposes from the inspector {#why-proposes-from-the-inspector}

**ID**: `testing.testcasesketch.why-proposes-from-the-inspector`

**Type**: `testcasesketch`

Component test: Why? opens the form, needs a class for 'Another class' and a line, sends the request and shows the proposal it made, with errors clearing as the reviewer types.

#### Attributes

| Name   | Value |
| ------ | ----- |
| status | draft |

#### Relationships

| Type        | Related Element          | Predicate | Direction |
| ----------- | ------------------------ | --------- | --------- |
| inter-layer | `ux.subview.capture-why` | `tests`   | outbound  |

### Context Studio Backend Test Coverage Model {#context-studio-backend-test-coverage-model}

**ID**: `testing.testcoveragemodel.context-studio-backend-test-coverage-model`

**Type**: `testcoveragemodel`

ISP-based test coverage model for the Context Studio local-server backend, covering unit, integration, E2E, and performance test tiers across all bounded contexts

#### Attributes

| Name        | Value                       |
| ----------- | --------------------------- |
| application | context-studio-local-server |
| version     | 1.0                         |

#### Relationships

| Type        | Related Element                                              | Predicate  | Direction |
| ----------- | ------------------------------------------------------------ | ---------- | --------- |
| intra-layer | `testing.inputspacepartition.entity-node-type-discriminator` | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.adapter-integration-tests`       | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.adapter-unit-tests`              | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.admin-health`                    | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.chat-and-mcp-integration-tests`  | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.domain-unit-tests`               | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.e2e-test-suite`                  | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.extraction-pipeline`             | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.graph-analysis`                  | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.interchange-integration-tests`   | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.llm-pipeline-execution`          | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.ontology-crud`                   | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.performance-test-suite`          | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.pipeline-integration-tests`      | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.proposal-reversal`               | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.proposal-search-and-short-id`    | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.reject-reason-codes`             | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.revert-preview`                  | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.route-integration-tests`         | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.source-integration-tests`        | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.versioning-integration-tests`    | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.versioning-workflow`             | `composes` | outbound  |

### Context Studio UX Test Coverage Model {#context-studio-ux-test-coverage-model}

**ID**: `testing.testcoveragemodel.context-studio-ux-test-coverage-model`

**Type**: `testcoveragemodel`

Suite-level coverage model for the React UX: vitest component/route/API-client suites and the Playwright end-to-end suite. Test functions are not modelled one by one.

#### Attributes

| Name        | Value             |
| ----------- | ----------------- |
| application | context-studio-ux |
| version     | 1.0               |

#### Relationships

| Type        | Related Element                                     | Predicate  | Direction |
| ----------- | --------------------------------------------------- | ---------- | --------- |
| inter-layer | `ux.uxapplication.context-studio-spa`               | `covers`   | outbound  |
| intra-layer | `testing.testcoveragetarget.mapping-pages`          | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.one-review-page`        | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.pane-rails`             | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.playwright-e2e-tests`   | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.revert-and-reversal-ui` | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.ux-api-client-tests`    | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.ux-component-tests`     | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.ux-route-tests`         | `composes` | outbound  |
| intra-layer | `testing.testcoveragetarget.wide-diff-overlay`      | `composes` | outbound  |

### Adapter Integration Tests {#adapter-integration-tests}

**ID**: `testing.testcoveragetarget.adapter-integration-tests`

**Type**: `testcoveragetarget`

Adapter suites against real SQLite and providers: repositories, vector indexes, transaction scope.

#### Attributes

| Name       | Value                 |
| ---------- | --------------------- |
| priority   | high                  |
| targetType | application-component |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `application.applicationcomponent.sqlite-change-proposal-repository`   | `covers`   | outbound  |
| inter-layer | `application.applicationcomponent.sqlite-ontology-repository`          | `covers`   | outbound  |
| inter-layer | `application.applicationcomponent.sqlite-pipeline-repository`          | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |

### Adapter Unit Tests {#adapter-unit-tests}

**ID**: `testing.testcoveragetarget.adapter-unit-tests`

**Type**: `testcoveragetarget`

Unit suites for adapters with fakes: LLM providers and router, decision models, chat tools, interchange (DR) adapters, request guard, events, NLP (40 test files).

#### Attributes

| Name       | Value            |
| ---------- | ---------------- |
| priority   | high             |
| targetType | integration-flow |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `application.applicationcomponent.spa-cy-nlp-processor`                | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |

### Admin Health {#admin-health}

**ID**: `testing.testcoveragetarget.admin-health`

**Type**: `testcoveragetarget`

Coverage target for health checks, background task management, and configuration in the SystemAdministration bounded context

#### Attributes

| Name        | Value                                                           |
| ----------- | --------------------------------------------------------------- |
| description | SystemAdministration bounded context health and task management |
| priority    | medium                                                          |
| targetType  | api-endpoint                                                    |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `ux.view.settings-view`                                                | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |

### Advocates {#advocates}

**ID**: `testing.testcoveragetarget.advocates`

**Type**: `testcoveragetarget`

Domain unit tests with fake ports (staleness, digest, panel), the pipeline over a recorded LLM cassette, repository and route tests, MCP tool tests, UI component tests for the Advocates page and a taxonomy's panel (AdvocatesPage, TaxonomyPanelEditor) and for the review surface.

#### Attributes

| Name       | Value                 |
| ---------- | --------------------- |
| targetType | application-component |

#### Relationships

| Type        | Related Element                                        | Predicate | Direction |
| ----------- | ------------------------------------------------------ | --------- | --------- |
| inter-layer | `api.operation.ask-advocates`                          | `covers`  | outbound  |
| inter-layer | `api.operation.create-advocate`                        | `covers`  | outbound  |
| inter-layer | `api.operation.get-advocate`                           | `covers`  | outbound  |
| inter-layer | `api.operation.get-panel`                              | `covers`  | outbound  |
| inter-layer | `api.operation.list-advocates`                         | `covers`  | outbound  |
| inter-layer | `api.operation.list-proposal-opinions`                 | `covers`  | outbound  |
| inter-layer | `api.operation.retire-advocate`                        | `covers`  | outbound  |
| inter-layer | `api.operation.set-panel`                              | `covers`  | outbound  |
| inter-layer | `api.operation.update-advocate`                        | `covers`  | outbound  |
| inter-layer | `application.applicationcomponent.advocate-chat-tools` | `covers`  | outbound  |
| inter-layer | `ux.subview.advocate-panel`                            | `covers`  | outbound  |
| inter-layer | `ux.subview.opinion-chips`                             | `covers`  | outbound  |
| inter-layer | `ux.subview.opinion-list`                              | `covers`  | outbound  |
| inter-layer | `ux.subview.review-inspector`                          | `covers`  | outbound  |
| inter-layer | `ux.subview.taxonomy-panel-editor`                     | `covers`  | outbound  |
| inter-layer | `ux.view.advocates-view`                               | `covers`  | outbound  |

### Anchored text edits {#anchored-text-edits}

**ID**: `testing.testcoveragetarget.anchored-text-edits`

**Type**: `testcoveragetarget`

apply_text_edits (insert, replace, delete; missing and ambiguous anchors; order); propose and amend resolve edits and refuse bad anchors; apply reapplies edits to text changed since the proposal, keeps that change and records what it applied to; an anchor that no longer matches makes the operation stale and apply fails as target_changed naming it; propose_changes over MCP and POST /proposals take edits; the review inspector notes an edited field and the stale cause.

#### Attributes

| Name       | Value        |
| ---------- | ------------ |
| targetType | api-endpoint |

#### Relationships

| Type        | Related Element                 | Predicate | Direction |
| ----------- | ------------------------------- | --------- | --------- |
| inter-layer | `api.operation.amend-proposal`  | `covers`  | outbound  |
| inter-layer | `api.operation.apply-proposal`  | `covers`  | outbound  |
| inter-layer | `api.operation.create-proposal` | `covers`  | outbound  |
| inter-layer | `ux.subview.review-inspector`   | `covers`  | outbound  |

### Chat And MCP Integration Tests {#chat-and-mcp-integration-tests}

**ID**: `testing.testcoveragetarget.chat-and-mcp-integration-tests`

**Type**: `testcoveragetarget`

Integration suites for the chat service, chat routes, tool parity between chat and MCP, and the MCP endpoint.

#### Attributes

| Name       | Value            |
| ---------- | ---------------- |
| priority   | high             |
| targetType | integration-flow |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `application.applicationcomponent.mcp-server`                          | `covers`   | outbound  |
| inter-layer | `application.applicationservice.chat-service`                          | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |

### Domain Unit Tests {#domain-unit-tests}

**ID**: `testing.testcoveragetarget.domain-unit-tests`

**Type**: `testcoveragetarget`

Pure unit suites for the domain contexts (ontology, graph, extraction, pipelines, versioning, chat, decision, interchange, admin) with fake ports (96 test files).

#### Attributes

| Name       | Value             |
| ---------- | ----------------- |
| priority   | critical          |
| targetType | business-workflow |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `application.applicationcomponent.claims-file-importer`                | `covers`   | outbound  |
| inter-layer | `application.applicationcomponent.sqlite-ontology-repository`          | `covers`   | outbound  |
| inter-layer | `application.applicationfunction.claim-ref-resolution`                 | `covers`   | outbound  |
| inter-layer | `application.applicationservice.claim-triage-categories`               | `covers`   | outbound  |
| inter-layer | `application.applicationservice.ontology-service`                      | `covers`   | outbound  |
| inter-layer | `application.applicationservice.proposal-service`                      | `covers`   | outbound  |
| inter-layer | `business.businessprocess.adjudicate-a-proposal`                       | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |
| intra-layer | `testing.coveragerequirement.domain-unit-test-coverage`                | `composes` | outbound  |

### E2E Test Suite {#e2e-test-suite}

**ID**: `testing.testcoveragetarget.e2e-test-suite`

**Type**: `testcoveragetarget`

End-to-end tests covering full-stack service interaction across ontology, graph, extraction, pipeline, versioning, and interchange contexts (8 test files)

#### Attributes

| Name       | Value             |
| ---------- | ----------------- |
| priority   | high              |
| targetType | business-workflow |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-store.collection.ontology-entities`                              | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |
| intra-layer | `testing.coveragerequirement.e2e-test-coverage`                        | `composes` | outbound  |

### Extraction Pipeline {#extraction-pipeline}

**ID**: `testing.testcoveragetarget.extraction-pipeline`

**Type**: `testcoveragetarget`

Coverage target for the RAG pipeline: text input -&gt; NLP extraction -&gt; embedding -&gt; entity output via the KnowledgeExtraction bounded context

#### Attributes

| Name        | Value                                        |
| ----------- | -------------------------------------------- |
| description | KnowledgeExtraction bounded context services |
| priority    | high                                         |
| targetType  | business-workflow                            |

#### Relationships

| Type        | Related Element                                                         | Predicate  | Direction |
| ----------- | ----------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `ux.view.pipelines-view`                                                | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model`  | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.pre-review-verdicts-reach-the-proposal-visibly` | `composes` | outbound  |
| intra-layer | `testing.testcasesketch.seeded-errors-are-built-and-scored-offline`     | `composes` | outbound  |
| intra-layer | `testing.testcasesketch.split-witness-fires-on-gate-ds-four-splits`     | `composes` | outbound  |

### Graph Analysis {#graph-analysis}

**ID**: `testing.testcoveragetarget.graph-analysis`

**Type**: `testcoveragetarget`

Coverage target for in-memory graph construction, traversal, SPARQL query execution, and network metrics computation

#### Attributes

| Name        | Value                                   |
| ----------- | --------------------------------------- |
| description | Graph Analysis bounded context services |
| priority    | critical                                |
| targetType  | business-workflow                       |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `ux.view.graph-view`                                                   | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |

### Interchange Integration Tests {#interchange-integration-tests}

**ID**: `testing.testcoveragetarget.interchange-integration-tests`

**Type**: `testcoveragetarget`

Integration test suite for SKOS/OWL/GraphML round-trip serialization, import run lifecycle, and persistence adapter correctness (6 test files)

#### Attributes

| Name       | Value            |
| ---------- | ---------------- |
| priority   | high             |
| targetType | integration-flow |

#### Relationships

| Type        | Related Element                                                                      | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------------------------ | ---------- | --------- |
| inter-layer | `application.applicationcomponent.claims-file-importer`                              | `covers`   | outbound  |
| inter-layer | `application.applicationcomponent.skos-interchange-adapter`                          | `covers`   | outbound  |
| inter-layer | `application.applicationcomponent.sqlite-interchange-repository`                     | `covers`   | outbound  |
| inter-layer | `application.applicationfunction.proposal-document-export`                           | `covers`   | outbound  |
| inter-layer | `application.applicationfunction.proposal-document-import`                           | `covers`   | outbound  |
| inter-layer | `application.applicationservice.bundle-import-service`                               | `covers`   | outbound  |
| inter-layer | `business.businessprocess.client-round-trip`                                         | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model`               | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.a-submitted-proposal-document-comes-back-with-its-decisions` | `composes` | outbound  |

### LLM Pipeline Execution {#llm-pipeline-execution}

**ID**: `testing.testcoveragetarget.llm-pipeline-execution`

**Type**: `testcoveragetarget`

Coverage target for pipeline execution: registry and selection, background run executor, run lifecycle (pending, running, cancel, resume, apply, revert) and LLM metadata on runs.

#### Attributes

| Name        | Value                                          |
| ----------- | ---------------------------------------------- |
| description | LLMPipelineManagement bounded context services |
| priority    | high                                           |
| targetType  | business-workflow                              |

#### Relationships

| Type        | Related Element                                                        | Predicate    | Direction |
| ----------- | ---------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `ux.view.pipeline-runs-view`                                           | `covers`     | outbound  |
| intra-layer | `testing.coverageexclusion.llm-api-live-call-tests`                    | `references` | inbound   |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes`   | inbound   |

### Mapping Pages {#mapping-pages}

**ID**: `testing.testcoveragetarget.mapping-pages`

**Type**: `testcoveragetarget`

The mapping page's rules by kind and flagged rules, the taxonomy page's mappings list, 'Used by mapping rules' on classes, the review renderer for mapping and mapping-rule operations, and the E2E that reviews and accepts a rule operation.

#### Attributes

| Name       | Value        |
| ---------- | ------------ |
| priority   | high         |
| targetType | ui-component |

#### Relationships

| Type        | Related Element                                                          | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------------ | ---------- | --------- |
| inter-layer | `navigation.route.mapping-detail-route`                                  | `covers`   | outbound  |
| inter-layer | `product.feature.mapping-pages`                                          | `covers`   | outbound  |
| inter-layer | `product.feature.mapping-rules-at-risk`                                  | `covers`   | outbound  |
| inter-layer | `ux.subview.attribute-removals`                                          | `covers`   | outbound  |
| inter-layer | `ux.subview.mapping-rule-line`                                           | `covers`   | outbound  |
| inter-layer | `ux.subview.mapping-rules`                                               | `covers`   | outbound  |
| inter-layer | `ux.subview.mapping-used-by`                                             | `covers`   | outbound  |
| inter-layer | `ux.subview.operation-rule`                                              | `covers`   | outbound  |
| inter-layer | `ux.view.mapping-detail-view`                                            | `covers`   | outbound  |
| inter-layer | `ux.view.propose-delete-drawer`                                          | `covers`   | outbound  |
| inter-layer | `ux.view.propose-mapping-change-drawer`                                  | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-ux-test-coverage-model`        | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.flag-a-rule-at-risk-on-the-mapping-page`         | `composes` | outbound  |
| intra-layer | `testing.testcasesketch.rules-at-risk-read`                              | `composes` | outbound  |
| intra-layer | `testing.testcasesketch.warn-when-the-proposal-already-changes-the-rule` | `composes` | outbound  |

### One Review Page {#one-review-page}

**ID**: `testing.testcoveragetarget.one-review-page`

**Type**: `testcoveragetarget`

Proposal detail as the one review surface: source pane only when cited, the list's groupings, Select and bulk bar (hidden on gold checks), the inspector for every operation kind, reason buttons per kind, keys, ?selected= and the /review and ?op= redirects.

#### Attributes

| Name       | Value        |
| ---------- | ------------ |
| priority   | critical     |
| targetType | ui-component |

#### Relationships

| Type        | Related Element                                                         | Predicate  | Direction |
| ----------- | ----------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.proposal-review-route`                                | `covers`   | outbound  |
| inter-layer | `product.feature.proposal-review-page`                                  | `covers`   | outbound  |
| inter-layer | `ux.subview.capture-why`                                                | `covers`   | outbound  |
| inter-layer | `ux.subview.review-elements-pane`                                       | `covers`   | outbound  |
| inter-layer | `ux.subview.review-inspector`                                           | `covers`   | outbound  |
| inter-layer | `ux.view.proposal-detail-view`                                          | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-ux-test-coverage-model`       | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.bulk-is-hidden-on-gold-checks`                  | `composes` | outbound  |
| intra-layer | `testing.testcasesketch.focus-mode-covers-the-window-and-escape-leaves` | `composes` | outbound  |
| intra-layer | `testing.testcasesketch.gold-marking-writes-one-apply-per-row`          | `composes` | outbound  |
| intra-layer | `testing.testcasesketch.review-route-redirects-to-proposal-detail`      | `composes` | outbound  |

### Ontology CRUD {#ontology-crud}

**ID**: `testing.testcoveragetarget.ontology-crud`

**Type**: `testcoveragetarget`

Coverage target for the full CRUD lifecycle of ontology entities (Taxonomy, ConceptScheme, Class) via the OntologyManagement bounded context and REST API

#### Attributes

| Name        | Value                                              |
| ----------- | -------------------------------------------------- |
| description | OntologyManagement bounded context CRUD operations |
| priority    | critical                                           |
| targetType  | api-endpoint                                       |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |
| intra-layer | `testing.outcomecategory.entity-creation-success`                      | `composes` | outbound  |
| intra-layer | `testing.outcomecategory.validation-error`                             | `composes` | outbound  |

### Pane Rails {#pane-rails}

**ID**: `testing.testcoveragetarget.pane-rails`

**Type**: `testcoveragetarget`

Folding the source or list pane to a rail: the map, notch and position, \[ and \] keys, one rail at a time, the list never folds without source text, J/K and A/X while folded, the choice remembered.

#### Attributes

| Name       | Value   |
| ---------- | ------- |
| priority   | medium  |
| targetType | library |

#### Relationships

| Type        | Related Element                                                   | Predicate  | Direction |
| ----------- | ----------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `ux.librarycomponent.pane-rail`                                   | `covers`   | outbound  |
| inter-layer | `ux.view.proposal-detail-view`                                    | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-ux-test-coverage-model` | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.folded-list-keeps-jk-and-ax-working`      | `composes` | outbound  |

### Performance Test Suite {#performance-test-suite}

**ID**: `testing.testcoveragetarget.performance-test-suite`

**Type**: `testcoveragetarget`

Performance tests covering scalability and throughput for ontology operations, graph traversal, extraction pipeline, and API response times (6 test files)

#### Attributes

| Name       | Value        |
| ---------- | ------------ |
| priority   | medium       |
| targetType | api-endpoint |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `data-store.collection.ontology-entities`                              | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |

### Pipeline Integration Tests {#pipeline-integration-tests}

**ID**: `testing.testcoveragetarget.pipeline-integration-tests`

**Type**: `testcoveragetarget`

Integration suites for every pipeline type (extraction, grounding, refinement, reflection, claims) with recorded LLM cassettes and quality floors.

#### Attributes

| Name       | Value             |
| ---------- | ----------------- |
| priority   | critical          |
| targetType | business-workflow |

#### Relationships

| Type        | Related Element                                                                | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------------------ | ---------- | --------- |
| inter-layer | `application.applicationservice.pipeline-selection-service`                    | `covers`   | outbound  |
| inter-layer | `application.applicationservice.source-extraction-service`                     | `covers`   | outbound  |
| inter-layer | `business.businessprocess.extract-a-source-into-a-dataset`                     | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model`         | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.benchmark-replay-runs-offline-with-the-fake-embedding` | `composes` | outbound  |

### Playwright E2E Tests {#playwright-e2e-tests}

**ID**: `testing.testcoveragetarget.playwright-e2e-tests`

**Type**: `testcoveragetarget`

Playwright end-to-end specs over the running stack: data, design, graph, ontology management, pipelines, proposals, schema and shell.

#### Attributes

| Name       | Value             |
| ---------- | ----------------- |
| priority   | high              |
| targetType | business-workflow |

#### Relationships

| Type        | Related Element                                                     | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `ux.view.classes-view`                                              | `covers`   | outbound  |
| inter-layer | `ux.view.graph-view`                                                | `covers`   | outbound  |
| inter-layer | `ux.view.proposals-view`                                            | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-ux-test-coverage-model`   | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.ctrlk-opens-and-closes-the-command-palette` | `composes` | outbound  |

### Proposal amend withdraw and links {#proposal-amend-withdraw-and-links}

**ID**: `testing.testcoveragetarget.proposal-amend-withdraw-and-links`

**Type**: `testcoveragetarget`

Amend (replace, add, remove; dry run; decided operations refused; amendments kept), withdraw (nothing applied; partly applied rolls back and ends withdrawn; a conflicting rollback is refused with blockers; with and without superseded_by), propose with supersedes, link reads both ways, MCP tools amend_proposal and withdraw_proposal and their REST parity.

#### Attributes

| Name       | Value        |
| ---------- | ------------ |
| targetType | api-endpoint |

#### Relationships

| Type        | Related Element                   | Predicate | Direction |
| ----------- | --------------------------------- | --------- | --------- |
| inter-layer | `api.operation.amend-proposal`    | `covers`  | outbound  |
| inter-layer | `api.operation.withdraw-proposal` | `covers`  | outbound  |

### Proposal Reversal {#proposal-reversal}

**ID**: `testing.testcoveragetarget.proposal-reversal`

**Type**: `testcoveragetarget`

Reversal planning and the reversal endpoint: event-to-operation mapping (create, update, move, delete as restore create, relationship side effects), $ref wiring, refusals (not landed, open reversal exists, id now taken), the reverses link both ways (proposal_links, #1624), and the original moving to reversed when the reversal lands, also in part.

#### Attributes

| Name       | Value                 |
| ---------- | --------------------- |
| priority   | critical              |
| targetType | application-component |

#### Relationships

| Type        | Related Element                                                         | Predicate  | Direction |
| ----------- | ----------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.propose-reversal`                                        | `covers`   | outbound  |
| inter-layer | `application.applicationservice.proposal-service`                       | `covers`   | outbound  |
| inter-layer | `data-store.collection.proposals-table`                                 | `covers`   | outbound  |
| inter-layer | `product.feature.reversal-proposals`                                    | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model`  | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.a-second-open-reversal-is-refused`              | `composes` | outbound  |
| intra-layer | `testing.testcasesketch.partial-reversal-marks-the-original-reversed`   | `composes` | outbound  |
| intra-layer | `testing.testcasesketch.reversal-restores-a-deleted-entity-with-its-id` | `composes` | outbound  |

### Proposal search and short id {#proposal-search-and-short-id}

**ID**: `testing.testcoveragetarget.proposal-search-and-short-id`

**Type**: `testcoveragetarget`

ProposalFilter.query (words in title or rationale, id prefixes of 4+ hex characters, dashes, case) in test_proposal_filter_query.py, and GET /api/proposals?q= with its total in test_proposals_routes.py.

#### Attributes

| Name       | Value        |
| ---------- | ------------ |
| targetType | api-endpoint |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.list-proposals`                                         | `covers`   | outbound  |
| inter-layer | `application.applicationcomponent.sqlite-change-proposal-repository`   | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |

### Reject Reason Codes {#reject-reason-codes}

**ID**: `testing.testcoveragetarget.reject-reason-codes`

**Type**: `testcoveragetarget`

Rejecting any operation kind, singly and in bulk, with each reason code including incorrect, keep_current and outdated; gold only special-cases duplicate; system rejections keep their text and no code.

#### Attributes

| Name       | Value        |
| ---------- | ------------ |
| priority   | high         |
| targetType | api-endpoint |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.reject-proposal`                                        | `covers`   | outbound  |
| inter-layer | `data-model.objectschema.proposal-decision-entity`                     | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.keep-current-rejects-an-update`                | `composes` | outbound  |

### Revert and Reversal UI {#revert-and-reversal-ui}

**ID**: `testing.testcoveragetarget.revert-and-reversal-ui`

**Type**: `testcoveragetarget`

The Revert control by landing state, the in-place revert dialog listing overwritten edits, the propose-reversal dialog, and the reversal links and chips (reversal open, reversed, N of M changes reversed).

#### Attributes

| Name       | Value        |
| ---------- | ------------ |
| priority   | high         |
| targetType | ui-component |

#### Relationships

| Type        | Related Element                                                   | Predicate  | Direction |
| ----------- | ----------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `ux.view.propose-reversal-dialog`                                 | `covers`   | outbound  |
| inter-layer | `ux.view.revert-proposal-dialog`                                  | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-ux-test-coverage-model` | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.landed-proposal-offers-the-reversal`      | `composes` | outbound  |

### Revert Preview {#revert-preview}

**ID**: `testing.testcoveragetarget.revert-preview`

**Type**: `testcoveragetarget`

The fields an in-place revert would overwrite: none when untouched since the apply; each later edit listed with applied and current value; deletes and creates do not appear.

#### Attributes

| Name       | Value        |
| ---------- | ------------ |
| priority   | high         |
| targetType | api-endpoint |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.preview-revert`                                         | `covers`   | outbound  |
| inter-layer | `application.applicationservice.revert-service`                        | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.revert-preview-lists-a-later-edit`             | `composes` | outbound  |

### Route Integration Tests {#route-integration-tests}

**ID**: `testing.testcoveragetarget.route-integration-tests`

**Type**: `testcoveragetarget`

Route-level integration suites for the FastAPI routers (ontology, datasets, graph, pipelines, proposals, comparison, claims, sources, admin, decision models, provenance) against real SQLite (21 test files).

#### Attributes

| Name       | Value        |
| ---------- | ------------ |
| priority   | high         |
| targetType | api-endpoint |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.operation.get-claim-categories`                                   | `covers`   | outbound  |
| inter-layer | `application.applicationcomponent.sqlite-ontology-repository`          | `covers`   | outbound  |
| inter-layer | `business.businessprocess.adjudicate-a-proposal`                       | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |
| intra-layer | `testing.coveragerequirement.route-integration-test-coverage`          | `composes` | outbound  |

### Source Integration Tests {#source-integration-tests}

**ID**: `testing.testcoveragetarget.source-integration-tests`

**Type**: `testcoveragetarget`

Integration suites for sources: readers, fetching, file store and source routes.

#### Attributes

| Name       | Value            |
| ---------- | ---------------- |
| priority   | high             |
| targetType | integration-flow |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `application.applicationservice.source-service`                        | `covers`   | outbound  |
| inter-layer | `business.businessprocess.extract-a-source-into-a-dataset`             | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |

### UX API Client Tests {#ux-api-client-tests}

**ID**: `testing.testcoveragetarget.ux-api-client-tests`

**Type**: `testcoveragetarget`

Vitest (and MSW) suites for API services, TanStack Query hooks and mutation error handling.

#### Attributes

| Name       | Value            |
| ---------- | ---------------- |
| priority   | medium           |
| targetType | integration-flow |

#### Relationships

| Type        | Related Element                                                            | Predicate  | Direction |
| ----------- | -------------------------------------------------------------------------- | ---------- | --------- |
| intra-layer | `testing.testcoveragemodel.context-studio-ux-test-coverage-model`          | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.a-delete-leaves-the-deleted-entitys-queries-alone` | `composes` | outbound  |

### UX Component Tests {#ux-component-tests}

**ID**: `testing.testcoveragetarget.ux-component-tests`

**Type**: `testcoveragetarget`

Vitest + React Testing Library suites for components (proposals, pipeline, ontology, ui, entity, crud, graph, sources, shell, schema, chat, datasets, claims, settings, reference) and hooks.

#### Attributes

| Name       | Value        |
| ---------- | ------------ |
| priority   | high         |
| targetType | ui-component |

#### Relationships

| Type        | Related Element                                                         | Predicate  | Direction |
| ----------- | ----------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `ux.librarycomponent.app-ui-primitives`                                 | `covers`   | outbound  |
| inter-layer | `ux.subview.proposal-id-resolver`                                       | `covers`   | outbound  |
| inter-layer | `ux.view.proposal-detail-view`                                          | `covers`   | outbound  |
| inter-layer | `ux.view.run-detail-drawer`                                             | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-ux-test-coverage-model`       | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.proposal-list-searches-and-copies-short-ids`    | `composes` | outbound  |
| intra-layer | `testing.testcasesketch.short-id-route-opens-the-one-matching-proposal` | `composes` | outbound  |

### UX Route Tests {#ux-route-tests}

**ID**: `testing.testcoveragetarget.ux-route-tests`

**Type**: `testcoveragetarget`

Vitest suites rendering the /app route pages (populated, empty and error states).

#### Attributes

| Name       | Value        |
| ---------- | ------------ |
| priority   | high         |
| targetType | ui-component |

#### Relationships

| Type        | Related Element                                                   | Predicate  | Direction |
| ----------- | ----------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `ux.view.dashboard-view`                                          | `covers`   | outbound  |
| inter-layer | `ux.view.individuals-view`                                        | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-ux-test-coverage-model` | `composes` | inbound   |

### Versioning Integration Tests {#versioning-integration-tests}

**ID**: `testing.testcoveragetarget.versioning-integration-tests`

**Type**: `testcoveragetarget`

Integration suites for the versioning context against real SQLite: proposals and their operations, decisions and gold, claims, approval policy, bundle and drift import, provenance, change events (18 test files).

#### Attributes

| Name       | Value            |
| ---------- | ---------------- |
| priority   | high             |
| targetType | integration-flow |

#### Relationships

| Type        | Related Element                                                        | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `application.applicationcomponent.sqlite-change-repository`            | `covers`   | outbound  |
| inter-layer | `application.applicationservice.claim-service`                         | `covers`   | outbound  |
| inter-layer | `application.applicationservice.proposal-service`                      | `covers`   | outbound  |
| inter-layer | `business.businessprocess.adjudicate-a-proposal`                       | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes` | inbound   |

### Versioning Workflow {#versioning-workflow}

**ID**: `testing.testcoveragetarget.versioning-workflow`

**Type**: `testcoveragetarget`

Coverage target for change management: change proposals (create, decide, apply, reject, reopen, revert, land), approval policies, claims, gold decisions, change events and sync.

#### Attributes

| Name        | Value                                                             |
| ----------- | ----------------------------------------------------------------- |
| description | VersionControl bounded context versioning and changeset lifecycle |
| priority    | critical                                                          |
| targetType  | business-workflow                                                 |

#### Relationships

| Type        | Related Element                                                        | Predicate    | Direction |
| ----------- | ---------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `ux.view.datasets-view`                                                | `covers`     | outbound  |
| intra-layer | `testing.coveragegap.s3-sync-e2e-coverage`                             | `references` | inbound   |
| intra-layer | `testing.testcoveragemodel.context-studio-backend-test-coverage-model` | `composes`   | inbound   |

### Wide Diff Overlay {#wide-diff-overlay}

**ID**: `testing.testcoveragetarget.wide-diff-overlay`

**Type**: `testcoveragetarget`

The wide side-by-side diff: opening from the row or W, field tabs and arrows, J/K following, Esc/Back returning focus, &diff= in the URL, sentence pairing and folded unchanged runs.

#### Attributes

| Name       | Value        |
| ---------- | ------------ |
| priority   | medium       |
| targetType | ui-component |

#### Relationships

| Type        | Related Element                                                     | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `ux.librarycomponent.side-by-side-diff`                             | `covers`   | outbound  |
| inter-layer | `ux.view.wide-diff-overlay`                                         | `covers`   | outbound  |
| intra-layer | `testing.testcoveragemodel.context-studio-ux-test-coverage-model`   | `composes` | inbound   |
| intra-layer | `testing.testcasesketch.esc-closes-the-wide-diff-and-returns-focus` | `composes` | outbound  |

---

Generated: 2026-12-08T02:40:50.259Z | Model Version: 0.1.0
