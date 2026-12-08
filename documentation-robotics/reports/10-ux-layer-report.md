# UX

[← Back to README](../README.md)

User interface components, screens, and user experience elements.

## Report Index

- [Layer Introduction](#layer-introduction)
- [Intra-Layer Relationships](#intra-layer-relationships)
- [Inter-Layer Dependencies](#inter-layer-dependencies)
- [Inter-Layer Relationships Table](#inter-layer-relationships-table)
- [Element Reference](#element-reference)

## Layer Introduction

| Metric                    | Count |
| ------------------------- | ----- |
| Elements                  | 307   |
| Intra-Layer Relationships | 524   |
| Inter-Layer Relationships | 450   |
| Inbound Relationships     | 108   |
| Outbound Relationships    | 342   |

**Cross-Layer References**:

- **Upstream layers**: [APM](./12-apm-layer-report.md), [Navigation](./11-navigation-layer-report.md), [Testing](./13-testing-layer-report.md)
- **Downstream layers**: [API](./07-api-layer-report.md), [Business](./02-business-layer-report.md), [Data Model](./08-data-model-layer-report.md), [Motivation](./01-motivation-layer-report.md), [Product](./03-product-layer-report.md), [Security](./04-security-layer-report.md), [Technology](./06-technology-layer-report.md)

## Intra-Layer Relationships

*This layer has >30 elements. Summary table shown instead of diagram.*

| Element                                             | Type                | Relationships |
| --------------------------------------------------- | ------------------- | ------------- |
| `ux.actioncomponent.accept-with-another-title`      | `actioncomponent`   | 1             |
| `ux.actioncomponent.agree-with-my-reason`           | `actioncomponent`   | 2             |
| `ux.actioncomponent.bulk-select`                    | `actioncomponent`   | 3             |
| `ux.actioncomponent.gold-mark-correct`              | `actioncomponent`   | 2             |
| `ux.actioncomponent.not-an-element-button`          | `actioncomponent`   | 1             |
| `ux.actioncomponent.proposal-short-id`              | `actioncomponent`   | 1             |
| `ux.actioncomponent.reject-reason-picker`           | `actioncomponent`   | 2             |
| `ux.actioncomponent.reverse-relationship-button`    | `actioncomponent`   | 1             |
| `ux.actioncomponent.revert-control`                 | `actioncomponent`   | 4             |
| `ux.actioncomponent.review-focus-enter`             | `actioncomponent`   | 1             |
| `ux.actioncomponent.review-focus-toggle`            | `actioncomponent`   | 1             |
| `ux.actioncomponent.use-possible-duplicate`         | `actioncomponent`   | 1             |
| `ux.actioncomponent.wide-diff-button`               | `actioncomponent`   | 3             |
| `ux.componentinstance.list-rail`                    | `componentinstance` | 3             |
| `ux.componentinstance.merge-change`                 | `componentinstance` | 1             |
| `ux.componentinstance.proposal-rationale`           | `componentinstance` | 1             |
| `ux.componentinstance.source-rail`                  | `componentinstance` | 3             |
| `ux.componentinstance.wide-field-diff`              | `componentinstance` | 2             |
| `ux.dataconfig.pane-rail-preference`                | `dataconfig`        | 3             |
| `ux.dataconfig.use-accept-rest`                     | `dataconfig`        | 1             |
| `ux.dataconfig.use-add-class-to-individual`         | `dataconfig`        | 1             |
| `ux.dataconfig.use-add-proposal-individual`         | `dataconfig`        | 1             |
| `ux.dataconfig.use-add-source`                      | `dataconfig`        | 1             |
| `ux.dataconfig.use-advocate-hit-rates`              | `dataconfig`        | 1             |
| `ux.dataconfig.use-advocates`                       | `dataconfig`        | 2             |
| `ux.dataconfig.use-agree-with-claim`                | `dataconfig`        | 2             |
| `ux.dataconfig.use-all-change-proposals`            | `dataconfig`        | 1             |
| `ux.dataconfig.use-amend-change-proposal`           | `dataconfig`        | 3             |
| `ux.dataconfig.use-apply-change-proposal`           | `dataconfig`        | 3             |
| `ux.dataconfig.use-apply-run`                       | `dataconfig`        | 6             |
| `ux.dataconfig.use-ask-advocates`                   | `dataconfig`        | 1             |
| `ux.dataconfig.use-attribute-definitions-by-ids`    | `dataconfig`        | 5             |
| `ux.dataconfig.use-build-graph`                     | `dataconfig`        | 1             |
| `ux.dataconfig.use-cancel-extraction-run`           | `dataconfig`        | 1             |
| `ux.dataconfig.use-change-proposal`                 | `dataconfig`        | 7             |
| `ux.dataconfig.use-change-proposals`                | `dataconfig`        | 8             |
| `ux.dataconfig.use-changes`                         | `dataconfig`        | 2             |
| `ux.dataconfig.use-chat-session`                    | `dataconfig`        | 1             |
| `ux.dataconfig.use-chat-status`                     | `dataconfig`        | 2             |
| `ux.dataconfig.use-claim`                           | `dataconfig`        | 1             |
| `ux.dataconfig.use-claim-categories`                | `dataconfig`        | 2             |
| `ux.dataconfig.use-claims`                          | `dataconfig`        | 1             |
| `ux.dataconfig.use-class`                           | `dataconfig`        | 4             |
| `ux.dataconfig.use-class-attribute-definitions`     | `dataconfig`        | 1             |
| `ux.dataconfig.use-class-counts`                    | `dataconfig`        | 3             |
| `ux.dataconfig.use-class-counts-by-scheme`          | `dataconfig`        | 2             |
| `ux.dataconfig.use-class-search`                    | `dataconfig`        | 7             |
| `ux.dataconfig.use-classes`                         | `dataconfig`        | 8             |
| `ux.dataconfig.use-classes-by-ids`                  | `dataconfig`        | 16            |
| `ux.dataconfig.use-clear-claim-verdict`             | `dataconfig`        | 1             |
| `ux.dataconfig.use-config`                          | `dataconfig`        | 4             |
| `ux.dataconfig.use-create-advocate`                 | `dataconfig`        | 1             |
| `ux.dataconfig.use-create-change-proposal`          | `dataconfig`        | 2             |
| `ux.dataconfig.use-create-class`                    | `dataconfig`        | 2             |
| `ux.dataconfig.use-create-configuration`            | `dataconfig`        | 1             |
| `ux.dataconfig.use-create-dataset`                  | `dataconfig`        | 1             |
| `ux.dataconfig.use-create-grounding-workflow`       | `dataconfig`        | 1             |
| `ux.dataconfig.use-create-individual`               | `dataconfig`        | 2             |
| `ux.dataconfig.use-create-property`                 | `dataconfig`        | 2             |
| `ux.dataconfig.use-create-relationship`             | `dataconfig`        | 2             |
| `ux.dataconfig.use-create-scheme`                   | `dataconfig`        | 2             |
| `ux.dataconfig.use-create-taxonomy`                 | `dataconfig`        | 2             |
| `ux.dataconfig.use-datasets`                        | `dataconfig`        | 16            |
| `ux.dataconfig.use-decide-pair`                     | `dataconfig`        | 1             |
| `ux.dataconfig.use-delete-attribute-definition`     | `dataconfig`        | 1             |
| `ux.dataconfig.use-delete-class`                    | `dataconfig`        | 2             |
| `ux.dataconfig.use-delete-configuration`            | `dataconfig`        | 1             |
| `ux.dataconfig.use-delete-dataset`                  | `dataconfig`        | 1             |
| `ux.dataconfig.use-delete-grounding-workflow`       | `dataconfig`        | 2             |
| `ux.dataconfig.use-delete-individual`               | `dataconfig`        | 2             |
| `ux.dataconfig.use-delete-property`                 | `dataconfig`        | 2             |
| `ux.dataconfig.use-delete-relationship`             | `dataconfig`        | 2             |
| `ux.dataconfig.use-delete-scheme`                   | `dataconfig`        | 2             |
| `ux.dataconfig.use-delete-taxonomy`                 | `dataconfig`        | 2             |
| `ux.dataconfig.use-demo-datasets`                   | `dataconfig`        | 1             |
| `ux.dataconfig.use-dr-spec-drift`                   | `dataconfig`        | 1             |
| `ux.dataconfig.use-edge-attributes`                 | `dataconfig`        | 1             |
| `ux.dataconfig.use-enqueue-batch-runs`              | `dataconfig`        | 1             |
| `ux.dataconfig.use-entities-by-id`                  | `dataconfig`        | 6             |
| `ux.dataconfig.use-entity-counts`                   | `dataconfig`        | 6             |
| `ux.dataconfig.use-entity-sources`                  | `dataconfig`        | 3             |
| `ux.dataconfig.use-entity-type-query`               | `dataconfig`        | 6             |
| `ux.dataconfig.use-export-bundle`                   | `dataconfig`        | 1             |
| `ux.dataconfig.use-export-claims`                   | `dataconfig`        | 1             |
| `ux.dataconfig.use-export-gold`                     | `dataconfig`        | 1             |
| `ux.dataconfig.use-export-proposal-decisions`       | `dataconfig`        | 1             |
| `ux.dataconfig.use-extract-source`                  | `dataconfig`        | 1             |
| `ux.dataconfig.use-extraction-run`                  | `dataconfig`        | 2             |
| `ux.dataconfig.use-graph-metrics`                   | `dataconfig`        | 1             |
| `ux.dataconfig.use-graph-view`                      | `dataconfig`        | 1             |
| `ux.dataconfig.use-grounding-workflow`              | `dataconfig`        | 1             |
| `ux.dataconfig.use-grounding-workflow-runs`         | `dataconfig`        | 1             |
| `ux.dataconfig.use-grounding-workflows`             | `dataconfig`        | 1             |
| `ux.dataconfig.use-health`                          | `dataconfig`        | 4             |
| `ux.dataconfig.use-individual`                      | `dataconfig`        | 2             |
| `ux.dataconfig.use-individual-inherited-properties` | `dataconfig`        | 1             |
| `ux.dataconfig.use-individual-search`               | `dataconfig`        | 1             |
| `ux.dataconfig.use-individuals`                     | `dataconfig`        | 8             |
| `ux.dataconfig.use-individuals-by-ids`              | `dataconfig`        | 5             |
| `ux.dataconfig.use-individuals-in-classes`          | `dataconfig`        | 1             |
| `ux.dataconfig.use-inspector-model`                 | `dataconfig`        | 5             |
| `ux.dataconfig.use-litmus-tests`                    | `dataconfig`        | 1             |
| `ux.dataconfig.use-litmus-tests-by-ids`             | `dataconfig`        | 1             |
| `ux.dataconfig.use-load-demo-dataset`               | `dataconfig`        | 1             |
| `ux.dataconfig.use-mapping`                         | `dataconfig`        | 3             |
| `ux.dataconfig.use-mapping-check`                   | `dataconfig`        | 1             |
| `ux.dataconfig.use-mapping-choices`                 | `dataconfig`        | 1             |
| `ux.dataconfig.use-mapping-rules-at-risk`           | `dataconfig`        | 1             |
| `ux.dataconfig.use-mapping-uses`                    | `dataconfig`        | 3             |
| `ux.dataconfig.use-mappings`                        | `dataconfig`        | 1             |
| `ux.dataconfig.use-mcp-connection`                  | `dataconfig`        | 1             |
| `ux.dataconfig.use-measure-litmus-test`             | `dataconfig`        | 1             |
| `ux.dataconfig.use-move-class`                      | `dataconfig`        | 2             |
| `ux.dataconfig.use-move-scheme`                     | `dataconfig`        | 1             |
| `ux.dataconfig.use-panel`                           | `dataconfig`        | 1             |
| `ux.dataconfig.use-parameter-bounds`                | `dataconfig`        | 1             |
| `ux.dataconfig.use-pipeline-candidates`             | `dataconfig`        | 5             |
| `ux.dataconfig.use-pipeline-configurations`         | `dataconfig`        | 8             |
| `ux.dataconfig.use-pipeline-implementations`        | `dataconfig`        | 8             |
| `ux.dataconfig.use-pipeline-run`                    | `dataconfig`        | 6             |
| `ux.dataconfig.use-pipeline-run-change-events`      | `dataconfig`        | 1             |
| `ux.dataconfig.use-pipeline-runs`                   | `dataconfig`        | 1             |
| `ux.dataconfig.use-pipeline-types`                  | `dataconfig`        | 2             |
| `ux.dataconfig.use-predicates-by-ids`               | `dataconfig`        | 5             |
| `ux.dataconfig.use-preview-change-proposal`         | `dataconfig`        | 1             |
| `ux.dataconfig.use-properties`                      | `dataconfig`        | 6             |
| `ux.dataconfig.use-properties-by-ids`               | `dataconfig`        | 12            |
| `ux.dataconfig.use-proposal-comparison`             | `dataconfig`        | 1             |
| `ux.dataconfig.use-proposal-decisions`              | `dataconfig`        | 1             |
| `ux.dataconfig.use-proposal-opinions`               | `dataconfig`        | 1             |
| `ux.dataconfig.use-propose-reversal`                | `dataconfig`        | 1             |
| `ux.dataconfig.use-propose-review-why`              | `dataconfig`        | 2             |
| `ux.dataconfig.use-propose-rule-fixes`              | `dataconfig`        | 1             |
| `ux.dataconfig.use-publish-diff-stats`              | `dataconfig`        | 1             |
| `ux.dataconfig.use-publish-taxonomy`                | `dataconfig`        | 1             |
| `ux.dataconfig.use-pull-sync`                       | `dataconfig`        | 1             |
| `ux.dataconfig.use-push-sync`                       | `dataconfig`        | 1             |
| `ux.dataconfig.use-reference-status`                | `dataconfig`        | 4             |
| `ux.dataconfig.use-registered-models`               | `dataconfig`        | 1             |
| `ux.dataconfig.use-reject-change-proposal`          | `dataconfig`        | 3             |
| `ux.dataconfig.use-relationships`                   | `dataconfig`        | 4             |
| `ux.dataconfig.use-relationships-by-ids`            | `dataconfig`        | 5             |
| `ux.dataconfig.use-relationships-touching`          | `dataconfig`        | 1             |
| `ux.dataconfig.use-remove-class-from-individual`    | `dataconfig`        | 1             |
| `ux.dataconfig.use-remove-source`                   | `dataconfig`        | 1             |
| `ux.dataconfig.use-reopen-proposal-operations`      | `dataconfig`        | 1             |
| `ux.dataconfig.use-reorder-individual-classes`      | `dataconfig`        | 1             |
| `ux.dataconfig.use-retire-advocate`                 | `dataconfig`        | 1             |
| `ux.dataconfig.use-revert-change-proposal`          | `dataconfig`        | 2             |
| `ux.dataconfig.use-revert-preview`                  | `dataconfig`        | 1             |
| `ux.dataconfig.use-revert-run`                      | `dataconfig`        | 1             |
| `ux.dataconfig.use-review-value`                    | `dataconfig`        | 1             |
| `ux.dataconfig.use-run-grounding-workflow`          | `dataconfig`        | 2             |
| `ux.dataconfig.use-run-pipeline`                    | `dataconfig`        | 5             |
| `ux.dataconfig.use-run-wizard`                      | `dataconfig`        | 5             |
| `ux.dataconfig.use-scheme`                          | `dataconfig`        | 3             |
| `ux.dataconfig.use-scheme-counts`                   | `dataconfig`        | 2             |
| `ux.dataconfig.use-scheme-counts-for-taxonomies`    | `dataconfig`        | 1             |
| `ux.dataconfig.use-schemes`                         | `dataconfig`        | 12            |
| `ux.dataconfig.use-schemes-by-ids`                  | `dataconfig`        | 7             |
| `ux.dataconfig.use-seats-by-advocate`               | `dataconfig`        | 1             |
| `ux.dataconfig.use-set-claim-verdict`               | `dataconfig`        | 1             |
| `ux.dataconfig.use-set-panel`                       | `dataconfig`        | 1             |
| `ux.dataconfig.use-set-property-relevance`          | `dataconfig`        | 1             |
| `ux.dataconfig.use-shortest-path`                   | `dataconfig`        | 1             |
| `ux.dataconfig.use-source`                          | `dataconfig`        | 4             |
| `ux.dataconfig.use-source-text`                     | `dataconfig`        | 2             |
| `ux.dataconfig.use-sources`                         | `dataconfig`        | 1             |
| `ux.dataconfig.use-sources-by-ids`                  | `dataconfig`        | 2             |
| `ux.dataconfig.use-sparql-query`                    | `dataconfig`        | 1             |
| `ux.dataconfig.use-start-from-scratch-review`       | `dataconfig`        | 1             |
| `ux.dataconfig.use-stats-trends`                    | `dataconfig`        | 1             |
| `ux.dataconfig.use-sync-status`                     | `dataconfig`        | 2             |
| `ux.dataconfig.use-taxonomies`                      | `dataconfig`        | 13            |
| `ux.dataconfig.use-taxonomies-by-ids`               | `dataconfig`        | 5             |
| `ux.dataconfig.use-taxonomy`                        | `dataconfig`        | 7             |
| `ux.dataconfig.use-taxonomy-classes`                | `dataconfig`        | 2             |
| `ux.dataconfig.use-taxonomy-predicates`             | `dataconfig`        | 2             |
| `ux.dataconfig.use-update-advocate`                 | `dataconfig`        | 1             |
| `ux.dataconfig.use-update-attribute-definition`     | `dataconfig`        | 1             |
| `ux.dataconfig.use-update-class`                    | `dataconfig`        | 2             |
| `ux.dataconfig.use-update-config`                   | `dataconfig`        | 1             |
| `ux.dataconfig.use-update-configuration`            | `dataconfig`        | 1             |
| `ux.dataconfig.use-update-grounding-workflow`       | `dataconfig`        | 1             |
| `ux.dataconfig.use-update-individual`               | `dataconfig`        | 1             |
| `ux.dataconfig.use-update-property`                 | `dataconfig`        | 1             |
| `ux.dataconfig.use-update-scheme`                   | `dataconfig`        | 2             |
| `ux.dataconfig.use-update-taxonomy`                 | `dataconfig`        | 2             |
| `ux.experiencestate.entity-crud-state`              | `experiencestate`   | 1             |
| `ux.librarycomponent.app-ui-primitives`             | `librarycomponent`  | 7             |
| `ux.librarycomponent.editable-field`                | `librarycomponent`  | 1             |
| `ux.librarycomponent.empty-state`                   | `librarycomponent`  | 1             |
| `ux.librarycomponent.error-banner`                  | `librarycomponent`  | 1             |
| `ux.librarycomponent.error-boundary`                | `librarycomponent`  | 1             |
| `ux.librarycomponent.inline-inspector`              | `librarycomponent`  | 1             |
| `ux.librarycomponent.pane-rail`                     | `librarycomponent`  | 3             |
| `ux.librarycomponent.side-by-side-diff`             | `librarycomponent`  | 2             |
| `ux.librarycomponent.toast`                         | `librarycomponent`  | 1             |
| `ux.librarycomponent.type-to-confirm-dialog`        | `librarycomponent`  | 1             |
| `ux.statepattern.crud-entity-pattern`               | `statepattern`      | 1             |
| `ux.subview.add-source-panel`                       | `subview`           | 2             |
| `ux.subview.advocate-inspector`                     | `subview`           | 2             |
| `ux.subview.advocate-panel`                         | `subview`           | 3             |
| `ux.subview.attribute-removals`                     | `subview`           | 4             |
| `ux.subview.blocked-change-fixes`                   | `subview`           | 5             |
| `ux.subview.capture-why`                            | `subview`           | 2             |
| `ux.subview.change-history-list`                    | `subview`           | 2             |
| `ux.subview.chat-panel`                             | `subview`           | 5             |
| `ux.subview.claim-inspector`                        | `subview`           | 8             |
| `ux.subview.connection-refinement-review`           | `subview`           | 1             |
| `ux.subview.connection-refinement-wizard`           | `subview`           | 7             |
| `ux.subview.definition-refinement-review`           | `subview`           | 1             |
| `ux.subview.definition-refinement-wizard`           | `subview`           | 7             |
| `ux.subview.entity-navigator`                       | `subview`           | 15            |
| `ux.subview.export-gold-button`                     | `subview`           | 2             |
| `ux.subview.extract-run-panel`                      | `subview`           | 2             |
| `ux.subview.graph-canvas`                           | `subview`           | 1             |
| `ux.subview.graph-node-inspector`                   | `subview`           | 1             |
| `ux.subview.grounding-review`                       | `subview`           | 1             |
| `ux.subview.hierarchy-tree`                         | `subview`           | 8             |
| `ux.subview.in-use-resolver`                        | `subview`           | 1             |
| `ux.subview.individual-extraction-wizard`           | `subview`           | 7             |
| `ux.subview.litmus-advice`                          | `subview`           | 1             |
| `ux.subview.litmus-operation`                       | `subview`           | 2             |
| `ux.subview.litmus-tests-panel`                     | `subview`           | 4             |
| `ux.subview.llm-key-banner`                         | `subview`           | 2             |
| `ux.subview.mapping-apply-failure`                  | `subview`           | 2             |
| `ux.subview.mapping-rule-editor`                    | `subview`           | 2             |
| `ux.subview.mapping-rule-line`                      | `subview`           | 2             |
| `ux.subview.mapping-rules`                          | `subview`           | 1             |
| `ux.subview.mapping-used-by`                        | `subview`           | 3             |
| `ux.subview.mcp-connection-panel`                   | `subview`           | 2             |
| `ux.subview.metrics-panel`                          | `subview`           | 2             |
| `ux.subview.operation-rule`                         | `subview`           | 2             |
| `ux.subview.opinion-chips`                          | `subview`           | 0             |
| `ux.subview.opinion-list`                           | `subview`           | 0             |
| `ux.subview.path-finder`                            | `subview`           | 3             |
| `ux.subview.proposal-id-resolver`                   | `subview`           | 2             |
| `ux.subview.review-elements-pane`                   | `subview`           | 3             |
| `ux.subview.review-inspector`                       | `subview`           | 13            |
| `ux.subview.schema-extraction-wizard`               | `subview`           | 6             |
| `ux.subview.schema-grounding-wizard`                | `subview`           | 8             |
| `ux.subview.sparql-editor`                          | `subview`           | 2             |
| `ux.subview.status-bar-sync`                        | `subview`           | 2             |
| `ux.subview.sync-status`                            | `subview`           | 5             |
| `ux.subview.taxonomy-panel-editor`                  | `subview`           | 4             |
| `ux.uxapplication.context-studio-spa`               | `uxapplication`     | 1             |
| `ux.uxlibrary.heimdall-ui-library`                  | `uxlibrary`         | 3             |
| `ux.uxspec.ontology-editor-ux-spec`                 | `uxspec`            | 2             |
| `ux.view.advocate-form-modal`                       | `view`              | 3             |
| `ux.view.advocates-view`                            | `view`              | 5             |
| `ux.view.app-shell-view`                            | `view`              | 11            |
| `ux.view.batch-detail-view`                         | `view`              | 0             |
| `ux.view.benchmark-gold-view`                       | `view`              | 1             |
| `ux.view.cascade-delete-dialog`                     | `view`              | 0             |
| `ux.view.claims-view`                               | `view`              | 12            |
| `ux.view.class-detail-view`                         | `view`              | 23            |
| `ux.view.class-drawer`                              | `view`              | 18            |
| `ux.view.classes-view`                              | `view`              | 7             |
| `ux.view.command-palette`                           | `view`              | 0             |
| `ux.view.concept-scheme-detail-view`                | `view`              | 8             |
| `ux.view.concept-schemes-index-view`                | `view`              | 6             |
| `ux.view.concept-schemes-view`                      | `view`              | 0             |
| `ux.view.contact-sheet-view`                        | `view`              | 0             |
| `ux.view.create-dataset-modal`                      | `view`              | 1             |
| `ux.view.create-drawer`                             | `view`              | 17            |
| `ux.view.dashboard-view`                            | `view`              | 9             |
| `ux.view.datasets-view`                             | `view`              | 3             |
| `ux.view.delete-dataset-dialog`                     | `view`              | 0             |
| `ux.view.dr-spec-drift-dialog`                      | `view`              | 1             |
| `ux.view.extract-source-view`                       | `view`              | 10            |
| `ux.view.graph-view`                                | `view`              | 9             |
| `ux.view.grounding-workflow-drawer`                 | `view`              | 5             |
| `ux.view.grounding-workflows-view`                  | `view`              | 7             |
| `ux.view.individual-detail-view`                    | `view`              | 12            |
| `ux.view.individual-drawer`                         | `view`              | 13            |
| `ux.view.individuals-view`                          | `view`              | 5             |
| `ux.view.mapping-detail-view`                       | `view`              | 6             |
| `ux.view.pipeline-runs-view`                        | `view`              | 3             |
| `ux.view.pipelines-view`                            | `view`              | 9             |
| `ux.view.properties-view`                           | `view`              | 4             |
| `ux.view.property-drawer`                           | `view`              | 21            |
| `ux.view.proposal-compare-view`                     | `view`              | 9             |
| `ux.view.proposal-detail-view`                      | `view`              | 56            |
| `ux.view.proposals-view`                            | `view`              | 3             |
| `ux.view.propose-delete-drawer`                     | `view`              | 3             |
| `ux.view.propose-mapping-change-drawer`             | `view`              | 5             |
| `ux.view.propose-reversal-dialog`                   | `view`              | 2             |
| `ux.view.reference-source-drawer`                   | `view`              | 1             |
| `ux.view.reference-sources-view`                    | `view`              | 1             |
| `ux.view.relationship-drawer`                       | `view`              | 7             |
| `ux.view.relationships-view`                        | `view`              | 7             |
| `ux.view.retire-advocate-dialog`                    | `view`              | 0             |
| `ux.view.revert-proposal-dialog`                    | `view`              | 3             |
| `ux.view.review-value-view`                         | `view`              | 1             |
| `ux.view.run-detail-drawer`                         | `view`              | 7             |
| `ux.view.run-wizard-view`                           | `view`              | 5             |
| `ux.view.scheme-drawer`                             | `view`              | 8             |
| `ux.view.settings-view`                             | `view`              | 4             |
| `ux.view.sources-view`                              | `view`              | 6             |
| `ux.view.taxonomies-view`                           | `view`              | 4             |
| `ux.view.taxonomy-detail-view`                      | `view`              | 19            |
| `ux.view.taxonomy-drawer`                           | `view`              | 9             |
| `ux.view.taxonomy-publish-dialog`                   | `view`              | 2             |
| `ux.view.versioning-view`                           | `view`              | 2             |
| `ux.view.welcome-view`                              | `view`              | 1             |
| `ux.view.wide-diff-overlay`                         | `view`              | 3             |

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
  apm --> ux
  navigation --> ux
  testing --> ux
  ux --> api
  ux --> business
  ux --> data_model
  ux --> motivation
  ux --> product
  ux --> security
  ux --> technology
  class ux current
```

## Inter-Layer Relationships Table

| Relationship ID                                         | Source Node                                                                            | Dest Node                                                                    | Dest Layer   | Predicate    | Cardinality  | Strength |
| ------------------------------------------------------- | -------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- | ------------ | ------------ | ------------ | -------- |
| `apm.span.monitors.ux.view`                             | `apm.span.api-request-span`                                                            | `ux.view.pipelines-view`                                                     | `ux`         | `monitors`   | many-to-many | medium   |
| `apm.span.monitors.ux.view`                             | `apm.span.browser-http-client-span`                                                    | `ux.view.app-shell-view`                                                     | `ux`         | `monitors`   | many-to-many | medium   |
| `apm.span.monitors.ux.view`                             | `apm.span.browser-navigation-span`                                                     | `ux.view.app-shell-view`                                                     | `ux`         | `monitors`   | many-to-many | medium   |
| `apm.span.monitors.ux.view`                             | `apm.span.database-query-span`                                                         | `ux.view.datasets-view`                                                      | `ux`         | `monitors`   | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.advocates-route`                                                     | `ux.view.advocates-view`                                                     | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.app-shell-route`                                                     | `ux.view.app-shell-view`                                                     | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.batch-detail-route`                                                  | `ux.view.batch-detail-view`                                                  | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.benchmark-gold-route`                                                | `ux.view.benchmark-gold-view`                                                | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.claims-route`                                                        | `ux.view.claims-view`                                                        | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.class-detail-route`                                                  | `ux.view.class-detail-view`                                                  | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.classes-route`                                                       | `ux.view.classes-view`                                                       | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.concept-scheme-detail-route`                                         | `ux.view.concept-scheme-detail-view`                                         | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.concept-schemes-index-route`                                         | `ux.view.concept-schemes-index-view`                                         | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.concept-schemes-route`                                               | `ux.view.concept-schemes-view`                                               | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.contact-sheet-route`                                                 | `ux.view.contact-sheet-view`                                                 | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.dashboard-route`                                                     | `ux.view.dashboard-view`                                                     | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.datasets-route`                                                      | `ux.view.datasets-view`                                                      | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.extract-source-route`                                                | `ux.view.extract-source-view`                                                | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.graph-route`                                                         | `ux.view.graph-view`                                                         | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.grounding-workflows-route`                                           | `ux.view.grounding-workflows-view`                                           | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.individual-detail-route`                                             | `ux.view.individual-detail-view`                                             | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.individuals-route`                                                   | `ux.view.individuals-view`                                                   | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.mapping-detail-route`                                                | `ux.view.mapping-detail-view`                                                | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.pipeline-runs-route`                                                 | `ux.view.pipeline-runs-view`                                                 | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.pipelines-route`                                                     | `ux.view.pipelines-view`                                                     | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.properties-route`                                                    | `ux.view.properties-view`                                                    | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.proposal-compare-route`                                              | `ux.view.proposal-compare-view`                                              | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.proposal-detail-route`                                               | `ux.view.proposal-detail-view`                                               | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.proposals-route`                                                     | `ux.view.proposals-view`                                                     | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.reference-sources-route`                                             | `ux.view.reference-sources-view`                                             | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.relationships-route`                                                 | `ux.view.relationships-view`                                                 | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.review-value-route`                                                  | `ux.view.review-value-view`                                                  | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.run-wizard-route`                                                    | `ux.view.run-wizard-view`                                                    | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.settings-route`                                                      | `ux.view.settings-view`                                                      | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.sources-route`                                                       | `ux.view.sources-view`                                                       | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.taxonomies-route`                                                    | `ux.view.taxonomies-view`                                                    | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.taxonomy-detail-route`                                               | `ux.view.taxonomy-detail-view`                                               | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.versioning-route`                                                    | `ux.view.versioning-view`                                                    | `ux`         | `maps-to`    | many-to-many | medium   |
| `navigation.route.maps-to.ux.view`                      | `navigation.route.welcome-route`                                                       | `ux.view.welcome-view`                                                       | `ux`         | `maps-to`    | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                  | `testing.testcasesketch.a-delete-leaves-the-deleted-entitys-queries-alone`             | `ux.view.class-drawer`                                                       | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                  | `testing.testcasesketch.a-delete-leaves-the-deleted-entitys-queries-alone`             | `ux.view.property-drawer`                                                    | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`               | `testing.testcasesketch.attribute-removal-lists-the-rules-it-would-break`              | `ux.subview.attribute-removals`                                              | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                  | `testing.testcasesketch.attribute-removal-lists-the-rules-it-would-break`              | `ux.view.propose-delete-drawer`                                              | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`               | `testing.testcasesketch.blocked-change-offers-rule-fixes-in-review`                    | `ux.subview.blocked-change-fixes`                                            | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.actioncomponent`       | `testing.testcasesketch.bulk-is-hidden-on-gold-checks`                                 | `ux.actioncomponent.bulk-select`                                             | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`               | `testing.testcasesketch.bulk-is-hidden-on-gold-checks`                                 | `ux.subview.review-elements-pane`                                            | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                  | `testing.testcasesketch.ctrlk-opens-and-closes-the-command-palette`                    | `ux.view.command-palette`                                                    | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                  | `testing.testcasesketch.delete-drawer-lists-the-rules-a-delete-would-break`            | `ux.view.propose-delete-drawer`                                              | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.actioncomponent`       | `testing.testcasesketch.end-search-finds-a-pending-element-and-reverse-swaps-the-ends` | `ux.actioncomponent.reverse-relationship-button`                             | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`               | `testing.testcasesketch.end-search-finds-a-pending-element-and-reverse-swaps-the-ends` | `ux.subview.review-inspector`                                                | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                  | `testing.testcasesketch.esc-closes-the-wide-diff-and-returns-focus`                    | `ux.view.wide-diff-overlay`                                                  | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`               | `testing.testcasesketch.fix-a-rule-before-removing-an-allowed-value`                   | `ux.subview.attribute-removals`                                              | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`               | `testing.testcasesketch.flag-a-rule-at-risk-on-the-mapping-page`                       | `ux.subview.mapping-rules`                                                   | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                  | `testing.testcasesketch.flag-a-rule-at-risk-on-the-mapping-page`                       | `ux.view.mapping-detail-view`                                                | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.actioncomponent`       | `testing.testcasesketch.focus-mode-covers-the-window-and-escape-leaves`                | `ux.actioncomponent.review-focus-toggle`                                     | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.librarycomponent`      | `testing.testcasesketch.folded-list-keeps-jk-and-ax-working`                           | `ux.librarycomponent.pane-rail`                                              | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.actioncomponent`       | `testing.testcasesketch.gold-marking-writes-one-apply-per-row`                         | `ux.actioncomponent.gold-mark-correct`                                       | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.actioncomponent`       | `testing.testcasesketch.landed-proposal-offers-the-reversal`                           | `ux.actioncomponent.revert-control`                                          | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`               | `testing.testcasesketch.litmus-operations-read-by-question-direction-and-snippet`      | `ux.subview.litmus-operation`                                                | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`               | `testing.testcasesketch.mapping-apply-failure-offers-its-fix-and-retry`                | `ux.subview.mapping-apply-failure`                                           | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.actioncomponent`       | `testing.testcasesketch.not-an-element-opens-the-reason-step`                          | `ux.actioncomponent.not-an-element-button`                                   | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`               | `testing.testcasesketch.not-an-element-opens-the-reason-step`                          | `ux.subview.review-inspector`                                                | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.actioncomponent`       | `testing.testcasesketch.proposal-list-searches-and-copies-short-ids`                   | `ux.actioncomponent.proposal-short-id`                                       | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                  | `testing.testcasesketch.proposal-list-searches-and-copies-short-ids`                   | `ux.view.proposals-view`                                                     | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`               | `testing.testcasesketch.rule-of-another-taxonomy-offers-a-proposal-there`              | `ux.subview.blocked-change-fixes`                                            | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`               | `testing.testcasesketch.short-id-route-opens-the-one-matching-proposal`                | `ux.subview.proposal-id-resolver`                                            | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.view`                  | `testing.testcasesketch.warn-when-the-proposal-already-changes-the-rule`               | `ux.view.propose-mapping-change-drawer`                                      | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcasesketch.tests.ux.subview`               | `testing.testcasesketch.why-proposes-from-the-inspector`                               | `ux.subview.capture-why`                                                     | `ux`         | `tests`      | many-to-many | medium   |
| `testing.testcoveragemodel.covers.ux.uxapplication`     | `testing.testcoveragemodel.context-studio-ux-test-coverage-model`                      | `ux.uxapplication.context-studio-spa`                                        | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.admin-health`                                              | `ux.view.settings-view`                                                      | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.advocates`                                                 | `ux.subview.advocate-panel`                                                  | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.advocates`                                                 | `ux.subview.opinion-chips`                                                   | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.advocates`                                                 | `ux.subview.opinion-list`                                                    | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.advocates`                                                 | `ux.subview.review-inspector`                                                | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.advocates`                                                 | `ux.subview.taxonomy-panel-editor`                                           | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.advocates`                                                 | `ux.view.advocates-view`                                                     | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.anchored-text-edits`                                       | `ux.subview.review-inspector`                                                | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.extraction-pipeline`                                       | `ux.view.pipelines-view`                                                     | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.graph-analysis`                                            | `ux.view.graph-view`                                                         | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.llm-pipeline-execution`                                    | `ux.view.pipeline-runs-view`                                                 | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.mapping-pages`                                             | `ux.subview.attribute-removals`                                              | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.mapping-pages`                                             | `ux.subview.mapping-rule-line`                                               | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.mapping-pages`                                             | `ux.subview.mapping-rules`                                                   | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.mapping-pages`                                             | `ux.subview.mapping-used-by`                                                 | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.mapping-pages`                                             | `ux.subview.operation-rule`                                                  | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.mapping-pages`                                             | `ux.view.mapping-detail-view`                                                | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.mapping-pages`                                             | `ux.view.propose-delete-drawer`                                              | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.mapping-pages`                                             | `ux.view.propose-mapping-change-drawer`                                      | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.one-review-page`                                           | `ux.subview.capture-why`                                                     | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.one-review-page`                                           | `ux.subview.review-elements-pane`                                            | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.one-review-page`                                           | `ux.subview.review-inspector`                                                | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.one-review-page`                                           | `ux.view.proposal-detail-view`                                               | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.librarycomponent` | `testing.testcoveragetarget.pane-rails`                                                | `ux.librarycomponent.pane-rail`                                              | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.pane-rails`                                                | `ux.view.proposal-detail-view`                                               | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.playwright-e2e-tests`                                      | `ux.view.classes-view`                                                       | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.playwright-e2e-tests`                                      | `ux.view.graph-view`                                                         | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.playwright-e2e-tests`                                      | `ux.view.proposals-view`                                                     | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.revert-and-reversal-ui`                                    | `ux.view.propose-reversal-dialog`                                            | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.revert-and-reversal-ui`                                    | `ux.view.revert-proposal-dialog`                                             | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.librarycomponent` | `testing.testcoveragetarget.ux-component-tests`                                        | `ux.librarycomponent.app-ui-primitives`                                      | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.subview`          | `testing.testcoveragetarget.ux-component-tests`                                        | `ux.subview.proposal-id-resolver`                                            | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.ux-component-tests`                                        | `ux.view.proposal-detail-view`                                               | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.ux-component-tests`                                        | `ux.view.run-detail-drawer`                                                  | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.ux-route-tests`                                            | `ux.view.dashboard-view`                                                     | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.ux-route-tests`                                            | `ux.view.individuals-view`                                                   | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.versioning-workflow`                                       | `ux.view.datasets-view`                                                      | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.librarycomponent` | `testing.testcoveragetarget.wide-diff-overlay`                                         | `ux.librarycomponent.side-by-side-diff`                                      | `ux`         | `covers`     | many-to-many | medium   |
| `testing.testcoveragetarget.covers.ux.view`             | `testing.testcoveragetarget.wide-diff-overlay`                                         | `ux.view.wide-diff-overlay`                                                  | `ux`         | `covers`     | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`   | `ux.actioncomponent.agree-with-my-reason`                                              | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`          | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.triggers.api.operation`             | `ux.actioncomponent.agree-with-my-reason`                                              | `api.operation.agree-with-claim`                                             | `api`        | `triggers`   | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`   | `ux.actioncomponent.bulk-select`                                                       | `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks` | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.triggers.api.operation`             | `ux.actioncomponent.bulk-select`                                                       | `api.operation.apply-proposal`                                               | `api`        | `triggers`   | many-to-many | medium   |
| `ux.actioncomponent.triggers.api.operation`             | `ux.actioncomponent.bulk-select`                                                       | `api.operation.reject-proposal`                                              | `api`        | `triggers`   | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`   | `ux.actioncomponent.gold-mark-correct`                                                 | `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each`     | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.triggers.api.operation`             | `ux.actioncomponent.gold-mark-correct`                                                 | `api.operation.apply-proposal`                                               | `api`        | `triggers`   | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`   | `ux.actioncomponent.proposal-short-id`                                                 | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`      | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`   | `ux.actioncomponent.reject-reason-picker`                                              | `motivation.requirement.reason-codes-for-every-reject`                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.triggers.api.operation`             | `ux.actioncomponent.reject-reason-picker`                                              | `api.operation.reject-proposal`                                              | `api`        | `triggers`   | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`   | `ux.actioncomponent.revert-control`                                                    | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`  | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.triggers.api.operation`             | `ux.actioncomponent.revert-control`                                                    | `api.operation.propose-reversal`                                             | `api`        | `triggers`   | many-to-many | medium   |
| `ux.actioncomponent.triggers.api.operation`             | `ux.actioncomponent.revert-control`                                                    | `api.operation.revert-proposal`                                              | `api`        | `triggers`   | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`   | `ux.actioncomponent.review-focus-toggle`                                               | `motivation.requirement.review-columns-go-full-screen-together`              | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`   | `ux.actioncomponent.wide-diff-button`                                                  | `motivation.requirement.wide-side-by-side-diff`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-accept-rest`                                                        | `api.requestbody.accept-rest-request`                                        | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-accept-rest`                                                        | `api.response.accept-rest-response`                                          | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-add-class-to-individual`                                            | `api.requestbody.individual-class-request`                                   | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-add-class-to-individual`                                            | `api.response.individual-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-add-proposal-individual`                                            | `api.requestbody.add-individual-request`                                     | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-add-proposal-individual`                                            | `api.response.change-proposal-response`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-add-source`                                                         | `api.requestbody.add-source-request`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-add-source`                                                         | `api.response.source-response`                                               | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.data-model.objectschema`         | `ux.dataconfig.use-advocate-hit-rates`                                                 | `data-model.objectschema.advocate-hit-rate`                                  | `data-model` | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-agree-with-claim`                                                   | `api.response.claim-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-all-change-proposals`                                               | `api.response.change-proposal-response`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-apply-change-proposal`                                              | `api.requestbody.change-proposal-apply-request`                              | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-apply-change-proposal`                                              | `api.response.change-proposal-response`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-apply-run`                                                          | `api.requestbody.apply-run-request`                                          | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-apply-run`                                                          | `api.response.apply-run-response`                                            | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-attribute-definitions-by-ids`                                       | `api.response.attribute-definition-response`                                 | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-build-graph`                                                        | `api.response.knowledge-graph-response`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-cancel-extraction-run`                                              | `api.response.pipeline-run-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-change-proposal`                                                    | `api.response.change-proposal-response`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-change-proposals`                                                   | `api.response.change-proposal-response`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-changes`                                                            | `api.response.change-history-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-chat-session`                                                       | `api.response.chat-status-response`                                          | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-chat-session`                                                       | `api.response.conversation-detail-response`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-chat-session`                                                       | `api.response.conversation-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-chat-status`                                                        | `api.response.chat-status-response`                                          | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-claim-categories`                                                   | `api.response.claim-categories-response`                                     | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-claim`                                                              | `api.response.claim-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-claims`                                                             | `api.response.claim-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-class-attribute-definitions`                                        | `api.response.attribute-definition-response`                                 | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-class-counts-by-scheme`                                             | `api.response.class-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-class-counts`                                                       | `api.response.class-counts-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-class`                                                              | `api.response.class-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-class-search`                                                       | `api.response.class-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-classes-by-ids`                                                     | `api.response.class-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-classes`                                                            | `api.response.class-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-clear-claim-verdict`                                                | `api.response.claim-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-config`                                                             | `api.response.app-configuration-response`                                    | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-create-class`                                                       | `api.requestbody.class-create-request`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-create-class`                                                       | `api.response.class-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-create-configuration`                                               | `api.requestbody.pipeline-configuration-create-request`                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-create-configuration`                                               | `api.response.pipeline-configuration-response`                               | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-create-dataset`                                                     | `api.requestbody.dataset-create-request`                                     | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-create-dataset`                                                     | `api.response.dataset-response`                                              | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-create-grounding-workflow`                                          | `api.requestbody.grounding-workflow-create`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-create-grounding-workflow`                                          | `api.response.grounding-workflow-response`                                   | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-create-individual`                                                  | `api.requestbody.individual-create-request`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-create-individual`                                                  | `api.response.individual-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-create-property`                                                    | `api.requestbody.property-definition-create-request`                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-create-property`                                                    | `api.response.property-definition-response`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-create-relationship`                                                | `api.requestbody.relationship-create-request`                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-create-relationship`                                                | `api.response.relationship-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-create-scheme`                                                      | `api.requestbody.concept-scheme-create-request`                              | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-create-scheme`                                                      | `api.response.concept-scheme-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-create-taxonomy`                                                    | `api.requestbody.taxonomy-create-request`                                    | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-create-taxonomy`                                                    | `api.response.taxonomy-response`                                             | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-datasets`                                                           | `api.response.dataset-response`                                              | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-decide-pair`                                                        | `api.requestbody.pair-decision-request`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-decide-pair`                                                        | `api.response.pair-decision-response`                                        | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-delete-dataset`                                                     | `api.response.dataset-deletion-response`                                     | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-demo-datasets`                                                      | `api.response.demo-dataset-descriptor-response`                              | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-dr-spec-drift`                                                      | `api.requestbody.dr-spec-drift-request`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-dr-spec-drift`                                                      | `api.response.drift-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-edge-attributes`                                                    | `api.response.attribute-definition-response`                                 | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-enqueue-batch-runs`                                                 | `api.requestbody.enqueue-batch-runs-request`                                 | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-enqueue-batch-runs`                                                 | `api.response.enqueue-batch-runs-response`                                   | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entities-by-id`                                                     | `api.response.class-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entities-by-id`                                                     | `api.response.concept-scheme-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entities-by-id`                                                     | `api.response.individual-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entities-by-id`                                                     | `api.response.property-definition-response`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entities-by-id`                                                     | `api.response.taxonomy-response`                                             | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entity-counts`                                                      | `api.response.class-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entity-counts`                                                      | `api.response.concept-scheme-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entity-counts`                                                      | `api.response.individual-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entity-counts`                                                      | `api.response.property-definition-response`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entity-counts`                                                      | `api.response.relationship-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entity-counts`                                                      | `api.response.taxonomy-response`                                             | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entity-sources`                                                     | `api.response.entity-source-response`                                        | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entity-type-query`                                                  | `api.response.class-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entity-type-query`                                                  | `api.response.concept-scheme-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entity-type-query`                                                  | `api.response.individual-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entity-type-query`                                                  | `api.response.property-definition-response`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-entity-type-query`                                                  | `api.response.taxonomy-response`                                             | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-export-gold`                                                        | `api.response.gold-decision-response`                                        | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-export-proposal-decisions`                                          | `api.response.dr-decision-response`                                          | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-extract-source`                                                     | `api.requestbody.source-extract-request`                                     | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-extract-source`                                                     | `api.response.source-extract-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-extraction-run`                                                     | `api.response.pipeline-run-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-graph-metrics`                                                      | `api.response.graph-metrics-response`                                        | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-graph-view`                                                         | `api.response.graph-view-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-grounding-workflow`                                                 | `api.response.grounding-workflow-response`                                   | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-grounding-workflow-runs`                                            | `api.response.workflow-run-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-grounding-workflows`                                                | `api.response.grounding-workflow-response`                                   | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-health`                                                             | `api.response.system-health-response`                                        | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-individual-inherited-properties`                                    | `api.response.data-property-value-response`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-individual`                                                         | `api.response.individual-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-individual-search`                                                  | `api.response.individual-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-individuals-by-ids`                                                 | `api.response.individual-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-individuals-in-classes`                                             | `api.response.individual-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-individuals`                                                        | `api.response.individual-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-inspector-model`                                                    | `api.response.change-proposal-response`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-load-demo-dataset`                                                  | `api.response.demo-dataset-load-response`                                    | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-mcp-connection`                                                     | `api.response.mcp-connection-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-move-class`                                                         | `api.requestbody.class-move-request`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-move-class`                                                         | `api.response.class-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-move-scheme`                                                        | `api.requestbody.concept-scheme-update-request`                              | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-move-scheme`                                                        | `api.response.concept-scheme-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-pipeline-candidates`                                                | `api.response.candidate-item`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-pipeline-configurations`                                            | `api.response.pipeline-configuration-response`                               | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-pipeline-implementations`                                           | `api.response.implementation-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-pipeline-run-change-events`                                         | `api.response.versioning-change-event-response`                              | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-pipeline-run`                                                       | `api.response.pipeline-run-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-pipeline-runs`                                                      | `api.response.pipeline-run-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-pipeline-types`                                                     | `api.response.pipeline-type-response`                                        | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-predicates-by-ids`                                                  | `api.response.predicate-response`                                            | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-properties-by-ids`                                                  | `api.response.property-definition-response`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-properties`                                                         | `api.response.property-definition-response`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-proposal-comparison`                                                | `api.response.proposal-comparison-response`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-proposal-decisions`                                                 | `api.response.gold-decision-response`                                        | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-propose-reversal`                                                   | `api.response.change-proposal-response`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-propose-review-why`                                                 | `api.response.change-proposal-response`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-publish-diff-stats`                                                 | `api.response.publish-diff-stats`                                            | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-publish-taxonomy`                                                   | `api.requestbody.taxonomy-publish-request`                                   | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-publish-taxonomy`                                                   | `api.response.taxonomy-response`                                             | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-pull-sync`                                                          | `api.response.sync-result-response`                                          | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-push-sync`                                                          | `api.response.sync-result-response`                                          | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-reference-status`                                                   | `api.response.reference-status-response-schema`                              | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-registered-models`                                                  | `api.response.pipeline-configuration-response`                               | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-reject-change-proposal`                                             | `api.requestbody.change-proposal-reject-request`                             | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-reject-change-proposal`                                             | `api.response.change-proposal-response`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-relationships-by-ids`                                               | `api.response.relationship-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-relationships`                                                      | `api.response.relationship-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-relationships-touching`                                             | `api.response.relationship-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-remove-source`                                                      | `api.response.source-response`                                               | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-reopen-proposal-operations`                                         | `api.requestbody.change-proposal-reopen-request`                             | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-reopen-proposal-operations`                                         | `api.response.change-proposal-response`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-reorder-individual-classes`                                         | `api.requestbody.individual-class-list-request`                              | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-reorder-individual-classes`                                         | `api.response.individual-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-revert-change-proposal`                                             | `api.response.change-proposal-revert-response`                               | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-revert-preview`                                                     | `api.response.revert-preview-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-revert-run`                                                         | `api.response.revert-run-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-review-value`                                                       | `api.response.review-value-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-run-grounding-workflow`                                             | `api.response.workflow-run-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-run-pipeline`                                                       | `api.requestbody.pipeline-run-request`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-run-pipeline`                                                       | `api.response.pipeline-run-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-run-wizard`                                                         | `api.response.pipeline-run-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-scheme-counts-for-taxonomies`                                       | `api.response.scheme-counts-response`                                        | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-scheme-counts`                                                      | `api.response.scheme-counts-response`                                        | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-scheme`                                                             | `api.response.concept-scheme-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-schemes-by-ids`                                                     | `api.response.concept-scheme-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-schemes`                                                            | `api.response.concept-scheme-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-set-claim-verdict`                                                  | `api.requestbody.claim-verdict-request`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-set-claim-verdict`                                                  | `api.response.claim-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-set-property-relevance`                                             | `api.requestbody.property-definition-update-request`                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-set-property-relevance`                                             | `api.response.property-definition-response`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-shortest-path`                                                      | `api.response.path-result-response`                                          | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-source`                                                             | `api.response.source-response`                                               | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-source-text`                                                        | `api.response.source-text-response`                                          | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-sources-by-ids`                                                     | `api.response.source-response`                                               | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-sources`                                                            | `api.response.source-response`                                               | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-sparql-query`                                                       | `api.requestbody.sparqlrequest`                                              | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-sparql-query`                                                       | `api.response.sparqlresponse`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-start-from-scratch-review`                                          | `api.requestbody.source-from-scratch-request`                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-start-from-scratch-review`                                          | `api.response.change-proposal-response`                                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-stats-trends`                                                       | `api.response.stats-trends-response`                                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-sync-status`                                                        | `api.response.sync-status-response`                                          | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-taxonomies-by-ids`                                                  | `api.response.taxonomy-response`                                             | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-taxonomies`                                                         | `api.response.taxonomy-response`                                             | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-taxonomy-classes`                                                   | `api.response.class-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-taxonomy`                                                           | `api.response.taxonomy-response`                                             | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-taxonomy-predicates`                                                | `api.response.predicate-response`                                            | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-update-class`                                                       | `api.requestbody.class-update-request`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-update-class`                                                       | `api.response.class-response`                                                | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-update-config`                                                      | `api.requestbody.config-section-update-request`                              | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-update-config`                                                      | `api.response.app-configuration-response`                                    | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-update-configuration`                                               | `api.requestbody.pipeline-configuration-update-request`                      | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-update-configuration`                                               | `api.response.pipeline-configuration-response`                               | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-update-grounding-workflow`                                          | `api.requestbody.grounding-workflow-update`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-update-grounding-workflow`                                          | `api.response.grounding-workflow-response`                                   | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-update-individual`                                                  | `api.requestbody.individual-update-request`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-update-individual`                                                  | `api.response.individual-response`                                           | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-update-property`                                                    | `api.requestbody.property-definition-update-request`                         | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-update-property`                                                    | `api.response.property-definition-response`                                  | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-update-scheme`                                                      | `api.requestbody.concept-scheme-update-request`                              | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-update-scheme`                                                      | `api.response.concept-scheme-response`                                       | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.requestbody`                 | `ux.dataconfig.use-update-taxonomy`                                                    | `api.requestbody.taxonomy-update-request`                                    | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.dataconfig.maps-to.api.response`                    | `ux.dataconfig.use-update-taxonomy`                                                    | `api.response.taxonomy-response`                                             | `api`        | `maps-to`    | many-to-many | medium   |
| `ux.librarycomponent.satisfies.motivation.requirement`  | `ux.librarycomponent.pane-rail`                                                        | `motivation.requirement.focus-by-folding-panes-to-rails`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.librarycomponent.satisfies.motivation.requirement`  | `ux.librarycomponent.side-by-side-diff`                                                | `motivation.requirement.wide-side-by-side-diff`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.advocate-form-modal`                                                          | `product.feature.advocates-page`                                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.advocates-view`                                                               | `product.feature.advocate-hit-rate`                                          | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.advocates-view`                                                               | `product.feature.advocates-page`                                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.advocates-view`                                                               | `motivation.requirement.advocates-advise-and-people-decide`                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.app-shell-view`                                                               | `technology.systemsoftware.axios`                                            | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.app-shell-view`                                                               | `technology.systemsoftware.heimdall-ui`                                      | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.app-shell-view`                                                               | `technology.systemsoftware.open-telemetry-web-sdk`                           | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.app-shell-view`                                                               | `technology.systemsoftware.react`                                            | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.app-shell-view`                                                               | `technology.systemsoftware.tan-stack-query`                                  | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.app-shell-view`                                                               | `technology.systemsoftware.tan-stack-router`                                 | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.app-shell-view`                                                               | `technology.systemsoftware.zustand`                                          | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.app-shell-view`                                                               | `product.feature.chat-panel`                                                 | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.app-shell-view`                                                               | `product.feature.system-health-and-background-tasks`                         | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.batch-detail-view`                                                            | `product.feature.runs-page`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.benchmark-gold-view`                                                          | `product.feature.gold-mode`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.cascade-delete-dialog`                                                        | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.claims-view`                                                                  | `product.feature.claim-history`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.claims-view`                                                                  | `product.feature.claims-page`                                                | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.claims-view`                                                                  | `product.feature.proposal-review-splits-its-reasons-into-claims`             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.class-detail-view`                                                            | `product.feature.mapping-pages`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.class-detail-view`                                                            | `product.feature.pending-changes-on-entity-pages`                            | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.class-detail-view`                                                            | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.class-drawer`                                                                 | `technology.systemsoftware.tan-stack-form`                                   | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.class-drawer`                                                                 | `product.feature.inline-suggesters-in-drawers`                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.class-drawer`                                                                 | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.class-drawer`                                                                 | `product.feature.warn-before-proposing-a-delete`                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.classes-view`                                                                 | `product.feature.dataset-selector`                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.classes-view`                                                                 | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.command-palette`                                                              | `technology.systemsoftware.heimdall-ui`                                      | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.concept-scheme-detail-view`                                                   | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.concept-schemes-index-view`                                                   | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.concept-schemes-view`                                                         | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.create-dataset-modal`                                                         | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.create-drawer`                                                                | `product.feature.inline-suggesters-in-drawers`                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.create-drawer`                                                                | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.dashboard-view`                                                               | `product.feature.dataset-selector`                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.dashboard-view`                                                               | `product.feature.demo-dataset-loader`                                        | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.dashboard-view`                                                               | `product.feature.system-health-and-background-tasks`                         | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.datasets-view`                                                                | `product.feature.dataset-selector`                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.datasets-view`                                                                | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.delete-dataset-dialog`                                                        | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.dr-spec-drift-dialog`                                                         | `product.feature.check-drift`                                                | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.extract-source-view`                                                          | `product.feature.from-scratch-baseline-review`                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.extract-source-view`                                                          | `product.feature.run-cost-and-stage-progress`                                | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.extract-source-view`                                                          | `product.feature.sources-page-and-extract-flow`                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.graph-view`                                                                   | `product.feature.dataset-selector`                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.graph-view`                                                                   | `product.feature.graph-view`                                                 | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.grounding-workflow-drawer`                                                    | `technology.systemsoftware.tan-stack-form`                                   | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.grounding-workflow-drawer`                                                    | `product.feature.reference-sources-and-grounding-workflows`                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.grounding-workflows-view`                                                     | `product.feature.reference-sources-and-grounding-workflows`                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.individual-detail-view`                                                       | `product.feature.dataset-selector`                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.individual-detail-view`                                                       | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.individual-detail-view`                                                       | `product.feature.source-citations-on-entity-pages`                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.individual-drawer`                                                            | `technology.systemsoftware.tan-stack-form`                                   | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.individual-drawer`                                                            | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.individuals-view`                                                             | `technology.systemsoftware.tan-stack-table`                                  | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.individuals-view`                                                             | `product.feature.dataset-selector`                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.individuals-view`                                                             | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.mapping-detail-view`                                                          | `product.feature.mapping-pages`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.mapping-detail-view`                                                          | `product.feature.mapping-rules-at-risk`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.mapping-detail-view`                                                          | `product.feature.propose-mapping-rule-changes`                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.pipeline-runs-view`                                                           | `product.feature.runs-page`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.pipelines-view`                                                               | `product.feature.pipeline-run-wizard`                                        | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.properties-view`                                                              | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.property-drawer`                                                              | `technology.systemsoftware.tan-stack-form`                                   | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.property-drawer`                                                              | `product.feature.inline-suggesters-in-drawers`                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.property-drawer`                                                              | `product.feature.mapping-pages`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.property-drawer`                                                              | `product.feature.pending-changes-on-entity-pages`                            | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.property-drawer`                                                              | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.property-drawer`                                                              | `product.feature.warn-before-proposing-a-delete`                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.proposal-compare-view`                                                        | `product.feature.compare-two-pipelines`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.proposal-detail-view`                                                         | `product.feature.apply-failures-point-to-the-fix`                            | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.proposal-detail-view`                                                         | `product.feature.fix-blocked-rules-from-review`                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.proposal-detail-view`                                                         | `product.feature.fix-rules-on-the-owning-taxonomy`                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.proposal-detail-view`                                                         | `product.feature.gold-mode`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.proposal-detail-view`                                                         | `product.feature.proposal-queue-and-detail`                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.proposal-detail-view`                                                         | `product.feature.proposal-review-page`                                       | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.proposal-detail-view`                                                         | `product.feature.reversal-proposals`                                         | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.proposal-detail-view`                                                         | `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks` | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.proposal-detail-view`                                                         | `motivation.requirement.focus-by-folding-panes-to-rails`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.proposal-detail-view`                                                         | `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each`     | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.proposal-detail-view`                                                         | `motivation.requirement.only-the-content-pane-scrolls`                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.proposal-detail-view`                                                         | `motivation.requirement.reason-codes-for-every-reject`                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.proposal-detail-view`                                                         | `motivation.requirement.reversal-is-decided-like-any-proposal`               | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.proposal-detail-view`                                                         | `motivation.requirement.reversed-proposal-status`                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.proposal-detail-view`                                                         | `motivation.requirement.review-columns-go-full-screen-together`              | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.serves.business.businessrole`                  | `ux.view.proposal-detail-view`                                                         | `business.businessrole.reviewer`                                             | `business`   | `serves`     | many-to-many | medium   |
| `ux.view.supports.motivation.goal`                      | `ux.view.proposal-detail-view`                                                         | `motivation.goal.one-review-surface`                                         | `motivation` | `supports`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.proposals-view`                                                               | `product.feature.proposal-queue-and-detail`                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.proposals-view`                                                               | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`      | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.proposals-view`                                                               | `motivation.requirement.reversed-proposal-status`                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.serves.business.businessrole`                  | `ux.view.proposals-view`                                                               | `business.businessrole.reviewer`                                             | `business`   | `serves`     | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.propose-delete-drawer`                                                        | `product.feature.fix-rules-on-the-owning-taxonomy`                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.propose-delete-drawer`                                                        | `product.feature.warn-before-proposing-a-delete`                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.propose-delete-drawer`                                                        | `product.feature.warn-before-removing-an-attribute-or-allowed-value`         | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.propose-mapping-change-drawer`                                                | `product.feature.fix-blocked-rules-from-review`                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.propose-mapping-change-drawer`                                                | `product.feature.propose-mapping-rule-changes`                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.propose-mapping-change-drawer`                                                | `product.feature.warn-before-proposing-a-delete`                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.propose-reversal-dialog`                                                      | `product.feature.reversal-proposals`                                         | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.propose-reversal-dialog`                                                      | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`  | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.serves.business.businessrole`                  | `ux.view.propose-reversal-dialog`                                                      | `business.businessrole.reviewer`                                             | `business`   | `serves`     | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.reference-source-drawer`                                                      | `product.feature.reference-sources-and-grounding-workflows`                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.reference-sources-view`                                                       | `product.feature.reference-sources-and-grounding-workflows`                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.relationship-drawer`                                                          | `technology.systemsoftware.tan-stack-form`                                   | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.relationship-drawer`                                                          | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.relationship-drawer`                                                          | `product.feature.source-citations-on-entity-pages`                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.relationships-view`                                                           | `product.feature.dataset-selector`                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.relationships-view`                                                           | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.retire-advocate-dialog`                                                       | `product.feature.advocates-page`                                             | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.revert-proposal-dialog`                                                       | `product.feature.proposal-queue-and-detail`                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.revert-proposal-dialog`                                                       | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`          | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.serves.business.businessrole`                  | `ux.view.revert-proposal-dialog`                                                       | `business.businessrole.reviewer`                                             | `business`   | `serves`     | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.review-value-view`                                                            | `product.feature.from-scratch-baseline-review`                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.review-value-view`                                                            | `product.feature.review-value`                                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.run-detail-drawer`                                                            | `product.feature.runs-page`                                                  | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.run-wizard-view`                                                              | `product.feature.pipeline-run-wizard`                                        | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.scheme-drawer`                                                                | `technology.systemsoftware.tan-stack-form`                                   | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.scheme-drawer`                                                                | `product.feature.inline-suggesters-in-drawers`                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.scheme-drawer`                                                                | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.settings-view`                                                                | `product.feature.configuration-settings`                                     | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.settings-view`                                                                | `product.feature.mcp-integration-settings`                                   | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.requires.security.role`                        | `ux.view.settings-view`                                                                | `security.role.local-operator`                                               | `security`   | `requires`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.sources-view`                                                                 | `product.feature.sources-page-and-extract-flow`                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.taxonomies-view`                                                              | `product.feature.dataset-selector`                                           | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.taxonomies-view`                                                              | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.taxonomy-detail-view`                                                         | `product.feature.check-drift`                                                | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.taxonomy-detail-view`                                                         | `product.feature.export-bundle`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.taxonomy-detail-view`                                                         | `product.feature.mapping-pages`                                              | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.taxonomy-detail-view`                                                         | `product.feature.pending-changes-on-entity-pages`                            | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.taxonomy-detail-view`                                                         | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.taxonomy-drawer`                                                              | `technology.systemsoftware.tan-stack-form`                                   | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.taxonomy-drawer`                                                              | `product.feature.inline-suggesters-in-drawers`                               | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.taxonomy-drawer`                                                              | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.taxonomy-publish-dialog`                                                      | `product.feature.schema-and-data-pages`                                      | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.versioning-view`                                                              | `product.feature.change-history-and-sync`                                    | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.depends-on.technology.systemsoftware`          | `ux.view.wide-diff-overlay`                                                            | `technology.systemsoftware.heimdall-ui`                                      | `technology` | `depends-on` | many-to-many | medium   |
| `ux.view.realizes.product.feature`                      | `ux.view.wide-diff-overlay`                                                            | `product.feature.proposal-review-page`                                       | `product`    | `realizes`   | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`              | `ux.view.wide-diff-overlay`                                                            | `motivation.requirement.wide-side-by-side-diff`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.serves.business.businessrole`                  | `ux.view.wide-diff-overlay`                                                            | `business.businessrole.reviewer`                                             | `business`   | `serves`     | many-to-many | medium   |

## Element Reference

### Accept With Another Title {#accept-with-another-title}

**ID**: `ux.actioncomponent.accept-with-another-title`

**Type**: `actioncomponent`

OR ANOTHER TITLE in the review inspector, for an individual create awaiting a decision (key T): an inline title field filled with the proposed title and an optional class pick; Enter accepts it with edits \{title, class_ids?\}, recorded as applied_with_edits. The decision line then reads 'Accepted as &lt;title&gt;, proposed &lt;title&gt;'. Disabled, with a note, while an existing individual is chosen (#2069).

#### Attributes

| Name    | Value                     |
| ------- | ------------------------- |
| channel | web                       |
| label   | Accept with another title |
| style   | secondary                 |
| type    | button                    |

#### Relationships

| Type        | Related Element                | Predicate  | Direction |
| ----------- | ------------------------------ | ---------- | --------- |
| intra-layer | `ux.view.proposal-detail-view` | `composes` | inbound   |

### Agree With My Reason {#agree-with-my-reason}

**ID**: `ux.actioncomponent.agree-with-my-reason`

**Type**: `actioncomponent`

#2023, #2058: on a claim split from the person's own decision reason, one click records the claim's triage as their verdict, with their reason as rationale; the button names the validity it records (e.g. 'Agree: works as designed'), is disabled with a note to triage first when the claim is untriaged, and no verdict is recorded without the click.

#### Attributes

| Name | Value  |
| ---- | ------ |
| type | button |

#### Relationships

| Type        | Related Element                                                     | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment` | `satisfies` | outbound  |
| inter-layer | `api.operation.agree-with-claim`                                    | `triggers`  | outbound  |
| intra-layer | `ux.dataconfig.use-agree-with-claim`                                | `binds-to`  | outbound  |
| intra-layer | `ux.view.claims-view`                                               | `composes`  | inbound   |

### Bulk Select {#bulk-select}

**ID**: `ux.actioncomponent.bulk-select`

**Type**: `actioncomponent`

Select ▾ (all ready · at threshold · all awaiting) and the bulk bar: Accept N ready, Reject all (with one reason code). On every proposal except gold checks.

#### Attributes

| Name  | Value  |
| ----- | ------ |
| label | Select |
| type  | menu   |

#### Relationships

| Type        | Related Element                                                              | Predicate   | Direction |
| ----------- | ---------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `testing.testcasesketch.bulk-is-hidden-on-gold-checks`                       | `tests`     | inbound   |
| inter-layer | `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks` | `satisfies` | outbound  |
| inter-layer | `api.operation.apply-proposal`                                               | `triggers`  | outbound  |
| inter-layer | `api.operation.reject-proposal`                                              | `triggers`  | outbound  |
| intra-layer | `ux.dataconfig.use-apply-change-proposal`                                    | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-reject-change-proposal`                                   | `binds-to`  | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                                               | `composes`  | inbound   |

### Gold Mark Correct {#gold-mark-correct}

**ID**: `ux.actioncomponent.gold-mark-correct`

**Type**: `actioncomponent`

The gold check's bulk bar: N selected, Clear and Mark N correct, which accepts each checked row on its own apply, elements before relationships, with its review time and gold notes.

#### Attributes

| Name  | Value          |
| ----- | -------------- |
| label | Mark N correct |
| style | primary        |
| type  | button         |

#### Relationships

| Type        | Related Element                                                          | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------------ | ----------- | --------- |
| inter-layer | `testing.testcasesketch.gold-marking-writes-one-apply-per-row`           | `tests`     | inbound   |
| inter-layer | `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each` | `satisfies` | outbound  |
| inter-layer | `api.operation.apply-proposal`                                           | `triggers`  | outbound  |
| intra-layer | `ux.dataconfig.use-apply-change-proposal`                                | `binds-to`  | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                                           | `composes`  | inbound   |

### Not An Element Button {#not-an-element-button}

**ID**: `ux.actioncomponent.not-an-element-button`

**Type**: `actioncomponent`

The inspector's "Not an element" / "Not a relationship" button (key X). It opens the reason step: scrolls the reasons into view, highlights them with "Pick a reason to reject it" and focuses the first reason, or in gold mode with no note yet, the note field. The rejection is recorded when a reason is picked.

#### Attributes

| Name    | Value          |
| ------- | -------------- |
| channel | web            |
| label   | Not an element |
| style   | secondary      |
| type    | button         |

#### Relationships

| Type        | Related Element                                               | Predicate  | Direction |
| ----------- | ------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcasesketch.not-an-element-opens-the-reason-step` | `tests`    | inbound   |
| intra-layer | `ux.view.proposal-detail-view`                                | `composes` | inbound   |

### Proposal Short Id {#proposal-short-id}

**ID**: `ux.actioncomponent.proposal-short-id`

**Type**: `actioncomponent`

ProposalShortId: a proposal's short id (the first 8 characters of its id) as a button that copies it to the clipboard, with a toast that says whether it was copied. On each row of the proposal list and in the proposal header's status row.

#### Attributes

| Name | Value  |
| ---- | ------ |
| type | button |

#### Relationships

| Type        | Related Element                                                         | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `testing.testcasesketch.proposal-list-searches-and-copies-short-ids`    | `tests`     | inbound   |
| inter-layer | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id` | `satisfies` | outbound  |
| intra-layer | `ux.view.proposals-view`                                                | `composes`  | inbound   |

### Reject Reason Picker {#reject-reason-picker}

**ID**: `ux.actioncomponent.reject-reason-picker`

**Type**: `actioncomponent`

'Or reject it, because': the reason-code buttons filtered by operation kind (outdated leads when stale) plus an optional note, in the inspector; the same picker in the bulk reject dialog.

#### Attributes

| Name  | Value         |
| ----- | ------------- |
| label | Reject reason |
| type  | button        |

#### Relationships

| Type        | Related Element                                        | Predicate   | Direction |
| ----------- | ------------------------------------------------------ | ----------- | --------- |
| inter-layer | `motivation.requirement.reason-codes-for-every-reject` | `satisfies` | outbound  |
| inter-layer | `api.operation.reject-proposal`                        | `triggers`  | outbound  |
| intra-layer | `ux.dataconfig.use-reject-change-proposal`             | `binds-to`  | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                         | `composes`  | inbound   |

### Reverse Relationship Button {#reverse-relationship-button}

**ID**: `ux.actioncomponent.reverse-relationship-button`

**Type**: `actioncomponent`

Or correct it · Reverse: swaps a relationship's source and target in the draft; when its predicate doesn't allow the reversed direction, opens the predicate row on the ones that do or says none does.

#### Attributes

| Name    | Value   |
| ------- | ------- |
| channel | web     |
| label   | Reverse |
| style   | ghost   |
| type    | button  |

#### Relationships

| Type        | Related Element                                                                        | Predicate  | Direction |
| ----------- | -------------------------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcasesketch.end-search-finds-a-pending-element-and-reverse-swaps-the-ends` | `tests`    | inbound   |
| intra-layer | `ux.view.proposal-detail-view`                                                         | `composes` | inbound   |

### Revert Control {#revert-control}

**ID**: `ux.actioncomponent.revert-control`

**Type**: `actioncomponent`

Header control: 'Revert proposal' while unlanded (its dialog's confirm calls the in-place revert), 'Propose the reversal…' once landed (its dialog's confirm creates the reversal proposal); hidden while a reversal is open. Reads the landing state from the proposal.

#### Attributes

| Name  | Value                                   |
| ----- | --------------------------------------- |
| label | Revert proposal / Propose the reversal… |
| style | danger                                  |
| type  | button                                  |

#### Relationships

| Type        | Related Element                                                             | Predicate      | Direction |
| ----------- | --------------------------------------------------------------------------- | -------------- | --------- |
| inter-layer | `testing.testcasesketch.landed-proposal-offers-the-reversal`                | `tests`        | inbound   |
| inter-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal` | `satisfies`    | outbound  |
| inter-layer | `api.operation.propose-reversal`                                            | `triggers`     | outbound  |
| inter-layer | `api.operation.revert-proposal`                                             | `triggers`     | outbound  |
| intra-layer | `ux.dataconfig.use-change-proposal`                                         | `binds-to`     | outbound  |
| intra-layer | `ux.view.propose-reversal-dialog`                                           | `navigates-to` | outbound  |
| intra-layer | `ux.view.revert-proposal-dialog`                                            | `navigates-to` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                                              | `composes`     | inbound   |

### Review Focus Enter {#review-focus-enter}

**ID**: `ux.actioncomponent.review-focus-enter`

**Type**: `actioncomponent`

Focused review in the proposal page header (F): enters focus mode, so the source, operations and details fill the window without scrolling past the summary and advocate panels first (#2063).

#### Attributes

| Name    | Value          |
| ------- | -------------- |
| channel | web            |
| icon    | fullscreen     |
| label   | Focused review |
| style   | ghost          |
| type    | button         |

#### Relationships

| Type        | Related Element                | Predicate  | Direction |
| ----------- | ------------------------------ | ---------- | --------- |
| intra-layer | `ux.view.proposal-detail-view` | `composes` | inbound   |

### Review Focus Toggle {#review-focus-toggle}

**ID**: `ux.actioncomponent.review-focus-toggle`

**Type**: `actioncomponent`

Focus / Leave focus in the operations pane header (aria-pressed, F): puts the source, operations and inspector over the whole window; Escape leaves. The choice is remembered per viewer in local storage, so the next proposal opens focused (#2063).

#### Attributes

| Name    | Value                       |
| ------- | --------------------------- |
| label   | Focus                       |
| style   | ghost                       |
| tooltip | Full screen (F); Esc leaves |
| type    | button                      |

#### Relationships

| Type        | Related Element                                                         | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `testing.testcasesketch.focus-mode-covers-the-window-and-escape-leaves` | `tests`     | inbound   |
| inter-layer | `motivation.requirement.review-columns-go-full-screen-together`         | `satisfies` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                                          | `composes`  | inbound   |

### Use Possible Duplicate {#use-possible-duplicate}

**ID**: `ux.actioncomponent.use-possible-duplicate`

**Type**: `actioncomponent`

Possible duplicate callout in the review inspector, on an individual create awaiting a decision: each match found since the proposal was made, why it matched and the proposal that landed it, with Use this one, which applies the create as that individual through chosen_alternatives so its relationships follow it. A create that failed on an exact title clash offers the clashing one as Use the existing one (#2067).

#### Attributes

| Name    | Value        |
| ------- | ------------ |
| channel | web          |
| label   | Use this one |
| style   | secondary    |
| type    | button       |

#### Relationships

| Type        | Related Element                | Predicate  | Direction |
| ----------- | ------------------------------ | ---------- | --------- |
| intra-layer | `ux.view.proposal-detail-view` | `composes` | inbound   |

### Wide Diff Button {#wide-diff-button}

**ID**: `ux.actioncomponent.wide-diff-button`

**Type**: `actioncomponent`

⤤ Wide on a long-text diff row, or W in the inspector: opens the wide diff overlay on that field.

#### Attributes

| Name  | Value       |
| ----- | ----------- |
| icon  | maximize-2  |
| label | Wide        |
| type  | icon-button |

#### Relationships

| Type        | Related Element                                 | Predicate      | Direction |
| ----------- | ----------------------------------------------- | -------------- | --------- |
| inter-layer | `motivation.requirement.wide-side-by-side-diff` | `satisfies`    | outbound  |
| intra-layer | `ux.dataconfig.use-inspector-model`             | `binds-to`     | outbound  |
| intra-layer | `ux.view.wide-diff-overlay`                     | `navigates-to` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                  | `composes`     | inbound   |

### List Rail {#list-rail}

**ID**: `ux.componentinstance.list-rail`

**Type**: `componentinstance`

The list folded (\]): rows in list order with the position (5 / 37). Only when the proposal has source text.

#### Attributes

| Name | Value                         |
| ---- | ----------------------------- |
| ref  | ux.librarycomponent.pane-rail |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| intra-layer | `ux.dataconfig.pane-rail-preference` | `binds-to` | outbound  |
| intra-layer | `ux.librarycomponent.pane-rail`      | `realizes` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`       | `composes` | inbound   |

### Merge Change {#merge-change}

**ID**: `ux.componentinstance.merge-change`

**Type**: `componentinstance`

The review page's rendering of a merge operation: the survivor, the merged individuals by title (while pending, and after they're deleted, from merged_titles), and what moves; the operations list reads 'merge &lt;survivor&gt;, absorbs &lt;names&gt;' (#2068).

#### Relationships

| Type        | Related Element                | Predicate  | Direction |
| ----------- | ------------------------------ | ---------- | --------- |
| intra-layer | `ux.view.proposal-detail-view` | `composes` | inbound   |

### Proposal Rationale {#proposal-rationale}

**ID**: `ux.componentinstance.proposal-rationale`

**Type**: `componentinstance`

The proposal's rationale under the page header, rendered as markdown (code spans, lists, emphasis, safe links; images as alt text) and capped in height so a long one scrolls in place (#2064). The subtitle keeps who proposed it and when.

#### Relationships

| Type        | Related Element                | Predicate  | Direction |
| ----------- | ------------------------------ | ---------- | --------- |
| intra-layer | `ux.view.proposal-detail-view` | `composes` | inbound   |

### Source Rail {#source-rail}

**ID**: `ux.componentinstance.source-rail`

**Type**: `componentinstance`

The source pane folded (\[): highlights at their positions in the text in verdict colours.

#### Attributes

| Name | Value                         |
| ---- | ----------------------------- |
| ref  | ux.librarycomponent.pane-rail |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| intra-layer | `ux.dataconfig.pane-rail-preference` | `binds-to` | outbound  |
| intra-layer | `ux.librarycomponent.pane-rail`      | `realizes` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`       | `composes` | inbound   |

### Wide Field Diff {#wide-field-diff}

**ID**: `ux.componentinstance.wide-field-diff`

**Type**: `componentinstance`

The side-by-side diff of the selected field in the wide diff overlay.

#### Attributes

| Name | Value                                 |
| ---- | ------------------------------------- |
| ref  | ux.librarycomponent.side-by-side-diff |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| intra-layer | `ux.librarycomponent.side-by-side-diff` | `realizes` | outbound  |
| intra-layer | `ux.view.wide-diff-overlay`             | `composes` | inbound   |

### Pane Rail Preference {#pane-rail-preference}

**ID**: `ux.dataconfig.pane-rail-preference`

**Type**: `dataconfig`

Which left pane is folded, remembered per viewer in local storage.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | local-storage                 |
| target | ux.librarycomponent.pane-rail |

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| intra-layer | `ux.componentinstance.list-rail`   | `binds-to` | inbound   |
| intra-layer | `ux.componentinstance.source-rail` | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`     | `binds-to` | inbound   |

### useAcceptRest {#useacceptrest}

**ID**: `ux.dataconfig.use-accept-rest`

**Type**: `dataconfig`

POST /api/proposals/\{a_id\}/compare/\{b_id\}/accept-rest.

#### Attributes

| Name   | Value                                   |
| ------ | --------------------------------------- |
| source | api                                     |
| target | api.operation.accept-rest-of-comparison |

#### Relationships

| Type        | Related Element                       | Predicate  | Direction |
| ----------- | ------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.accept-rest-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.accept-rest-response`   | `maps-to`  | outbound  |
| intra-layer | `ux.view.proposal-compare-view`       | `binds-to` | inbound   |

### useAddClassToIndividual {#useaddclasstoindividual}

**ID**: `ux.dataconfig.use-add-class-to-individual`

**Type**: `dataconfig`

POST /api/individuals/\{individual_id\}/classes.

#### Attributes

| Name   | Value                                        |
| ------ | -------------------------------------------- |
| source | api                                          |
| target | api.operation.add-parent-class-to-individual |

#### Relationships

| Type        | Related Element                            | Predicate  | Direction |
| ----------- | ------------------------------------------ | ---------- | --------- |
| inter-layer | `api.requestbody.individual-class-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.individual-response`         | `maps-to`  | outbound  |
| intra-layer | `ux.view.individual-drawer`                | `binds-to` | inbound   |

### useAddProposalIndividual {#useaddproposalindividual}

**ID**: `ux.dataconfig.use-add-proposal-individual`

**Type**: `dataconfig`

POST /api/proposals/\{proposal_id\}/operations.

#### Attributes

| Name   | Value                                 |
| ------ | ------------------------------------- |
| source | api                                   |
| target | api.operation.add-proposal-operations |

#### Relationships

| Type        | Related Element                          | Predicate  | Direction |
| ----------- | ---------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.add-individual-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.change-proposal-response`  | `maps-to`  | outbound  |
| intra-layer | `ux.view.proposal-detail-view`           | `binds-to` | inbound   |

### useAddSource {#useaddsource}

**ID**: `ux.dataconfig.use-add-source`

**Type**: `dataconfig`

POST /api/sources. Refreshes sources and datasets after it: the first source of a taxonomy with no dataset makes its "default" dataset.

#### Attributes

| Name   | Value                    |
| ------ | ------------------------ |
| source | api                      |
| target | api.operation.add-source |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.requestbody.add-source-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.source-response`       | `maps-to`  | outbound  |
| intra-layer | `ux.subview.add-source-panel`        | `binds-to` | inbound   |

### useAdvocateHitRates {#useadvocatehitrates}

**ID**: `ux.dataconfig.use-advocate-hit-rates`

**Type**: `dataconfig`

#2025: an advocate's hit rate over all versions and per persona version, read with the advocate (hit_rate, version_hit_rates) by useAdvocates.

#### Attributes

| Name   | Value                                         |
| ------ | --------------------------------------------- |
| source | api                                           |
| target | advocate.hit_rate, advocate.version_hit_rates |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `data-model.objectschema.advocate-hit-rate` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.advocate-inspector`             | `binds-to` | inbound   |

### useAdvocates {#useadvocates}

**ID**: `ux.dataconfig.use-advocates`

**Type**: `dataconfig`

GET /api/advocates (include_retired when asked).

#### Attributes

| Name   | Value                        |
| ------ | ---------------------------- |
| source | api                          |
| target | api.operation.list-advocates |

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.taxonomy-panel-editor` | `binds-to` | inbound   |
| intra-layer | `ux.view.advocates-view`           | `binds-to` | inbound   |

### useAgreeWithClaim {#useagreewithclaim}

**ID**: `ux.dataconfig.use-agree-with-claim`

**Type**: `dataconfig`

POST /api/claims/\{claim_id\}/agree.

#### Attributes

| Name   | Value |
| ------ | ----- |
| source | api   |
| target | claim |

#### Relationships

| Type        | Related Element                           | Predicate  | Direction |
| ----------- | ----------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.claim-response`             | `maps-to`  | outbound  |
| intra-layer | `ux.actioncomponent.agree-with-my-reason` | `binds-to` | inbound   |
| intra-layer | `ux.subview.claim-inspector`              | `binds-to` | inbound   |

### useAllChangeProposals {#useallchangeproposals}

**ID**: `ux.dataconfig.use-all-change-proposals`

**Type**: `dataconfig`

GET /api/proposals.

#### Attributes

| Name   | Value                        |
| ------ | ---------------------------- |
| source | api                          |
| target | api.operation.list-proposals |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.change-proposal-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.benchmark-gold-view`           | `binds-to` | inbound   |

### useAmendChangeProposal {#useamendchangeproposal}

**ID**: `ux.dataconfig.use-amend-change-proposal`

**Type**: `dataconfig`

POST /api/proposals/\{proposal_id\}/amend.

#### Attributes

| Name   | Value                                     |
| ------ | ----------------------------------------- |
| source | api                                       |
| target | POST /api/proposals/\{proposal_id\}/amend |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.blocked-change-fixes`       | `binds-to` | inbound   |
| intra-layer | `ux.subview.mapping-apply-failure`      | `binds-to` | inbound   |
| intra-layer | `ux.view.propose-mapping-change-drawer` | `binds-to` | inbound   |

### useApplyChangeProposal {#useapplychangeproposal}

**ID**: `ux.dataconfig.use-apply-change-proposal`

**Type**: `dataconfig`

POST /api/proposals/\{proposal_id\}/apply.

#### Attributes

| Name   | Value                        |
| ------ | ---------------------------- |
| source | api                          |
| target | api.operation.apply-proposal |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.change-proposal-apply-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.change-proposal-response`         | `maps-to`  | outbound  |
| intra-layer | `ux.actioncomponent.bulk-select`                | `binds-to` | inbound   |
| intra-layer | `ux.actioncomponent.gold-mark-correct`          | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`                  | `binds-to` | inbound   |

### useApplyRun {#useapplyrun}

**ID**: `ux.dataconfig.use-apply-run`

**Type**: `dataconfig`

POST /api/pipelines/runs/\{run_id\}/apply.

#### Attributes

| Name   | Value                            |
| ------ | -------------------------------- |
| source | api                              |
| target | api.operation.apply-pipeline-run |

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.apply-run-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.apply-run-response`   | `maps-to`  | outbound  |
| intra-layer | `ux.view.class-drawer`              | `binds-to` | inbound   |
| intra-layer | `ux.view.create-drawer`             | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`           | `binds-to` | inbound   |
| intra-layer | `ux.view.run-detail-drawer`         | `binds-to` | inbound   |
| intra-layer | `ux.view.scheme-drawer`             | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-drawer`           | `binds-to` | inbound   |

### useAskAdvocates {#useaskadvocates}

**ID**: `ux.dataconfig.use-ask-advocates`

**Type**: `dataconfig`

Starts an advocate_review run on a proposal.

#### Attributes

| Name   | Value                       |
| ------ | --------------------------- |
| source | api                         |
| target | api.operation.ask-advocates |

#### Relationships

| Type        | Related Element             | Predicate  | Direction |
| ----------- | --------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.advocate-panel` | `binds-to` | inbound   |

### useAttributeDefinitionsByIds {#useattributedefinitionsbyids}

**ID**: `ux.dataconfig.use-attribute-definitions-by-ids`

**Type**: `dataconfig`

GET /api/attribute-definitions/\{attribute_definition_id\}.

#### Attributes

| Name   | Value                                  |
| ------ | -------------------------------------- |
| source | api                                    |
| target | api.operation.get-attribute-definition |

#### Relationships

| Type        | Related Element                              | Predicate  | Direction |
| ----------- | -------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.attribute-definition-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.review-inspector`                | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`                  | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`                    | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`               | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`               | `binds-to` | inbound   |

### useBuildGraph {#usebuildgraph}

**ID**: `ux.dataconfig.use-build-graph`

**Type**: `dataconfig`

POST /api/graph/build.

#### Attributes

| Name   | Value                     |
| ------ | ------------------------- |
| source | api                       |
| target | api.operation.build-graph |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.knowledge-graph-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.graph-view`                    | `binds-to` | inbound   |

### useCancelExtractionRun {#usecancelextractionrun}

**ID**: `ux.dataconfig.use-cancel-extraction-run`

**Type**: `dataconfig`

POST /api/pipelines/runs/\{run_id\}/cancel.

#### Attributes

| Name   | Value                             |
| ------ | --------------------------------- |
| source | api                               |
| target | api.operation.cancel-pipeline-run |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.pipeline-run-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.extract-source-view`        | `binds-to` | inbound   |

### useChangeProposal {#usechangeproposal}

**ID**: `ux.dataconfig.use-change-proposal`

**Type**: `dataconfig`

GET /api/proposals/\{proposal_id\}.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.get-proposal |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.change-proposal-response` | `maps-to`  | outbound  |
| intra-layer | `ux.actioncomponent.revert-control`     | `binds-to` | inbound   |
| intra-layer | `ux.subview.chat-panel`                 | `binds-to` | inbound   |
| intra-layer | `ux.subview.extract-run-panel`          | `binds-to` | inbound   |
| intra-layer | `ux.subview.review-elements-pane`       | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-compare-view`         | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`          | `binds-to` | inbound   |
| intra-layer | `ux.view.propose-mapping-change-drawer` | `binds-to` | inbound   |

### useChangeProposals {#usechangeproposals}

**ID**: `ux.dataconfig.use-change-proposals`

**Type**: `dataconfig`

GET /api/proposals.

#### Attributes

| Name   | Value                        |
| ------ | ---------------------------- |
| source | api                          |
| target | api.operation.list-proposals |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.change-proposal-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.proposal-id-resolver`       | `binds-to` | inbound   |
| intra-layer | `ux.view.app-shell-view`                | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`             | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`               | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`          | `binds-to` | inbound   |
| intra-layer | `ux.view.proposals-view`                | `binds-to` | inbound   |
| intra-layer | `ux.view.propose-mapping-change-drawer` | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`          | `binds-to` | inbound   |

### useChanges {#usechanges}

**ID**: `ux.dataconfig.use-changes`

**Type**: `dataconfig`

GET /api/v1/versioning/changes.

#### Attributes

| Name   | Value                                |
| ------ | ------------------------------------ |
| source | api                                  |
| target | api.operation.get-change-history-all |

#### Relationships

| Type        | Related Element                        | Predicate  | Direction |
| ----------- | -------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.change-history-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.change-history-list`       | `binds-to` | inbound   |
| intra-layer | `ux.view.dashboard-view`               | `binds-to` | inbound   |

### useChatSession {#usechatsession}

**ID**: `ux.dataconfig.use-chat-session`

**Type**: `dataconfig`

GET /api/chat/status, GET /api/chat/conversations, GET /api/chat/conversations/\{conversation_id\}, POST /api/chat/conversations, POST /api/chat/conversations/\{conversation_id\}/messages.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.get-chat-status |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.chat-status-response`         | `maps-to`  | outbound  |
| inter-layer | `api.response.conversation-detail-response` | `maps-to`  | outbound  |
| inter-layer | `api.response.conversation-response`        | `maps-to`  | outbound  |
| intra-layer | `ux.subview.chat-panel`                     | `binds-to` | inbound   |

### useChatStatus {#usechatstatus}

**ID**: `ux.dataconfig.use-chat-status`

**Type**: `dataconfig`

GET /api/chat/status.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.get-chat-status |

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| inter-layer | `api.response.chat-status-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.chat-panel`             | `binds-to` | inbound   |
| intra-layer | `ux.view.settings-view`             | `binds-to` | inbound   |

### useClaim {#useclaim}

**ID**: `ux.dataconfig.use-claim`

**Type**: `dataconfig`

GET /api/claims/\{claim_id\}.

#### Attributes

| Name   | Value                   |
| ------ | ----------------------- |
| source | api                     |
| target | api.operation.get-claim |

#### Relationships

| Type        | Related Element               | Predicate  | Direction |
| ----------- | ----------------------------- | ---------- | --------- |
| inter-layer | `api.response.claim-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.claims-view`         | `binds-to` | inbound   |

### useClaimCategories {#useclaimcategories}

**ID**: `ux.dataconfig.use-claim-categories`

**Type**: `dataconfig`

GET /api/claims/\{claim_id\}/categories.

#### Attributes

| Name   | Value                              |
| ------ | ---------------------------------- |
| source | api                                |
| target | api.operation.get-claim-categories |

#### Relationships

| Type        | Related Element                          | Predicate  | Direction |
| ----------- | ---------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.claim-categories-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.claim-inspector`             | `binds-to` | inbound   |
| intra-layer | `ux.view.claims-view`                    | `binds-to` | inbound   |

### useClaims {#useclaims}

**ID**: `ux.dataconfig.use-claims`

**Type**: `dataconfig`

GET /api/taxonomies/\{taxonomy_id\}/claims.

#### Attributes

| Name   | Value                     |
| ------ | ------------------------- |
| source | api                       |
| target | api.operation.list-claims |

#### Relationships

| Type        | Related Element               | Predicate  | Direction |
| ----------- | ----------------------------- | ---------- | --------- |
| inter-layer | `api.response.claim-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.claims-view`         | `binds-to` | inbound   |

### useClass {#useclass}

**ID**: `ux.dataconfig.use-class`

**Type**: `dataconfig`

GET /api/classes/\{class_id\}.

#### Attributes

| Name   | Value                   |
| ------ | ----------------------- |
| source | api                     |
| target | api.operation.get-class |

#### Relationships

| Type        | Related Element                           | Predicate  | Direction |
| ----------- | ----------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.class-response`             | `maps-to`  | outbound  |
| intra-layer | `ux.subview.connection-refinement-wizard` | `binds-to` | inbound   |
| intra-layer | `ux.subview.definition-refinement-wizard` | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`               | `binds-to` | inbound   |
| intra-layer | `ux.view.class-drawer`                    | `binds-to` | inbound   |

### useClassAttributeDefinitions {#useclassattributedefinitions}

**ID**: `ux.dataconfig.use-class-attribute-definitions`

**Type**: `dataconfig`

GET /api/classes/\{class_id\}/attribute-definitions.

#### Attributes

| Name   | Value                                          |
| ------ | ---------------------------------------------- |
| source | api                                            |
| target | api.operation.list-class-attribute-definitions |

#### Relationships

| Type        | Related Element                              | Predicate  | Direction |
| ----------- | -------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.attribute-definition-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.class-detail-view`                  | `binds-to` | inbound   |

### useClassCounts {#useclasscounts}

**ID**: `ux.dataconfig.use-class-counts`

**Type**: `dataconfig`

GET /api/schemes/\{scheme_id\}/class-counts.

#### Attributes

| Name   | Value                                 |
| ------ | ------------------------------------- |
| source | api                                   |
| target | api.operation.get-scheme-class-counts |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.class-counts-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.hierarchy-tree`          | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`          | `binds-to` | inbound   |
| intra-layer | `ux.view.concept-scheme-detail-view` | `binds-to` | inbound   |

### useClassCountsByScheme {#useclasscountsbyscheme}

**ID**: `ux.dataconfig.use-class-counts-by-scheme`

**Type**: `dataconfig`

GET /api/classes.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.list-classes |

#### Relationships

| Type        | Related Element               | Predicate  | Direction |
| ----------- | ----------------------------- | ---------- | --------- |
| inter-layer | `api.response.class-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.hierarchy-tree`   | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-drawer`     | `binds-to` | inbound   |

### useClassSearch {#useclasssearch}

**ID**: `ux.dataconfig.use-class-search`

**Type**: `dataconfig`

GET /api/classes.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.list-classes |

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| inter-layer | `api.response.class-response`      | `maps-to`  | outbound  |
| intra-layer | `ux.subview.path-finder`           | `binds-to` | inbound   |
| intra-layer | `ux.view.app-shell-view`           | `binds-to` | inbound   |
| intra-layer | `ux.view.class-drawer`             | `binds-to` | inbound   |
| intra-layer | `ux.view.create-drawer`            | `binds-to` | inbound   |
| intra-layer | `ux.view.grounding-workflows-view` | `binds-to` | inbound   |
| intra-layer | `ux.view.individual-drawer`        | `binds-to` | inbound   |
| intra-layer | `ux.view.relationship-drawer`      | `binds-to` | inbound   |

### useClasses {#useclasses}

**ID**: `ux.dataconfig.use-classes`

**Type**: `dataconfig`

GET /api/classes.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.list-classes |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.class-response`        | `maps-to`  | outbound  |
| intra-layer | `ux.subview.entity-navigator`        | `binds-to` | inbound   |
| intra-layer | `ux.subview.hierarchy-tree`          | `binds-to` | inbound   |
| intra-layer | `ux.view.class-drawer`               | `binds-to` | inbound   |
| intra-layer | `ux.view.classes-view`               | `binds-to` | inbound   |
| intra-layer | `ux.view.concept-scheme-detail-view` | `binds-to` | inbound   |
| intra-layer | `ux.view.create-drawer`              | `binds-to` | inbound   |
| intra-layer | `ux.view.dashboard-view`             | `binds-to` | inbound   |
| intra-layer | `ux.view.scheme-drawer`              | `binds-to` | inbound   |

### useClassesByIds {#useclassesbyids}

**ID**: `ux.dataconfig.use-classes-by-ids`

**Type**: `dataconfig`

GET /api/classes.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.list-classes |

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| inter-layer | `api.response.class-response`      | `maps-to`  | outbound  |
| intra-layer | `ux.subview.claim-inspector`       | `binds-to` | inbound   |
| intra-layer | `ux.subview.entity-navigator`      | `binds-to` | inbound   |
| intra-layer | `ux.subview.review-inspector`      | `binds-to` | inbound   |
| intra-layer | `ux.view.claims-view`              | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`        | `binds-to` | inbound   |
| intra-layer | `ux.view.class-drawer`             | `binds-to` | inbound   |
| intra-layer | `ux.view.classes-view`             | `binds-to` | inbound   |
| intra-layer | `ux.view.create-drawer`            | `binds-to` | inbound   |
| intra-layer | `ux.view.grounding-workflows-view` | `binds-to` | inbound   |
| intra-layer | `ux.view.individual-detail-view`   | `binds-to` | inbound   |
| intra-layer | `ux.view.individual-drawer`        | `binds-to` | inbound   |
| intra-layer | `ux.view.individuals-view`         | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`          | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`     | `binds-to` | inbound   |
| intra-layer | `ux.view.relationships-view`       | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`     | `binds-to` | inbound   |

### useClearClaimVerdict {#useclearclaimverdict}

**ID**: `ux.dataconfig.use-clear-claim-verdict`

**Type**: `dataconfig`

DELETE /api/claims/\{claim_id\}/verdict.

#### Attributes

| Name   | Value                             |
| ------ | --------------------------------- |
| source | api                               |
| target | api.operation.clear-claim-verdict |

#### Relationships

| Type        | Related Element               | Predicate  | Direction |
| ----------- | ----------------------------- | ---------- | --------- |
| inter-layer | `api.response.claim-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.claim-inspector`  | `binds-to` | inbound   |

### useConfig {#useconfig}

**ID**: `ux.dataconfig.use-config`

**Type**: `dataconfig`

GET /api/v1/admin/configuration.

#### Attributes

| Name   | Value                           |
| ------ | ------------------------------- |
| source | api                             |
| target | api.operation.get-configuration |

#### Relationships

| Type        | Related Element                           | Predicate  | Direction |
| ----------- | ----------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.app-configuration-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.sync-status`                  | `binds-to` | inbound   |
| intra-layer | `ux.view.app-shell-view`                  | `binds-to` | inbound   |
| intra-layer | `ux.view.settings-view`                   | `binds-to` | inbound   |
| intra-layer | `ux.view.welcome-view`                    | `binds-to` | inbound   |

### useCreateAdvocate {#usecreateadvocate}

**ID**: `ux.dataconfig.use-create-advocate`

**Type**: `dataconfig`

POST /api/advocates.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.create-advocate |

#### Relationships

| Type        | Related Element               | Predicate  | Direction |
| ----------- | ----------------------------- | ---------- | --------- |
| intra-layer | `ux.view.advocate-form-modal` | `binds-to` | inbound   |

### useCreateChangeProposal {#usecreatechangeproposal}

**ID**: `ux.dataconfig.use-create-change-proposal`

**Type**: `dataconfig`

POST /api/proposals.

#### Attributes

| Name   | Value               |
| ------ | ------------------- |
| source | api                 |
| target | POST /api/proposals |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| intra-layer | `ux.view.propose-delete-drawer`         | `binds-to` | inbound   |
| intra-layer | `ux.view.propose-mapping-change-drawer` | `binds-to` | inbound   |

### useCreateClass {#usecreateclass}

**ID**: `ux.dataconfig.use-create-class`

**Type**: `dataconfig`

POST /api/schemes/\{scheme_id\}/classes.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.create-class |

#### Relationships

| Type        | Related Element                        | Predicate  | Direction |
| ----------- | -------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.class-create-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.class-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.class-drawer`                 | `binds-to` | inbound   |
| intra-layer | `ux.view.create-drawer`                | `binds-to` | inbound   |

### useCreateConfiguration {#usecreateconfiguration}

**ID**: `ux.dataconfig.use-create-configuration`

**Type**: `dataconfig`

POST /api/pipelines/types/\{pipeline_type\}/implementations/\{impl_id\}/configurations.

#### Attributes

| Name   | Value                                       |
| ------ | ------------------------------------------- |
| source | api                                         |
| target | api.operation.create-pipeline-configuration |

#### Relationships

| Type        | Related Element                                         | Predicate  | Direction |
| ----------- | ------------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.pipeline-configuration-create-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.pipeline-configuration-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.pipelines-view`                                | `binds-to` | inbound   |

### useCreateDataset {#usecreatedataset}

**ID**: `ux.dataconfig.use-create-dataset`

**Type**: `dataconfig`

POST /api/datasets.

#### Attributes

| Name   | Value                        |
| ------ | ---------------------------- |
| source | api                          |
| target | api.operation.create-dataset |

#### Relationships

| Type        | Related Element                          | Predicate  | Direction |
| ----------- | ---------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.dataset-create-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.dataset-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.create-dataset-modal`           | `binds-to` | inbound   |

### useCreateGroundingWorkflow {#usecreategroundingworkflow}

**ID**: `ux.dataconfig.use-create-grounding-workflow`

**Type**: `dataconfig`

POST /api/reference/grounding-workflows.

#### Attributes

| Name   | Value                                   |
| ------ | --------------------------------------- |
| source | api                                     |
| target | api.operation.create-grounding-workflow |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.grounding-workflow-create` | `maps-to`  | outbound  |
| inter-layer | `api.response.grounding-workflow-response`  | `maps-to`  | outbound  |
| intra-layer | `ux.view.grounding-workflows-view`          | `binds-to` | inbound   |

### useCreateIndividual {#usecreateindividual}

**ID**: `ux.dataconfig.use-create-individual`

**Type**: `dataconfig`

POST /api/individuals.

#### Attributes

| Name   | Value                           |
| ------ | ------------------------------- |
| source | api                             |
| target | api.operation.create-individual |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.individual-create-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.individual-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.create-drawer`                     | `binds-to` | inbound   |
| intra-layer | `ux.view.individual-drawer`                 | `binds-to` | inbound   |

### useCreateProperty {#usecreateproperty}

**ID**: `ux.dataconfig.use-create-property`

**Type**: `dataconfig`

POST /api/properties.

#### Attributes

| Name   | Value                                    |
| ------ | ---------------------------------------- |
| source | api                                      |
| target | api.operation.create-property-definition |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.property-definition-create-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.property-definition-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.create-drawer`                              | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`                            | `binds-to` | inbound   |

### useCreateRelationship {#usecreaterelationship}

**ID**: `ux.dataconfig.use-create-relationship`

**Type**: `dataconfig`

POST /api/relationships.

#### Attributes

| Name   | Value                             |
| ------ | --------------------------------- |
| source | api                               |
| target | api.operation.create-relationship |

#### Relationships

| Type        | Related Element                               | Predicate  | Direction |
| ----------- | --------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.relationship-create-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.relationship-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.create-drawer`                       | `binds-to` | inbound   |
| intra-layer | `ux.view.relationship-drawer`                 | `binds-to` | inbound   |

### useCreateScheme {#usecreatescheme}

**ID**: `ux.dataconfig.use-create-scheme`

**Type**: `dataconfig`

POST /api/taxonomies/\{taxonomy_id\}/schemes.

#### Attributes

| Name   | Value                               |
| ------ | ----------------------------------- |
| source | api                                 |
| target | api.operation.create-concept-scheme |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.concept-scheme-create-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.concept-scheme-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.create-drawer`                         | `binds-to` | inbound   |
| intra-layer | `ux.view.scheme-drawer`                         | `binds-to` | inbound   |

### useCreateTaxonomy {#usecreatetaxonomy}

**ID**: `ux.dataconfig.use-create-taxonomy`

**Type**: `dataconfig`

POST /api/taxonomies.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.create-taxonomy |

#### Relationships

| Type        | Related Element                           | Predicate  | Direction |
| ----------- | ----------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.taxonomy-create-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.taxonomy-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.create-drawer`                   | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-drawer`                 | `binds-to` | inbound   |

### useDatasets {#usedatasets}

**ID**: `ux.dataconfig.use-datasets`

**Type**: `dataconfig`

GET /api/datasets.

#### Attributes

| Name   | Value                       |
| ------ | --------------------------- |
| source | api                         |
| target | api.operation.list-datasets |

#### Relationships

| Type        | Related Element                           | Predicate  | Direction |
| ----------- | ----------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.dataset-response`           | `maps-to`  | outbound  |
| intra-layer | `ux.subview.entity-navigator`             | `binds-to` | inbound   |
| intra-layer | `ux.subview.individual-extraction-wizard` | `binds-to` | inbound   |
| intra-layer | `ux.subview.review-inspector`             | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`               | `binds-to` | inbound   |
| intra-layer | `ux.view.concept-scheme-detail-view`      | `binds-to` | inbound   |
| intra-layer | `ux.view.create-drawer`                   | `binds-to` | inbound   |
| intra-layer | `ux.view.dashboard-view`                  | `binds-to` | inbound   |
| intra-layer | `ux.view.datasets-view`                   | `binds-to` | inbound   |
| intra-layer | `ux.view.extract-source-view`             | `binds-to` | inbound   |
| intra-layer | `ux.view.graph-view`                      | `binds-to` | inbound   |
| intra-layer | `ux.view.individual-detail-view`          | `binds-to` | inbound   |
| intra-layer | `ux.view.individuals-view`                | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`            | `binds-to` | inbound   |
| intra-layer | `ux.view.relationships-view`              | `binds-to` | inbound   |
| intra-layer | `ux.view.sources-view`                    | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`            | `binds-to` | inbound   |

### useDecidePair {#usedecidepair}

**ID**: `ux.dataconfig.use-decide-pair`

**Type**: `dataconfig`

POST /api/proposals/\{a_id\}/compare/\{b_id\}/decide.

#### Attributes

| Name   | Value                                |
| ------ | ------------------------------------ |
| source | api                                  |
| target | api.operation.decide-comparison-pair |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.pair-decision-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.pair-decision-response`   | `maps-to`  | outbound  |
| intra-layer | `ux.view.proposal-compare-view`         | `binds-to` | inbound   |

### useDeleteAttributeDefinition {#usedeleteattributedefinition}

**ID**: `ux.dataconfig.use-delete-attribute-definition`

**Type**: `dataconfig`

DELETE /api/attribute-definitions/\{attribute_definition_id\}. On success refreshes the class attribute lists and the edge attribute lists.

#### Attributes

| Name   | Value                                     |
| ------ | ----------------------------------------- |
| source | api                                       |
| target | api.operation.delete-attribute-definition |

#### Relationships

| Type        | Related Element                 | Predicate  | Direction |
| ----------- | ------------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.attribute-removals` | `binds-to` | inbound   |

### useDeleteClass {#usedeleteclass}

**ID**: `ux.dataconfig.use-delete-class`

**Type**: `dataconfig`

DELETE /api/classes/\{class_id\}. On success it refreshes every query under the classes root key except the deleted class's own (\[classesRoot, id, ...\]), which could only answer 404 while the drawer still shows it, and the schemes root for the scheme's class count.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.delete-class |

#### Relationships

| Type        | Related Element        | Predicate  | Direction |
| ----------- | ---------------------- | ---------- | --------- |
| intra-layer | `ux.view.class-drawer` | `binds-to` | inbound   |
| intra-layer | `ux.view.classes-view` | `binds-to` | inbound   |

### useDeleteConfiguration {#usedeleteconfiguration}

**ID**: `ux.dataconfig.use-delete-configuration`

**Type**: `dataconfig`

DELETE /api/pipeline_configurations/\{config_id\}.

#### Attributes

| Name   | Value                                       |
| ------ | ------------------------------------------- |
| source | api                                         |
| target | api.operation.delete-pipeline-configuration |

#### Relationships

| Type        | Related Element          | Predicate  | Direction |
| ----------- | ------------------------ | ---------- | --------- |
| intra-layer | `ux.view.pipelines-view` | `binds-to` | inbound   |

### useDeleteDataset {#usedeletedataset}

**ID**: `ux.dataconfig.use-delete-dataset`

**Type**: `dataconfig`

DELETE /api/datasets/\{dataset_id\}.

#### Attributes

| Name   | Value                        |
| ------ | ---------------------------- |
| source | api                          |
| target | api.operation.delete-dataset |

#### Relationships

| Type        | Related Element                          | Predicate  | Direction |
| ----------- | ---------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.dataset-deletion-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.datasets-view`                  | `binds-to` | inbound   |

### useDeleteGroundingWorkflow {#usedeletegroundingworkflow}

**ID**: `ux.dataconfig.use-delete-grounding-workflow`

**Type**: `dataconfig`

DELETE /api/reference/grounding-workflows/\{workflow_id\}.

#### Attributes

| Name   | Value                                   |
| ------ | --------------------------------------- |
| source | api                                     |
| target | api.operation.delete-grounding-workflow |

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| intra-layer | `ux.view.grounding-workflow-drawer` | `binds-to` | inbound   |
| intra-layer | `ux.view.grounding-workflows-view`  | `binds-to` | inbound   |

### useDeleteIndividual {#usedeleteindividual}

**ID**: `ux.dataconfig.use-delete-individual`

**Type**: `dataconfig`

DELETE /api/individuals/\{individual_id\}.

#### Attributes

| Name   | Value                           |
| ------ | ------------------------------- |
| source | api                             |
| target | api.operation.delete-individual |

#### Relationships

| Type        | Related Element             | Predicate  | Direction |
| ----------- | --------------------------- | ---------- | --------- |
| intra-layer | `ux.view.individual-drawer` | `binds-to` | inbound   |
| intra-layer | `ux.view.individuals-view`  | `binds-to` | inbound   |

### useDeleteProperty {#usedeleteproperty}

**ID**: `ux.dataconfig.use-delete-property`

**Type**: `dataconfig`

DELETE /api/properties/\{property_id\}. On success it refreshes every query under the properties root key except the deleted property's own (its edge attributes), which could only answer 404 while the drawer still shows it, and the content counts root (property counts by domain class).

#### Attributes

| Name   | Value                                    |
| ------ | ---------------------------------------- |
| source | api                                      |
| target | api.operation.delete-property-definition |

#### Relationships

| Type        | Related Element           | Predicate  | Direction |
| ----------- | ------------------------- | ---------- | --------- |
| intra-layer | `ux.view.properties-view` | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer` | `binds-to` | inbound   |

### useDeleteRelationship {#usedeleterelationship}

**ID**: `ux.dataconfig.use-delete-relationship`

**Type**: `dataconfig`

DELETE /api/relationships/\{relationship_id\}.

#### Attributes

| Name   | Value                             |
| ------ | --------------------------------- |
| source | api                               |
| target | api.operation.delete-relationship |

#### Relationships

| Type        | Related Element               | Predicate  | Direction |
| ----------- | ----------------------------- | ---------- | --------- |
| intra-layer | `ux.view.relationship-drawer` | `binds-to` | inbound   |
| intra-layer | `ux.view.relationships-view`  | `binds-to` | inbound   |

### useDeleteScheme {#usedeletescheme}

**ID**: `ux.dataconfig.use-delete-scheme`

**Type**: `dataconfig`

DELETE /api/schemes/\{scheme_id\}.

#### Attributes

| Name   | Value                               |
| ------ | ----------------------------------- |
| source | api                                 |
| target | api.operation.delete-concept-scheme |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| intra-layer | `ux.view.concept-schemes-index-view` | `binds-to` | inbound   |
| intra-layer | `ux.view.scheme-drawer`              | `binds-to` | inbound   |

### useDeleteTaxonomy {#usedeletetaxonomy}

**ID**: `ux.dataconfig.use-delete-taxonomy`

**Type**: `dataconfig`

DELETE /api/taxonomies/\{taxonomy_id\}.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.delete-taxonomy |

#### Relationships

| Type        | Related Element           | Predicate  | Direction |
| ----------- | ------------------------- | ---------- | --------- |
| intra-layer | `ux.view.taxonomies-view` | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-drawer` | `binds-to` | inbound   |

### useDemoDatasets {#usedemodatasets}

**ID**: `ux.dataconfig.use-demo-datasets`

**Type**: `dataconfig`

GET /api/v1/admin/demo-datasets.

#### Attributes

| Name   | Value                            |
| ------ | -------------------------------- |
| source | api                              |
| target | api.operation.list-demo-datasets |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.demo-dataset-descriptor-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.hierarchy-tree`                     | `binds-to` | inbound   |

### useDrSpecDrift {#usedrspecdrift}

**ID**: `ux.dataconfig.use-dr-spec-drift`

**Type**: `dataconfig`

POST /api/v1/interchange/dr-spec/drift.

#### Attributes

| Name   | Value                       |
| ------ | --------------------------- |
| source | api                         |
| target | api.operation.dr-spec-drift |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.dr-spec-drift-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.drift-response`           | `maps-to`  | outbound  |
| intra-layer | `ux.view.dr-spec-drift-dialog`          | `binds-to` | inbound   |

### useEdgeAttributes {#useedgeattributes}

**ID**: `ux.dataconfig.use-edge-attributes`

**Type**: `dataconfig`

GET /api/properties/\{property_id\}/attributes.

#### Attributes

| Name   | Value                              |
| ------ | ---------------------------------- |
| source | api                                |
| target | api.operation.list-edge-attributes |

#### Relationships

| Type        | Related Element                              | Predicate  | Direction |
| ----------- | -------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.attribute-definition-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.property-drawer`                    | `binds-to` | inbound   |

### useEnqueueBatchRuns {#useenqueuebatchruns}

**ID**: `ux.dataconfig.use-enqueue-batch-runs`

**Type**: `dataconfig`

POST /api/pipelines/batches, then POST /api/pipelines/batches/\{id\}/runs: one run per spec in one batch.

#### Attributes

| Name   | Value                            |
| ------ | -------------------------------- |
| source | api                              |
| target | api.operation.enqueue-batch-runs |

#### Relationships

| Type        | Related Element                              | Predicate  | Direction |
| ----------- | -------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.enqueue-batch-runs-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.enqueue-batch-runs-response`   | `maps-to`  | outbound  |
| intra-layer | `ux.subview.schema-grounding-wizard`         | `binds-to` | inbound   |

### useEntitiesById {#useentitiesbyid}

**ID**: `ux.dataconfig.use-entities-by-id`

**Type**: `dataconfig`

GET /api/classes, GET /api/individuals, GET /api/properties, GET /api/taxonomies, GET /api/schemes.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.list-classes |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.class-response`               | `maps-to`  | outbound  |
| inter-layer | `api.response.concept-scheme-response`      | `maps-to`  | outbound  |
| inter-layer | `api.response.individual-response`          | `maps-to`  | outbound  |
| inter-layer | `api.response.property-definition-response` | `maps-to`  | outbound  |
| inter-layer | `api.response.taxonomy-response`            | `maps-to`  | outbound  |
| intra-layer | `ux.subview.connection-refinement-wizard`   | `binds-to` | inbound   |
| intra-layer | `ux.subview.definition-refinement-wizard`   | `binds-to` | inbound   |
| intra-layer | `ux.subview.individual-extraction-wizard`   | `binds-to` | inbound   |
| intra-layer | `ux.subview.schema-extraction-wizard`       | `binds-to` | inbound   |
| intra-layer | `ux.subview.schema-grounding-wizard`        | `binds-to` | inbound   |
| intra-layer | `ux.view.claims-view`                       | `binds-to` | inbound   |

### useEntityCounts {#useentitycounts}

**ID**: `ux.dataconfig.use-entity-counts`

**Type**: `dataconfig`

GET /api/taxonomies, GET /api/schemes, GET /api/classes, GET /api/individuals, GET /api/properties, GET /api/relationships.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.list-taxonomies |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.class-response`               | `maps-to`  | outbound  |
| inter-layer | `api.response.concept-scheme-response`      | `maps-to`  | outbound  |
| inter-layer | `api.response.individual-response`          | `maps-to`  | outbound  |
| inter-layer | `api.response.property-definition-response` | `maps-to`  | outbound  |
| inter-layer | `api.response.relationship-response`        | `maps-to`  | outbound  |
| inter-layer | `api.response.taxonomy-response`            | `maps-to`  | outbound  |
| intra-layer | `ux.view.app-shell-view`                    | `binds-to` | inbound   |
| intra-layer | `ux.view.classes-view`                      | `binds-to` | inbound   |
| intra-layer | `ux.view.concept-schemes-index-view`        | `binds-to` | inbound   |
| intra-layer | `ux.view.properties-view`                   | `binds-to` | inbound   |
| intra-layer | `ux.view.relationships-view`                | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomies-view`                   | `binds-to` | inbound   |

### useEntitySources {#useentitysources}

**ID**: `ux.dataconfig.use-entity-sources`

**Type**: `dataconfig`

GET /api/individuals/\{individual_id\}/sources, GET /api/relationships/\{relationship_id\}/sources, GET /api/classes/\{class_id\}/sources.

#### Attributes

| Name   | Value                                |
| ------ | ------------------------------------ |
| source | api                                  |
| target | api.operation.get-individual-sources |

#### Relationships

| Type        | Related Element                       | Predicate  | Direction |
| ----------- | ------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.entity-source-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.class-detail-view`           | `binds-to` | inbound   |
| intra-layer | `ux.view.individual-detail-view`      | `binds-to` | inbound   |
| intra-layer | `ux.view.relationship-drawer`         | `binds-to` | inbound   |

### useEntityTypeQuery {#useentitytypequery}

**ID**: `ux.dataconfig.use-entity-type-query`

**Type**: `dataconfig`

GET /api/classes, GET /api/individuals, GET /api/properties, GET /api/taxonomies, GET /api/schemes.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.list-classes |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.class-response`               | `maps-to`  | outbound  |
| inter-layer | `api.response.concept-scheme-response`      | `maps-to`  | outbound  |
| inter-layer | `api.response.individual-response`          | `maps-to`  | outbound  |
| inter-layer | `api.response.property-definition-response` | `maps-to`  | outbound  |
| inter-layer | `api.response.taxonomy-response`            | `maps-to`  | outbound  |
| intra-layer | `ux.subview.connection-refinement-wizard`   | `binds-to` | inbound   |
| intra-layer | `ux.subview.definition-refinement-wizard`   | `binds-to` | inbound   |
| intra-layer | `ux.subview.individual-extraction-wizard`   | `binds-to` | inbound   |
| intra-layer | `ux.subview.schema-extraction-wizard`       | `binds-to` | inbound   |
| intra-layer | `ux.subview.schema-grounding-wizard`        | `binds-to` | inbound   |
| intra-layer | `ux.view.claims-view`                       | `binds-to` | inbound   |

### useExportBundle {#useexportbundle}

**ID**: `ux.dataconfig.use-export-bundle`

**Type**: `dataconfig`

GET /api/v1/interchange/bundles/\{taxonomy_id\}.

#### Attributes

| Name   | Value                       |
| ------ | --------------------------- |
| source | api                         |
| target | api.operation.export-bundle |

#### Relationships

| Type        | Related Element                | Predicate  | Direction |
| ----------- | ------------------------------ | ---------- | --------- |
| intra-layer | `ux.view.taxonomy-detail-view` | `binds-to` | inbound   |

### useExportClaims {#useexportclaims}

**ID**: `ux.dataconfig.use-export-claims`

**Type**: `dataconfig`

GET /api/taxonomies/\{taxonomy_id\}/claims/export.

#### Attributes

| Name   | Value                       |
| ------ | --------------------------- |
| source | api                         |
| target | api.operation.export-claims |

#### Relationships

| Type        | Related Element       | Predicate  | Direction |
| ----------- | --------------------- | ---------- | --------- |
| intra-layer | `ux.view.claims-view` | `binds-to` | inbound   |

### useExportGold {#useexportgold}

**ID**: `ux.dataconfig.use-export-gold`

**Type**: `dataconfig`

GET /api/taxonomies/\{taxonomy_id\}/gold/export: downloads the taxonomy's gold as JSONL.

#### Attributes

| Name   | Value                     |
| ------ | ------------------------- |
| source | api                       |
| target | api.operation.export-gold |

#### Relationships

| Type        | Related Element                       | Predicate  | Direction |
| ----------- | ------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.gold-decision-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.export-gold-button`       | `binds-to` | inbound   |

### useExportProposalDecisions {#useexportproposaldecisions}

**ID**: `ux.dataconfig.use-export-proposal-decisions`

**Type**: `dataconfig`

GET /api/proposals/\{proposal_id\}/decisions.

#### Attributes

| Name   | Value                                |
| ------ | ------------------------------------ |
| source | api                                  |
| target | api.operation.get-proposal-decisions |

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| inter-layer | `api.response.dr-decision-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.proposal-detail-view`      | `binds-to` | inbound   |

### useExtractSource {#useextractsource}

**ID**: `ux.dataconfig.use-extract-source`

**Type**: `dataconfig`

POST /api/sources/\{source_id\}/extract.

#### Attributes

| Name   | Value                        |
| ------ | ---------------------------- |
| source | api                          |
| target | api.operation.extract-source |

#### Relationships

| Type        | Related Element                          | Predicate  | Direction |
| ----------- | ---------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.source-extract-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.source-extract-response`   | `maps-to`  | outbound  |
| intra-layer | `ux.view.extract-source-view`            | `binds-to` | inbound   |

### useExtractionRun {#useextractionrun}

**ID**: `ux.dataconfig.use-extraction-run`

**Type**: `dataconfig`

GET /api/pipelines/runs/\{run_id\}.

#### Attributes

| Name   | Value                          |
| ------ | ------------------------------ |
| source | api                            |
| target | api.operation.get-pipeline-run |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.pipeline-run-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.extract-source-view`        | `binds-to` | inbound   |
| intra-layer | `ux.view.sources-view`               | `binds-to` | inbound   |

### useGraphMetrics {#usegraphmetrics}

**ID**: `ux.dataconfig.use-graph-metrics`

**Type**: `dataconfig`

GET /api/graph/metrics.

#### Attributes

| Name   | Value                           |
| ------ | ------------------------------- |
| source | api                             |
| target | api.operation.get-graph-metrics |

#### Relationships

| Type        | Related Element                       | Predicate  | Direction |
| ----------- | ------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.graph-metrics-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.metrics-panel`            | `binds-to` | inbound   |

### useGraphView {#usegraphview}

**ID**: `ux.dataconfig.use-graph-view`

**Type**: `dataconfig`

GET /api/graph/view.

#### Attributes

| Name   | Value                        |
| ------ | ---------------------------- |
| source | api                          |
| target | api.operation.get-graph-view |

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| inter-layer | `api.response.graph-view-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.graph-view`               | `binds-to` | inbound   |

### useGroundingWorkflow {#usegroundingworkflow}

**ID**: `ux.dataconfig.use-grounding-workflow`

**Type**: `dataconfig`

GET /api/reference/grounding-workflows/\{workflow_id\}.

#### Attributes

| Name   | Value                                |
| ------ | ------------------------------------ |
| source | api                                  |
| target | api.operation.get-grounding-workflow |

#### Relationships

| Type        | Related Element                            | Predicate  | Direction |
| ----------- | ------------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.grounding-workflow-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.grounding-workflow-drawer`        | `binds-to` | inbound   |

### useGroundingWorkflowRuns {#usegroundingworkflowruns}

**ID**: `ux.dataconfig.use-grounding-workflow-runs`

**Type**: `dataconfig`

GET /api/reference/grounding-workflows/\{workflow_id\}/runs.

#### Attributes

| Name   | Value                            |
| ------ | -------------------------------- |
| source | api                              |
| target | api.operation.list-workflow-runs |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.workflow-run-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.grounding-workflow-drawer`  | `binds-to` | inbound   |

### useGroundingWorkflows {#usegroundingworkflows}

**ID**: `ux.dataconfig.use-grounding-workflows`

**Type**: `dataconfig`

GET /api/reference/grounding-workflows.

#### Attributes

| Name   | Value                                  |
| ------ | -------------------------------------- |
| source | api                                    |
| target | api.operation.list-grounding-workflows |

#### Relationships

| Type        | Related Element                            | Predicate  | Direction |
| ----------- | ------------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.grounding-workflow-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.grounding-workflows-view`         | `binds-to` | inbound   |

### useHealth {#usehealth}

**ID**: `ux.dataconfig.use-health`

**Type**: `dataconfig`

GET /api/v1/admin/health.

#### Attributes

| Name   | Value                           |
| ------ | ------------------------------- |
| source | api                             |
| target | api.operation.get-system-health |

#### Relationships

| Type        | Related Element                       | Predicate  | Direction |
| ----------- | ------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.system-health-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.llm-key-banner`           | `binds-to` | inbound   |
| intra-layer | `ux.view.app-shell-view`              | `binds-to` | inbound   |
| intra-layer | `ux.view.dashboard-view`              | `binds-to` | inbound   |
| intra-layer | `ux.view.pipelines-view`              | `binds-to` | inbound   |

### useIndividual {#useindividual}

**ID**: `ux.dataconfig.use-individual`

**Type**: `dataconfig`

GET /api/individuals/\{individual_id\}.

#### Attributes

| Name   | Value                        |
| ------ | ---------------------------- |
| source | api                          |
| target | api.operation.get-individual |

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| inter-layer | `api.response.individual-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.individual-detail-view`   | `binds-to` | inbound   |
| intra-layer | `ux.view.individual-drawer`        | `binds-to` | inbound   |

### useIndividualInheritedProperties {#useindividualinheritedproperties}

**ID**: `ux.dataconfig.use-individual-inherited-properties`

**Type**: `dataconfig`

GET /api/individuals/\{individual_id\}/inherited-properties.

#### Attributes

| Name   | Value                                             |
| ------ | ------------------------------------------------- |
| source | api                                               |
| target | api.operation.get-individual-inherited-properties |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.data-property-value-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.individual-drawer`                 | `binds-to` | inbound   |

### useIndividualSearch {#useindividualsearch}

**ID**: `ux.dataconfig.use-individual-search`

**Type**: `dataconfig`

GET /api/individuals.

#### Attributes

| Name   | Value                          |
| ------ | ------------------------------ |
| source | api                            |
| target | api.operation.list-individuals |

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| inter-layer | `api.response.individual-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.app-shell-view`           | `binds-to` | inbound   |

### useIndividuals {#useindividuals}

**ID**: `ux.dataconfig.use-individuals`

**Type**: `dataconfig`

GET /api/individuals.

#### Attributes

| Name   | Value                          |
| ------ | ------------------------------ |
| source | api                            |
| target | api.operation.list-individuals |

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| inter-layer | `api.response.individual-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.entity-navigator`      | `binds-to` | inbound   |
| intra-layer | `ux.subview.hierarchy-tree`        | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`        | `binds-to` | inbound   |
| intra-layer | `ux.view.class-drawer`             | `binds-to` | inbound   |
| intra-layer | `ux.view.dashboard-view`           | `binds-to` | inbound   |
| intra-layer | `ux.view.individual-detail-view`   | `binds-to` | inbound   |
| intra-layer | `ux.view.individuals-view`         | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`     | `binds-to` | inbound   |

### useIndividualsByIds {#useindividualsbyids}

**ID**: `ux.dataconfig.use-individuals-by-ids`

**Type**: `dataconfig`

GET /api/individuals.

#### Attributes

| Name   | Value                          |
| ------ | ------------------------------ |
| source | api                            |
| target | api.operation.list-individuals |

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| inter-layer | `api.response.individual-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.review-inspector`      | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`        | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`          | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`     | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`     | `binds-to` | inbound   |

### useIndividualsInClasses {#useindividualsinclasses}

**ID**: `ux.dataconfig.use-individuals-in-classes`

**Type**: `dataconfig`

GET /api/individuals.

#### Attributes

| Name   | Value                          |
| ------ | ------------------------------ |
| source | api                            |
| target | api.operation.list-individuals |

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| inter-layer | `api.response.individual-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.individual-drawer`        | `binds-to` | inbound   |

### useInspectorModel {#useinspectormodel}

**ID**: `ux.dataconfig.use-inspector-model`

**Type**: `dataconfig`

Derives the inspector's data for any operation of a proposal (pills, evidence, the change, why, decided record, verbs, applicable reason codes) from the proposal and the entities it names.

#### Attributes

| Name   | Value                                 |
| ------ | ------------------------------------- |
| source | state                                 |
| target | api.response.change-proposal-response |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.change-proposal-response` | `maps-to`  | outbound  |
| intra-layer | `ux.actioncomponent.wide-diff-button`   | `binds-to` | inbound   |
| intra-layer | `ux.subview.review-elements-pane`       | `binds-to` | inbound   |
| intra-layer | `ux.subview.review-inspector`           | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`          | `binds-to` | inbound   |
| intra-layer | `ux.view.wide-diff-overlay`             | `binds-to` | inbound   |

### useLitmusTests {#uselitmustests}

**ID**: `ux.dataconfig.use-litmus-tests`

**Type**: `dataconfig`

GET /api/litmus-tests?entity_id= for each entity given.

#### Attributes

| Name   | Value                           |
| ------ | ------------------------------- |
| source | api                             |
| target | api.operation.list-litmus-tests |

#### Relationships

| Type        | Related Element                 | Predicate  | Direction |
| ----------- | ------------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.litmus-tests-panel` | `binds-to` | inbound   |

### useLitmusTestsByIds {#uselitmustestsbyids}

**ID**: `ux.dataconfig.use-litmus-tests-by-ids`

**Type**: `dataconfig`

GET /api/litmus-tests/\{test_id\} for each test id given (the tests litmus operations name by id), for their question.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | /api/litmus-tests/\{test_id\} |

#### Relationships

| Type        | Related Element               | Predicate  | Direction |
| ----------- | ----------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.litmus-operation` | `binds-to` | inbound   |

### useLoadDemoDataset {#useloaddemodataset}

**ID**: `ux.dataconfig.use-load-demo-dataset`

**Type**: `dataconfig`

POST /api/v1/admin/demo-datasets/\{name\}/load.

#### Attributes

| Name   | Value                           |
| ------ | ------------------------------- |
| source | api                             |
| target | api.operation.load-demo-dataset |

#### Relationships

| Type        | Related Element                           | Predicate  | Direction |
| ----------- | ----------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.demo-dataset-load-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.hierarchy-tree`               | `binds-to` | inbound   |

### useMapping {#usemapping}

**ID**: `ux.dataconfig.use-mapping`

**Type**: `dataconfig`

GET /api/mappings/\{mapping_id\}.

#### Attributes

| Name   | Value                            |
| ------ | -------------------------------- |
| source | api                              |
| target | GET /api/mappings/\{mapping_id\} |

#### Relationships

| Type        | Related Element                   | Predicate  | Direction |
| ----------- | --------------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.blocked-change-fixes` | `binds-to` | inbound   |
| intra-layer | `ux.subview.operation-rule`       | `binds-to` | inbound   |
| intra-layer | `ux.view.mapping-detail-view`     | `binds-to` | inbound   |

### useMappingCheck {#usemappingcheck}

**ID**: `ux.dataconfig.use-mapping-check`

**Type**: `dataconfig`

GET /api/mappings/\{mapping_id\}/check.

#### Attributes

| Name   | Value                                  |
| ------ | -------------------------------------- |
| source | api                                    |
| target | GET /api/mappings/\{mapping_id\}/check |

#### Relationships

| Type        | Related Element               | Predicate  | Direction |
| ----------- | ----------------------------- | ---------- | --------- |
| intra-layer | `ux.view.mapping-detail-view` | `binds-to` | inbound   |

### useMappingChoices {#usemappingchoices}

**ID**: `ux.dataconfig.use-mapping-choices`

**Type**: `dataconfig`

GET /api/mappings/\{mapping_id\}/choices.

#### Attributes

| Name   | Value                                    |
| ------ | ---------------------------------------- |
| source | api                                      |
| target | GET /api/mappings/\{mapping_id\}/choices |

#### Relationships

| Type        | Related Element                  | Predicate  | Direction |
| ----------- | -------------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.mapping-rule-editor` | `binds-to` | inbound   |

### useMappingRulesAtRisk {#usemappingrulesatrisk}

**ID**: `ux.dataconfig.use-mapping-rules-at-risk`

**Type**: `dataconfig`

GET /api/mappings/\{mapping_id\}/at-risk.

#### Attributes

| Name   | Value                                |
| ------ | ------------------------------------ |
| source | api                                  |
| target | /api/mappings/\{mapping_id\}/at-risk |

#### Relationships

| Type        | Related Element               | Predicate  | Direction |
| ----------- | ----------------------------- | ---------- | --------- |
| intra-layer | `ux.view.mapping-detail-view` | `binds-to` | inbound   |

### useMappingUses {#usemappinguses}

**ID**: `ux.dataconfig.use-mapping-uses`

**Type**: `dataconfig`

GET /api/mappings/uses.

#### Attributes

| Name   | Value                           |
| ------ | ------------------------------- |
| source | api                             |
| target | api.operation.list-mapping-uses |

#### Relationships

| Type        | Related Element              | Predicate  | Direction |
| ----------- | ---------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.mapping-used-by` | `binds-to` | inbound   |
| intra-layer | `ux.view.class-drawer`       | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`    | `binds-to` | inbound   |

### useMappings {#usemappings}

**ID**: `ux.dataconfig.use-mappings`

**Type**: `dataconfig`

GET /api/mappings (a taxonomy's mappings).

#### Attributes

| Name   | Value             |
| ------ | ----------------- |
| source | api               |
| target | GET /api/mappings |

#### Relationships

| Type        | Related Element                | Predicate  | Direction |
| ----------- | ------------------------------ | ---------- | --------- |
| intra-layer | `ux.view.taxonomy-detail-view` | `binds-to` | inbound   |

### useMcpConnection {#usemcpconnection}

**ID**: `ux.dataconfig.use-mcp-connection`

**Type**: `dataconfig`

GET /api/v1/admin/mcp.

#### Attributes

| Name   | Value                                    |
| ------ | ---------------------------------------- |
| source | api                                      |
| target | api.operation.get-mcp-connection-details |

#### Relationships

| Type        | Related Element                        | Predicate  | Direction |
| ----------- | -------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.mcp-connection-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.mcp-connection-panel`      | `binds-to` | inbound   |

### useMeasureLitmusTest {#usemeasurelitmustest}

**ID**: `ux.dataconfig.use-measure-litmus-test`

**Type**: `dataconfig`

POST /api/litmus-tests/\{test_id\}/measure; refreshes the litmus test lists after.

#### Attributes

| Name   | Value                             |
| ------ | --------------------------------- |
| source | api                               |
| target | api.operation.measure-litmus-test |

#### Relationships

| Type        | Related Element                 | Predicate  | Direction |
| ----------- | ------------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.litmus-tests-panel` | `binds-to` | inbound   |

### useMoveClass {#usemoveclass}

**ID**: `ux.dataconfig.use-move-class`

**Type**: `dataconfig`

POST /api/classes/\{class_id\}/move.

#### Attributes

| Name   | Value                    |
| ------ | ------------------------ |
| source | api                      |
| target | api.operation.move-class |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.requestbody.class-move-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.class-response`        | `maps-to`  | outbound  |
| intra-layer | `ux.view.class-drawer`               | `binds-to` | inbound   |
| intra-layer | `ux.view.classes-view`               | `binds-to` | inbound   |

### useMoveScheme {#usemovescheme}

**ID**: `ux.dataconfig.use-move-scheme`

**Type**: `dataconfig`

PUT /api/schemes/\{scheme_id\}.

#### Attributes

| Name   | Value                               |
| ------ | ----------------------------------- |
| source | api                                 |
| target | api.operation.update-concept-scheme |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.concept-scheme-update-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.concept-scheme-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.concept-schemes-index-view`            | `binds-to` | inbound   |

### usePanel {#usepanel}

**ID**: `ux.dataconfig.use-panel`

**Type**: `dataconfig`

GET /api/taxonomies/\{taxonomy_id\}/advocates.

#### Attributes

| Name   | Value                   |
| ------ | ----------------------- |
| source | api                     |
| target | api.operation.get-panel |

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.taxonomy-panel-editor` | `binds-to` | inbound   |

### useParameterBounds {#useparameterbounds}

**ID**: `ux.dataconfig.use-parameter-bounds`

**Type**: `dataconfig`

Reads the parameter ranges from the served OpenAPI document (/openapi.json).

#### Attributes

| Name   | Value                                            |
| ------ | ------------------------------------------------ |
| source | api                                              |
| target | api.openapidocument.context-studio-open-api-spec |

#### Relationships

| Type        | Related Element          | Predicate  | Direction |
| ----------- | ------------------------ | ---------- | --------- |
| intra-layer | `ux.view.pipelines-view` | `binds-to` | inbound   |

### usePipelineCandidates {#usepipelinecandidates}

**ID**: `ux.dataconfig.use-pipeline-candidates`

**Type**: `dataconfig`

GET /api/pipelines/runs/\{run_id\}/candidates.

#### Attributes

| Name   | Value                                         |
| ------ | --------------------------------------------- |
| source | api                                           |
| target | api.operation.get-pipeline-candidates-generic |

#### Relationships

| Type        | Related Element               | Predicate  | Direction |
| ----------- | ----------------------------- | ---------- | --------- |
| inter-layer | `api.response.candidate-item` | `maps-to`  | outbound  |
| intra-layer | `ux.view.class-drawer`        | `binds-to` | inbound   |
| intra-layer | `ux.view.create-drawer`       | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`     | `binds-to` | inbound   |
| intra-layer | `ux.view.scheme-drawer`       | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-drawer`     | `binds-to` | inbound   |

### usePipelineConfigurations {#usepipelineconfigurations}

**ID**: `ux.dataconfig.use-pipeline-configurations`

**Type**: `dataconfig`

GET /api/pipelines/types/\{pipeline_type\}/implementations/\{impl_id\}/configurations.

#### Attributes

| Name   | Value                                      |
| ------ | ------------------------------------------ |
| source | api                                        |
| target | api.operation.list-pipeline-configurations |

#### Relationships

| Type        | Related Element                                | Predicate  | Direction |
| ----------- | ---------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.pipeline-configuration-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.connection-refinement-wizard`      | `binds-to` | inbound   |
| intra-layer | `ux.subview.definition-refinement-wizard`      | `binds-to` | inbound   |
| intra-layer | `ux.subview.individual-extraction-wizard`      | `binds-to` | inbound   |
| intra-layer | `ux.subview.schema-extraction-wizard`          | `binds-to` | inbound   |
| intra-layer | `ux.subview.schema-grounding-wizard`           | `binds-to` | inbound   |
| intra-layer | `ux.view.advocate-form-modal`                  | `binds-to` | inbound   |
| intra-layer | `ux.view.extract-source-view`                  | `binds-to` | inbound   |
| intra-layer | `ux.view.pipelines-view`                       | `binds-to` | inbound   |

### usePipelineImplementations {#usepipelineimplementations}

**ID**: `ux.dataconfig.use-pipeline-implementations`

**Type**: `dataconfig`

GET /api/pipelines/types/\{pipeline_type\}/implementations.

#### Attributes

| Name   | Value                              |
| ------ | ---------------------------------- |
| source | api                                |
| target | api.operation.list-implementations |

#### Relationships

| Type        | Related Element                           | Predicate  | Direction |
| ----------- | ----------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.implementation-response`    | `maps-to`  | outbound  |
| intra-layer | `ux.subview.connection-refinement-wizard` | `binds-to` | inbound   |
| intra-layer | `ux.subview.definition-refinement-wizard` | `binds-to` | inbound   |
| intra-layer | `ux.subview.individual-extraction-wizard` | `binds-to` | inbound   |
| intra-layer | `ux.subview.schema-extraction-wizard`     | `binds-to` | inbound   |
| intra-layer | `ux.subview.schema-grounding-wizard`      | `binds-to` | inbound   |
| intra-layer | `ux.view.extract-source-view`             | `binds-to` | inbound   |
| intra-layer | `ux.view.pipeline-runs-view`              | `binds-to` | inbound   |
| intra-layer | `ux.view.pipelines-view`                  | `binds-to` | inbound   |

### usePipelineRun {#usepipelinerun}

**ID**: `ux.dataconfig.use-pipeline-run`

**Type**: `dataconfig`

GET /api/pipelines/runs/\{run_id\}.

#### Attributes

| Name   | Value                          |
| ------ | ------------------------------ |
| source | api                            |
| target | api.operation.get-pipeline-run |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.pipeline-run-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.class-drawer`               | `binds-to` | inbound   |
| intra-layer | `ux.view.create-drawer`              | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`            | `binds-to` | inbound   |
| intra-layer | `ux.view.run-detail-drawer`          | `binds-to` | inbound   |
| intra-layer | `ux.view.scheme-drawer`              | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-drawer`            | `binds-to` | inbound   |

### usePipelineRunChangeEvents {#usepipelinerunchangeevents}

**ID**: `ux.dataconfig.use-pipeline-run-change-events`

**Type**: `dataconfig`

GET /api/pipelines/runs/\{run_id\}/change-events.

#### Attributes

| Name   | Value                                        |
| ------ | -------------------------------------------- |
| source | api                                          |
| target | api.operation.get-pipeline-run-change-events |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.versioning-change-event-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.run-detail-drawer`                     | `binds-to` | inbound   |

### usePipelineRuns {#usepipelineruns}

**ID**: `ux.dataconfig.use-pipeline-runs`

**Type**: `dataconfig`

GET /api/pipelines/runs.

#### Attributes

| Name   | Value                                 |
| ------ | ------------------------------------- |
| source | api                                   |
| target | api.operation.get-pipeline-executions |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.pipeline-run-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.pipeline-runs-view`         | `binds-to` | inbound   |

### usePipelineTypes {#usepipelinetypes}

**ID**: `ux.dataconfig.use-pipeline-types`

**Type**: `dataconfig`

GET /api/pipelines/types.

#### Attributes

| Name   | Value                             |
| ------ | --------------------------------- |
| source | api                               |
| target | api.operation.list-pipeline-types |

#### Relationships

| Type        | Related Element                       | Predicate  | Direction |
| ----------- | ------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.pipeline-type-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.pipeline-runs-view`          | `binds-to` | inbound   |
| intra-layer | `ux.view.pipelines-view`              | `binds-to` | inbound   |

### usePredicatesByIds {#usepredicatesbyids}

**ID**: `ux.dataconfig.use-predicates-by-ids`

**Type**: `dataconfig`

GET /api/predicates.

#### Attributes

| Name   | Value                                |
| ------ | ------------------------------------ |
| source | api                                  |
| target | api.operation.list-predicates-by-ids |

#### Relationships

| Type        | Related Element                   | Predicate  | Direction |
| ----------- | --------------------------------- | ---------- | --------- |
| inter-layer | `api.response.predicate-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.review-inspector`     | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`       | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`         | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`    | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`    | `binds-to` | inbound   |

### usePreviewChangeProposal {#usepreviewchangeproposal}

**ID**: `ux.dataconfig.use-preview-change-proposal`

**Type**: `dataconfig`

POST /api/proposals?dry_run=true: the proposal as it would be stored (blockers, mapping_in_use with suggested fixes), nothing stored.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.create-proposal |

#### Relationships

| Type        | Related Element                 | Predicate  | Direction |
| ----------- | ------------------------------- | ---------- | --------- |
| intra-layer | `ux.view.propose-delete-drawer` | `binds-to` | inbound   |

### useProperties {#useproperties}

**ID**: `ux.dataconfig.use-properties`

**Type**: `dataconfig`

GET /api/properties.

#### Attributes

| Name   | Value                                   |
| ------ | --------------------------------------- |
| source | api                                     |
| target | api.operation.list-property-definitions |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.property-definition-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.class-detail-view`                 | `binds-to` | inbound   |
| intra-layer | `ux.view.create-drawer`                     | `binds-to` | inbound   |
| intra-layer | `ux.view.properties-view`                   | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-compare-view`             | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`              | `binds-to` | inbound   |
| intra-layer | `ux.view.relationship-drawer`               | `binds-to` | inbound   |

### usePropertiesByIds {#usepropertiesbyids}

**ID**: `ux.dataconfig.use-properties-by-ids`

**Type**: `dataconfig`

GET /api/properties.

#### Attributes

| Name   | Value                                   |
| ------ | --------------------------------------- |
| source | api                                     |
| target | api.operation.list-property-definitions |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.property-definition-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.claim-inspector`                | `binds-to` | inbound   |
| intra-layer | `ux.subview.review-inspector`               | `binds-to` | inbound   |
| intra-layer | `ux.view.claims-view`                       | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`                 | `binds-to` | inbound   |
| intra-layer | `ux.view.class-drawer`                      | `binds-to` | inbound   |
| intra-layer | `ux.view.individual-detail-view`            | `binds-to` | inbound   |
| intra-layer | `ux.view.individual-drawer`                 | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`                   | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`              | `binds-to` | inbound   |
| intra-layer | `ux.view.relationship-drawer`               | `binds-to` | inbound   |
| intra-layer | `ux.view.relationships-view`                | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`              | `binds-to` | inbound   |

### useProposalComparison {#useproposalcomparison}

**ID**: `ux.dataconfig.use-proposal-comparison`

**Type**: `dataconfig`

GET /api/proposals/\{a_id\}/compare/\{b_id\}.

#### Attributes

| Name   | Value                           |
| ------ | ------------------------------- |
| source | api                             |
| target | api.operation.compare-proposals |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.proposal-comparison-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.proposal-compare-view`             | `binds-to` | inbound   |

### useProposalDecisions {#useproposaldecisions}

**ID**: `ux.dataconfig.use-proposal-decisions`

**Type**: `dataconfig`

GET /api/taxonomies/\{taxonomy_id\}/gold.

#### Attributes

| Name   | Value                   |
| ------ | ----------------------- |
| source | api                     |
| target | api.operation.list-gold |

#### Relationships

| Type        | Related Element                       | Predicate  | Direction |
| ----------- | ------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.gold-decision-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.proposal-detail-view`        | `binds-to` | inbound   |

### useProposalOpinions {#useproposalopinions}

**ID**: `ux.dataconfig.use-proposal-opinions`

**Type**: `dataconfig`

Reads a proposal's opinions, re-reading every two seconds while a run asks.

#### Attributes

| Name   | Value                                |
| ------ | ------------------------------------ |
| source | api                                  |
| target | api.operation.list-proposal-opinions |

#### Relationships

| Type        | Related Element             | Predicate  | Direction |
| ----------- | --------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.advocate-panel` | `binds-to` | inbound   |

### useProposeReversal {#useproposereversal}

**ID**: `ux.dataconfig.use-propose-reversal`

**Type**: `dataconfig`

POST /api/proposals/\{proposal_id\}/reversal.

#### Attributes

| Name   | Value                          |
| ------ | ------------------------------ |
| source | api                            |
| target | api.operation.propose-reversal |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.change-proposal-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.propose-reversal-dialog`       | `binds-to` | inbound   |

### useProposeReviewWhy {#useproposereviewwhy}

**ID**: `ux.dataconfig.use-propose-review-why`

**Type**: `dataconfig`

Mutation posting a reviewer's why to /api/proposals/\{id\}/why; caches the new proposal.

#### Attributes

| Name   | Value                            |
| ------ | -------------------------------- |
| source | api                              |
| target | api.operation.propose-review-why |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.change-proposal-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.capture-why`                | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`          | `binds-to` | inbound   |

### Use Propose Rule Fixes {#use-propose-rule-fixes}

**ID**: `ux.dataconfig.use-propose-rule-fixes`

**Type**: `dataconfig`

useProposeRuleFixes: the mutation behind Start a proposal on &lt;taxonomy&gt; (POST /api/proposals/rule-fixes); invalidates the proposal queries so the blocked change shows the proposal that must land first.

#### Attributes

| Name   | Value                     |
| ------ | ------------------------- |
| source | api                       |
| target | /api/proposals/rule-fixes |

#### Relationships

| Type        | Related Element                   | Predicate  | Direction |
| ----------- | --------------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.blocked-change-fixes` | `binds-to` | inbound   |

### usePublishDiffStats {#usepublishdiffstats}

**ID**: `ux.dataconfig.use-publish-diff-stats`

**Type**: `dataconfig`

GET /api/taxonomies/\{taxonomy_id\}/publish-diff.

#### Attributes

| Name   | Value                                |
| ------ | ------------------------------------ |
| source | api                                  |
| target | api.operation.get-publish-diff-stats |

#### Relationships

| Type        | Related Element                   | Predicate  | Direction |
| ----------- | --------------------------------- | ---------- | --------- |
| inter-layer | `api.response.publish-diff-stats` | `maps-to`  | outbound  |
| intra-layer | `ux.view.taxonomy-publish-dialog` | `binds-to` | inbound   |

### usePublishTaxonomy {#usepublishtaxonomy}

**ID**: `ux.dataconfig.use-publish-taxonomy`

**Type**: `dataconfig`

POST /api/taxonomies/\{taxonomy_id\}/publish.

#### Attributes

| Name   | Value                          |
| ------ | ------------------------------ |
| source | api                            |
| target | api.operation.publish-taxonomy |

#### Relationships

| Type        | Related Element                            | Predicate  | Direction |
| ----------- | ------------------------------------------ | ---------- | --------- |
| inter-layer | `api.requestbody.taxonomy-publish-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.taxonomy-response`           | `maps-to`  | outbound  |
| intra-layer | `ux.view.taxonomy-publish-dialog`          | `binds-to` | inbound   |

### usePullSync {#usepullsync}

**ID**: `ux.dataconfig.use-pull-sync`

**Type**: `dataconfig`

POST /api/v1/versioning/sync/pull.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.pull-changes |

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| inter-layer | `api.response.sync-result-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.sync-status`            | `binds-to` | inbound   |

### usePushSync {#usepushsync}

**ID**: `ux.dataconfig.use-push-sync`

**Type**: `dataconfig`

POST /api/v1/versioning/sync/push.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.push-changes |

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| inter-layer | `api.response.sync-result-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.sync-status`            | `binds-to` | inbound   |

### useReferenceStatus {#usereferencestatus}

**ID**: `ux.dataconfig.use-reference-status`

**Type**: `dataconfig`

GET /api/reference/status.

#### Attributes

| Name   | Value                              |
| ------ | ---------------------------------- |
| source | api                                |
| target | api.operation.get-reference-status |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.reference-status-response-schema` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.schema-grounding-wizard`            | `binds-to` | inbound   |
| intra-layer | `ux.view.grounding-workflows-view`              | `binds-to` | inbound   |
| intra-layer | `ux.view.reference-source-drawer`               | `binds-to` | inbound   |
| intra-layer | `ux.view.reference-sources-view`                | `binds-to` | inbound   |

### useRegisteredModels {#useregisteredmodels}

**ID**: `ux.dataconfig.use-registered-models`

**Type**: `dataconfig`

GET /api/pipelines/types/\{pipeline_type\}/implementations/\{impl_id\}/configurations.

#### Attributes

| Name   | Value                                      |
| ------ | ------------------------------------------ |
| source | api                                        |
| target | api.operation.list-pipeline-configurations |

#### Relationships

| Type        | Related Element                                | Predicate  | Direction |
| ----------- | ---------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.pipeline-configuration-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.pipelines-view`                       | `binds-to` | inbound   |

### useRejectChangeProposal {#userejectchangeproposal}

**ID**: `ux.dataconfig.use-reject-change-proposal`

**Type**: `dataconfig`

POST /api/proposals/\{proposal_id\}/reject.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.reject-proposal |

#### Relationships

| Type        | Related Element                                  | Predicate  | Direction |
| ----------- | ------------------------------------------------ | ---------- | --------- |
| inter-layer | `api.requestbody.change-proposal-reject-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.change-proposal-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.actioncomponent.bulk-select`                 | `binds-to` | inbound   |
| intra-layer | `ux.actioncomponent.reject-reason-picker`        | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`                   | `binds-to` | inbound   |

### useRelationships {#userelationships}

**ID**: `ux.dataconfig.use-relationships`

**Type**: `dataconfig`

GET /api/relationships.

#### Attributes

| Name   | Value                            |
| ------ | -------------------------------- |
| source | api                              |
| target | api.operation.list-relationships |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.relationship-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.class-drawer`               | `binds-to` | inbound   |
| intra-layer | `ux.view.individual-detail-view`     | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`            | `binds-to` | inbound   |
| intra-layer | `ux.view.relationships-view`         | `binds-to` | inbound   |

### useRelationshipsByIds {#userelationshipsbyids}

**ID**: `ux.dataconfig.use-relationships-by-ids`

**Type**: `dataconfig`

GET /api/relationships/\{relationship_id\}.

#### Attributes

| Name   | Value                          |
| ------ | ------------------------------ |
| source | api                            |
| target | api.operation.get-relationship |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.relationship-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.review-inspector`        | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`          | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`            | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`       | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`       | `binds-to` | inbound   |

### useRelationshipsTouching {#userelationshipstouching}

**ID**: `ux.dataconfig.use-relationships-touching`

**Type**: `dataconfig`

GET /api/relationships.

#### Attributes

| Name   | Value                            |
| ------ | -------------------------------- |
| source | api                              |
| target | api.operation.list-relationships |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.relationship-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.individual-drawer`          | `binds-to` | inbound   |

### useRemoveClassFromIndividual {#useremoveclassfromindividual}

**ID**: `ux.dataconfig.use-remove-class-from-individual`

**Type**: `dataconfig`

DELETE /api/individuals/\{individual_id\}/classes/\{class_id\}.

#### Attributes

| Name   | Value                                             |
| ------ | ------------------------------------------------- |
| source | api                                               |
| target | api.operation.remove-parent-class-from-individual |

#### Relationships

| Type        | Related Element             | Predicate  | Direction |
| ----------- | --------------------------- | ---------- | --------- |
| intra-layer | `ux.view.individual-drawer` | `binds-to` | inbound   |

### useRemoveSource {#useremovesource}

**ID**: `ux.dataconfig.use-remove-source`

**Type**: `dataconfig`

DELETE /api/sources/\{source_id\}.

#### Attributes

| Name   | Value                       |
| ------ | --------------------------- |
| source | api                         |
| target | api.operation.remove-source |

#### Relationships

| Type        | Related Element                | Predicate  | Direction |
| ----------- | ------------------------------ | ---------- | --------- |
| inter-layer | `api.response.source-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.sources-view`         | `binds-to` | inbound   |

### useReopenProposalOperations {#usereopenproposaloperations}

**ID**: `ux.dataconfig.use-reopen-proposal-operations`

**Type**: `dataconfig`

POST /api/proposals/\{proposal_id\}/reopen.

#### Attributes

| Name   | Value                           |
| ------ | ------------------------------- |
| source | api                             |
| target | api.operation.reopen-operations |

#### Relationships

| Type        | Related Element                                  | Predicate  | Direction |
| ----------- | ------------------------------------------------ | ---------- | --------- |
| inter-layer | `api.requestbody.change-proposal-reopen-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.change-proposal-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                   | `binds-to` | inbound   |

### useReorderIndividualClasses {#usereorderindividualclasses}

**ID**: `ux.dataconfig.use-reorder-individual-classes`

**Type**: `dataconfig`

PUT /api/individuals/\{individual_id\}/classes.

#### Attributes

| Name   | Value                                    |
| ------ | ---------------------------------------- |
| source | api                                      |
| target | api.operation.reorder-individual-classes |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.individual-class-list-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.individual-response`              | `maps-to`  | outbound  |
| intra-layer | `ux.view.individual-drawer`                     | `binds-to` | inbound   |

### useRetireAdvocate {#useretireadvocate}

**ID**: `ux.dataconfig.use-retire-advocate`

**Type**: `dataconfig`

DELETE /api/advocates/\{advocate_id\}.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.retire-advocate |

#### Relationships

| Type        | Related Element          | Predicate  | Direction |
| ----------- | ------------------------ | ---------- | --------- |
| intra-layer | `ux.view.advocates-view` | `binds-to` | inbound   |

### useRevertChangeProposal {#userevertchangeproposal}

**ID**: `ux.dataconfig.use-revert-change-proposal`

**Type**: `dataconfig`

POST /api/proposals/\{proposal_id\}/revert.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.revert-proposal |

#### Relationships

| Type        | Related Element                                | Predicate  | Direction |
| ----------- | ---------------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.change-proposal-revert-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                 | `binds-to` | inbound   |
| intra-layer | `ux.view.revert-proposal-dialog`               | `binds-to` | inbound   |

### useRevertPreview {#userevertpreview}

**ID**: `ux.dataconfig.use-revert-preview`

**Type**: `dataconfig`

GET /api/proposals/\{proposal_id\}/revert/preview.

#### Attributes

| Name   | Value                        |
| ------ | ---------------------------- |
| source | api                          |
| target | api.operation.preview-revert |

#### Relationships

| Type        | Related Element                        | Predicate  | Direction |
| ----------- | -------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.revert-preview-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.revert-proposal-dialog`       | `binds-to` | inbound   |

### useRevertRun {#userevertrun}

**ID**: `ux.dataconfig.use-revert-run`

**Type**: `dataconfig`

POST /api/pipelines/runs/\{run_id\}/revert.

#### Attributes

| Name   | Value                             |
| ------ | --------------------------------- |
| source | api                               |
| target | api.operation.revert-pipeline-run |

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| inter-layer | `api.response.revert-run-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.run-detail-drawer`        | `binds-to` | inbound   |

### useReviewValue {#usereviewvalue}

**ID**: `ux.dataconfig.use-review-value`

**Type**: `dataconfig`

GET /api/review-value.

#### Attributes

| Name   | Value                          |
| ------ | ------------------------------ |
| source | api                            |
| target | api.operation.get-review-value |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.review-value-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.review-value-view`          | `binds-to` | inbound   |

### useRunGroundingWorkflow {#userungroundingworkflow}

**ID**: `ux.dataconfig.use-run-grounding-workflow`

**Type**: `dataconfig`

POST /api/reference/grounding-workflows/\{workflow_id\}/run.

#### Attributes

| Name   | Value                                |
| ------ | ------------------------------------ |
| source | api                                  |
| target | api.operation.run-grounding-workflow |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.workflow-run-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.grounding-workflow-drawer`  | `binds-to` | inbound   |
| intra-layer | `ux.view.grounding-workflows-view`   | `binds-to` | inbound   |

### useRunPipeline {#userunpipeline}

**ID**: `ux.dataconfig.use-run-pipeline`

**Type**: `dataconfig`

POST /api/pipelines/\{pipeline_type\}/run.

#### Attributes

| Name   | Value                          |
| ------ | ------------------------------ |
| source | api                            |
| target | api.operation.execute-pipeline |

#### Relationships

| Type        | Related Element                        | Predicate  | Direction |
| ----------- | -------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.pipeline-run-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.pipeline-run-response`   | `maps-to`  | outbound  |
| intra-layer | `ux.view.class-drawer`                 | `binds-to` | inbound   |
| intra-layer | `ux.view.create-drawer`                | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`              | `binds-to` | inbound   |
| intra-layer | `ux.view.scheme-drawer`                | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-drawer`              | `binds-to` | inbound   |

### useRunWizard {#userunwizard}

**ID**: `ux.dataconfig.use-run-wizard`

**Type**: `dataconfig`

POST /api/pipelines/\{pipeline_type\}/run.

#### Attributes

| Name   | Value                          |
| ------ | ------------------------------ |
| source | api                            |
| target | api.operation.execute-pipeline |

#### Relationships

| Type        | Related Element                           | Predicate  | Direction |
| ----------- | ----------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.pipeline-run-response`      | `maps-to`  | outbound  |
| intra-layer | `ux.subview.connection-refinement-wizard` | `binds-to` | inbound   |
| intra-layer | `ux.subview.definition-refinement-wizard` | `binds-to` | inbound   |
| intra-layer | `ux.subview.individual-extraction-wizard` | `binds-to` | inbound   |
| intra-layer | `ux.subview.schema-extraction-wizard`     | `binds-to` | inbound   |
| intra-layer | `ux.subview.schema-grounding-wizard`      | `binds-to` | inbound   |

### useScheme {#usescheme}

**ID**: `ux.dataconfig.use-scheme`

**Type**: `dataconfig`

GET /api/schemes/\{scheme_id\}.

#### Attributes

| Name   | Value                            |
| ------ | -------------------------------- |
| source | api                              |
| target | api.operation.get-concept-scheme |

#### Relationships

| Type        | Related Element                        | Predicate  | Direction |
| ----------- | -------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.concept-scheme-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.class-detail-view`            | `binds-to` | inbound   |
| intra-layer | `ux.view.concept-scheme-detail-view`   | `binds-to` | inbound   |
| intra-layer | `ux.view.individual-detail-view`       | `binds-to` | inbound   |

### useSchemeCounts {#useschemecounts}

**ID**: `ux.dataconfig.use-scheme-counts`

**Type**: `dataconfig`

GET /api/taxonomies/\{taxonomy_id\}/scheme-counts.

#### Attributes

| Name   | Value                                    |
| ------ | ---------------------------------------- |
| source | api                                      |
| target | api.operation.get-taxonomy-scheme-counts |

#### Relationships

| Type        | Related Element                       | Predicate  | Direction |
| ----------- | ------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.scheme-counts-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.concept-scheme-detail-view`  | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`        | `binds-to` | inbound   |

### useSchemeCountsForTaxonomies {#useschemecountsfortaxonomies}

**ID**: `ux.dataconfig.use-scheme-counts-for-taxonomies`

**Type**: `dataconfig`

GET /api/taxonomies/\{taxonomy_id\}/scheme-counts.

#### Attributes

| Name   | Value                                    |
| ------ | ---------------------------------------- |
| source | api                                      |
| target | api.operation.get-taxonomy-scheme-counts |

#### Relationships

| Type        | Related Element                       | Predicate  | Direction |
| ----------- | ------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.scheme-counts-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.hierarchy-tree`           | `binds-to` | inbound   |

### useSchemes {#useschemes}

**ID**: `ux.dataconfig.use-schemes`

**Type**: `dataconfig`

GET /api/schemes.

#### Attributes

| Name   | Value                              |
| ------ | ---------------------------------- |
| source | api                                |
| target | api.operation.list-concept-schemes |

#### Relationships

| Type        | Related Element                        | Predicate  | Direction |
| ----------- | -------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.concept-scheme-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.entity-navigator`          | `binds-to` | inbound   |
| intra-layer | `ux.view.app-shell-view`               | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`            | `binds-to` | inbound   |
| intra-layer | `ux.view.class-drawer`                 | `binds-to` | inbound   |
| intra-layer | `ux.view.classes-view`                 | `binds-to` | inbound   |
| intra-layer | `ux.view.concept-schemes-index-view`   | `binds-to` | inbound   |
| intra-layer | `ux.view.create-drawer`                | `binds-to` | inbound   |
| intra-layer | `ux.view.dashboard-view`               | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-compare-view`        | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`         | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`         | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-drawer`              | `binds-to` | inbound   |

### useSchemesByIds {#useschemesbyids}

**ID**: `ux.dataconfig.use-schemes-by-ids`

**Type**: `dataconfig`

GET /api/schemes/\{scheme_id\}.

#### Attributes

| Name   | Value                            |
| ------ | -------------------------------- |
| source | api                              |
| target | api.operation.get-concept-scheme |

#### Relationships

| Type        | Related Element                        | Predicate  | Direction |
| ----------- | -------------------------------------- | ---------- | --------- |
| inter-layer | `api.response.concept-scheme-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.claim-inspector`           | `binds-to` | inbound   |
| intra-layer | `ux.subview.review-inspector`          | `binds-to` | inbound   |
| intra-layer | `ux.view.claims-view`                  | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`            | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`              | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`         | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`         | `binds-to` | inbound   |

### useSeatsByAdvocate {#useseatsbyadvocate}

**ID**: `ux.dataconfig.use-seats-by-advocate`

**Type**: `dataconfig`

GET /api/taxonomies/\{taxonomy_id\}/advocates for each taxonomy, combined into the taxonomies that seat each advocate.

#### Attributes

| Name   | Value                   |
| ------ | ----------------------- |
| source | api                     |
| target | api.operation.get-panel |

#### Relationships

| Type        | Related Element          | Predicate  | Direction |
| ----------- | ------------------------ | ---------- | --------- |
| intra-layer | `ux.view.advocates-view` | `binds-to` | inbound   |

### useSetClaimVerdict {#usesetclaimverdict}

**ID**: `ux.dataconfig.use-set-claim-verdict`

**Type**: `dataconfig`

PUT /api/claims/\{claim_id\}/verdict.

#### Attributes

| Name   | Value                           |
| ------ | ------------------------------- |
| source | api                             |
| target | api.operation.set-claim-verdict |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.claim-verdict-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.claim-response`           | `maps-to`  | outbound  |
| intra-layer | `ux.subview.claim-inspector`            | `binds-to` | inbound   |

### useSetPanel {#usesetpanel}

**ID**: `ux.dataconfig.use-set-panel`

**Type**: `dataconfig`

PUT /api/taxonomies/\{taxonomy_id\}/advocates.

#### Attributes

| Name   | Value                   |
| ------ | ----------------------- |
| source | api                     |
| target | api.operation.set-panel |

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.taxonomy-panel-editor` | `binds-to` | inbound   |

### useSetPropertyRelevance {#usesetpropertyrelevance}

**ID**: `ux.dataconfig.use-set-property-relevance`

**Type**: `dataconfig`

PUT /api/properties/\{property_id\}.

#### Attributes

| Name   | Value                                    |
| ------ | ---------------------------------------- |
| source | api                                      |
| target | api.operation.update-property-definition |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.property-definition-update-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.property-definition-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.properties-view`                            | `binds-to` | inbound   |

### useShortestPath {#useshortestpath}

**ID**: `ux.dataconfig.use-shortest-path`

**Type**: `dataconfig`

GET /api/graph/paths/shortest.

#### Attributes

| Name   | Value                           |
| ------ | ------------------------------- |
| source | api                             |
| target | api.operation.get-shortest-path |

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| inter-layer | `api.response.path-result-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.path-finder`            | `binds-to` | inbound   |

### useSource {#usesource}

**ID**: `ux.dataconfig.use-source`

**Type**: `dataconfig`

GET /api/sources/\{source_id\}.

#### Attributes

| Name   | Value                    |
| ------ | ------------------------ |
| source | api                      |
| target | api.operation.get-source |

#### Relationships

| Type        | Related Element                 | Predicate  | Direction |
| ----------- | ------------------------------- | ---------- | --------- |
| inter-layer | `api.response.source-response`  | `maps-to`  | outbound  |
| intra-layer | `ux.subview.review-inspector`   | `binds-to` | inbound   |
| intra-layer | `ux.view.extract-source-view`   | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-compare-view` | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`  | `binds-to` | inbound   |

### useSourceText {#usesourcetext}

**ID**: `ux.dataconfig.use-source-text`

**Type**: `dataconfig`

GET /api/sources/\{source_id\}/text.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.get-source-text |

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| inter-layer | `api.response.source-text-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.review-inspector`       | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`      | `binds-to` | inbound   |

### useSources {#usesources}

**ID**: `ux.dataconfig.use-sources`

**Type**: `dataconfig`

GET /api/sources.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.list-sources |

#### Relationships

| Type        | Related Element                | Predicate  | Direction |
| ----------- | ------------------------------ | ---------- | --------- |
| inter-layer | `api.response.source-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.sources-view`         | `binds-to` | inbound   |

### useSourcesByIds {#usesourcesbyids}

**ID**: `ux.dataconfig.use-sources-by-ids`

**Type**: `dataconfig`

GET /api/sources/\{source_id\}.

#### Attributes

| Name   | Value                    |
| ------ | ------------------------ |
| source | api                      |
| target | api.operation.get-source |

#### Relationships

| Type        | Related Element                  | Predicate  | Direction |
| ----------- | -------------------------------- | ---------- | --------- |
| inter-layer | `api.response.source-response`   | `maps-to`  | outbound  |
| intra-layer | `ux.view.individual-detail-view` | `binds-to` | inbound   |
| intra-layer | `ux.view.relationship-drawer`    | `binds-to` | inbound   |

### useSparqlQuery {#usesparqlquery}

**ID**: `ux.dataconfig.use-sparql-query`

**Type**: `dataconfig`

POST /api/graph/sparql.

#### Attributes

| Name   | Value                        |
| ------ | ---------------------------- |
| source | api                          |
| target | api.operation.execute-sparql |

#### Relationships

| Type        | Related Element                 | Predicate  | Direction |
| ----------- | ------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.sparqlrequest` | `maps-to`  | outbound  |
| inter-layer | `api.response.sparqlresponse`   | `maps-to`  | outbound  |
| intra-layer | `ux.subview.sparql-editor`      | `binds-to` | inbound   |

### useStartFromScratchReview {#usestartfromscratchreview}

**ID**: `ux.dataconfig.use-start-from-scratch-review`

**Type**: `dataconfig`

POST /api/sources/\{source_id\}/from-scratch.

#### Attributes

| Name   | Value                                   |
| ------ | --------------------------------------- |
| source | api                                     |
| target | api.operation.start-from-scratch-review |

#### Relationships

| Type        | Related Element                               | Predicate  | Direction |
| ----------- | --------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.source-from-scratch-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.change-proposal-response`       | `maps-to`  | outbound  |
| intra-layer | `ux.view.extract-source-view`                 | `binds-to` | inbound   |

### useStatsTrends {#usestatstrends}

**ID**: `ux.dataconfig.use-stats-trends`

**Type**: `dataconfig`

GET /api/v1/admin/stats/trends.

#### Attributes

| Name   | Value                          |
| ------ | ------------------------------ |
| source | api                            |
| target | api.operation.get-stats-trends |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.stats-trends-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.dashboard-view`             | `binds-to` | inbound   |

### useSyncStatus {#usesyncstatus}

**ID**: `ux.dataconfig.use-sync-status`

**Type**: `dataconfig`

GET /api/v1/versioning/sync/status.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.get-sync-status |

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| inter-layer | `api.response.sync-status-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.status-bar-sync`        | `binds-to` | inbound   |
| intra-layer | `ux.subview.sync-status`            | `binds-to` | inbound   |

### useTaxonomies {#usetaxonomies}

**ID**: `ux.dataconfig.use-taxonomies`

**Type**: `dataconfig`

GET /api/taxonomies.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.list-taxonomies |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.taxonomy-response`     | `maps-to`  | outbound  |
| intra-layer | `ux.subview.entity-navigator`        | `binds-to` | inbound   |
| intra-layer | `ux.view.advocates-view`             | `binds-to` | inbound   |
| intra-layer | `ux.view.app-shell-view`             | `binds-to` | inbound   |
| intra-layer | `ux.view.claims-view`                | `binds-to` | inbound   |
| intra-layer | `ux.view.concept-schemes-index-view` | `binds-to` | inbound   |
| intra-layer | `ux.view.create-drawer`              | `binds-to` | inbound   |
| intra-layer | `ux.view.dashboard-view`             | `binds-to` | inbound   |
| intra-layer | `ux.view.datasets-view`              | `binds-to` | inbound   |
| intra-layer | `ux.view.graph-view`                 | `binds-to` | inbound   |
| intra-layer | `ux.view.proposals-view`             | `binds-to` | inbound   |
| intra-layer | `ux.view.relationships-view`         | `binds-to` | inbound   |
| intra-layer | `ux.view.sources-view`               | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomies-view`            | `binds-to` | inbound   |

### useTaxonomiesByIds {#usetaxonomiesbyids}

**ID**: `ux.dataconfig.use-taxonomies-by-ids`

**Type**: `dataconfig`

GET /api/taxonomies/\{taxonomy_id\}.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.get-taxonomy |

#### Relationships

| Type        | Related Element                  | Predicate  | Direction |
| ----------- | -------------------------------- | ---------- | --------- |
| inter-layer | `api.response.taxonomy-response` | `maps-to`  | outbound  |
| intra-layer | `ux.subview.review-inspector`    | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`      | `binds-to` | inbound   |
| intra-layer | `ux.view.property-drawer`        | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`   | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`   | `binds-to` | inbound   |

### useTaxonomy {#usetaxonomy}

**ID**: `ux.dataconfig.use-taxonomy`

**Type**: `dataconfig`

GET /api/taxonomies/\{taxonomy_id\}.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.get-taxonomy |

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| inter-layer | `api.response.taxonomy-response`     | `maps-to`  | outbound  |
| intra-layer | `ux.subview.chat-panel`              | `binds-to` | inbound   |
| intra-layer | `ux.view.class-detail-view`          | `binds-to` | inbound   |
| intra-layer | `ux.view.concept-scheme-detail-view` | `binds-to` | inbound   |
| intra-layer | `ux.view.extract-source-view`        | `binds-to` | inbound   |
| intra-layer | `ux.view.individual-detail-view`     | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`       | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`       | `binds-to` | inbound   |

### useTaxonomyClasses {#usetaxonomyclasses}

**ID**: `ux.dataconfig.use-taxonomy-classes`

**Type**: `dataconfig`

GET /api/taxonomies/\{taxonomy_id\}/classes.

#### Attributes

| Name   | Value                               |
| ------ | ----------------------------------- |
| source | api                                 |
| target | api.operation.list-taxonomy-classes |

#### Relationships

| Type        | Related Element                 | Predicate  | Direction |
| ----------- | ------------------------------- | ---------- | --------- |
| inter-layer | `api.response.class-response`   | `maps-to`  | outbound  |
| intra-layer | `ux.view.proposal-compare-view` | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`  | `binds-to` | inbound   |

### useTaxonomyPredicates {#usetaxonomypredicates}

**ID**: `ux.dataconfig.use-taxonomy-predicates`

**Type**: `dataconfig`

GET /api/taxonomies/\{taxonomy_id\}/predicates.

#### Attributes

| Name   | Value                                  |
| ------ | -------------------------------------- |
| source | api                                    |
| target | api.operation.list-taxonomy-predicates |

#### Relationships

| Type        | Related Element                   | Predicate  | Direction |
| ----------- | --------------------------------- | ---------- | --------- |
| inter-layer | `api.response.predicate-response` | `maps-to`  | outbound  |
| intra-layer | `ux.view.proposal-compare-view`   | `binds-to` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`    | `binds-to` | inbound   |

### useUpdateAdvocate {#useupdateadvocate}

**ID**: `ux.dataconfig.use-update-advocate`

**Type**: `dataconfig`

PATCH /api/advocates/\{advocate_id\}.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.update-advocate |

#### Relationships

| Type        | Related Element               | Predicate  | Direction |
| ----------- | ----------------------------- | ---------- | --------- |
| intra-layer | `ux.view.advocate-form-modal` | `binds-to` | inbound   |

### useUpdateAttributeDefinition {#useupdateattributedefinition}

**ID**: `ux.dataconfig.use-update-attribute-definition`

**Type**: `dataconfig`

PUT /api/attribute-definitions/\{attribute_definition_id\}, used to remove an allowed value (the remaining list). On success refreshes the class attribute lists and the edge attribute lists.

#### Attributes

| Name   | Value                                     |
| ------ | ----------------------------------------- |
| source | api                                       |
| target | api.operation.update-attribute-definition |

#### Relationships

| Type        | Related Element                 | Predicate  | Direction |
| ----------- | ------------------------------- | ---------- | --------- |
| intra-layer | `ux.subview.attribute-removals` | `binds-to` | inbound   |

### useUpdateClass {#useupdateclass}

**ID**: `ux.dataconfig.use-update-class`

**Type**: `dataconfig`

PUT /api/classes/\{class_id\}.

#### Attributes

| Name   | Value                      |
| ------ | -------------------------- |
| source | api                        |
| target | api.operation.update-class |

#### Relationships

| Type        | Related Element                        | Predicate  | Direction |
| ----------- | -------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.class-update-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.class-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.class-detail-view`            | `binds-to` | inbound   |
| intra-layer | `ux.view.class-drawer`                 | `binds-to` | inbound   |

### useUpdateConfig {#useupdateconfig}

**ID**: `ux.dataconfig.use-update-config`

**Type**: `dataconfig`

PATCH /api/v1/admin/configuration/\{section\}.

#### Attributes

| Name   | Value                                      |
| ------ | ------------------------------------------ |
| source | api                                        |
| target | api.operation.update-configuration-section |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.config-section-update-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.app-configuration-response`       | `maps-to`  | outbound  |
| intra-layer | `ux.view.settings-view`                         | `binds-to` | inbound   |

### useUpdateConfiguration {#useupdateconfiguration}

**ID**: `ux.dataconfig.use-update-configuration`

**Type**: `dataconfig`

PUT /api/pipeline_configurations/\{config_id\}.

#### Attributes

| Name   | Value                                       |
| ------ | ------------------------------------------- |
| source | api                                         |
| target | api.operation.update-pipeline-configuration |

#### Relationships

| Type        | Related Element                                         | Predicate  | Direction |
| ----------- | ------------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.pipeline-configuration-update-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.pipeline-configuration-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.pipelines-view`                                | `binds-to` | inbound   |

### useUpdateGroundingWorkflow {#useupdategroundingworkflow}

**ID**: `ux.dataconfig.use-update-grounding-workflow`

**Type**: `dataconfig`

PUT /api/reference/grounding-workflows/\{workflow_id\}.

#### Attributes

| Name   | Value                                   |
| ------ | --------------------------------------- |
| source | api                                     |
| target | api.operation.update-grounding-workflow |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.grounding-workflow-update` | `maps-to`  | outbound  |
| inter-layer | `api.response.grounding-workflow-response`  | `maps-to`  | outbound  |
| intra-layer | `ux.view.grounding-workflow-drawer`         | `binds-to` | inbound   |

### useUpdateIndividual {#useupdateindividual}

**ID**: `ux.dataconfig.use-update-individual`

**Type**: `dataconfig`

PUT /api/individuals/\{individual_id\}.

#### Attributes

| Name   | Value                           |
| ------ | ------------------------------- |
| source | api                             |
| target | api.operation.update-individual |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.individual-update-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.individual-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.individual-drawer`                 | `binds-to` | inbound   |

### useUpdateProperty {#useupdateproperty}

**ID**: `ux.dataconfig.use-update-property`

**Type**: `dataconfig`

PUT /api/properties/\{property_id\}.

#### Attributes

| Name   | Value                                    |
| ------ | ---------------------------------------- |
| source | api                                      |
| target | api.operation.update-property-definition |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.property-definition-update-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.property-definition-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.property-drawer`                            | `binds-to` | inbound   |

### useUpdateScheme {#useupdatescheme}

**ID**: `ux.dataconfig.use-update-scheme`

**Type**: `dataconfig`

PUT /api/schemes/\{scheme_id\}.

#### Attributes

| Name   | Value                               |
| ------ | ----------------------------------- |
| source | api                                 |
| target | api.operation.update-concept-scheme |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.concept-scheme-update-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.concept-scheme-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.concept-scheme-detail-view`            | `binds-to` | inbound   |
| intra-layer | `ux.view.scheme-drawer`                         | `binds-to` | inbound   |

### useUpdateTaxonomy {#useupdatetaxonomy}

**ID**: `ux.dataconfig.use-update-taxonomy`

**Type**: `dataconfig`

PUT /api/taxonomies/\{taxonomy_id\}.

#### Attributes

| Name   | Value                         |
| ------ | ----------------------------- |
| source | api                           |
| target | api.operation.update-taxonomy |

#### Relationships

| Type        | Related Element                           | Predicate  | Direction |
| ----------- | ----------------------------------------- | ---------- | --------- |
| inter-layer | `api.requestbody.taxonomy-update-request` | `maps-to`  | outbound  |
| inter-layer | `api.response.taxonomy-response`          | `maps-to`  | outbound  |
| intra-layer | `ux.view.taxonomy-detail-view`            | `binds-to` | inbound   |
| intra-layer | `ux.view.taxonomy-drawer`                 | `binds-to` | inbound   |

### Entity CRUD State {#entity-crud-state}

**ID**: `ux.experiencestate.entity-crud-state`

**Type**: `experiencestate`

The composite experience state representing the loading, success, and error states for entity CRUD operations in the Context Studio SPA. Governs component visibility and enabled/disabled states during entity create, read, update, and delete workflows.

#### Attributes

| Name    | Value |
| ------- | ----- |
| channel | web   |
| initial | false |

#### Relationships

| Type        | Related Element                       | Predicate    | Direction |
| ----------- | ------------------------------------- | ------------ | --------- |
| intra-layer | `ux.statepattern.crud-entity-pattern` | `aggregates` | inbound   |

### App UI Primitives {#app-ui-primitives}

**ID**: `ux.librarycomponent.app-ui-primitives`

**Type**: `librarycomponent`

The app's own UI primitives over Heimdall: Drawer, InlineInspector, TypeToConfirmDialog, Toast, EmptyState, ErrorBanner, EditableField, ErrorBoundary.

#### Attributes

| Name     | Value         |
| -------- | ------------- |
| category | ui-primitives |
| type     | display       |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcoveragetarget.ux-component-tests` | `covers`   | inbound   |
| intra-layer | `ux.librarycomponent.editable-field`            | `composes` | outbound  |
| intra-layer | `ux.librarycomponent.empty-state`               | `composes` | outbound  |
| intra-layer | `ux.librarycomponent.error-banner`              | `composes` | outbound  |
| intra-layer | `ux.librarycomponent.error-boundary`            | `composes` | outbound  |
| intra-layer | `ux.librarycomponent.inline-inspector`          | `composes` | outbound  |
| intra-layer | `ux.librarycomponent.toast`                     | `composes` | outbound  |
| intra-layer | `ux.librarycomponent.type-to-confirm-dialog`    | `composes` | outbound  |

### Editable Field {#editable-field}

**ID**: `ux.librarycomponent.editable-field`

**Type**: `librarycomponent`

Inline-editable field primitive: click to edit, saves on blur or Enter, cancels on Escape.

#### Attributes

| Name     | Value         |
| -------- | ------------- |
| category | ui-primitives |
| type     | input         |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| intra-layer | `ux.librarycomponent.app-ui-primitives` | `composes` | inbound   |

### Empty State {#empty-state}

**ID**: `ux.librarycomponent.empty-state`

**Type**: `librarycomponent`

Placeholder shown when a list or panel has nothing to show, with an optional action.

#### Attributes

| Name     | Value         |
| -------- | ------------- |
| category | ui-primitives |
| type     | feedback      |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| intra-layer | `ux.librarycomponent.app-ui-primitives` | `composes` | inbound   |

### Error Banner {#error-banner}

**ID**: `ux.librarycomponent.error-banner`

**Type**: `librarycomponent`

Banner that reports a failed request, with a copyable server log path.

#### Attributes

| Name     | Value         |
| -------- | ------------- |
| category | ui-primitives |
| type     | feedback      |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| intra-layer | `ux.librarycomponent.app-ui-primitives` | `composes` | inbound   |

### Error Boundary {#error-boundary}

**ID**: `ux.librarycomponent.error-boundary`

**Type**: `librarycomponent`

React error boundary that catches render errors in a subtree and shows a fallback.

#### Attributes

| Name     | Value         |
| -------- | ------------- |
| category | ui-primitives |
| type     | feedback      |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| intra-layer | `ux.librarycomponent.app-ui-primitives` | `composes` | inbound   |

### Inline Inspector {#inline-inspector}

**ID**: `ux.librarycomponent.inline-inspector`

**Type**: `librarycomponent`

Inspector panel shown beside a table for the selected row, with a row action menu.

#### Attributes

| Name     | Value         |
| -------- | ------------- |
| category | ui-primitives |
| type     | display       |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| intra-layer | `ux.librarycomponent.app-ui-primitives` | `composes` | inbound   |

### Pane Rail {#pane-rail}

**ID**: `ux.librarycomponent.pane-rail`

**Type**: `librarycomponent`

New Heimdall component: a 40 px folded pane with, top to bottom, the expand button, a map of the pane's items (marks at their positions, with hover cards), an amber selection notch, the pane's name written up the rail and its key. Clicking the rail or a mark expands it.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| category | pane-rail |
| type     | layout    |

#### Relationships

| Type        | Related Element                                              | Predicate    | Direction |
| ----------- | ------------------------------------------------------------ | ------------ | --------- |
| inter-layer | `testing.testcasesketch.folded-list-keeps-jk-and-ax-working` | `tests`      | inbound   |
| inter-layer | `testing.testcoveragetarget.pane-rails`                      | `covers`     | inbound   |
| inter-layer | `motivation.requirement.focus-by-folding-panes-to-rails`     | `satisfies`  | outbound  |
| intra-layer | `ux.componentinstance.list-rail`                             | `realizes`   | inbound   |
| intra-layer | `ux.componentinstance.source-rail`                           | `realizes`   | inbound   |
| intra-layer | `ux.uxlibrary.heimdall-ui-library`                           | `aggregates` | inbound   |

### Side By Side Diff {#side-by-side-diff}

**ID**: `ux.librarycomponent.side-by-side-diff`

**Type**: `librarycomponent`

Heimdall SideBySideDiff, extended where the wide diff needs it: sentences paired across the two sides and unchanged runs folded.

#### Attributes

| Name     | Value   |
| -------- | ------- |
| category | diff    |
| type     | display |

#### Relationships

| Type        | Related Element                                 | Predicate    | Direction |
| ----------- | ----------------------------------------------- | ------------ | --------- |
| inter-layer | `testing.testcoveragetarget.wide-diff-overlay`  | `covers`     | inbound   |
| inter-layer | `motivation.requirement.wide-side-by-side-diff` | `satisfies`  | outbound  |
| intra-layer | `ux.componentinstance.wide-field-diff`          | `realizes`   | inbound   |
| intra-layer | `ux.uxlibrary.heimdall-ui-library`              | `aggregates` | inbound   |

### Toast {#toast}

**ID**: `ux.librarycomponent.toast`

**Type**: `librarycomponent`

Toast notifications: the provider, viewport and useToasts hook the app reports outcomes and errors through.

#### Attributes

| Name     | Value         |
| -------- | ------------- |
| category | ui-primitives |
| type     | feedback      |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| intra-layer | `ux.librarycomponent.app-ui-primitives` | `composes` | inbound   |

### Type To Confirm Dialog {#type-to-confirm-dialog}

**ID**: `ux.librarycomponent.type-to-confirm-dialog`

**Type**: `librarycomponent`

Confirmation dialog for destructive actions that requires typing the target's name.

#### Attributes

| Name     | Value         |
| -------- | ------------- |
| category | ui-primitives |
| type     | form          |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| intra-layer | `ux.librarycomponent.app-ui-primitives` | `composes` | inbound   |

### CRUD Entity Pattern {#crud-entity-pattern}

**ID**: `ux.statepattern.crud-entity-pattern`

**Type**: `statepattern`

State pattern for create/read/update/delete operations on ontology entities: idle -&gt; form open -&gt; submitting -&gt; success/error

#### Attributes

| Name        | Value                                                      |
| ----------- | ---------------------------------------------------------- |
| category    | form                                                       |
| description | Standard CRUD state machine for ontology entity operations |

#### Relationships

| Type        | Related Element                        | Predicate    | Direction |
| ----------- | -------------------------------------- | ------------ | --------- |
| intra-layer | `ux.experiencestate.entity-crud-state` | `aggregates` | outbound  |

### Add Source Panel {#add-source-panel}

**ID**: `ux.subview.add-source-panel`

**Type**: `subview`

Add a file, web page or text as a source.

#### Relationships

| Type        | Related Element                | Predicate  | Direction |
| ----------- | ------------------------------ | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-add-source` | `binds-to` | outbound  |
| intra-layer | `ux.view.sources-view`         | `composes` | inbound   |

### Advocate Inspector {#advocate-inspector}

**ID**: `ux.subview.advocate-inspector`

**Type**: `subview`

The selected advocate: who it speaks for, its perspective, its stated bar for oppose when it has one, its configuration, version and digest, its hit rate per persona version from judged claims (#2025), the panels it sits on, and edit and retire actions.

#### Attributes

| Name  | Value    |
| ----- | -------- |
| title | Advocate |

#### Relationships

| Type        | Related Element                        | Predicate  | Direction |
| ----------- | -------------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-advocate-hit-rates` | `binds-to` | outbound  |
| intra-layer | `ux.view.advocates-view`               | `composes` | inbound   |

### Advocate panel {#advocate-panel}

**ID**: `ux.subview.advocate-panel`

**Type**: `subview`

The panel above a proposal review: Ask the advocates, the run's progress, the tally of what the advocates think by stance, and their opinions on the whole proposal. Advice only: it never blocks or changes a decision.

#### Relationships

| Type        | Related Element                        | Predicate  | Direction |
| ----------- | -------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcoveragetarget.advocates` | `covers`   | inbound   |
| intra-layer | `ux.dataconfig.use-ask-advocates`      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-proposal-opinions`  | `binds-to` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`         | `composes` | inbound   |

### Attribute Removals {#attribute-removals}

**ID**: `ux.subview.attribute-removals`

**Type**: `subview`

AttributeRemovals: the attributes of a class or relationship type, each with its type and allowed values, a Remove button and, when it allows two or more values, a remove × per value. Once the mapping-use lookup has answered (a toast until then), a removal of an attribute a mapping rule names opens the Propose delete drawer on it (an attribute delete, or an attribute update with the remaining allowed values); otherwise a confirm dialog, then DELETE or PUT directly.

#### Attributes

| Name  | Value      |
| ----- | ---------- |
| title | Attributes |

#### Relationships

| Type        | Related Element                                                           | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcasesketch.attribute-removal-lists-the-rules-it-would-break` | `tests`    | inbound   |
| inter-layer | `testing.testcasesketch.fix-a-rule-before-removing-an-allowed-value`      | `tests`    | inbound   |
| inter-layer | `testing.testcoveragetarget.mapping-pages`                                | `covers`   | inbound   |
| intra-layer | `ux.dataconfig.use-delete-attribute-definition`                           | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-update-attribute-definition`                           | `binds-to` | outbound  |
| intra-layer | `ux.view.class-drawer`                                                    | `composes` | inbound   |
| intra-layer | `ux.view.property-drawer`                                                 | `composes` | inbound   |

### Blocked Change Fixes {#blocked-change-fixes}

**ID**: `ux.subview.blocked-change-fixes`

**Type**: `subview`

BlockedChangeFixes: in the review inspector's Decide block, under a mapping_in_use callout, each rule (or settings) that names what the operation removes with its suggested fixes as buttons: Remove rule, Edit rule, Point at &lt;entity&gt; (basis and what the rule would then match). A use already fixed shows the seq that fixes it; a rule on another taxonomy shows a plain note. Remove and Point at amend the proposal with the fix's operation at once; Edit rule opens the propose drawer on this proposal and seq. In draft mode (onDraft, from the Propose delete drawer, #1870) there is no proposal yet: a chosen fix is handed back to be held, the rule reads as fixed by a change the proposal will make first, and Undo fix takes it back.

#### Attributes

| Name  | Value         |
| ----- | ------------- |
| title | Fix the rules |

#### Relationships

| Type        | Related Element                                                           | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcasesketch.blocked-change-offers-rule-fixes-in-review`       | `tests`    | inbound   |
| inter-layer | `testing.testcasesketch.rule-of-another-taxonomy-offers-a-proposal-there` | `tests`    | inbound   |
| intra-layer | `ux.dataconfig.use-amend-change-proposal`                                 | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-mapping`                                               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-propose-rule-fixes`                                    | `binds-to` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                                            | `composes` | inbound   |
| intra-layer | `ux.view.propose-delete-drawer`                                           | `composes` | inbound   |

### Capture Why {#capture-why}

**ID**: `ux.subview.capture-why`

**Type**: `subview`

In the inspector, next to Accept and Reject on an extracted element: 'Why?' opens a form to pick what it should have been (another class, through the class picker; a new entity; nothing), write one line, and propose it; then links the proposal it made.

#### Relationships

| Type        | Related Element                                          | Predicate  | Direction |
| ----------- | -------------------------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcasesketch.why-proposes-from-the-inspector` | `tests`    | inbound   |
| inter-layer | `testing.testcoveragetarget.one-review-page`             | `covers`   | inbound   |
| intra-layer | `ux.dataconfig.use-propose-review-why`                   | `binds-to` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                           | `composes` | inbound   |

### Change History List {#change-history-list}

**ID**: `ux.subview.change-history-list`

**Type**: `subview`

Change event history, filterable by entity.

#### Relationships

| Type        | Related Element             | Predicate  | Direction |
| ----------- | --------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-changes` | `binds-to` | outbound  |
| intra-layer | `ux.view.versioning-view`   | `composes` | inbound   |

### Chat Panel {#chat-panel}

**ID**: `ux.subview.chat-panel`

**Type**: `subview`

Chat with the workspace assistant: streamed turns, tool calls and page context.

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-change-proposal` | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-chat-session`    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-chat-status`     | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomy`        | `binds-to` | outbound  |
| intra-layer | `ux.view.app-shell-view`            | `composes` | inbound   |

### Claim Inspector {#claim-inspector}

**ID**: `ux.subview.claim-inspector`

**Type**: `subview`

Inspector for one claim: state, triage answers, verdict form and verdict history (every earlier verdict and clearing: who, when, what), the proposal that resolved it (#2022) or the re-split that superseded it (claim-superseded line, #2028), and Agree for a claim from the person's own decision reason (#2023). The verdict form offers the categories the claim's triage run used (from its triage probabilities) plus the neutral default categories, not a client's list.

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-agree-with-claim`    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-claim-categories`    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-clear-claim-verdict` | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-properties-by-ids`   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-schemes-by-ids`      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-set-claim-verdict`   | `binds-to` | outbound  |
| intra-layer | `ux.view.claims-view`                   | `composes` | inbound   |

### Connection Refinement Review {#connection-refinement-review}

**ID**: `ux.subview.connection-refinement-review`

**Type**: `subview`

Review a connection-refinement run's candidates.

#### Relationships

| Type        | Related Element             | Predicate  | Direction |
| ----------- | --------------------------- | ---------- | --------- |
| intra-layer | `ux.view.run-detail-drawer` | `composes` | inbound   |

### Connection Refinement Wizard {#connection-refinement-wizard}

**ID**: `ux.subview.connection-refinement-wizard`

**Type**: `subview`

Run wizard step set for connection refinement.

#### Relationships

| Type        | Related Element                              | Predicate  | Direction |
| ----------- | -------------------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-class`                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entities-by-id`           | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entity-type-query`        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-configurations`  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-implementations` | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-run-wizard`               | `binds-to` | outbound  |
| intra-layer | `ux.view.run-wizard-view`                    | `composes` | inbound   |

### Definition Refinement Review {#definition-refinement-review}

**ID**: `ux.subview.definition-refinement-review`

**Type**: `subview`

Review a definition-refinement run's candidates.

#### Relationships

| Type        | Related Element             | Predicate  | Direction |
| ----------- | --------------------------- | ---------- | --------- |
| intra-layer | `ux.view.run-detail-drawer` | `composes` | inbound   |

### Definition Refinement Wizard {#definition-refinement-wizard}

**ID**: `ux.subview.definition-refinement-wizard`

**Type**: `subview`

Run wizard step set for definition refinement.

#### Relationships

| Type        | Related Element                              | Predicate  | Direction |
| ----------- | -------------------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-class`                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entities-by-id`           | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entity-type-query`        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-configurations`  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-implementations` | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-run-wizard`               | `binds-to` | outbound  |
| intra-layer | `ux.view.run-wizard-view`                    | `composes` | inbound   |

### Entity Navigator {#entity-navigator}

**ID**: `ux.subview.entity-navigator`

**Type**: `subview`

Left-hand navigator over taxonomies, schemes, classes and individuals.

#### Relationships

| Type        | Related Element                      | Predicate  | Direction |
| ----------- | ------------------------------------ | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-classes`          | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`         | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-individuals`      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-schemes`          | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies`       | `binds-to` | outbound  |
| intra-layer | `ux.view.class-detail-view`          | `composes` | inbound   |
| intra-layer | `ux.view.classes-view`               | `composes` | inbound   |
| intra-layer | `ux.view.concept-scheme-detail-view` | `composes` | inbound   |
| intra-layer | `ux.view.concept-schemes-index-view` | `composes` | inbound   |
| intra-layer | `ux.view.individual-detail-view`     | `composes` | inbound   |
| intra-layer | `ux.view.individuals-view`           | `composes` | inbound   |
| intra-layer | `ux.view.mapping-detail-view`        | `composes` | inbound   |
| intra-layer | `ux.view.taxonomies-view`            | `composes` | inbound   |
| intra-layer | `ux.view.taxonomy-detail-view`       | `composes` | inbound   |

### Export Gold Button {#export-gold-button}

**ID**: `ux.subview.export-gold-button`

**Type**: `subview`

The taxonomy page's Export gold button: downloads the taxonomy's gold (every decision, with its pipeline, version and model) as a JSONL file.

#### Attributes

| Name  | Value       |
| ----- | ----------- |
| title | Export gold |

#### Relationships

| Type        | Related Element                 | Predicate  | Direction |
| ----------- | ------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-export-gold` | `binds-to` | outbound  |
| intra-layer | `ux.view.taxonomy-detail-view`  | `composes` | inbound   |

### Extract Run Panel {#extract-run-panel}

**ID**: `ux.subview.extract-run-panel`

**Type**: `subview`

Pick a pipeline and configuration and start the extraction of a source.

#### Relationships

| Type        | Related Element                     | Predicate  | Direction |
| ----------- | ----------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-change-proposal` | `binds-to` | outbound  |
| intra-layer | `ux.view.extract-source-view`       | `composes` | inbound   |

### Graph Canvas {#graph-canvas}

**ID**: `ux.subview.graph-canvas`

**Type**: `subview`

Interactive ontology graph (Heimdall GraphCanvas) with layers and layouts.

#### Relationships

| Type        | Related Element      | Predicate  | Direction |
| ----------- | -------------------- | ---------- | --------- |
| intra-layer | `ux.view.graph-view` | `composes` | inbound   |

### Graph Node Inspector {#graph-node-inspector}

**ID**: `ux.subview.graph-node-inspector`

**Type**: `subview`

Inspector for the selected graph node.

#### Relationships

| Type        | Related Element      | Predicate  | Direction |
| ----------- | -------------------- | ---------- | --------- |
| intra-layer | `ux.view.graph-view` | `composes` | inbound   |

### Grounding Review {#grounding-review}

**ID**: `ux.subview.grounding-review`

**Type**: `subview`

Review a grounding run's candidates.

#### Relationships

| Type        | Related Element             | Predicate  | Direction |
| ----------- | --------------------------- | ---------- | --------- |
| intra-layer | `ux.view.run-detail-drawer` | `composes` | inbound   |

### Hierarchy Tree {#hierarchy-tree}

**ID**: `ux.subview.hierarchy-tree`

**Type**: `subview`

Taxonomy hierarchy tree with demo dataset picker.

#### Relationships

| Type        | Related Element                                  | Predicate  | Direction |
| ----------- | ------------------------------------------------ | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-class-counts`                 | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-class-counts-by-scheme`       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-classes`                      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-demo-datasets`                | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-individuals`                  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-load-demo-dataset`            | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-scheme-counts-for-taxonomies` | `binds-to` | outbound  |
| intra-layer | `ux.view.dashboard-view`                         | `composes` | inbound   |

### In Use Resolver {#in-use-resolver}

**ID**: `ux.subview.in-use-resolver`

**Type**: `subview`

Resolves in-use blockers before a delete or retype operation is applied.

#### Relationships

| Type        | Related Element                | Predicate  | Direction |
| ----------- | ------------------------------ | ---------- | --------- |
| intra-layer | `ux.view.proposal-detail-view` | `composes` | inbound   |

### Individual Extraction Wizard {#individual-extraction-wizard}

**ID**: `ux.subview.individual-extraction-wizard`

**Type**: `subview`

Run wizard step set for individual extraction.

#### Relationships

| Type        | Related Element                              | Predicate  | Direction |
| ----------- | -------------------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-datasets`                 | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entities-by-id`           | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entity-type-query`        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-configurations`  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-implementations` | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-run-wizard`               | `binds-to` | outbound  |
| intra-layer | `ux.view.run-wizard-view`                    | `composes` | inbound   |

### Litmus Advice {#litmus-advice}

**ID**: `ux.subview.litmus-advice`

**Type**: `subview`

In the review inspector of an extracted individual: each litmus test asked, its answer and probability, and which classes it points toward or away from; when the tests point to another class, that class is offered first under Or a better class, marked as the tests' suggestion.

#### Relationships

| Type        | Related Element                | Predicate  | Direction |
| ----------- | ------------------------------ | ---------- | --------- |
| intra-layer | `ux.view.proposal-detail-view` | `composes` | inbound   |

### Litmus Operation {#litmus-operation}

**ID**: `ux.subview.litmus-operation`

**Type**: `subview`

A litmus_test, litmus_attachment or litmus_example operation on the proposal review page, read as what it is (#2009): a test by its question (and identifier, state); an attachment as 'toward Risk' or 'away from Assessment' with its test's question; an example by its snippet, its expected answer (yes / no) and reason, with its test's question. Shown inline in a list row and as THE CHANGE in the review inspector; a test named by '$ref' reads by the question of the test the proposal creates, an existing one by a lookup.

#### Relationships

| Type        | Related Element                                                                   | Predicate  | Direction |
| ----------- | --------------------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcasesketch.litmus-operations-read-by-question-direction-and-snippet` | `tests`    | inbound   |
| intra-layer | `ux.dataconfig.use-litmus-tests-by-ids`                                           | `binds-to` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                                                    | `composes` | inbound   |

### Litmus Tests Panel {#litmus-tests-panel}

**ID**: `ux.subview.litmus-tests-panel`

**Type**: `subview`

The litmus tests on a class or an individual (and, on an individual, on its classes): each test's question, state, which way a yes pushes, and its measured agreement on N examples, with a Measure action that measures it with the default decision model and shows the result (and which examples disagreed). Renders nothing when no test sits there.

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-litmus-tests`        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-measure-litmus-test` | `binds-to` | outbound  |
| intra-layer | `ux.view.class-detail-view`             | `composes` | inbound   |
| intra-layer | `ux.view.individual-detail-view`        | `composes` | inbound   |

### LLM Key Banner {#llm-key-banner}

**ID**: `ux.subview.llm-key-banner`

**Type**: `subview`

Banner above every /app page while health reports no LLM provider; points to Settings to add a key. Absent while loading, on error, or when a provider is available.

#### Relationships

| Type        | Related Element            | Predicate  | Direction |
| ----------- | -------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-health` | `binds-to` | outbound  |
| intra-layer | `ux.view.app-shell-view`   | `composes` | inbound   |

### Mapping Apply Failure {#mapping-apply-failure}

**ID**: `ux.subview.mapping-apply-failure`

**Type**: `subview`

MappingApplyFailure: the failure state of an operation whose apply failed with mapping_in_use, shared by the apply results table and the review inspector. Blocked: says mapping rules name what it removes and renders BlockedChangeFixes. Fixed in this proposal: names the fixing seqs and offers Retry with its fixes (the fixes and the change in one apply). Clear: says nothing names it any more and offers Retry.

#### Relationships

| Type        | Related Element                                                         | Predicate  | Direction |
| ----------- | ----------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcasesketch.mapping-apply-failure-offers-its-fix-and-retry` | `tests`    | inbound   |
| intra-layer | `ux.dataconfig.use-amend-change-proposal`                               | `binds-to` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                                          | `composes` | inbound   |

### Mapping Rule Editor {#mapping-rule-editor}

**ID**: `ux.subview.mapping-rule-editor`

**Type**: `subview`

RuleEditor: one entry point that renders the editor for a rule kind's params (element, identity, containment, fold, relationship, derived) or the mapping's settings, each field an entity picker scoped to the side of the mapping the params name, a choice or text. Reused by the review page's 'Edit rule' (#1865).

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-mapping-choices`     | `binds-to` | outbound  |
| intra-layer | `ux.view.propose-mapping-change-drawer` | `composes` | inbound   |

### Mapping Rule Line {#mapping-rule-line}

**ID**: `ux.subview.mapping-rule-line`

**Type**: `subview`

One mapping rule as source chip, arrow, target chip and notes; shared by the mapping page and the review renderer.

#### Relationships

| Type        | Related Element                            | Predicate  | Direction |
| ----------- | ------------------------------------------ | ---------- | --------- |
| inter-layer | `testing.testcoveragetarget.mapping-pages` | `covers`   | inbound   |
| intra-layer | `ux.view.mapping-detail-view`              | `composes` | inbound   |
| intra-layer | `ux.view.proposal-detail-view`             | `composes` | inbound   |

### Mapping Rules {#mapping-rules}

**ID**: `ux.subview.mapping-rules`

**Type**: `subview`

A mapping's rules grouped by kind and in order, each as source-to-target chips with the problems the check found marked, the check's suggested fixes, and Propose a change / Propose delete. A rule (or the settings) that an open proposal's pending or failed delete or allowed-value removal would orphan is flagged 'At risk', naming and linking the proposal and operation, with the fix offered into that proposal (#1868).

#### Relationships

| Type        | Related Element                                                  | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcasesketch.flag-a-rule-at-risk-on-the-mapping-page` | `tests`    | inbound   |
| inter-layer | `testing.testcoveragetarget.mapping-pages`                       | `covers`   | inbound   |
| intra-layer | `ux.view.mapping-detail-view`                                    | `composes` | inbound   |

### Mapping Used By {#mapping-used-by}

**ID**: `ux.subview.mapping-used-by`

**Type**: `subview`

The mapping rules that name a class, attribute, predicate or relationship type, each linking to that rule on its mapping page (scrolled to and highlighted).

#### Relationships

| Type        | Related Element                            | Predicate  | Direction |
| ----------- | ------------------------------------------ | ---------- | --------- |
| inter-layer | `testing.testcoveragetarget.mapping-pages` | `covers`   | inbound   |
| intra-layer | `ux.dataconfig.use-mapping-uses`           | `binds-to` | outbound  |
| intra-layer | `ux.view.class-detail-view`                | `composes` | inbound   |
| intra-layer | `ux.view.property-drawer`                  | `composes` | inbound   |

### MCP Connection Panel {#mcp-connection-panel}

**ID**: `ux.subview.mcp-connection-panel`

**Type**: `subview`

Shows the MCP endpoint URL and bearer token for agent clients.

#### Relationships

| Type        | Related Element                    | Predicate  | Direction |
| ----------- | ---------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-mcp-connection` | `binds-to` | outbound  |
| intra-layer | `ux.view.settings-view`            | `composes` | inbound   |

### Metrics Panel {#metrics-panel}

**ID**: `ux.subview.metrics-panel`

**Type**: `subview`

Graph metrics, centrality and communities.

#### Relationships

| Type        | Related Element                   | Predicate  | Direction |
| ----------- | --------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-graph-metrics` | `binds-to` | outbound  |
| intra-layer | `ux.view.graph-view`              | `composes` | inbound   |

### Operation Rule {#operation-rule}

**ID**: `ux.subview.operation-rule`

**Type**: `subview`

A mapping_rule operation on the review page as chips: a create's rule, a delete struck through, an update as it is now and as it becomes; also a mapping operation's target taxonomy and settings.

#### Relationships

| Type        | Related Element                            | Predicate  | Direction |
| ----------- | ------------------------------------------ | ---------- | --------- |
| inter-layer | `testing.testcoveragetarget.mapping-pages` | `covers`   | inbound   |
| intra-layer | `ux.dataconfig.use-mapping`                | `binds-to` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`             | `composes` | inbound   |

### Opinion chips {#opinion-chips}

**ID**: `ux.subview.opinion-chips`

**Type**: `subview`

A stance chip per advocate on each review row (supports, opposes, concerned, no view), dimmed when the opinion is stale.

#### Relationships

| Type        | Related Element                        | Predicate | Direction |
| ----------- | -------------------------------------- | --------- | --------- |
| inter-layer | `testing.testcoveragetarget.advocates` | `covers`  | inbound   |

### Opinion list {#opinion-list}

**ID**: `ux.subview.opinion-list`

**Type**: `subview`

The inspector's block of the selected operation's opinions: rationale, citations, suggested change and the advocate's lookups; stale ones dimmed with why.

#### Relationships

| Type        | Related Element                        | Predicate | Direction |
| ----------- | -------------------------------------- | --------- | --------- |
| inter-layer | `testing.testcoveragetarget.advocates` | `covers`  | inbound   |

### Path Finder {#path-finder}

**ID**: `ux.subview.path-finder`

**Type**: `subview`

Shortest/all paths between two entities.

#### Relationships

| Type        | Related Element                   | Predicate  | Direction |
| ----------- | --------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-class-search`  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-shortest-path` | `binds-to` | outbound  |
| intra-layer | `ux.view.graph-view`              | `composes` | inbound   |

### Proposal Id Resolver {#proposal-id-resolver}

**ID**: `ux.subview.proposal-id-resolver`

**Type**: `subview`

ProposalIdResolver: what /app/proposals/&lt;id&gt; renders when the id is not a whole proposal id. Looks the start up through the list's q (summary form), keeps the proposals whose id starts with it, and redirects to the one match (keeping ?selected and ?diff); with several it lists them with their short ids and titles, with none it says no proposal has an id starting with it.

#### Relationships

| Type        | Related Element                                                         | Predicate  | Direction |
| ----------- | ----------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcasesketch.short-id-route-opens-the-one-matching-proposal` | `tests`    | inbound   |
| inter-layer | `testing.testcoveragetarget.ux-component-tests`                         | `covers`   | inbound   |
| intra-layer | `ux.dataconfig.use-change-proposals`                                    | `binds-to` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                                          | `composes` | inbound   |

### Review Elements Pane {#review-elements-pane}

**ID**: `ux.subview.review-elements-pane`

**Type**: `subview`

The one operation list of the review surface (ReviewElementsPane, rebuilt): groupings by change kind, layer or sequence, inline conflict cards, op and scope filters, inline update diffs, Select ▾ and the bulk bar (hidden on gold checks), J/K and ?selected= selection. Replaces OperationColumns, the Heimdall Table and TieredOperations on proposal detail.

#### Attributes

| Name  | Value      |
| ----- | ---------- |
| title | Operations |

#### Relationships

| Type        | Related Element                                        | Predicate  | Direction |
| ----------- | ------------------------------------------------------ | ---------- | --------- |
| inter-layer | `testing.testcasesketch.bulk-is-hidden-on-gold-checks` | `tests`    | inbound   |
| inter-layer | `testing.testcoveragetarget.one-review-page`           | `covers`   | inbound   |
| intra-layer | `ux.dataconfig.use-change-proposal`                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-inspector-model`                    | `binds-to` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                         | `composes` | inbound   |

### Review Inspector {#review-inspector}

**ID**: `ux.subview.review-inspector`

**Type**: `subview`

Inspector for one operation of any kind (the #1631 inspector, extended): pills and evidence (quotes with captions when sourceless), 'The change' as was/now rows with a word diff for long text, Why, the decided record, stale and failed verbs with callouts, DR relationship types (class-ended triple, reflection quick picks, 'Or correct it'), replacement and in-use blocks, and reason-code buttons filtered by operation kind. A field proposed as anchored edits (#1630) is marked as applied to the text as it is at accept, and a stale one says which anchor no longer matches. Replaces OperationInspector, OperationDecision, OperationDecided, DecisionBars, the ReflectionAnswers and DrTripleEditor UIs, and the source passage sections.

#### Relationships

| Type        | Related Element                                                                        | Predicate  | Direction |
| ----------- | -------------------------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcasesketch.end-search-finds-a-pending-element-and-reverse-swaps-the-ends` | `tests`    | inbound   |
| inter-layer | `testing.testcasesketch.not-an-element-opens-the-reason-step`                          | `tests`    | inbound   |
| inter-layer | `testing.testcoveragetarget.advocates`                                                 | `covers`   | inbound   |
| inter-layer | `testing.testcoveragetarget.anchored-text-edits`                                       | `covers`   | inbound   |
| inter-layer | `testing.testcoveragetarget.one-review-page`                                           | `covers`   | inbound   |
| intra-layer | `ux.dataconfig.use-attribute-definitions-by-ids`                                       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`                                                     | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`                                                           | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-individuals-by-ids`                                                 | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-inspector-model`                                                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-predicates-by-ids`                                                  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-properties-by-ids`                                                  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-relationships-by-ids`                                               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-schemes-by-ids`                                                     | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-source`                                                             | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-source-text`                                                        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies-by-ids`                                                  | `binds-to` | outbound  |
| intra-layer | `ux.view.proposal-detail-view`                                                         | `composes` | inbound   |

### Schema Extraction Wizard {#schema-extraction-wizard}

**ID**: `ux.subview.schema-extraction-wizard`

**Type**: `subview`

Run wizard step set for schema extraction.

#### Relationships

| Type        | Related Element                              | Predicate  | Direction |
| ----------- | -------------------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-entities-by-id`           | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entity-type-query`        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-configurations`  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-implementations` | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-run-wizard`               | `binds-to` | outbound  |
| intra-layer | `ux.view.run-wizard-view`                    | `composes` | inbound   |

### Schema Grounding Wizard {#schema-grounding-wizard}

**ID**: `ux.subview.schema-grounding-wizard`

**Type**: `subview`

Run wizard for schema-node grounding: pick classes (one or several) and knowledge sources; one grounding run per class, enqueued as one batch. Classes only: grounding's node_id resolves classes.

#### Relationships

| Type        | Related Element                              | Predicate  | Direction |
| ----------- | -------------------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-enqueue-batch-runs`       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entities-by-id`           | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entity-type-query`        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-configurations`  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-implementations` | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-reference-status`         | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-run-wizard`               | `binds-to` | outbound  |
| intra-layer | `ux.view.run-wizard-view`                    | `composes` | inbound   |

### SPARQL Editor {#sparql-editor}

**ID**: `ux.subview.sparql-editor`

**Type**: `subview`

SPARQL query editor and results.

#### Relationships

| Type        | Related Element                  | Predicate  | Direction |
| ----------- | -------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-sparql-query` | `binds-to` | outbound  |
| intra-layer | `ux.view.graph-view`             | `composes` | inbound   |

### Status Bar Sync {#status-bar-sync}

**ID**: `ux.subview.status-bar-sync`

**Type**: `subview`

Status bar item showing the real sync state from the sync status API: off, unsynced change count, last sync time, degraded or never synced. Absent while loading or on error.

#### Relationships

| Type        | Related Element                 | Predicate  | Direction |
| ----------- | ------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-sync-status` | `binds-to` | outbound  |
| intra-layer | `ux.view.app-shell-view`        | `composes` | inbound   |

### Sync Status {#sync-status}

**ID**: `ux.subview.sync-status`

**Type**: `subview`

Sync status with push and pull.

#### Relationships

| Type        | Related Element                 | Predicate  | Direction |
| ----------- | ------------------------------- | ---------- | --------- |
| intra-layer | `ux.dataconfig.use-config`      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pull-sync`   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-push-sync`   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-sync-status` | `binds-to` | outbound  |
| intra-layer | `ux.view.versioning-view`       | `composes` | inbound   |

### Taxonomy Panel Editor {#taxonomy-panel-editor}

**ID**: `ux.subview.taxonomy-panel-editor`

**Type**: `subview`

The Advocates panel on a taxonomy's page: the advocates on its panel, each linking to the Advocates page, and a picker of the workspace's active advocates that saves the panel whole.

#### Attributes

| Name  | Value     |
| ----- | --------- |
| title | Advocates |

#### Relationships

| Type        | Related Element                        | Predicate  | Direction |
| ----------- | -------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcoveragetarget.advocates` | `covers`   | inbound   |
| intra-layer | `ux.dataconfig.use-advocates`          | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-panel`              | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-set-panel`          | `binds-to` | outbound  |
| intra-layer | `ux.view.taxonomy-detail-view`         | `composes` | inbound   |

### Context Studio SPA {#context-studio-spa}

**ID**: `ux.uxapplication.context-studio-spa`

**Type**: `uxapplication`

React single-page application for knowledge graph management — the shared front end connecting to the local-server API

#### Attributes

| Name        | Value                                           |
| ----------- | ----------------------------------------------- |
| channel     | web                                             |
| description | Local-first knowledge graph editor and RAG tool |
| version     | 1.0.0                                           |

#### Relationships

| Type        | Related Element                                                   | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `testing.testcoveragemodel.context-studio-ux-test-coverage-model` | `covers`     | inbound   |
| intra-layer | `ux.uxspec.ontology-editor-ux-spec`                               | `aggregates` | outbound  |

### Heimdall UI Library {#heimdall-ui-library}

**ID**: `ux.uxlibrary.heimdall-ui-library`

**Type**: `uxlibrary`

@tinkermonkey/heimdall-ui design system: shell, navigation, inputs, overlays, data display, charts, graph, chat and observability components used by every view.

#### Attributes

| Name        | Value                          |
| ----------- | ------------------------------ |
| description | Heimdall design system (React) |
| version     | 0.19.1                         |

#### Relationships

| Type        | Related Element                         | Predicate    | Direction |
| ----------- | --------------------------------------- | ------------ | --------- |
| intra-layer | `ux.librarycomponent.pane-rail`         | `aggregates` | outbound  |
| intra-layer | `ux.librarycomponent.side-by-side-diff` | `aggregates` | outbound  |
| intra-layer | `ux.uxspec.ontology-editor-ux-spec`     | `uses`       | inbound   |

### Ontology Editor UX Spec {#ontology-editor-ux-spec}

**ID**: `ux.uxspec.ontology-editor-ux-spec`

**Type**: `uxspec`

UX specification for the Ontology Editor experience within Context Studio SPA. Covers the views for managing layers, domains, terms, predicates, datasets, and configuration within the React/Vite front-end.

#### Attributes

| Name       | Value  |
| ---------- | ------ |
| experience | visual |
| version    | 0.1.0  |

#### Relationships

| Type        | Related Element                       | Predicate    | Direction |
| ----------- | ------------------------------------- | ------------ | --------- |
| intra-layer | `ux.uxapplication.context-studio-spa` | `aggregates` | inbound   |
| intra-layer | `ux.uxlibrary.heimdall-ui-library`    | `uses`       | outbound  |

### Advocate Form Modal {#advocate-form-modal}

**ID**: `ux.view.advocate-form-modal`

**Type**: `view`

Define an advocate, or edit one's persona (name, who it speaks for, perspective, an optional stated bar for oppose, advocate_review configuration); an edit sends only what changed, and emptying the stated bar clears it.

#### Attributes

| Name     | Value                        |
| -------- | ---------------------------- |
| routable | false                        |
| title    | New advocate / Edit advocate |
| type     | modal                        |

#### Relationships

| Type        | Related Element                             | Predicate  | Direction |
| ----------- | ------------------------------------------- | ---------- | --------- |
| inter-layer | `product.feature.advocates-page`            | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-create-advocate`         | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-configurations` | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-update-advocate`         | `binds-to` | outbound  |

### Advocates View {#advocates-view}

**ID**: `ux.view.advocates-view`

**Type**: `view`

The Advocates page: the workspace's advocates (active, or with retired ones) with who they speak for, the panels that seat them and their version, searchable, with an inspector beside the table.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| routable | true      |
| title    | Advocates |
| type     | page      |

#### Relationships

| Type        | Related Element                                             | Predicate   | Direction |
| ----------- | ----------------------------------------------------------- | ----------- | --------- |
| inter-layer | `navigation.route.advocates-route`                          | `maps-to`   | inbound   |
| inter-layer | `testing.testcoveragetarget.advocates`                      | `covers`    | inbound   |
| inter-layer | `product.feature.advocate-hit-rate`                         | `realizes`  | outbound  |
| inter-layer | `product.feature.advocates-page`                            | `realizes`  | outbound  |
| inter-layer | `motivation.requirement.advocates-advise-and-people-decide` | `satisfies` | outbound  |
| intra-layer | `ux.dataconfig.use-advocates`                               | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-retire-advocate`                         | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-seats-by-advocate`                       | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies`                              | `binds-to`  | outbound  |
| intra-layer | `ux.subview.advocate-inspector`                             | `composes`  | outbound  |

### App Shell View {#app-shell-view}

**ID**: `ux.view.app-shell-view`

**Type**: `view`

Application shell: titlebar, sidebar navigation, command palette, chat panel, status bar (daemon health and counts, sync state) and the outlet for /app pages.

#### Attributes

| Name     | Value       |
| -------- | ----------- |
| routable | true        |
| type     | full-screen |

#### Relationships

| Type        | Related Element                                      | Predicate    | Direction |
| ----------- | ---------------------------------------------------- | ------------ | --------- |
| inter-layer | `apm.span.browser-http-client-span`                  | `monitors`   | inbound   |
| inter-layer | `apm.span.browser-navigation-span`                   | `monitors`   | inbound   |
| inter-layer | `navigation.route.app-shell-route`                   | `maps-to`    | inbound   |
| inter-layer | `technology.systemsoftware.axios`                    | `depends-on` | outbound  |
| inter-layer | `technology.systemsoftware.heimdall-ui`              | `depends-on` | outbound  |
| inter-layer | `technology.systemsoftware.open-telemetry-web-sdk`   | `depends-on` | outbound  |
| inter-layer | `technology.systemsoftware.react`                    | `depends-on` | outbound  |
| inter-layer | `technology.systemsoftware.tan-stack-query`          | `depends-on` | outbound  |
| inter-layer | `technology.systemsoftware.tan-stack-router`         | `depends-on` | outbound  |
| inter-layer | `technology.systemsoftware.zustand`                  | `depends-on` | outbound  |
| inter-layer | `product.feature.chat-panel`                         | `realizes`   | outbound  |
| inter-layer | `product.feature.system-health-and-background-tasks` | `realizes`   | outbound  |
| intra-layer | `ux.dataconfig.use-change-proposals`                 | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-class-search`                     | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-config`                           | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-entity-counts`                    | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-health`                           | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-individual-search`                | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-schemes`                          | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies`                       | `binds-to`   | outbound  |
| intra-layer | `ux.subview.chat-panel`                              | `composes`   | outbound  |
| intra-layer | `ux.subview.llm-key-banner`                          | `composes`   | outbound  |
| intra-layer | `ux.subview.status-bar-sync`                         | `composes`   | outbound  |

### Batch Detail View {#batch-detail-view}

**ID**: `ux.view.batch-detail-view`

**Type**: `view`

A batch of pipeline runs with aggregate status, cancel and resume.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                       | Predicate  | Direction |
| ----------- | ------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.batch-detail-route` | `maps-to`  | inbound   |
| inter-layer | `product.feature.runs-page`           | `realizes` | outbound  |

### Benchmark Gold View {#benchmark-gold-view}

**ID**: `ux.view.benchmark-gold-view`

**Type**: `view`

The benchmark gold checks, each with its document, split, size and check progress, from the gold-check proposals' summary counts (no operations downloaded).

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                          | Predicate  | Direction |
| ----------- | ---------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.benchmark-gold-route`  | `maps-to`  | inbound   |
| inter-layer | `product.feature.gold-mode`              | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-all-change-proposals` | `binds-to` | outbound  |

### Cascade Delete Dialog {#cascade-delete-dialog}

**ID**: `ux.view.cascade-delete-dialog`

**Type**: `view`

Confirm a delete that cascades to dependent entities.

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | dialog |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `product.feature.schema-and-data-pages` | `realizes` | outbound  |

### Claims View {#claims-view}

**ID**: `ux.view.claims-view`

**Type**: `view`

A taxonomy's claims with triage and verdicts, filtered by state (a radio dropdown: needs attention is the default and is left out of the URL; all and each of the six states are the others) and by proposal (?proposal), each row with its state (#2022, #2023, #2028).

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                                  | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.claims-route`                                  | `maps-to`  | inbound   |
| inter-layer | `product.feature.claim-history`                                  | `realizes` | outbound  |
| inter-layer | `product.feature.claims-page`                                    | `realizes` | outbound  |
| inter-layer | `product.feature.proposal-review-splits-its-reasons-into-claims` | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-claim`                                        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-claim-categories`                             | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-claims`                                       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`                               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entities-by-id`                               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entity-type-query`                            | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-export-claims`                                | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-properties-by-ids`                            | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-schemes-by-ids`                               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies`                                   | `binds-to` | outbound  |
| intra-layer | `ux.actioncomponent.agree-with-my-reason`                        | `composes` | outbound  |
| intra-layer | `ux.subview.claim-inspector`                                     | `composes` | outbound  |

### Class Detail View {#class-detail-view}

**ID**: `ux.view.class-detail-view`

**Type**: `view`

One class with attributes, individuals, relationships and in-use checks.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                   | Predicate  | Direction |
| ----------- | ------------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.class-detail-route`             | `maps-to`  | inbound   |
| inter-layer | `product.feature.mapping-pages`                   | `realizes` | outbound  |
| inter-layer | `product.feature.pending-changes-on-entity-pages` | `realizes` | outbound  |
| inter-layer | `product.feature.schema-and-data-pages`           | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-attribute-definitions-by-ids`  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-change-proposals`              | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-class`                         | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-class-attribute-definitions`   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-class-counts`                  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`                | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`                      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entity-sources`                | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-individuals`                   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-individuals-by-ids`            | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-predicates-by-ids`             | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-properties`                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-properties-by-ids`             | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-relationships-by-ids`          | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-scheme`                        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-schemes`                       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-schemes-by-ids`                | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies-by-ids`             | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomy`                      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-update-class`                  | `binds-to` | outbound  |
| intra-layer | `ux.subview.entity-navigator`                     | `composes` | outbound  |
| intra-layer | `ux.subview.litmus-tests-panel`                   | `composes` | outbound  |
| intra-layer | `ux.subview.mapping-used-by`                      | `composes` | outbound  |

### Class Drawer {#class-drawer}

**ID**: `ux.view.class-drawer`

**Type**: `view`

Create/edit a class (opened from the classes page).

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | drawer |

#### Relationships

| Type        | Related Element                                                            | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `testing.testcasesketch.a-delete-leaves-the-deleted-entitys-queries-alone` | `tests`      | inbound   |
| inter-layer | `technology.systemsoftware.tan-stack-form`                                 | `depends-on` | outbound  |
| inter-layer | `product.feature.inline-suggesters-in-drawers`                             | `realizes`   | outbound  |
| inter-layer | `product.feature.schema-and-data-pages`                                    | `realizes`   | outbound  |
| inter-layer | `product.feature.warn-before-proposing-a-delete`                           | `realizes`   | outbound  |
| intra-layer | `ux.dataconfig.use-apply-run`                                              | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-class`                                                  | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-class-search`                                           | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-classes`                                                | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`                                         | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-create-class`                                           | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-delete-class`                                           | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-individuals`                                            | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-mapping-uses`                                           | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-move-class`                                             | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-candidates`                                    | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-run`                                           | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-properties-by-ids`                                      | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-relationships`                                          | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-run-pipeline`                                           | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-schemes`                                                | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-update-class`                                           | `binds-to`   | outbound  |
| intra-layer | `ux.subview.attribute-removals`                                            | `composes`   | outbound  |

### Classes View {#classes-view}

**ID**: `ux.view.classes-view`

**Type**: `view`

Browse and manage ontology classes

#### Attributes

| Name | Value |
| ---- | ----- |
| type | page  |

#### Relationships

| Type        | Related Element                                   | Predicate  | Direction |
| ----------- | ------------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.classes-route`                  | `maps-to`  | inbound   |
| inter-layer | `testing.testcoveragetarget.playwright-e2e-tests` | `covers`   | inbound   |
| inter-layer | `product.feature.dataset-selector`                | `realizes` | outbound  |
| inter-layer | `product.feature.schema-and-data-pages`           | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-classes`                       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`                | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-delete-class`                  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entity-counts`                 | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-move-class`                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-schemes`                       | `binds-to` | outbound  |
| intra-layer | `ux.subview.entity-navigator`                     | `composes` | outbound  |

### Command Palette {#command-palette}

**ID**: `ux.view.command-palette`

**Type**: `view`

Command palette: navigation and actions (global).

#### Attributes

| Name     | Value   |
| -------- | ------- |
| routable | false   |
| type     | overlay |

#### Relationships

| Type        | Related Element                                                     | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `testing.testcasesketch.ctrlk-opens-and-closes-the-command-palette` | `tests`      | inbound   |
| inter-layer | `technology.systemsoftware.heimdall-ui`                             | `depends-on` | outbound  |

### Concept Scheme Detail View {#concept-scheme-detail-view}

**ID**: `ux.view.concept-scheme-detail-view`

**Type**: `view`

One concept scheme with its classes and counts.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                | Predicate  | Direction |
| ----------- | ---------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.concept-scheme-detail-route` | `maps-to`  | inbound   |
| inter-layer | `product.feature.schema-and-data-pages`        | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-class-counts`               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-classes`                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`                   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-scheme`                     | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-scheme-counts`              | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomy`                   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-update-scheme`              | `binds-to` | outbound  |
| intra-layer | `ux.subview.entity-navigator`                  | `composes` | outbound  |

### Concept Schemes Index View {#concept-schemes-index-view}

**ID**: `ux.view.concept-schemes-index-view`

**Type**: `view`

Index page under the concept-schemes layout.

#### Attributes

| Name     | Value    |
| -------- | -------- |
| routable | true     |
| type     | embedded |

#### Relationships

| Type        | Related Element                                | Predicate  | Direction |
| ----------- | ---------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.concept-schemes-index-route` | `maps-to`  | inbound   |
| inter-layer | `product.feature.schema-and-data-pages`        | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-delete-scheme`              | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entity-counts`              | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-move-scheme`                | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-schemes`                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies`                 | `binds-to` | outbound  |
| intra-layer | `ux.subview.entity-navigator`                  | `composes` | outbound  |

### Concept Schemes View {#concept-schemes-view}

**ID**: `ux.view.concept-schemes-view`

**Type**: `view`

Browse and manage concept schemes within taxonomies

#### Attributes

| Name | Value |
| ---- | ----- |
| type | page  |

#### Relationships

| Type        | Related Element                          | Predicate  | Direction |
| ----------- | ---------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.concept-schemes-route` | `maps-to`  | inbound   |
| inter-layer | `product.feature.schema-and-data-pages`  | `realizes` | outbound  |

### Contact Sheet View {#contact-sheet-view}

**ID**: `ux.view.contact-sheet-view`

**Type**: `view`

Developer contact sheet of design-system components.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                        | Predicate | Direction |
| ----------- | -------------------------------------- | --------- | --------- |
| inter-layer | `navigation.route.contact-sheet-route` | `maps-to` | inbound   |

### Create Dataset Modal {#create-dataset-modal}

**ID**: `ux.view.create-dataset-modal`

**Type**: `view`

Create a dataset over a taxonomy (datasets page).

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | false |
| type     | modal |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `product.feature.schema-and-data-pages` | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-create-dataset`      | `binds-to` | outbound  |

### Create Drawer {#create-drawer}

**ID**: `ux.view.create-drawer`

**Type**: `view`

Generic create drawer used by entity surfaces.

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | drawer |

#### Relationships

| Type        | Related Element                                | Predicate  | Direction |
| ----------- | ---------------------------------------------- | ---------- | --------- |
| inter-layer | `product.feature.inline-suggesters-in-drawers` | `realizes` | outbound  |
| inter-layer | `product.feature.schema-and-data-pages`        | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-apply-run`                  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-class-search`               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-classes`                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`             | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-create-class`               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-create-individual`          | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-create-property`            | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-create-relationship`        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-create-scheme`              | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-create-taxonomy`            | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`                   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-candidates`        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-run`               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-properties`                 | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-run-pipeline`               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-schemes`                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies`                 | `binds-to` | outbound  |

### Dashboard View {#dashboard-view}

**ID**: `ux.view.dashboard-view`

**Type**: `view`

Workspace dashboard: stats, trends, recent activity and quick access.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                      | Predicate  | Direction |
| ----------- | ---------------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.dashboard-route`                   | `maps-to`  | inbound   |
| inter-layer | `testing.testcoveragetarget.ux-route-tests`          | `covers`   | inbound   |
| inter-layer | `product.feature.dataset-selector`                   | `realizes` | outbound  |
| inter-layer | `product.feature.demo-dataset-loader`                | `realizes` | outbound  |
| inter-layer | `product.feature.system-health-and-background-tasks` | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-changes`                          | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-classes`                          | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`                         | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-health`                           | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-individuals`                      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-schemes`                          | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-stats-trends`                     | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies`                       | `binds-to` | outbound  |
| intra-layer | `ux.subview.hierarchy-tree`                          | `composes` | outbound  |

### Datasets View {#datasets-view}

**ID**: `ux.view.datasets-view`

**Type**: `view`

Page view for dataset workspace management — list, create, activate, and switch between SQLite dataset files

#### Attributes

| Name     | Value    |
| -------- | -------- |
| routable | true     |
| title    | Datasets |
| type     | page     |

#### Relationships

| Type        | Related Element                                  | Predicate  | Direction |
| ----------- | ------------------------------------------------ | ---------- | --------- |
| inter-layer | `apm.span.database-query-span`                   | `monitors` | inbound   |
| inter-layer | `navigation.route.datasets-route`                | `maps-to`  | inbound   |
| inter-layer | `testing.testcoveragetarget.versioning-workflow` | `covers`   | inbound   |
| inter-layer | `product.feature.dataset-selector`               | `realizes` | outbound  |
| inter-layer | `product.feature.schema-and-data-pages`          | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`                     | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-delete-dataset`               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies`                   | `binds-to` | outbound  |

### Delete Dataset Dialog {#delete-dataset-dialog}

**ID**: `ux.view.delete-dataset-dialog`

**Type**: `view`

Confirm deleting a dataset with its individuals (datasets page).

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | dialog |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `product.feature.schema-and-data-pages` | `realizes` | outbound  |

### DR Spec Drift Dialog {#dr-spec-drift-dialog}

**ID**: `ux.view.dr-spec-drift-dialog`

**Type**: `view`

Report or propose drift between the DR spec and its taxonomy (taxonomy detail).

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | dialog |

#### Relationships

| Type        | Related Element                   | Predicate  | Direction |
| ----------- | --------------------------------- | ---------- | --------- |
| inter-layer | `product.feature.check-drift`     | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-dr-spec-drift` | `binds-to` | outbound  |

### Extract Source View {#extract-source-view}

**ID**: `ux.view.extract-source-view`

**Type**: `view`

Choose a pipeline and extract one source into proposals, or start a from-scratch review of it with no pipeline.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.extract-source-route`         | `maps-to`  | inbound   |
| inter-layer | `product.feature.from-scratch-baseline-review`  | `realizes` | outbound  |
| inter-layer | `product.feature.run-cost-and-stage-progress`   | `realizes` | outbound  |
| inter-layer | `product.feature.sources-page-and-extract-flow` | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-cancel-extraction-run`       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-extract-source`              | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-extraction-run`              | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-configurations`     | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-implementations`    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-source`                      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-start-from-scratch-review`   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomy`                    | `binds-to` | outbound  |
| intra-layer | `ux.subview.extract-run-panel`                  | `composes` | outbound  |

### Graph View {#graph-view}

**ID**: `ux.view.graph-view`

**Type**: `view`

Graph view of the ontology (Heimdall GraphCanvas).

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                   | Predicate  | Direction |
| ----------- | ------------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.graph-route`                    | `maps-to`  | inbound   |
| inter-layer | `testing.testcoveragetarget.graph-analysis`       | `covers`   | inbound   |
| inter-layer | `testing.testcoveragetarget.playwright-e2e-tests` | `covers`   | inbound   |
| inter-layer | `product.feature.dataset-selector`                | `realizes` | outbound  |
| inter-layer | `product.feature.graph-view`                      | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-build-graph`                   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`                      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-graph-view`                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies`                    | `binds-to` | outbound  |
| intra-layer | `ux.subview.graph-canvas`                         | `composes` | outbound  |
| intra-layer | `ux.subview.graph-node-inspector`                 | `composes` | outbound  |
| intra-layer | `ux.subview.metrics-panel`                        | `composes` | outbound  |
| intra-layer | `ux.subview.path-finder`                          | `composes` | outbound  |
| intra-layer | `ux.subview.sparql-editor`                        | `composes` | outbound  |

### Grounding Workflow Drawer {#grounding-workflow-drawer}

**ID**: `ux.view.grounding-workflow-drawer`

**Type**: `view`

Create/edit a grounding workflow and run it (workflows page).

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | drawer |

#### Relationships

| Type        | Related Element                                             | Predicate    | Direction |
| ----------- | ----------------------------------------------------------- | ------------ | --------- |
| inter-layer | `technology.systemsoftware.tan-stack-form`                  | `depends-on` | outbound  |
| inter-layer | `product.feature.reference-sources-and-grounding-workflows` | `realizes`   | outbound  |
| intra-layer | `ux.dataconfig.use-delete-grounding-workflow`               | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-grounding-workflow`                      | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-grounding-workflow-runs`                 | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-run-grounding-workflow`                  | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-update-grounding-workflow`               | `binds-to`   | outbound  |

### Grounding Workflows View {#grounding-workflows-view}

**ID**: `ux.view.grounding-workflows-view`

**Type**: `view`

Saved grounding workflows and their runs.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.grounding-workflows-route`                | `maps-to`  | inbound   |
| inter-layer | `product.feature.reference-sources-and-grounding-workflows` | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-class-search`                            | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`                          | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-create-grounding-workflow`               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-delete-grounding-workflow`               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-grounding-workflows`                     | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-reference-status`                        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-run-grounding-workflow`                  | `binds-to` | outbound  |

### Individual Detail View {#individual-detail-view}

**ID**: `ux.view.individual-detail-view`

**Type**: `view`

One individual with its classes, attributes, relationships and sources.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                    | Predicate  | Direction |
| ----------- | -------------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.individual-detail-route`         | `maps-to`  | inbound   |
| inter-layer | `product.feature.dataset-selector`                 | `realizes` | outbound  |
| inter-layer | `product.feature.schema-and-data-pages`            | `realizes` | outbound  |
| inter-layer | `product.feature.source-citations-on-entity-pages` | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`                 | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`                       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entity-sources`                 | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-individual`                     | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-individuals`                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-properties-by-ids`              | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-relationships`                  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-scheme`                         | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-sources-by-ids`                 | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomy`                       | `binds-to` | outbound  |
| intra-layer | `ux.subview.entity-navigator`                      | `composes` | outbound  |
| intra-layer | `ux.subview.litmus-tests-panel`                    | `composes` | outbound  |

### Individual Drawer {#individual-drawer}

**ID**: `ux.view.individual-drawer`

**Type**: `view`

Create/edit an individual, its classes and attributes (individuals page).

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | drawer |

#### Relationships

| Type        | Related Element                                     | Predicate    | Direction |
| ----------- | --------------------------------------------------- | ------------ | --------- |
| inter-layer | `technology.systemsoftware.tan-stack-form`          | `depends-on` | outbound  |
| inter-layer | `product.feature.schema-and-data-pages`             | `realizes`   | outbound  |
| intra-layer | `ux.dataconfig.use-add-class-to-individual`         | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-class-search`                    | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`                  | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-create-individual`               | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-delete-individual`               | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-individual`                      | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-individual-inherited-properties` | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-individuals-in-classes`          | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-properties-by-ids`               | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-relationships-touching`          | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-remove-class-from-individual`    | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-reorder-individual-classes`      | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-update-individual`               | `binds-to`   | outbound  |

### Individuals View {#individuals-view}

**ID**: `ux.view.individuals-view`

**Type**: `view`

Browse and manage individual instances of classes

#### Attributes

| Name | Value |
| ---- | ----- |
| type | page  |

#### Relationships

| Type        | Related Element                             | Predicate    | Direction |
| ----------- | ------------------------------------------- | ------------ | --------- |
| inter-layer | `navigation.route.individuals-route`        | `maps-to`    | inbound   |
| inter-layer | `testing.testcoveragetarget.ux-route-tests` | `covers`     | inbound   |
| inter-layer | `technology.systemsoftware.tan-stack-table` | `depends-on` | outbound  |
| inter-layer | `product.feature.dataset-selector`          | `realizes`   | outbound  |
| inter-layer | `product.feature.schema-and-data-pages`     | `realizes`   | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`          | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`                | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-delete-individual`       | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-individuals`             | `binds-to`   | outbound  |
| intra-layer | `ux.subview.entity-navigator`               | `composes`   | outbound  |

### Mapping Detail View {#mapping-detail-view}

**ID**: `ux.view.mapping-detail-view`

**Type**: `view`

One mapping between two taxonomies: settings, rules by kind and what the check found. Each rule and the settings offer Propose a change and Propose delete, a broken rule its suggested fixes, all opening the propose drawer; ?rule=&lt;id&gt; scrolls to and highlights a rule.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                                  | Predicate  | Direction |
| ----------- | ---------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.mapping-detail-route`                          | `maps-to`  | inbound   |
| inter-layer | `testing.testcasesketch.flag-a-rule-at-risk-on-the-mapping-page` | `tests`    | inbound   |
| inter-layer | `testing.testcoveragetarget.mapping-pages`                       | `covers`   | inbound   |
| inter-layer | `product.feature.mapping-pages`                                  | `realizes` | outbound  |
| inter-layer | `product.feature.mapping-rules-at-risk`                          | `realizes` | outbound  |
| inter-layer | `product.feature.propose-mapping-rule-changes`                   | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-mapping`                                      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-mapping-check`                                | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-mapping-rules-at-risk`                        | `binds-to` | outbound  |
| intra-layer | `ux.subview.entity-navigator`                                    | `composes` | outbound  |
| intra-layer | `ux.subview.mapping-rule-line`                                   | `composes` | outbound  |
| intra-layer | `ux.subview.mapping-rules`                                       | `composes` | outbound  |

### Pipeline Runs View {#pipeline-runs-view}

**ID**: `ux.view.pipeline-runs-view`

**Type**: `view`

Pipeline runs with status, progress and the proposals they produced.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                     | Predicate  | Direction |
| ----------- | --------------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.pipeline-runs-route`              | `maps-to`  | inbound   |
| inter-layer | `testing.testcoveragetarget.llm-pipeline-execution` | `covers`   | inbound   |
| inter-layer | `product.feature.runs-page`                         | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-implementations`        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-runs`                   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-types`                  | `binds-to` | outbound  |

### Pipelines View {#pipelines-view}

**ID**: `ux.view.pipelines-view`

**Type**: `view`

Pipeline types, implementations and configurations; start runs.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                  | Predicate  | Direction |
| ----------- | ------------------------------------------------ | ---------- | --------- |
| inter-layer | `apm.span.api-request-span`                      | `monitors` | inbound   |
| inter-layer | `navigation.route.pipelines-route`               | `maps-to`  | inbound   |
| inter-layer | `testing.testcoveragetarget.extraction-pipeline` | `covers`   | inbound   |
| inter-layer | `product.feature.pipeline-run-wizard`            | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-create-configuration`         | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-delete-configuration`         | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-health`                       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-parameter-bounds`             | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-configurations`      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-implementations`     | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-types`               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-registered-models`            | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-update-configuration`         | `binds-to` | outbound  |

### Properties View {#properties-view}

**ID**: `ux.view.properties-view`

**Type**: `view`

Browse and manage object property definitions

#### Attributes

| Name | Value |
| ---- | ----- |
| type | page  |

#### Relationships

| Type        | Related Element                            | Predicate  | Direction |
| ----------- | ------------------------------------------ | ---------- | --------- |
| inter-layer | `navigation.route.properties-route`        | `maps-to`  | inbound   |
| inter-layer | `product.feature.schema-and-data-pages`    | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-delete-property`        | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entity-counts`          | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-properties`             | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-set-property-relevance` | `binds-to` | outbound  |

### Property Drawer {#property-drawer}

**ID**: `ux.view.property-drawer`

**Type**: `view`

Create/edit a property definition (properties page).

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | drawer |

#### Relationships

| Type        | Related Element                                                            | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `testing.testcasesketch.a-delete-leaves-the-deleted-entitys-queries-alone` | `tests`      | inbound   |
| inter-layer | `technology.systemsoftware.tan-stack-form`                                 | `depends-on` | outbound  |
| inter-layer | `product.feature.inline-suggesters-in-drawers`                             | `realizes`   | outbound  |
| inter-layer | `product.feature.mapping-pages`                                            | `realizes`   | outbound  |
| inter-layer | `product.feature.pending-changes-on-entity-pages`                          | `realizes`   | outbound  |
| inter-layer | `product.feature.schema-and-data-pages`                                    | `realizes`   | outbound  |
| inter-layer | `product.feature.warn-before-proposing-a-delete`                           | `realizes`   | outbound  |
| intra-layer | `ux.dataconfig.use-apply-run`                                              | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-attribute-definitions-by-ids`                           | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-change-proposals`                                       | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`                                         | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-create-property`                                        | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-delete-property`                                        | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-edge-attributes`                                        | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-individuals-by-ids`                                     | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-mapping-uses`                                           | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-candidates`                                    | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-run`                                           | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-predicates-by-ids`                                      | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-properties-by-ids`                                      | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-relationships`                                          | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-relationships-by-ids`                                   | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-run-pipeline`                                           | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-schemes-by-ids`                                         | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies-by-ids`                                      | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-update-property`                                        | `binds-to`   | outbound  |
| intra-layer | `ux.subview.attribute-removals`                                            | `composes`   | outbound  |
| intra-layer | `ux.subview.mapping-used-by`                                               | `composes`   | outbound  |

### Proposal Compare View {#proposal-compare-view}

**ID**: `ux.view.proposal-compare-view`

**Type**: `view`

Two pipelines' proposals for one source, decided once for both.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                           | Predicate  | Direction |
| ----------- | ----------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.proposal-compare-route` | `maps-to`  | inbound   |
| inter-layer | `product.feature.compare-two-pipelines`   | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-accept-rest`           | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-change-proposal`       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-decide-pair`           | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-properties`            | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-proposal-comparison`   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-schemes`               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-source`                | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomy-classes`      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomy-predicates`   | `binds-to` | outbound  |

### Proposal Detail View {#proposal-detail-view}

**ID**: `ux.view.proposal-detail-view`

**Type**: `view`

The one review surface for a proposal (ProposalDetailPage): header (its id chip the short id) and status strip (the copyable short id, apply, revert in place or propose the reversal, landed and reversal chips, review timer, export, compare, apply results and revert conflicts), a source pane only when an operation cites a passage (highlights, pills, add from text), the operation list and the review inspector. Either left pane folds to a rail; long changes open in the wide diff overlay; gold checks open here in gold mode without bulk. Reached by a short id, the route resolves it first (Proposal Id Resolver).

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                                              | Predicate   | Direction |
| ----------- | ---------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `navigation.route.proposal-detail-route`                                     | `maps-to`   | inbound   |
| inter-layer | `testing.testcoveragetarget.one-review-page`                                 | `covers`    | inbound   |
| inter-layer | `testing.testcoveragetarget.pane-rails`                                      | `covers`    | inbound   |
| inter-layer | `testing.testcoveragetarget.ux-component-tests`                              | `covers`    | inbound   |
| inter-layer | `product.feature.apply-failures-point-to-the-fix`                            | `realizes`  | outbound  |
| inter-layer | `product.feature.fix-blocked-rules-from-review`                              | `realizes`  | outbound  |
| inter-layer | `product.feature.fix-rules-on-the-owning-taxonomy`                           | `realizes`  | outbound  |
| inter-layer | `product.feature.gold-mode`                                                  | `realizes`  | outbound  |
| inter-layer | `product.feature.proposal-queue-and-detail`                                  | `realizes`  | outbound  |
| inter-layer | `product.feature.proposal-review-page`                                       | `realizes`  | outbound  |
| inter-layer | `product.feature.reversal-proposals`                                         | `realizes`  | outbound  |
| inter-layer | `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks` | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.focus-by-folding-panes-to-rails`                     | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each`     | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.only-the-content-pane-scrolls`                       | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.reason-codes-for-every-reject`                       | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.reversal-is-decided-like-any-proposal`               | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.reversed-proposal-status`                            | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.review-columns-go-full-screen-together`              | `satisfies` | outbound  |
| inter-layer | `business.businessrole.reviewer`                                             | `serves`    | outbound  |
| inter-layer | `motivation.goal.one-review-surface`                                         | `supports`  | outbound  |
| intra-layer | `ux.dataconfig.pane-rail-preference`                                         | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-add-proposal-individual`                                  | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-apply-change-proposal`                                    | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-attribute-definitions-by-ids`                             | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-change-proposal`                                          | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-change-proposals`                                         | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`                                           | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`                                                 | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-export-proposal-decisions`                                | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-individuals`                                              | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-individuals-by-ids`                                       | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-inspector-model`                                          | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-predicates-by-ids`                                        | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-properties`                                               | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-properties-by-ids`                                        | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-proposal-decisions`                                       | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-propose-review-why`                                       | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-reject-change-proposal`                                   | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-relationships-by-ids`                                     | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-reopen-proposal-operations`                               | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-revert-change-proposal`                                   | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-schemes`                                                  | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-schemes-by-ids`                                           | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-source`                                                   | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-source-text`                                              | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies-by-ids`                                        | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomy`                                                 | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomy-classes`                                         | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomy-predicates`                                      | `binds-to`  | outbound  |
| intra-layer | `ux.actioncomponent.accept-with-another-title`                               | `composes`  | outbound  |
| intra-layer | `ux.actioncomponent.bulk-select`                                             | `composes`  | outbound  |
| intra-layer | `ux.actioncomponent.gold-mark-correct`                                       | `composes`  | outbound  |
| intra-layer | `ux.actioncomponent.not-an-element-button`                                   | `composes`  | outbound  |
| intra-layer | `ux.actioncomponent.reject-reason-picker`                                    | `composes`  | outbound  |
| intra-layer | `ux.actioncomponent.reverse-relationship-button`                             | `composes`  | outbound  |
| intra-layer | `ux.actioncomponent.revert-control`                                          | `composes`  | outbound  |
| intra-layer | `ux.actioncomponent.review-focus-enter`                                      | `composes`  | outbound  |
| intra-layer | `ux.actioncomponent.review-focus-toggle`                                     | `composes`  | outbound  |
| intra-layer | `ux.actioncomponent.use-possible-duplicate`                                  | `composes`  | outbound  |
| intra-layer | `ux.actioncomponent.wide-diff-button`                                        | `composes`  | outbound  |
| intra-layer | `ux.componentinstance.list-rail`                                             | `composes`  | outbound  |
| intra-layer | `ux.componentinstance.merge-change`                                          | `composes`  | outbound  |
| intra-layer | `ux.componentinstance.proposal-rationale`                                    | `composes`  | outbound  |
| intra-layer | `ux.componentinstance.source-rail`                                           | `composes`  | outbound  |
| intra-layer | `ux.subview.advocate-panel`                                                  | `composes`  | outbound  |
| intra-layer | `ux.subview.blocked-change-fixes`                                            | `composes`  | outbound  |
| intra-layer | `ux.subview.capture-why`                                                     | `composes`  | outbound  |
| intra-layer | `ux.subview.in-use-resolver`                                                 | `composes`  | outbound  |
| intra-layer | `ux.subview.litmus-advice`                                                   | `composes`  | outbound  |
| intra-layer | `ux.subview.litmus-operation`                                                | `composes`  | outbound  |
| intra-layer | `ux.subview.mapping-apply-failure`                                           | `composes`  | outbound  |
| intra-layer | `ux.subview.mapping-rule-line`                                               | `composes`  | outbound  |
| intra-layer | `ux.subview.operation-rule`                                                  | `composes`  | outbound  |
| intra-layer | `ux.subview.proposal-id-resolver`                                            | `composes`  | outbound  |
| intra-layer | `ux.subview.review-elements-pane`                                            | `composes`  | outbound  |
| intra-layer | `ux.subview.review-inspector`                                                | `composes`  | outbound  |

### Proposals View {#proposals-view}

**ID**: `ux.view.proposals-view`

**Type**: `view`

The review queue: proposals filtered by status and taxonomy and searched by a search box (words in the title or rationale, or the start of an id; searched once typing pauses, the text kept in the URL as ?q=), with each one's pending count and strictest scope worked out from the list's summary counts (no operations downloaded). Each row shows the proposal's short id, which copies.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                                         | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `navigation.route.proposals-route`                                      | `maps-to`   | inbound   |
| inter-layer | `testing.testcasesketch.proposal-list-searches-and-copies-short-ids`    | `tests`     | inbound   |
| inter-layer | `testing.testcoveragetarget.playwright-e2e-tests`                       | `covers`    | inbound   |
| inter-layer | `product.feature.proposal-queue-and-detail`                             | `realizes`  | outbound  |
| inter-layer | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id` | `satisfies` | outbound  |
| inter-layer | `motivation.requirement.reversed-proposal-status`                       | `satisfies` | outbound  |
| inter-layer | `business.businessrole.reviewer`                                        | `serves`    | outbound  |
| intra-layer | `ux.dataconfig.use-change-proposals`                                    | `binds-to`  | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies`                                          | `binds-to`  | outbound  |
| intra-layer | `ux.actioncomponent.proposal-short-id`                                  | `composes`  | outbound  |

### Propose Delete Drawer {#propose-delete-drawer}

**ID**: `ux.view.propose-delete-drawer`

**Type**: `view`

ProposeDeleteDrawer: opened from the class or property drawer when mapping rules name what Delete would remove (the entity or its attributes), and from Attribute Removals when they name an attribute being removed or losing an allowed value (#1949); those drawers only decide once the rule lookup has answered, and never fall back to the direct change while it is loading or failed. Says the change goes in as a proposal because rules name it, then lists the rules with BlockedChangeFixes in draft mode over a dry run of the proposal (the removal plus the fixes chosen so far), so a chosen fix shows its rule as fixed and can be taken back. The removal at seq 1 is a delete of the class, relationship type or attribute, or an attribute update with the remaining allowed values. One fix is held per rule; a summary line says how many rules are still open (or that none is broken, as when no rule tests the value removed), whether any belong to another taxonomy, and whether a chosen fix leaves its rule open, with Clear chosen fixes (also offered when the dry run refuses them). Propose creates the proposal with the removal at seq 1 and each chosen fix at the seq the dry run suggested (apply runs fixes first), then shows a link to the proposal for review. Escape while a rule's edit drawer is open closes only that drawer, keeping the held fixes.

#### Attributes

| Name     | Value                           |
| -------- | ------------------------------- |
| routable | false                           |
| title    | Propose deleting &lt;entity&gt; |
| type     | drawer                          |

#### Relationships

| Type        | Related Element                                                             | Predicate  | Direction |
| ----------- | --------------------------------------------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcasesketch.attribute-removal-lists-the-rules-it-would-break`   | `tests`    | inbound   |
| inter-layer | `testing.testcasesketch.delete-drawer-lists-the-rules-a-delete-would-break` | `tests`    | inbound   |
| inter-layer | `testing.testcoveragetarget.mapping-pages`                                  | `covers`   | inbound   |
| inter-layer | `product.feature.fix-rules-on-the-owning-taxonomy`                          | `realizes` | outbound  |
| inter-layer | `product.feature.warn-before-proposing-a-delete`                            | `realizes` | outbound  |
| inter-layer | `product.feature.warn-before-removing-an-attribute-or-allowed-value`        | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-create-change-proposal`                                  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-preview-change-proposal`                                 | `binds-to` | outbound  |
| intra-layer | `ux.subview.blocked-change-fixes`                                           | `composes` | outbound  |

### Propose Mapping Change Drawer {#propose-mapping-change-drawer}

**ID**: `ux.view.propose-mapping-change-drawer`

**Type**: `view`

ProposeMappingChangeDrawer: proposes an update or delete of a rule or the mapping's settings (edited in the rule editor, or a suggested fix pre-filled), into a new proposal on the source taxonomy or one of the people's open proposals there, or one a rule at risk names (picked for the person). From review (#1865) it is given the proposal and the seq the fix takes, hides the proposal picker, and adds the operation there. From the Propose delete drawer (#1870) it is given an onDraft target instead: Use this fix hands the operation back at its seq for the delete's proposal, which does not exist yet. Before submitting, when the chosen proposal already holds an operation on the same rule (or the settings), it says so, shows that change, and offers to edit that operation instead (amend replace by seq) or pick another proposal (not from review); submit is held until they choose (#1934).

#### Attributes

| Name | Value  |
| ---- | ------ |
| type | drawer |

#### Relationships

| Type        | Related Element                                                          | Predicate  | Direction |
| ----------- | ------------------------------------------------------------------------ | ---------- | --------- |
| inter-layer | `testing.testcasesketch.warn-when-the-proposal-already-changes-the-rule` | `tests`    | inbound   |
| inter-layer | `testing.testcoveragetarget.mapping-pages`                               | `covers`   | inbound   |
| inter-layer | `product.feature.fix-blocked-rules-from-review`                          | `realizes` | outbound  |
| inter-layer | `product.feature.propose-mapping-rule-changes`                           | `realizes` | outbound  |
| inter-layer | `product.feature.warn-before-proposing-a-delete`                         | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-amend-change-proposal`                                | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-change-proposal`                                      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-change-proposals`                                     | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-create-change-proposal`                               | `binds-to` | outbound  |
| intra-layer | `ux.subview.mapping-rule-editor`                                         | `composes` | outbound  |

### Propose Reversal Dialog {#propose-reversal-dialog}

**ID**: `ux.view.propose-reversal-dialog`

**Type**: `view`

For a landed proposal: explains why it cannot be undone in place and what the reversal proposal will contain, then creates it and opens it.

#### Attributes

| Name     | Value                |
| -------- | -------------------- |
| routable | false                |
| title    | Propose the reversal |
| type     | dialog               |

#### Relationships

| Type        | Related Element                                                             | Predicate      | Direction |
| ----------- | --------------------------------------------------------------------------- | -------------- | --------- |
| inter-layer | `testing.testcoveragetarget.revert-and-reversal-ui`                         | `covers`       | inbound   |
| inter-layer | `product.feature.reversal-proposals`                                        | `realizes`     | outbound  |
| inter-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal` | `satisfies`    | outbound  |
| inter-layer | `business.businessrole.reviewer`                                            | `serves`       | outbound  |
| intra-layer | `ux.actioncomponent.revert-control`                                         | `navigates-to` | inbound   |
| intra-layer | `ux.dataconfig.use-propose-reversal`                                        | `binds-to`     | outbound  |

### Reference Source Drawer {#reference-source-drawer}

**ID**: `ux.view.reference-source-drawer`

**Type**: `view`

One external reference source with status and search (reference sources page).

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | drawer |

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| inter-layer | `product.feature.reference-sources-and-grounding-workflows` | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-reference-status`                        | `binds-to` | outbound  |

### Reference Sources View {#reference-sources-view}

**ID**: `ux.view.reference-sources-view`

**Type**: `view`

External reference sources and their status; search references.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                             | Predicate  | Direction |
| ----------- | ----------------------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.reference-sources-route`                  | `maps-to`  | inbound   |
| inter-layer | `product.feature.reference-sources-and-grounding-workflows` | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-reference-status`                        | `binds-to` | outbound  |

### Relationship Drawer {#relationship-drawer}

**ID**: `ux.view.relationship-drawer`

**Type**: `view`

Create/edit a relationship (relationships page).

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | drawer |

#### Relationships

| Type        | Related Element                                    | Predicate    | Direction |
| ----------- | -------------------------------------------------- | ------------ | --------- |
| inter-layer | `technology.systemsoftware.tan-stack-form`         | `depends-on` | outbound  |
| inter-layer | `product.feature.schema-and-data-pages`            | `realizes`   | outbound  |
| inter-layer | `product.feature.source-citations-on-entity-pages` | `realizes`   | outbound  |
| intra-layer | `ux.dataconfig.use-class-search`                   | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-create-relationship`            | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-delete-relationship`            | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-entity-sources`                 | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-properties`                     | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-properties-by-ids`              | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-sources-by-ids`                 | `binds-to`   | outbound  |

### Relationships View {#relationships-view}

**ID**: `ux.view.relationships-view`

**Type**: `view`

Browse and manage typed relationships between entities

#### Attributes

| Name | Value |
| ---- | ----- |
| type | page  |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.relationships-route`  | `maps-to`  | inbound   |
| inter-layer | `product.feature.dataset-selector`      | `realizes` | outbound  |
| inter-layer | `product.feature.schema-and-data-pages` | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`            | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-delete-relationship` | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entity-counts`       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-properties-by-ids`   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-relationships`       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies`          | `binds-to` | outbound  |

### Retire Advocate Dialog {#retire-advocate-dialog}

**ID**: `ux.view.retire-advocate-dialog`

**Type**: `view`

Confirm retiring an advocate: it leaves every panel; its opinions are kept.

#### Attributes

| Name     | Value            |
| -------- | ---------------- |
| routable | false            |
| title    | Retire advocate? |
| type     | dialog           |

#### Relationships

| Type        | Related Element                  | Predicate  | Direction |
| ----------- | -------------------------------- | ---------- | --------- |
| inter-layer | `product.feature.advocates-page` | `realizes` | outbound  |

### Revert Proposal Dialog {#revert-proposal-dialog}

**ID**: `ux.view.revert-proposal-dialog`

**Type**: `view`

Confirm an in-place revert of an unlanded proposal: names the fields edited since the apply that the revert will overwrite, and the revert conflicts.

#### Attributes

| Name     | Value           |
| -------- | --------------- |
| routable | false           |
| title    | Revert proposal |
| type     | dialog          |

#### Relationships

| Type        | Related Element                                                     | Predicate      | Direction |
| ----------- | ------------------------------------------------------------------- | -------------- | --------- |
| inter-layer | `testing.testcoveragetarget.revert-and-reversal-ui`                 | `covers`       | inbound   |
| inter-layer | `product.feature.proposal-queue-and-detail`                         | `realizes`     | outbound  |
| inter-layer | `motivation.requirement.in-place-revert-warns-of-overwritten-edits` | `satisfies`    | outbound  |
| inter-layer | `business.businessrole.reviewer`                                    | `serves`       | outbound  |
| intra-layer | `ux.actioncomponent.revert-control`                                 | `navigates-to` | inbound   |
| intra-layer | `ux.dataconfig.use-revert-change-proposal`                          | `binds-to`     | outbound  |
| intra-layer | `ux.dataconfig.use-revert-preview`                                  | `binds-to`     | outbound  |

### Review Value View {#review-value-view}

**ID**: `ux.view.review-value-view`

**Type**: `view`

Stat tiles, the by-pipeline-and-version table with the from-scratch baseline row first, the rejection-reason bars, and a 30 days / all time switch.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                | Predicate  | Direction |
| ----------- | ---------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.review-value-route`          | `maps-to`  | inbound   |
| inter-layer | `product.feature.from-scratch-baseline-review` | `realizes` | outbound  |
| inter-layer | `product.feature.review-value`                 | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-review-value`               | `binds-to` | outbound  |

### Run Detail Drawer {#run-detail-drawer}

**ID**: `ux.view.run-detail-drawer`

**Type**: `view`

One pipeline run: status, stages, candidates review, apply and revert (runs page).

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | drawer |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `testing.testcoveragetarget.ux-component-tests` | `covers`   | inbound   |
| inter-layer | `product.feature.runs-page`                     | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-apply-run`                   | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-run`                | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-run-change-events`  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-revert-run`                  | `binds-to` | outbound  |
| intra-layer | `ux.subview.connection-refinement-review`       | `composes` | outbound  |
| intra-layer | `ux.subview.definition-refinement-review`       | `composes` | outbound  |
| intra-layer | `ux.subview.grounding-review`                   | `composes` | outbound  |

### Run Wizard View {#run-wizard-view}

**ID**: `ux.view.run-wizard-view`

**Type**: `view`

Configure and start a run of one pipeline type.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                           | Predicate  | Direction |
| ----------- | ----------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.run-wizard-route`       | `maps-to`  | inbound   |
| inter-layer | `product.feature.pipeline-run-wizard`     | `realizes` | outbound  |
| intra-layer | `ux.subview.connection-refinement-wizard` | `composes` | outbound  |
| intra-layer | `ux.subview.definition-refinement-wizard` | `composes` | outbound  |
| intra-layer | `ux.subview.individual-extraction-wizard` | `composes` | outbound  |
| intra-layer | `ux.subview.schema-extraction-wizard`     | `composes` | outbound  |
| intra-layer | `ux.subview.schema-grounding-wizard`      | `composes` | outbound  |

### Scheme Drawer {#scheme-drawer}

**ID**: `ux.view.scheme-drawer`

**Type**: `view`

Create/edit a concept scheme (schemes page).

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | drawer |

#### Relationships

| Type        | Related Element                                | Predicate    | Direction |
| ----------- | ---------------------------------------------- | ------------ | --------- |
| inter-layer | `technology.systemsoftware.tan-stack-form`     | `depends-on` | outbound  |
| inter-layer | `product.feature.inline-suggesters-in-drawers` | `realizes`   | outbound  |
| inter-layer | `product.feature.schema-and-data-pages`        | `realizes`   | outbound  |
| intra-layer | `ux.dataconfig.use-apply-run`                  | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-classes`                    | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-create-scheme`              | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-delete-scheme`              | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-candidates`        | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-run`               | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-run-pipeline`               | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-update-scheme`              | `binds-to`   | outbound  |

### Settings View {#settings-view}

**ID**: `ux.view.settings-view`

**Type**: `view`

Configuration sections, LLM provider key fields (saved to the llm section; applied at restart), MCP connection details and demo datasets.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                            | Predicate  | Direction |
| ----------- | ------------------------------------------ | ---------- | --------- |
| inter-layer | `navigation.route.settings-route`          | `maps-to`  | inbound   |
| inter-layer | `testing.testcoveragetarget.admin-health`  | `covers`   | inbound   |
| inter-layer | `product.feature.configuration-settings`   | `realizes` | outbound  |
| inter-layer | `product.feature.mcp-integration-settings` | `realizes` | outbound  |
| inter-layer | `security.role.local-operator`             | `requires` | outbound  |
| intra-layer | `ux.dataconfig.use-chat-status`            | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-config`                 | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-update-config`          | `binds-to` | outbound  |
| intra-layer | `ux.subview.mcp-connection-panel`          | `composes` | outbound  |

### Sources View {#sources-view}

**ID**: `ux.view.sources-view`

**Type**: `view`

A taxonomy's source documents: add, list, remove and start extraction.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                 | Predicate  | Direction |
| ----------- | ----------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.sources-route`                | `maps-to`  | inbound   |
| inter-layer | `product.feature.sources-page-and-extract-flow` | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`                    | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-extraction-run`              | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-remove-source`               | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-sources`                     | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies`                  | `binds-to` | outbound  |
| intra-layer | `ux.subview.add-source-panel`                   | `composes` | outbound  |

### Taxonomies View {#taxonomies-view}

**ID**: `ux.view.taxonomies-view`

**Type**: `view`

Browse and manage taxonomy containers

#### Attributes

| Name | Value |
| ---- | ----- |
| type | page  |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.taxonomies-route`     | `maps-to`  | inbound   |
| inter-layer | `product.feature.dataset-selector`      | `realizes` | outbound  |
| inter-layer | `product.feature.schema-and-data-pages` | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-delete-taxonomy`     | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-entity-counts`       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies`          | `binds-to` | outbound  |
| intra-layer | `ux.subview.entity-navigator`           | `composes` | outbound  |

### Taxonomy Detail View {#taxonomy-detail-view}

**ID**: `ux.view.taxonomy-detail-view`

**Type**: `view`

One taxonomy with schemes, predicates, publish diff and approval policy.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                                   | Predicate  | Direction |
| ----------- | ------------------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.taxonomy-detail-route`          | `maps-to`  | inbound   |
| inter-layer | `product.feature.check-drift`                     | `realizes` | outbound  |
| inter-layer | `product.feature.export-bundle`                   | `realizes` | outbound  |
| inter-layer | `product.feature.mapping-pages`                   | `realizes` | outbound  |
| inter-layer | `product.feature.pending-changes-on-entity-pages` | `realizes` | outbound  |
| inter-layer | `product.feature.schema-and-data-pages`           | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-attribute-definitions-by-ids`  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-change-proposals`              | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-classes-by-ids`                | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-datasets`                      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-export-bundle`                 | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-individuals-by-ids`            | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-mappings`                      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-predicates-by-ids`             | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-properties-by-ids`             | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-relationships-by-ids`          | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-scheme-counts`                 | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-schemes`                       | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-schemes-by-ids`                | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomies-by-ids`             | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-taxonomy`                      | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-update-taxonomy`               | `binds-to` | outbound  |
| intra-layer | `ux.subview.entity-navigator`                     | `composes` | outbound  |
| intra-layer | `ux.subview.export-gold-button`                   | `composes` | outbound  |
| intra-layer | `ux.subview.taxonomy-panel-editor`                | `composes` | outbound  |

### Taxonomy Drawer {#taxonomy-drawer}

**ID**: `ux.view.taxonomy-drawer`

**Type**: `view`

Create/edit a taxonomy (taxonomies page).

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | drawer |

#### Relationships

| Type        | Related Element                                | Predicate    | Direction |
| ----------- | ---------------------------------------------- | ------------ | --------- |
| inter-layer | `technology.systemsoftware.tan-stack-form`     | `depends-on` | outbound  |
| inter-layer | `product.feature.inline-suggesters-in-drawers` | `realizes`   | outbound  |
| inter-layer | `product.feature.schema-and-data-pages`        | `realizes`   | outbound  |
| intra-layer | `ux.dataconfig.use-apply-run`                  | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-class-counts-by-scheme`     | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-create-taxonomy`            | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-delete-taxonomy`            | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-candidates`        | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-pipeline-run`               | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-run-pipeline`               | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-schemes`                    | `binds-to`   | outbound  |
| intra-layer | `ux.dataconfig.use-update-taxonomy`            | `binds-to`   | outbound  |

### Taxonomy Publish Dialog {#taxonomy-publish-dialog}

**ID**: `ux.view.taxonomy-publish-dialog`

**Type**: `view`

Publish a taxonomy after reviewing its publish diff.

#### Attributes

| Name     | Value  |
| -------- | ------ |
| routable | false  |
| type     | dialog |

#### Relationships

| Type        | Related Element                         | Predicate  | Direction |
| ----------- | --------------------------------------- | ---------- | --------- |
| inter-layer | `product.feature.schema-and-data-pages` | `realizes` | outbound  |
| intra-layer | `ux.dataconfig.use-publish-diff-stats`  | `binds-to` | outbound  |
| intra-layer | `ux.dataconfig.use-publish-taxonomy`    | `binds-to` | outbound  |

### Versioning View {#versioning-view}

**ID**: `ux.view.versioning-view`

**Type**: `view`

Change history and sync status.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                           | Predicate  | Direction |
| ----------- | ----------------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.versioning-route`       | `maps-to`  | inbound   |
| inter-layer | `product.feature.change-history-and-sync` | `realizes` | outbound  |
| intra-layer | `ux.subview.change-history-list`          | `composes` | outbound  |
| intra-layer | `ux.subview.sync-status`                  | `composes` | outbound  |

### Welcome View {#welcome-view}

**ID**: `ux.view.welcome-view`

**Type**: `view`

First-run welcome page.

#### Attributes

| Name     | Value |
| -------- | ----- |
| routable | true  |
| type     | page  |

#### Relationships

| Type        | Related Element                  | Predicate  | Direction |
| ----------- | -------------------------------- | ---------- | --------- |
| inter-layer | `navigation.route.welcome-route` | `maps-to`  | inbound   |
| intra-layer | `ux.dataconfig.use-config`       | `binds-to` | outbound  |

### Wide Diff Overlay {#wide-diff-overlay}

**ID**: `ux.view.wide-diff-overlay`

**Type**: `view`

Wide side-by-side diff over the source and list panes (the inspector stays beside it): changed fields as tabs, ↑↓/‹› between fields, J/K to the next operation with a long change, Esc/✕/Back close and return focus to the row; &diff=&lt;field&gt; in the URL.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| routable | false     |
| title    | Wide diff |
| type     | overlay   |

#### Relationships

| Type        | Related Element                                                     | Predicate      | Direction |
| ----------- | ------------------------------------------------------------------- | -------------- | --------- |
| inter-layer | `testing.testcasesketch.esc-closes-the-wide-diff-and-returns-focus` | `tests`        | inbound   |
| inter-layer | `testing.testcoveragetarget.wide-diff-overlay`                      | `covers`       | inbound   |
| inter-layer | `technology.systemsoftware.heimdall-ui`                             | `depends-on`   | outbound  |
| inter-layer | `product.feature.proposal-review-page`                              | `realizes`     | outbound  |
| inter-layer | `motivation.requirement.wide-side-by-side-diff`                     | `satisfies`    | outbound  |
| inter-layer | `business.businessrole.reviewer`                                    | `serves`       | outbound  |
| intra-layer | `ux.actioncomponent.wide-diff-button`                               | `navigates-to` | inbound   |
| intra-layer | `ux.dataconfig.use-inspector-model`                                 | `binds-to`     | outbound  |
| intra-layer | `ux.componentinstance.wide-field-diff`                              | `composes`     | outbound  |

---

Generated: 2026-12-08T19:23:31.359Z | Model Version: 0.1.0
