# Motivation

[← Back to README](../README.md)

Goals, requirements, drivers, and strategic outcomes of the architecture.

## Report Index

- [Layer Introduction](#layer-introduction)
- [Intra-Layer Relationships](#intra-layer-relationships)
- [Inter-Layer Dependencies](#inter-layer-dependencies)
- [Inter-Layer Relationships Table](#inter-layer-relationships-table)
- [Element Reference](#element-reference)

## Layer Introduction

| Metric                    | Count |
| ------------------------- | ----- |
| Elements                  | 112   |
| Intra-Layer Relationships | 137   |
| Inter-Layer Relationships | 363   |
| Inbound Relationships     | 363   |
| Outbound Relationships    | 0     |

**Cross-Layer References**:

- **Upstream layers**: [API](./07-api-layer-report.md), [Application](./05-application-layer-report.md), [Business](./02-business-layer-report.md), [Data Model](./08-data-model-layer-report.md), [Data Store](./09-data-store-layer-report.md), [Navigation](./11-navigation-layer-report.md), [Product](./03-product-layer-report.md), [Security](./04-security-layer-report.md), [Technology](./06-technology-layer-report.md), [Testing](./13-testing-layer-report.md), [UX](./10-ux-layer-report.md)

## Intra-Layer Relationships

*This layer has >30 elements. Summary table shown instead of diagram.*

| Element                                                                                      | Type          | Relationships |
| -------------------------------------------------------------------------------------------- | ------------- | ------------- |
| `motivation.assessment.benchmark-gold-is-thin-and-mostly-model-made`                         | `assessment`  | 3             |
| `motivation.assessment.relationship-extraction-is-unsolved`                                  | `assessment`  | 2             |
| `motivation.assessment.security-posture-assessment`                                          | `assessment`  | 3             |
| `motivation.assessment.splits-and-retypes-are-half-of-reviewer-changes`                      | `assessment`  | 2             |
| `motivation.constraint.configuration-only-through-the-config-file`                           | `constraint`  | 1             |
| `motivation.constraint.external-llm-provider-required`                                       | `constraint`  | 1             |
| `motivation.constraint.external-reference-source-rate-limits`                                | `constraint`  | 0             |
| `motivation.constraint.loopback-only-deployment`                                             | `constraint`  | 3             |
| `motivation.constraint.mac-os-on-apple-silicon-first`                                        | `constraint`  | 1             |
| `motivation.constraint.no-backwards-compatibility-with-legacy-server`                        | `constraint`  | 1             |
| `motivation.constraint.python-and-nodejs-runtime-versions`                                   | `constraint`  | 1             |
| `motivation.constraint.sqlite-only-persistence`                                              | `constraint`  | 1             |
| `motivation.driver.agents-invent-vocabulary`                                                 | `driver`      | 2             |
| `motivation.driver.client-ontologies-refined-by-hand`                                        | `driver`      | 3             |
| `motivation.driver.review-is-the-normal-workflow`                                            | `driver`      | 7             |
| `motivation.driver.unauthenticated-local-workspace-api`                                      | `driver`      | 2             |
| `motivation.goal.agents-ground-on-the-curated-model`                                         | `goal`        | 5             |
| `motivation.goal.every-decision-becomes-data`                                                | `goal`        | 4             |
| `motivation.goal.one-review-surface`                                                         | `goal`        | 19            |
| `motivation.goal.ontology-workbench-for-client-projects`                                     | `goal`        | 16            |
| `motivation.goal.packaged-desktop-application`                                               | `goal`        | 5             |
| `motivation.goal.safe-local-first-workspace`                                                 | `goal`        | 7             |
| `motivation.goal.trustworthy-extraction-into-datasets`                                       | `goal`        | 9             |
| `motivation.meaning.knowledge-as-infrastructure`                                             | `meaning`     | 3             |
| `motivation.outcome.agents-use-the-curated-vocabulary`                                       | `outcome`     | 3             |
| `motivation.outcome.client-changes-land-without-hand-edited-specs`                           | `outcome`     | 5             |
| `motivation.outcome.curated-domain-ontology`                                                 | `outcome`     | 3             |
| `motivation.outcome.every-reason-given-in-review-is-kept-judged-and-measured`                | `outcome`     | 5             |
| `motivation.outcome.extraction-proposals-worth-a-reviewers-time`                             | `outcome`     | 6             |
| `motivation.principle.agents-propose-and-people-decide`                                      | `principle`   | 21            |
| `motivation.principle.clients-drive-proposals`                                               | `principle`   | 2             |
| `motivation.principle.hexagonal-domain-purity`                                               | `principle`   | 3             |
| `motivation.principle.intent-travels-with-every-call`                                        | `principle`   | 1             |
| `motivation.principle.keep-several-implementations-and-garden-them`                          | `principle`   | 3             |
| `motivation.principle.one-tool-registry-for-every-face`                                      | `principle`   | 2             |
| `motivation.principle.reliability-and-simplicity-first-in-review`                            | `principle`   | 3             |
| `motivation.principle.the-repo-releases-and-context-studio-refines`                          | `principle`   | 1             |
| `motivation.requirement.a-claim-never-loses-a-judgment`                                      | `requirement` | 1             |
| `motivation.requirement.a-litmus-test-is-kept-only-when-measured-reliable`                   | `requirement` | 0             |
| `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`                     | `requirement` | 2             |
| `motivation.requirement.a-proposal-document-names-distinguish-from-classes-by-identifier`    | `requirement` | 1             |
| `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`                      | `requirement` | 1             |
| `motivation.requirement.a-proposal-operation-never-drops-a-key-silently`                     | `requirement` | 1             |
| `motivation.requirement.a-proposer-amends-its-open-proposal-in-place`                        | `requirement` | 2             |
| `motivation.requirement.a-proposer-withdraws-its-open-proposal`                              | `requirement` | 2             |
| `motivation.requirement.a-required-attribute-on-a-new-class-is-additive`                     | `requirement` | 1             |
| `motivation.requirement.a-review-only-proposal-is-never-auto-applied`                        | `requirement` | 1             |
| `motivation.requirement.a-reviewers-why-is-proposed-never-applied-at-once`                   | `requirement` | 0             |
| `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `requirement` | 1             |
| `motivation.requirement.advocates-advise-and-people-decide`                                  | `requirement` | 4             |
| `motivation.requirement.agent-claims-stay-apart-from-peoples`                                | `requirement` | 1             |
| `motivation.requirement.agent-file-sources-limited-to-allowed-roots`                         | `requirement` | 1             |
| `motivation.requirement.an-advocate-can-state-its-bar-for-oppose`                            | `requirement` | 1             |
| `motivation.requirement.an-agent-finds-a-predicate-by-name-or-definition`                    | `requirement` | 1             |
| `motivation.requirement.an-agent-reads-a-classs-attribute-ids-without-the-whole-class`       | `requirement` | 1             |
| `motivation.requirement.an-amended-operation-shows-what-it-replaced`                         | `requirement` | 1             |
| `motivation.requirement.an-anchored-edit-applies-to-the-current-text-or-goes-stale`          | `requirement` | 1             |
| `motivation.requirement.an-operation-without-a-probability-never-meets-the-probability-rule` | `requirement` | 1             |
| `motivation.requirement.an-opinion-goes-stale-when-its-operation-changes`                    | `requirement` | 1             |
| `motivation.requirement.breaking-changes-never-auto-apply`                                   | `requirement` | 1             |
| `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks`                 | `requirement` | 1             |
| `motivation.requirement.bundle-import-records-its-source-revision`                           | `requirement` | 1             |
| `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `requirement` | 1             |
| `motivation.requirement.contexts-depend-on-each-other-only-through-public-contracts`         | `requirement` | 1             |
| `motivation.requirement.desktop-app-bundles-its-own-runtime`                                 | `requirement` | 1             |
| `motivation.requirement.desktop-size-and-start-up-budget`                                    | `requirement` | 2             |
| `motivation.requirement.dev-server-not-reachable-from-the-lan`                               | `requirement` | 3             |
| `motivation.requirement.every-applied-proposal-is-revertible`                                | `requirement` | 3             |
| `motivation.requirement.extracted-facts-cite-their-source`                                   | `requirement` | 2             |
| `motivation.requirement.focus-by-folding-panes-to-rails`                                     | `requirement` | 1             |
| `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each`                     | `requirement` | 1             |
| `motivation.requirement.in-place-revert-warns-of-overwritten-edits`                          | `requirement` | 3             |
| `motivation.requirement.individuals-belong-to-one-dataset`                                   | `requirement` | 1             |
| `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `requirement` | 7             |
| `motivation.requirement.list-tools-honour-limit-up-to-their-documented-maximum`              | `requirement` | 1             |
| `motivation.requirement.litmus-tests-advise-extraction-and-never-retype`                     | `requirement` | 0             |
| `motivation.requirement.litmus-tests-change-only-through-proposals`                          | `requirement` | 0             |
| `motivation.requirement.local-api-refuses-foreign-origins`                                   | `requirement` | 1             |
| `motivation.requirement.mcp-requires-a-bearer-token-on-loopback`                             | `requirement` | 2             |
| `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client`    | `requirement` | 2             |
| `motivation.requirement.new-classes-can-distinguish-from-each-other-in-one-proposal`         | `requirement` | 1             |
| `motivation.requirement.new-classes-can-name-each-other-in-one-proposal`                     | `requirement` | 1             |
| `motivation.requirement.one-unexportable-operation-never-blocks-a-dr-spec-export`            | `requirement` | 1             |
| `motivation.requirement.one-way-to-select-a-pipeline`                                        | `requirement` | 1             |
| `motivation.requirement.only-the-content-pane-scrolls`                                       | `requirement` | 1             |
| `motivation.requirement.pre-review-is-adopted-only-by-a-rule-set-in-advance`                 | `requirement` | 2             |
| `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `requirement` | 1             |
| `motivation.requirement.proposals-link-to-each-other-through-one-link-model`                 | `requirement` | 2             |
| `motivation.requirement.proposals-record-their-pipeline-and-version`                         | `requirement` | 1             |
| `motivation.requirement.reason-codes-for-every-reject`                                       | `requirement` | 2             |
| `motivation.requirement.relationships-limited-to-allowed-types`                              | `requirement` | 1             |
| `motivation.requirement.reversal-is-decided-like-any-proposal`                               | `requirement` | 3             |
| `motivation.requirement.reversal-restores-deleted-entities-with-their-ids`                   | `requirement` | 2             |
| `motivation.requirement.reversed-proposal-status`                                            | `requirement` | 2             |
| `motivation.requirement.review-columns-go-full-screen-together`                              | `requirement` | 1             |
| `motivation.requirement.secrets-stay-in-the-configuration-file`                              | `requirement` | 2             |
| `motivation.requirement.starter-advocates-ship-as-demo-data`                                 | `requirement` | 1             |
| `motivation.requirement.the-boilerplate-skip-reports-a-language-it-doesnt-support`           | `requirement` | 1             |
| `motivation.requirement.the-proposals-list-filters-in-the-query-and-has-a-summary-form`      | `requirement` | 0             |
| `motivation.requirement.unlanded-lists-only-proposals-with-something-to-land`                | `requirement` | 1             |
| `motivation.requirement.url-sources-refuse-private-network-addresses`                        | `requirement` | 2             |
| `motivation.requirement.wide-side-by-side-diff`                                              | `requirement` | 1             |
| `motivation.stakeholder.agent-claude-code-and-in-app-chat`                                   | `stakeholder` | 3             |
| `motivation.stakeholder.desktop-application-user`                                            | `stakeholder` | 1             |
| `motivation.stakeholder.documentation-robotics-project`                                      | `stakeholder` | 3             |
| `motivation.stakeholder.house-project`                                                       | `stakeholder` | 3             |
| `motivation.stakeholder.ontology-owner-and-reviewer`                                         | `stakeholder` | 6             |
| `motivation.stakeholder.platform-developer`                                                  | `stakeholder` | 2             |
| `motivation.value.every-fact-is-traceable`                                                   | `value`       | 1             |
| `motivation.value.knowledge-reusability`                                                     | `value`       | 2             |
| `motivation.value.reduced-manual-curation-effort`                                            | `value`       | 1             |
| `motivation.value.reviewer-time-goes-to-judgment-calls`                                      | `value`       | 2             |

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
  api --> motivation
  application --> motivation
  business --> motivation
  data_model --> motivation
  data_store --> motivation
  navigation --> motivation
  product --> motivation
  security --> motivation
  technology --> motivation
  testing --> motivation
  ux --> motivation
  class motivation current
```

## Inter-Layer Relationships Table

| Relationship ID                                                     | Source Node                                                                                        | Dest Node                                                                                    | Dest Layer   | Predicate    | Cardinality  | Strength |
| ------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- | ------------ | ------------ | ------------ | -------- |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.agree-with-claim`                                                                   | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.amend-proposal`                                                                     | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.amend-proposal`                                                                     | `motivation.requirement.a-proposer-amends-its-open-proposal-in-place`                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.apply-proposal`                                                                     | `motivation.requirement.an-anchored-edit-applies-to-the-current-text-or-goes-stale`          | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.apply-proposal`                                                                     | `motivation.requirement.reversal-is-decided-like-any-proposal`                               | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.create-proposal`                                                                    | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.create-proposal`                                                                    | `motivation.requirement.new-classes-can-distinguish-from-each-other-in-one-proposal`         | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.export-bundle`                                                                      | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.export-ontology`                                                                    | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.get-class-sources`                                                                  | `motivation.requirement.extracted-facts-cite-their-source`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.get-individual-sources`                                                             | `motivation.requirement.extracted-facts-cite-their-source`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.import-bundle`                                                                      | `motivation.requirement.bundle-import-records-its-source-revision`                           | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.import-bundle`                                                                      | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.import-bundle`                                                                      | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.list-predicates-by-ids`                                                             | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.list-proposals`                                                                     | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.list-proposals`                                                                     | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.list-proposals`                                                                     | `motivation.requirement.the-proposals-list-filters-in-the-query-and-has-a-summary-form`      | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.list-proposals`                                                                     | `motivation.requirement.unlanded-lists-only-proposals-with-something-to-land`                | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.list-taxonomy-predicates`                                                           | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.measure-litmus-test`                                                                | `motivation.requirement.a-litmus-test-is-kept-only-when-measured-reliable`                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.preview-revert`                                                                     | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.propose-reversal`                                                                   | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.reject-proposal`                                                                    | `motivation.requirement.reason-codes-for-every-reject`                                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.revert-proposal`                                                                    | `motivation.requirement.every-applied-proposal-is-revertible`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.set-approval-policy`                                                                | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.operation.satisfies.motivation.requirement`                    | `api.operation.withdraw-proposal`                                                                  | `motivation.requirement.a-proposer-withdraws-its-open-proposal`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.ratelimit.satisfies.motivation.constraint`                     | `api.ratelimit.external-reference-api-rate-limit`                                                  | `motivation.constraint.external-reference-source-rate-limits`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `api.securityscheme.satisfies.motivation.requirement`               | `api.securityscheme.mcp-bearer-token`                                                              | `motivation.requirement.mcp-requires-a-bearer-token-on-loopback`                             | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement` | `application.applicationcomponent.canon-demo-dataset-loader`                                       | `motivation.requirement.starter-advocates-ship-as-demo-data`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement` | `application.applicationcomponent.claim-chat-tools`                                                | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement` | `application.applicationcomponent.dr-spec-changes-exporter`                                        | `motivation.requirement.new-classes-can-distinguish-from-each-other-in-one-proposal`         | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement` | `application.applicationcomponent.dr-spec-changes-exporter`                                        | `motivation.requirement.new-classes-can-name-each-other-in-one-proposal`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement` | `application.applicationcomponent.ontology-chat-tools`                                             | `motivation.requirement.an-agent-finds-a-predicate-by-name-or-definition`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement` | `application.applicationcomponent.ontology-chat-tools`                                             | `motivation.requirement.an-agent-reads-a-classs-attribute-ids-without-the-whole-class`       | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement` | `application.applicationcomponent.ontology-chat-tools`                                             | `motivation.requirement.list-tools-honour-limit-up-to-their-documented-maximum`              | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement` | `application.applicationcomponent.owl-interchange-adapter`                                         | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationcomponent.satisfies.motivation.requirement` | `application.applicationcomponent.proposal-chat-tools`                                             | `motivation.requirement.a-proposal-operation-never-drops-a-key-silently`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.advocate-hit-rate`                                                | `motivation.requirement.agent-claims-stay-apart-from-peoples`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.anchored-text-edits`                                              | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.anchored-text-edits`                                              | `motivation.requirement.an-anchored-edit-applies-to-the-current-text-or-goes-stale`          | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.boilerplate-section-skip`                                         | `motivation.requirement.the-boilerplate-skip-reports-a-language-it-doesnt-support`           | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.domain-import-check`                                              | `motivation.requirement.contexts-depend-on-each-other-only-through-public-contracts`         | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.in-use-inspection`                                                | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.individual-extraction-apply`                                      | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.proposal-amendment`                                               | `motivation.requirement.a-proposer-amends-its-open-proposal-in-place`                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.proposal-amendment`                                               | `motivation.requirement.an-amended-operation-shows-what-it-replaced`                         | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.proposal-document-export`                                         | `motivation.requirement.a-proposal-document-names-distinguish-from-classes-by-identifier`    | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.proposal-document-import`                                         | `motivation.requirement.a-proposal-document-names-distinguish-from-classes-by-identifier`    | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.proposal-linking`                                                 | `motivation.requirement.proposals-link-to-each-other-through-one-link-model`                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.proposal-withdrawal`                                              | `motivation.requirement.a-proposer-withdraws-its-open-proposal`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.reversal-planning`                                                | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.reversal-planning`                                                | `motivation.requirement.reversal-restores-deleted-entities-with-their-ids`                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.revert-preview`                                                   | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationfunction.satisfies.motivation.requirement`  | `application.applicationfunction.spec-changes-for-a-proposal`                                      | `motivation.requirement.one-unexportable-operation-never-blocks-a-dr-spec-export`            | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationprocess.satisfies.motivation.requirement`   | `application.applicationprocess.advocate-review-pipeline`                                          | `motivation.requirement.advocates-advise-and-people-decide`                                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationprocess.satisfies.motivation.requirement`   | `application.applicationprocess.advocate-review-pipeline`                                          | `motivation.requirement.an-advocate-can-state-its-bar-for-oppose`                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationprocess.satisfies.motivation.requirement`   | `application.applicationprocess.litmus-drafting-pipeline`                                          | `motivation.requirement.a-litmus-test-is-kept-only-when-measured-reliable`                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationprocess.satisfies.motivation.requirement`   | `application.applicationprocess.litmus-drafting-pipeline`                                          | `motivation.requirement.litmus-tests-change-only-through-proposals`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationprocess.satisfies.motivation.requirement`   | `application.applicationprocess.notes-to-claims-pipeline`                                          | `motivation.requirement.a-claim-never-loses-a-judgment`                                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationprocess.satisfies.motivation.requirement`   | `application.applicationprocess.notes-to-claims-pipeline`                                          | `motivation.requirement.agent-claims-stay-apart-from-peoples`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.advocate-service`                                                  | `motivation.requirement.an-opinion-goes-stale-when-its-operation-changes`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.approval-policy-service`                                           | `motivation.requirement.an-operation-without-a-probability-never-meets-the-probability-rule` | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.approval-policy-service`                                           | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.bundle-export-service`                                             | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.bundle-export-service`                                             | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.bundle-import-service`                                             | `motivation.requirement.bundle-import-records-its-source-revision`                           | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.bundle-import-service`                                             | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.bundle-import-service`                                             | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.change-proposal-repository`                                        | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.change-proposal-repository`                                        | `motivation.requirement.the-proposals-list-filters-in-the-query-and-has-a-summary-form`      | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.change-proposal-repository`                                        | `motivation.requirement.unlanded-lists-only-proposals-with-something-to-land`                | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.change-record-port`                                                | `motivation.requirement.every-applied-proposal-is-revertible`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.claim-service`                                                     | `motivation.requirement.a-claim-never-loses-a-judgment`                                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.claim-service`                                                     | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.drift-import-service`                                              | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client`    | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.extraction-service`                                                | `motivation.requirement.contexts-depend-on-each-other-only-through-public-contracts`         | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.import-run-service`                                                | `motivation.requirement.contexts-depend-on-each-other-only-through-public-contracts`         | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.litmus-advice`                                                     | `motivation.requirement.litmus-tests-advise-extraction-and-never-retype`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.litmus-measurement`                                                | `motivation.requirement.a-litmus-test-is-kept-only-when-measured-reliable`                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.litmus-service`                                                    | `motivation.requirement.a-litmus-test-is-kept-only-when-measured-reliable`                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.litmus-service`                                                    | `motivation.requirement.litmus-tests-change-only-through-proposals`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.ontology-service`                                                  | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.ontology-service`                                                  | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.ontology-service`                                                  | `motivation.requirement.relationships-limited-to-allowed-types`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.pipeline-selection-service`                                        | `motivation.requirement.one-way-to-select-a-pipeline`                                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-apply-rules`                                              | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client`    | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-apply-rules`                                              | `motivation.requirement.relationships-limited-to-allowed-types`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.a-proposer-amends-its-open-proposal-in-place`                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.a-proposer-withdraws-its-open-proposal`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.a-required-attribute-on-a-new-class-is-additive`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.a-review-only-proposal-is-never-auto-applied`                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.an-anchored-edit-applies-to-the-current-text-or-goes-stale`          | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.bundle-import-records-its-source-revision`                           | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client`    | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.new-classes-can-distinguish-from-each-other-in-one-proposal`         | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.new-classes-can-name-each-other-in-one-proposal`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.proposals-link-to-each-other-through-one-link-model`                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.reason-codes-for-every-reject`                                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.reversal-is-decided-like-any-proposal`                               | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.proposal-service`                                                  | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.revert-service`                                                    | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.revert-service`                                                    | `motivation.requirement.every-applied-proposal-is-revertible`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.revert-service`                                                    | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.review-why-service`                                                | `motivation.requirement.a-reviewers-why-is-proposed-never-applied-at-once`                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.review-why-service`                                                | `motivation.requirement.litmus-tests-change-only-through-proposals`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.source-extraction-service`                                         | `motivation.requirement.extracted-facts-cite-their-source`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.source-extraction-service`                                         | `motivation.requirement.proposals-record-their-pipeline-and-version`                         | `motivation` | `satisfies`  | many-to-many | medium   |
| `application.applicationservice.satisfies.motivation.requirement`   | `application.applicationservice.source-file-store`                                                 | `motivation.requirement.extracted-facts-cite-their-source`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessactor.references.motivation.stakeholder`          | `business.businessactor.documentation-robotics-project`                                            | `motivation.stakeholder.documentation-robotics-project`                                      | `motivation` | `references` | many-to-many | medium   |
| `business.businessactor.references.motivation.stakeholder`          | `business.businessactor.house-project`                                                             | `motivation.stakeholder.house-project`                                                       | `motivation` | `references` | many-to-many | medium   |
| `business.businessactor.references.motivation.stakeholder`          | `business.businessactor.ontology-maintainer`                                                       | `motivation.stakeholder.ontology-owner-and-reviewer`                                         | `motivation` | `references` | many-to-many | medium   |
| `business.businessprocess.realizes.motivation.outcome`              | `business.businessprocess.client-round-trip`                                                       | `motivation.outcome.client-changes-land-without-hand-edited-specs`                           | `motivation` | `realizes`   | many-to-many | medium   |
| `business.businessprocess.realizes.motivation.outcome`              | `business.businessprocess.extract-a-source-into-a-dataset`                                         | `motivation.outcome.extraction-proposals-worth-a-reviewers-time`                             | `motivation` | `realizes`   | many-to-many | medium   |
| `business.businessprocess.satisfies.motivation.requirement`         | `business.businessprocess.extract-a-source-into-a-dataset`                                         | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessprocess.realizes.motivation.outcome`              | `business.businessprocess.triage-claims`                                                           | `motivation.outcome.every-reason-given-in-review-is-kept-judged-and-measured`                | `motivation` | `realizes`   | many-to-many | medium   |
| `business.businessprocess.satisfies.motivation.requirement`         | `business.businessprocess.triage-claims`                                                           | `motivation.requirement.a-claim-never-loses-a-judgment`                                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessprocess.satisfies.motivation.requirement`         | `business.businessprocess.triage-claims`                                                           | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessrole.references.motivation.stakeholder`           | `business.businessrole.client-lander`                                                              | `motivation.stakeholder.documentation-robotics-project`                                      | `motivation` | `references` | many-to-many | medium   |
| `business.businessrole.references.motivation.stakeholder`           | `business.businessrole.client-lander`                                                              | `motivation.stakeholder.house-project`                                                       | `motivation` | `references` | many-to-many | medium   |
| `business.businessrole.references.motivation.stakeholder`           | `business.businessrole.proposer`                                                                   | `motivation.stakeholder.agent-claude-code-and-in-app-chat`                                   | `motivation` | `references` | many-to-many | medium   |
| `business.businessrole.references.motivation.stakeholder`           | `business.businessrole.reviewer`                                                                   | `motivation.stakeholder.ontology-owner-and-reviewer`                                         | `motivation` | `references` | many-to-many | medium   |
| `business.businessservice.delivers.motivation.value`                | `business.businessservice.agent-context-service`                                                   | `motivation.value.knowledge-reusability`                                                     | `motivation` | `delivers`   | many-to-many | medium   |
| `business.businessservice.realizes.motivation.goal`                 | `business.businessservice.agent-context-service`                                                   | `motivation.goal.agents-ground-on-the-curated-model`                                         | `motivation` | `realizes`   | many-to-many | medium   |
| `business.businessservice.realizes.motivation.outcome`              | `business.businessservice.client-interchange-service`                                              | `motivation.outcome.client-changes-land-without-hand-edited-specs`                           | `motivation` | `realizes`   | many-to-many | medium   |
| `business.businessservice.satisfies.motivation.requirement`         | `business.businessservice.client-interchange-service`                                              | `motivation.requirement.bundle-import-records-its-source-revision`                           | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessservice.satisfies.motivation.requirement`         | `business.businessservice.client-interchange-service`                                              | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessservice.satisfies.motivation.requirement`         | `business.businessservice.client-interchange-service`                                              | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client`    | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessservice.satisfies.motivation.requirement`         | `business.businessservice.client-interchange-service`                                              | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessservice.realizes.motivation.goal`                 | `business.businessservice.pipeline-benchmarking-service`                                           | `motivation.goal.every-decision-becomes-data`                                                | `motivation` | `realizes`   | many-to-many | medium   |
| `business.businessservice.delivers.motivation.value`                | `business.businessservice.proposal-adjudication-service`                                           | `motivation.value.reduced-manual-curation-effort`                                            | `motivation` | `delivers`   | many-to-many | medium   |
| `business.businessservice.delivers.motivation.value`                | `business.businessservice.proposal-adjudication-service`                                           | `motivation.value.reviewer-time-goes-to-judgment-calls`                                      | `motivation` | `delivers`   | many-to-many | medium   |
| `business.businessservice.realizes.motivation.goal`                 | `business.businessservice.proposal-adjudication-service`                                           | `motivation.goal.one-review-surface`                                                         | `motivation` | `realizes`   | many-to-many | medium   |
| `business.businessservice.realizes.motivation.goal`                 | `business.businessservice.proposal-adjudication-service`                                           | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `realizes`   | many-to-many | medium   |
| `business.businessservice.satisfies.motivation.requirement`         | `business.businessservice.proposal-adjudication-service`                                           | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessservice.satisfies.motivation.requirement`         | `business.businessservice.proposal-adjudication-service`                                           | `motivation.requirement.every-applied-proposal-is-revertible`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessservice.satisfies.motivation.requirement`         | `business.businessservice.proposal-adjudication-service`                                           | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessservice.satisfies.motivation.requirement`         | `business.businessservice.proposal-adjudication-service`                                           | `motivation.requirement.reason-codes-for-every-reject`                                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessservice.satisfies.motivation.requirement`         | `business.businessservice.proposal-adjudication-service`                                           | `motivation.requirement.reversal-is-decided-like-any-proposal`                               | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessservice.satisfies.motivation.requirement`         | `business.businessservice.proposal-adjudication-service`                                           | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessservice.delivers.motivation.value`                | `business.businessservice.source-extraction-service`                                               | `motivation.value.every-fact-is-traceable`                                                   | `motivation` | `delivers`   | many-to-many | medium   |
| `business.businessservice.realizes.motivation.goal`                 | `business.businessservice.source-extraction-service`                                               | `motivation.goal.trustworthy-extraction-into-datasets`                                       | `motivation` | `realizes`   | many-to-many | medium   |
| `business.businessservice.satisfies.motivation.requirement`         | `business.businessservice.source-extraction-service`                                               | `motivation.requirement.extracted-facts-cite-their-source`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `business.businessservice.satisfies.motivation.requirement`         | `business.businessservice.source-extraction-service`                                               | `motivation.requirement.relationships-limited-to-allowed-types`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-model.objectschema.satisfies.motivation.requirement`          | `data-model.objectschema.advocate-opinion`                                                         | `motivation.requirement.an-opinion-goes-stale-when-its-operation-changes`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-model.objectschema.satisfies.motivation.requirement`          | `data-model.objectschema.claim-note`                                                               | `motivation.requirement.agent-claims-stay-apart-from-peoples`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-model.objectschema.satisfies.motivation.requirement`          | `data-model.objectschema.claim-verdict`                                                            | `motivation.requirement.a-claim-never-loses-a-judgment`                                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-model.objectschema.satisfies.motivation.requirement`          | `data-model.objectschema.operation-amendment`                                                      | `motivation.requirement.an-amended-operation-shows-what-it-replaced`                         | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-model.objectschema.satisfies.motivation.requirement`          | `data-model.objectschema.operation-draft`                                                          | `motivation.requirement.contexts-depend-on-each-other-only-through-public-contracts`         | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-model.objectschema.satisfies.motivation.requirement`          | `data-model.objectschema.predicate-entity`                                                         | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-model.objectschema.satisfies.motivation.requirement`          | `data-model.objectschema.predicate-entity`                                                         | `motivation.requirement.relationships-limited-to-allowed-types`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-model.objectschema.satisfies.motivation.requirement`          | `data-model.objectschema.proposal-decision-entity`                                                 | `motivation.requirement.reason-codes-for-every-reject`                                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-model.objectschema.satisfies.motivation.requirement`          | `data-model.objectschema.proposal-entity`                                                          | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-model.objectschema.satisfies.motivation.requirement`          | `data-model.objectschema.proposal-filter`                                                          | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-model.objectschema.satisfies.motivation.requirement`          | `data-model.objectschema.proposal-link`                                                            | `motivation.requirement.proposals-link-to-each-other-through-one-link-model`                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-model.objectschema.satisfies.motivation.requirement`          | `data-model.objectschema.text-edit`                                                                | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.approval-policies`                                                          | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.attribute-definitions`                                                      | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.change-events`                                                              | `motivation.requirement.every-applied-proposal-is-revertible`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.claim-verdicts`                                                             | `motivation.requirement.a-claim-never-loses-a-judgment`                                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.datasets`                                                                   | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.entity-sources`                                                             | `motivation.requirement.extracted-facts-cite-their-source`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.predicates`                                                                 | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.predicates`                                                                 | `motivation.requirement.relationships-limited-to-allowed-types`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.proposal-decisions`                                                         | `motivation.requirement.reason-codes-for-every-reject`                                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.proposal-links`                                                             | `motivation.requirement.proposals-link-to-each-other-through-one-link-model`                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.proposal-operations`                                                        | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.proposals-table`                                                            | `motivation.requirement.bundle-import-records-its-source-revision`                           | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.proposals-table`                                                            | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.proposals-table`                                                            | `motivation.requirement.proposals-record-their-pipeline-and-version`                         | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.proposals-table`                                                            | `motivation.requirement.reversal-is-decided-like-any-proposal`                               | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.collection.satisfies.motivation.requirement`            | `data-store.collection.proposals-table`                                                            | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.database.satisfies.motivation.constraint`               | `data-store.database.localdb`                                                                      | `motivation.constraint.sqlite-only-persistence`                                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.database.satisfies.motivation.constraint`               | `data-store.database.operationsdb`                                                                 | `motivation.constraint.sqlite-only-persistence`                                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.database.satisfies.motivation.constraint`               | `data-store.database.reference-api-cachedb`                                                        | `motivation.constraint.sqlite-only-persistence`                                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.database.satisfies.motivation.constraint`               | `data-store.database.referencedb`                                                                  | `motivation.constraint.sqlite-only-persistence`                                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.retentionpolicy.satisfies.motivation.constraint`        | `data-store.retentionpolicy.reference-api-cache-cleanup`                                           | `motivation.constraint.external-reference-source-rate-limits`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.validationrule.satisfies.motivation.requirement`        | `data-store.validationrule.uk-dataset-taxonomy-identifier`                                         | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `data-store.validationrule.satisfies.motivation.requirement`        | `data-store.validationrule.uk-relationship-triple`                                                 | `motivation.requirement.relationships-limited-to-allowed-types`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `navigation.route.satisfies.motivation.requirement`                 | `navigation.route.proposal-detail-route`                                                           | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `navigation.route.satisfies.motivation.requirement`                 | `navigation.route.proposal-detail-route`                                                           | `motivation.requirement.wide-side-by-side-diff`                                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.advocate-concerns-become-claims`                                                  | `motivation.requirement.agent-claims-stay-apart-from-peoples`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.advocate-hit-rate`                                                                | `motivation.requirement.agent-claims-stay-apart-from-peoples`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.advocate-opinions-in-review`                                                      | `motivation.requirement.an-opinion-goes-stale-when-its-operation-changes`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.advocates-page`                                                                   | `motivation.requirement.advocates-advise-and-people-decide`                                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.advocates-page`                                                                   | `motivation.requirement.an-advocate-can-state-its-bar-for-oppose`                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.approval-policy`                                                                  | `motivation.requirement.a-review-only-proposal-is-never-auto-applied`                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.approval-policy`                                                                  | `motivation.requirement.an-operation-without-a-probability-never-meets-the-probability-rule` | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.approval-policy`                                                                  | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.check-drift`                                                                      | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client`    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.claim-history`                                                                    | `motivation.requirement.a-claim-never-loses-a-judgment`                                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.claims-from-conversations`                                                        | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.configuration-settings`                                                           | `motivation.requirement.secrets-stay-in-the-configuration-file`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.dataset-selector`                                                                 | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.delivers.motivation.value`                         | `product.feature.export-bundle`                                                                    | `motivation.value.knowledge-reusability`                                                     | `motivation` | `delivers`   | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.export-bundle`                                                                    | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.export-bundle`                                                                    | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.delivers.motivation.value`                         | `product.feature.extraction-pre-review`                                                            | `motivation.value.reviewer-time-goes-to-judgment-calls`                                      | `motivation` | `delivers`   | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.extraction-pre-review`                                                            | `motivation.requirement.pre-review-is-adopted-only-by-a-rule-set-in-advance`                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.gold-mode`                                                                        | `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.gold-mode`                                                                        | `motivation.requirement.proposals-record-their-pipeline-and-version`                         | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.installable-desktop-app`                                                          | `motivation.requirement.desktop-app-bundles-its-own-runtime`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.mcp-integration-settings`                                                         | `motivation.requirement.mcp-requires-a-bearer-token-on-loopback`                             | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.delivers.motivation.value`                         | `product.feature.owl-skos-and-graph-ml-import-and-export`                                          | `motivation.value.knowledge-reusability`                                                     | `motivation` | `delivers`   | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.owl-skos-and-graph-ml-import-and-export`                                          | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.pipeline-run-wizard`                                                              | `motivation.requirement.one-way-to-select-a-pipeline`                                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-queue-and-detail`                                                        | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-queue-and-detail`                                                        | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-queue-and-detail`                                                        | `motivation.requirement.a-proposer-amends-its-open-proposal-in-place`                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-queue-and-detail`                                                        | `motivation.requirement.a-proposer-withdraws-its-open-proposal`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-queue-and-detail`                                                        | `motivation.requirement.every-applied-proposal-is-revertible`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-queue-and-detail`                                                        | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-queue-and-detail`                                                        | `motivation.requirement.proposals-link-to-each-other-through-one-link-model`                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-queue-and-detail`                                                        | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.delivers.motivation.value`                         | `product.feature.proposal-review-page`                                                             | `motivation.value.reviewer-time-goes-to-judgment-calls`                                      | `motivation` | `delivers`   | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-review-page`                                                             | `motivation.requirement.an-anchored-edit-applies-to-the-current-text-or-goes-stale`          | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-review-page`                                                             | `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks`                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-review-page`                                                             | `motivation.requirement.focus-by-folding-panes-to-rails`                                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-review-page`                                                             | `motivation.requirement.reason-codes-for-every-reject`                                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-review-page`                                                             | `motivation.requirement.review-columns-go-full-screen-together`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-review-page`                                                             | `motivation.requirement.wide-side-by-side-diff`                                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.proposal-review-splits-its-reasons-into-claims`                                   | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.reversal-proposals`                                                               | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.reversal-proposals`                                                               | `motivation.requirement.reversal-is-decided-like-any-proposal`                               | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.reversal-proposals`                                                               | `motivation.requirement.reversal-restores-deleted-entities-with-their-ids`                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.reversal-proposals`                                                               | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.schema-and-data-pages`                                                            | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.schema-and-data-pages`                                                            | `motivation.requirement.relationships-limited-to-allowed-types`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.delivers.motivation.value`                         | `product.feature.source-citations-on-entity-pages`                                                 | `motivation.value.every-fact-is-traceable`                                                   | `motivation` | `delivers`   | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.source-citations-on-entity-pages`                                                 | `motivation.requirement.extracted-facts-cite-their-source`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.feature.satisfies.motivation.requirement`                  | `product.feature.sources-page-and-extract-flow`                                                    | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                | `product.milestone.agents-propose-spec-changes-without-workarounds`                                | `motivation.requirement.a-proposal-document-names-distinguish-from-classes-by-identifier`    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                | `product.milestone.agents-propose-spec-changes-without-workarounds`                                | `motivation.requirement.a-required-attribute-on-a-new-class-is-additive`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                | `product.milestone.agents-propose-spec-changes-without-workarounds`                                | `motivation.requirement.an-agent-finds-a-predicate-by-name-or-definition`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                | `product.milestone.agents-propose-spec-changes-without-workarounds`                                | `motivation.requirement.new-classes-can-distinguish-from-each-other-in-one-proposal`         | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                | `product.milestone.agents-propose-spec-changes-without-workarounds`                                | `motivation.requirement.new-classes-can-name-each-other-in-one-proposal`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                | `product.milestone.review-keeps-its-reasons-as-judged-claims`                                      | `motivation.requirement.a-claim-never-loses-a-judgment`                                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                | `product.milestone.review-keeps-its-reasons-as-judged-claims`                                      | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.milestone.satisfies.motivation.requirement`                | `product.milestone.review-keeps-its-reasons-as-judged-claims`                                      | `motivation.requirement.agent-claims-stay-apart-from-peoples`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.persona.references.motivation.stakeholder`                 | `product.persona.client-maintainer`                                                                | `motivation.stakeholder.documentation-robotics-project`                                      | `motivation` | `references` | many-to-many | medium   |
| `product.persona.references.motivation.stakeholder`                 | `product.persona.client-maintainer`                                                                | `motivation.stakeholder.house-project`                                                       | `motivation` | `references` | many-to-many | medium   |
| `product.persona.references.motivation.stakeholder`                 | `product.persona.ontology-curator`                                                                 | `motivation.stakeholder.desktop-application-user`                                            | `motivation` | `references` | many-to-many | medium   |
| `product.persona.references.motivation.stakeholder`                 | `product.persona.ontology-curator`                                                                 | `motivation.stakeholder.ontology-owner-and-reviewer`                                         | `motivation` | `references` | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.agent-access-over-mcp`                                                 | `motivation.requirement.mcp-requires-a-bearer-token-on-loopback`                             | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.agent-access-over-mcp`                                                 | `motivation.goal.agents-ground-on-the-curated-model`                                         | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.chat-assistant`                                                        | `motivation.goal.agents-ground-on-the-curated-model`                                         | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.claims-triage`                                                         | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.client-interchange`                                                    | `motivation.requirement.bundle-import-records-its-source-revision`                           | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.client-interchange`                                                    | `motivation.requirement.bundle-renames-re-import-as-updates`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.client-interchange`                                                    | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client`    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.client-interchange`                                                    | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.client-interchange`                                                    | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.decision-models`                                                       | `motivation.goal.trustworthy-extraction-into-datasets`                                       | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.desktop-application-packaging`                                         | `motivation.goal.packaged-desktop-application`                                               | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.extraction-benchmarking`                                               | `motivation.requirement.proposals-record-their-pipeline-and-version`                         | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.extraction-benchmarking`                                               | `motivation.goal.every-decision-becomes-data`                                                | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.graph-exploration`                                                     | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.pipeline-configuration-and-selection`                                  | `motivation.requirement.one-way-to-select-a-pipeline`                                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.pipeline-configuration-and-selection`                                  | `motivation.goal.trustworthy-extraction-into-datasets`                                       | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.proposal-review-and-apply`                                             | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.proposal-review-and-apply`                                             | `motivation.requirement.every-applied-proposal-is-revertible`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.proposal-review-and-apply`                                             | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.proposal-review-and-apply`                                             | `motivation.requirement.reason-codes-for-every-reject`                                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.proposal-review-and-apply`                                             | `motivation.requirement.reversal-is-decided-like-any-proposal`                               | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.proposal-review-and-apply`                                             | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.proposal-review-and-apply`                                             | `motivation.goal.one-review-surface`                                                         | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.proposal-review-and-apply`                                             | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.reference-grounding`                                                   | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.schema-and-data-curation`                                              | `motivation.requirement.individuals-belong-to-one-dataset`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.schema-and-data-curation`                                              | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.source-extraction`                                                     | `motivation.requirement.extracted-facts-cite-their-source`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.source-extraction`                                                     | `motivation.requirement.relationships-limited-to-allowed-types`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.source-extraction`                                                     | `motivation.goal.trustworthy-extraction-into-datasets`                                       | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.satisfies.motivation.requirement`       | `product.softwarecapability.workspace-administration`                                              | `motivation.requirement.secrets-stay-in-the-configuration-file`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.workspace-administration`                                              | `motivation.goal.safe-local-first-workspace`                                                 | `motivation` | `supports`   | many-to-many | medium   |
| `product.softwarecapability.supports.motivation.goal`               | `product.softwarecapability.workspace-sync`                                                        | `motivation.goal.ontology-workbench-for-client-projects`                                     | `motivation` | `supports`   | many-to-many | medium   |
| `product.userworkflow.delivers.motivation.outcome`                  | `product.userworkflow.adjudicate-a-client-plan`                                                    | `motivation.outcome.client-changes-land-without-hand-edited-specs`                           | `motivation` | `delivers`   | many-to-many | medium   |
| `product.userworkflow.delivers.motivation.outcome`                  | `product.userworkflow.check-benchmark-gold-workflow`                                               | `motivation.outcome.extraction-proposals-worth-a-reviewers-time`                             | `motivation` | `delivers`   | many-to-many | medium   |
| `product.userworkflow.delivers.motivation.outcome`                  | `product.userworkflow.connect-an-agent`                                                            | `motivation.outcome.agents-use-the-curated-vocabulary`                                       | `motivation` | `delivers`   | many-to-many | medium   |
| `product.userworkflow.delivers.motivation.outcome`                  | `product.userworkflow.extract-a-document-into-a-dataset`                                           | `motivation.outcome.extraction-proposals-worth-a-reviewers-time`                             | `motivation` | `delivers`   | many-to-many | medium   |
| `product.userworkflow.delivers.motivation.outcome`                  | `product.userworkflow.review-and-decide-a-proposal`                                                | `motivation.outcome.curated-domain-ontology`                                                 | `motivation` | `delivers`   | many-to-many | medium   |
| `product.userworkflow.delivers.motivation.outcome`                  | `product.userworkflow.review-and-decide-a-proposal`                                                | `motivation.outcome.every-reason-given-in-review-is-kept-judged-and-measured`                | `motivation` | `delivers`   | many-to-many | medium   |
| `security.countermeasure.satisfies.motivation.requirement`          | `security.countermeasure.connect-time-address-check-for-url-sources`                               | `motivation.requirement.url-sources-refuse-private-network-addresses`                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `security.countermeasure.satisfies.motivation.requirement`          | `security.countermeasure.human-review-gate-for-agent-writes`                                       | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `security.countermeasure.satisfies.motivation.requirement`          | `security.countermeasure.loopback-only-mcp-startup`                                                | `motivation.requirement.mcp-requires-a-bearer-token-on-loopback`                             | `motivation` | `satisfies`  | many-to-many | medium   |
| `security.countermeasure.satisfies.motivation.requirement`          | `security.countermeasure.mcp-bearer-token-check`                                                   | `motivation.requirement.mcp-requires-a-bearer-token-on-loopback`                             | `motivation` | `satisfies`  | many-to-many | medium   |
| `security.countermeasure.satisfies.motivation.requirement`          | `security.countermeasure.origin-and-host-request-guard`                                            | `motivation.requirement.local-api-refuses-foreign-origins`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `security.countermeasure.realizes.motivation.goal`                  | `security.countermeasure.parameterized-queries-via-orm`                                            | `motivation.goal.safe-local-first-workspace`                                                 | `motivation` | `realizes`   | many-to-many | medium   |
| `security.countermeasure.satisfies.motivation.requirement`          | `security.countermeasure.secret-safe-configuration`                                                | `motivation.requirement.secrets-stay-in-the-configuration-file`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `security.countermeasure.satisfies.motivation.requirement`          | `security.countermeasure.source-path-allowlist`                                                    | `motivation.requirement.agent-file-sources-limited-to-allowed-roots`                         | `motivation` | `satisfies`  | many-to-many | medium   |
| `security.countermeasure.realizes.motivation.goal`                  | `security.countermeasure.source-size-limit`                                                        | `motivation.goal.safe-local-first-workspace`                                                 | `motivation` | `realizes`   | many-to-many | medium   |
| `security.countermeasure.satisfies.motivation.requirement`          | `security.countermeasure.vite-dev-server-loopback-binding`                                         | `motivation.requirement.dev-server-not-reachable-from-the-lan`                               | `motivation` | `satisfies`  | many-to-many | medium   |
| `security.threat.references.motivation.driver`                      | `security.threat.arbitrary-file-read-via-mcp-sources`                                              | `motivation.driver.unauthenticated-local-workspace-api`                                      | `motivation` | `references` | many-to-many | medium   |
| `security.threat.references.motivation.driver`                      | `security.threat.cross-site-request-and-dns-rebinding-against-the-local-api`                       | `motivation.driver.unauthenticated-local-workspace-api`                                      | `motivation` | `references` | many-to-many | medium   |
| `security.threat.references.motivation.driver`                      | `security.threat.lan-exposure-via-the-vite-dev-server`                                             | `motivation.driver.unauthenticated-local-workspace-api`                                      | `motivation` | `references` | many-to-many | medium   |
| `security.threat.references.motivation.driver`                      | `security.threat.prompt-injection-via-sources-or-client-plans`                                     | `motivation.driver.review-is-the-normal-workflow`                                            | `motivation` | `references` | many-to-many | medium   |
| `security.threat.references.motivation.driver`                      | `security.threat.server-side-request-forgery-via-url-sources`                                      | `motivation.driver.unauthenticated-local-workspace-api`                                      | `motivation` | `references` | many-to-many | medium   |
| `security.threat.references.motivation.driver`                      | `security.threat.unauthorized-mcp-access`                                                          | `motivation.driver.unauthenticated-local-workspace-api`                                      | `motivation` | `references` | many-to-many | medium   |
| `technology.artifact.satisfies.motivation.requirement`              | `technology.artifact.desktop-runtime-payload`                                                      | `motivation.requirement.desktop-app-bundles-its-own-runtime`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `technology.node.satisfies.motivation.constraint`                   | `technology.node.local-workstation`                                                                | `motivation.constraint.mac-os-on-apple-silicon-first`                                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`         | `technology.systemsoftware.anthropic-sdk`                                                          | `motivation.constraint.external-llm-provider-required`                                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`         | `technology.systemsoftware.python`                                                                 | `motivation.constraint.python-and-nodejs-runtime-versions`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`         | `technology.systemsoftware.reference-api-buddy`                                                    | `motivation.constraint.external-reference-source-rate-limits`                                | `motivation` | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`         | `technology.systemsoftware.sqlite`                                                                 | `motivation.constraint.sqlite-only-persistence`                                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`         | `technology.systemsoftware.system-web-view`                                                        | `motivation.constraint.mac-os-on-apple-silicon-first`                                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`         | `technology.systemsoftware.tauri`                                                                  | `motivation.constraint.mac-os-on-apple-silicon-first`                                        | `motivation` | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`         | `technology.systemsoftware.uvicorn`                                                                | `motivation.constraint.loopback-only-deployment`                                             | `motivation` | `satisfies`  | many-to-many | medium   |
| `technology.systemsoftware.satisfies.motivation.constraint`         | `technology.systemsoftware.vite`                                                                   | `motivation.constraint.python-and-nodejs-runtime-versions`                                   | `motivation` | `satisfies`  | many-to-many | medium   |
| `technology.technologyprocess.satisfies.motivation.requirement`     | `technology.technologyprocess.build-desktop-payload`                                               | `motivation.requirement.desktop-app-bundles-its-own-runtime`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `technology.technologyprocess.satisfies.motivation.requirement`     | `technology.technologyprocess.build-desktop-release`                                               | `motivation.requirement.desktop-app-bundles-its-own-runtime`                                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `technology.technologyprocess.satisfies.motivation.requirement`     | `technology.technologyprocess.build-desktop-release`                                               | `motivation.requirement.desktop-size-and-start-up-budget`                                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `technology.technologyservice.realizes.motivation.goal`             | `technology.technologyservice.desktop-application-runtime`                                         | `motivation.goal.packaged-desktop-application`                                               | `motivation` | `realizes`   | many-to-many | medium   |
| `technology.technologyservice.satisfies.motivation.requirement`     | `technology.technologyservice.desktop-application-runtime`                                         | `motivation.requirement.desktop-size-and-start-up-budget`                                    | `motivation` | `satisfies`  | many-to-many | medium   |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.a-forced-re-split-supersedes-judged-claims`                                | `motivation.requirement.a-claim-never-loses-a-judgment`                                      | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.a-non-english-source-is-reported-not-skipped`                              | `motivation.requirement.the-boilerplate-skip-reports-a-language-it-doesnt-support`           | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.a-second-open-reversal-is-refused`                                         | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.advocate-concerns-split-into-agent-claims`                                 | `motivation.requirement.agent-claims-stay-apart-from-peoples`                                | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.bulk-is-hidden-on-gold-checks`                                             | `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks`                 | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.esc-closes-the-wide-diff-and-returns-focus`                                | `motivation.requirement.wide-side-by-side-diff`                                              | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.focus-mode-covers-the-window-and-escape-leaves`                            | `motivation.requirement.review-columns-go-full-screen-together`                              | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.folded-list-keeps-jk-and-ax-working`                                       | `motivation.requirement.focus-by-folding-panes-to-rails`                                     | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.gold-marking-writes-one-apply-per-row`                                     | `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each`                     | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.keep-current-rejects-an-update`                                            | `motivation.requirement.reason-codes-for-every-reject`                                       | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.landed-proposal-offers-the-reversal`                                       | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.partial-reversal-marks-the-original-reversed`                              | `motivation.requirement.reversal-is-decided-like-any-proposal`                               | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.partial-reversal-marks-the-original-reversed`                              | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.proposal-list-searches-and-copies-short-ids`                               | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`                      | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.reversal-restores-a-deleted-entity-with-its-id`                            | `motivation.requirement.reversal-restores-deleted-entities-with-their-ids`                   | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.revert-preview-lists-a-later-edit`                                         | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`                          | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.seeded-errors-are-built-and-scored-offline`                                | `motivation.requirement.pre-review-is-adopted-only-by-a-rule-set-in-advance`                 | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.short-id-route-opens-the-one-matching-proposal`                            | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`                      | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.sme-judgment-over-mcp-lands-on-the-existing-claim`                         | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.url-sources-refuse-private-addresses`                                      | `motivation.requirement.url-sources-refuse-private-network-addresses`                        | `motivation` | `satisfies`  | many-to-many | high     |
| `testing.testcasesketch.satisfies.motivation.requirement`           | `testing.testcasesketch.vite-config-does-not-open-the-dev-server-or-preview-to-the-network-mode-s` | `motivation.requirement.dev-server-not-reachable-from-the-lan`                               | `motivation` | `satisfies`  | many-to-many | high     |
| `ux.actioncomponent.satisfies.motivation.requirement`               | `ux.actioncomponent.agree-with-my-reason`                                                          | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`               | `ux.actioncomponent.bulk-select`                                                                   | `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks`                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`               | `ux.actioncomponent.gold-mark-correct`                                                             | `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`               | `ux.actioncomponent.proposal-short-id`                                                             | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`               | `ux.actioncomponent.reject-reason-picker`                                                          | `motivation.requirement.reason-codes-for-every-reject`                                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`               | `ux.actioncomponent.revert-control`                                                                | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`               | `ux.actioncomponent.review-focus-toggle`                                                           | `motivation.requirement.review-columns-go-full-screen-together`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.actioncomponent.satisfies.motivation.requirement`               | `ux.actioncomponent.wide-diff-button`                                                              | `motivation.requirement.wide-side-by-side-diff`                                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.librarycomponent.satisfies.motivation.requirement`              | `ux.librarycomponent.pane-rail`                                                                    | `motivation.requirement.focus-by-folding-panes-to-rails`                                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.librarycomponent.satisfies.motivation.requirement`              | `ux.librarycomponent.side-by-side-diff`                                                            | `motivation.requirement.wide-side-by-side-diff`                                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.advocates-view`                                                                           | `motivation.requirement.advocates-advise-and-people-decide`                                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.proposal-detail-view`                                                                     | `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks`                 | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.proposal-detail-view`                                                                     | `motivation.requirement.focus-by-folding-panes-to-rails`                                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.proposal-detail-view`                                                                     | `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each`                     | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.proposal-detail-view`                                                                     | `motivation.requirement.only-the-content-pane-scrolls`                                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.proposal-detail-view`                                                                     | `motivation.requirement.reason-codes-for-every-reject`                                       | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.proposal-detail-view`                                                                     | `motivation.requirement.reversal-is-decided-like-any-proposal`                               | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.proposal-detail-view`                                                                     | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.proposal-detail-view`                                                                     | `motivation.requirement.review-columns-go-full-screen-together`                              | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.supports.motivation.goal`                                  | `ux.view.proposal-detail-view`                                                                     | `motivation.goal.one-review-surface`                                                         | `motivation` | `supports`   | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.proposals-view`                                                                           | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`                      | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.proposals-view`                                                                           | `motivation.requirement.reversed-proposal-status`                                            | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.propose-reversal-dialog`                                                                  | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.revert-proposal-dialog`                                                                   | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`                          | `motivation` | `satisfies`  | many-to-many | medium   |
| `ux.view.satisfies.motivation.requirement`                          | `ux.view.wide-diff-overlay`                                                                        | `motivation.requirement.wide-side-by-side-diff`                                              | `motivation` | `satisfies`  | many-to-many | medium   |

## Element Reference

### Benchmark Gold Is Thin {#benchmark-gold-is-thin}

**ID**: `motivation.assessment.benchmark-gold-is-thin-and-mostly-model-made`

**Type**: `assessment`

The extraction benchmark has 3 documents (two dev, one holdout); all three documents' gold was checked by a person (edit_check 2026-11-18, the other two 2026-12-04), but three documents carry little evidence, the holdout has only 55 gold relationships, and differences under 0.08 typed F1 are noise.

#### Attributes

| Name           | Value |
| -------------- | ----- |
| assessmentType | risk  |

#### Relationships

| Type        | Related Element                                                              | Predicate         | Direction |
| ----------- | ---------------------------------------------------------------------------- | ----------------- | --------- |
| intra-layer | `motivation.driver.review-is-the-normal-workflow`                            | `associated-with` | outbound  |
| intra-layer | `motivation.outcome.extraction-proposals-worth-a-reviewers-time`             | `influence`       | outbound  |
| intra-layer | `motivation.requirement.pre-review-is-adopted-only-by-a-rule-set-in-advance` | `influence`       | outbound  |

### Relationship Extraction Is Unsolved {#relationship-extraction-is-unsolved}

**ID**: `motivation.assessment.relationship-extraction-is-unsolved`

**Type**: `assessment`

Best relationship recall is 0.32 dev / 0.16 holdout, limited mostly by the individuals found.

#### Attributes

| Name           | Value |
| -------------- | ----- |
| assessmentType | gap   |

#### Relationships

| Type        | Related Element                                                  | Predicate         | Direction |
| ----------- | ---------------------------------------------------------------- | ----------------- | --------- |
| intra-layer | `motivation.driver.review-is-the-normal-workflow`                | `associated-with` | outbound  |
| intra-layer | `motivation.outcome.extraction-proposals-worth-a-reviewers-time` | `influence`       | outbound  |

### Security Posture Assessment {#security-posture-assessment}

**ID**: `motivation.assessment.security-posture-assessment`

**Type**: `assessment`

Single-user, loopback-only posture. The REST API has no login, so anything that can reach the port can read and change the workspace. RequestGuard refuses foreign Origin and non-loopback Host headers. MCP needs a bearer token and starts only on loopback. Agent writes are proposals. Gaps, tracked as requirements to fix: the Vite dev server exposes /api (including the MCP token endpoint) to the LAN (#1655), and URL sources have no private-address (SSRF) check (#1656). Source text and ontology content go to external LLM providers.

#### Attributes

| Name           | Value |
| -------------- | ----- |
| assessmentType | gap   |

#### Relationships

| Type        | Related Element                                                       | Predicate         | Direction |
| ----------- | --------------------------------------------------------------------- | ----------------- | --------- |
| intra-layer | `motivation.driver.unauthenticated-local-workspace-api`               | `associated-with` | outbound  |
| intra-layer | `motivation.requirement.dev-server-not-reachable-from-the-lan`        | `influence`       | outbound  |
| intra-layer | `motivation.requirement.url-sources-refuse-private-network-addresses` | `influence`       | outbound  |

### Splits and Retypes Are Half of Reviewer Changes {#splits-and-retypes-are-half-of-reviewer-changes}

**ID**: `motivation.assessment.splits-and-retypes-are-half-of-reviewer-changes`

**Type**: `assessment`

Gate D (2026-11-21, one take per document, one reviewer): 15 of the 29 rejections and retypes the person made on two real documents came down to two questions: one item or several (4 House nodes naming two or three tools or kits) and the better class (11 retypes, 5 on the DR viewer README). The DR document had no splits; its other 5 rejections were 'not an element' (dependencies or facts stated as elements). Only DR's half reflects real use. Source: documentation/extraction/experiments/2026-11-21-gate-d-real-documents.md and the Gate D reading in rearchitecture/ontology_workbench_proposal.md (PR tinkermonkey/context-studio#1675, branch claude/gate-d-value-log).

#### Attributes

| Name           | Value |
| -------------- | ----- |
| assessmentType | gap   |

#### Relationships

| Type        | Related Element                                                  | Predicate         | Direction |
| ----------- | ---------------------------------------------------------------- | ----------------- | --------- |
| intra-layer | `motivation.driver.review-is-the-normal-workflow`                | `associated-with` | outbound  |
| intra-layer | `motivation.outcome.extraction-proposals-worth-a-reviewers-time` | `influence`       | outbound  |

### Configuration Only Through the Config File {#configuration-only-through-the-config-file}

**ID**: `motivation.constraint.configuration-only-through-the-config-file`

**Type**: `constraint`

Settings live in config.json (or the file CONFIG_PATH names); no environment overrides of app settings. The LLM key environment fallback is a development convenience and is never written back.

#### Attributes

| Name           | Value     |
| -------------- | --------- |
| constraintType | technical |

#### Relationships

| Type        | Related Element                                                 | Predicate    | Direction |
| ----------- | --------------------------------------------------------------- | ------------ | --------- |
| intra-layer | `motivation.requirement.secrets-stay-in-the-configuration-file` | `constrains` | outbound  |

### Anthropic Key Required {#anthropic-key-required}

**ID**: `motivation.constraint.external-llm-provider-required`

**Type**: `constraint`

Extraction, chat and refinement need an Anthropic API key in config.json (llm.anthropic_api_key); Anthropic is the only LLM provider, with no aggregators and no fallback (decision models optionally Cloudflare Workers AI). The default extraction costs about $0.7-1.5 per document.

#### Attributes

| Name           | Value    |
| -------------- | -------- |
| constraintType | external |

#### Relationships

| Type        | Related Element                                        | Predicate   | Direction |
| ----------- | ------------------------------------------------------ | ----------- | --------- |
| inter-layer | `technology.systemsoftware.anthropic-sdk`              | `satisfies` | inbound   |
| intra-layer | `motivation.goal.trustworthy-extraction-into-datasets` | `influence` | outbound  |

### External Reference Source Rate Limits {#external-reference-source-rate-limits}

**ID**: `motivation.constraint.external-reference-source-rate-limits`

**Type**: `constraint`

The built-in caching proxy (reference-api-buddy) enforces per-upstream limits: requests_per_hour for each source in config.json reference.proxy.sources (ConceptNet, DBpedia, Wikidata, and Wikipedia pages fetched as sources), with responses cached for 168 h.

#### Attributes

| Name           | Value    |
| -------------- | -------- |
| constraintType | external |

#### Relationships

| Type        | Related Element                                          | Predicate   | Direction |
| ----------- | -------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.ratelimit.external-reference-api-rate-limit`        | `satisfies` | inbound   |
| inter-layer | `data-store.retentionpolicy.reference-api-cache-cleanup` | `satisfies` | inbound   |
| inter-layer | `technology.systemsoftware.reference-api-buddy`          | `satisfies` | inbound   |

### Loopback-Only Deployment {#loopback-only-deployment}

**ID**: `motivation.constraint.loopback-only-deployment`

**Type**: `constraint`

The server binds 127.0.0.1 by default and MCP refuses to start on a non-loopback host; remote access is out of scope.

#### Attributes

| Name           | Value     |
| -------------- | --------- |
| constraintType | technical |

#### Relationships

| Type        | Related Element                                                                           | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `technology.systemsoftware.uvicorn`                                                       | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.dev-server-not-reachable-from-the-lan`                            | `constrains` | outbound  |
| intra-layer | `motivation.requirement.mcp-requires-a-bearer-token-on-loopback`                          | `constrains` | outbound  |
| intra-layer | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client` | `constrains` | outbound  |

### macOS on Apple Silicon First {#macos-on-apple-silicon-first}

**ID**: `motivation.constraint.mac-os-on-apple-silicon-first`

**Type**: `constraint`

Decided on #1671 (owner, 2026-11-24): the MVP's packaged build targets macOS on Apple Silicon (aarch64-apple-darwin) only. Intel Macs cannot run torch 2.3 or later, which publishes no macOS x86_64 wheels; Windows and Linux are later work with their own CI runners, signing and torch builds.

#### Attributes

| Name           | Value     |
| -------------- | --------- |
| constraintType | technical |

#### Relationships

| Type        | Related Element                                           | Predicate    | Direction |
| ----------- | --------------------------------------------------------- | ------------ | --------- |
| inter-layer | `technology.node.local-workstation`                       | `satisfies`  | inbound   |
| inter-layer | `technology.systemsoftware.system-web-view`               | `satisfies`  | inbound   |
| inter-layer | `technology.systemsoftware.tauri`                         | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.desktop-size-and-start-up-budget` | `constrains` | outbound  |

### No Backwards Compatibility with Legacy Server {#no-backwards-compatibility-with-legacy-server}

**ID**: `motivation.constraint.no-backwards-compatibility-with-legacy-server`

**Type**: `constraint`

The new server defines its own API contracts and database schema; nothing in legacy-server constrains it.

#### Attributes

| Name           | Value     |
| -------------- | --------- |
| constraintType | technical |

#### Relationships

| Type        | Related Element                                | Predicate   | Direction |
| ----------- | ---------------------------------------------- | ----------- | --------- |
| intra-layer | `motivation.principle.hexagonal-domain-purity` | `influence` | outbound  |

### Python and Node.js Runtime Versions {#python-and-node-js-runtime-versions}

**ID**: `motivation.constraint.python-and-nodejs-runtime-versions`

**Type**: `constraint`

The back end runs on Python 3.14 everywhere (venv, mypy, black, CI, Dockerfile.agent; local-server/.python-version); the front-end toolchain needs Node.js 24. The packaged desktop app ships its own interpreter, so users never choose a Python.

#### Attributes

| Name           | Value     |
| -------------- | --------- |
| constraintType | technical |

#### Relationships

| Type        | Related Element                                | Predicate   | Direction |
| ----------- | ---------------------------------------------- | ----------- | --------- |
| inter-layer | `technology.systemsoftware.python`             | `satisfies` | inbound   |
| inter-layer | `technology.systemsoftware.vite`               | `satisfies` | inbound   |
| intra-layer | `motivation.goal.packaged-desktop-application` | `influence` | outbound  |

### SQLite-Only Persistence {#sqlite-only-persistence}

**ID**: `motivation.constraint.sqlite-only-persistence`

**Type**: `constraint`

SQLite files only: local.db for the workspace, operations.db for pipeline runs, executions and chat, plus the droppable caches reference_api_cache.db and reference.db. Vector similarity is brute-force numpy cosine over embeddings stored in SQLite, not the SQLiteVector extension. S3/DuckDB sync is an optional export, not a store.

#### Attributes

| Name           | Value     |
| -------------- | --------- |
| constraintType | technical |

#### Relationships

| Type        | Related Element                                | Predicate   | Direction |
| ----------- | ---------------------------------------------- | ----------- | --------- |
| inter-layer | `data-store.database.localdb`                  | `satisfies` | inbound   |
| inter-layer | `data-store.database.operationsdb`             | `satisfies` | inbound   |
| inter-layer | `data-store.database.reference-api-cachedb`    | `satisfies` | inbound   |
| inter-layer | `data-store.database.referencedb`              | `satisfies` | inbound   |
| inter-layer | `technology.systemsoftware.sqlite`             | `satisfies` | inbound   |
| intra-layer | `motivation.goal.packaged-desktop-application` | `influence` | outbound  |

### Agents Invent Vocabulary {#agents-invent-vocabulary}

**ID**: `motivation.driver.agents-invent-vocabulary`

**Type**: `driver`

Without a shared, queryable model, each agent learns the vocabulary from whatever was pasted into its prompt and invents names.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| category | technical |

#### Relationships

| Type        | Related Element                                            | Predicate         | Direction |
| ----------- | ---------------------------------------------------------- | ----------------- | --------- |
| intra-layer | `motivation.goal.agents-ground-on-the-curated-model`       | `influence`       | outbound  |
| intra-layer | `motivation.stakeholder.agent-claude-code-and-in-app-chat` | `associated-with` | inbound   |

### Client Ontologies Refined by Hand {#client-ontologies-refined-by-hand}

**ID**: `motivation.driver.client-ontologies-refined-by-hand`

**Type**: `driver`

DR's spec was refined with scripts, JSONL and markdown reports, and House's schema was hand-copied into about seven code locations with visible drift; nothing was reusable across ontologies.

#### Attributes

| Name     | Value       |
| -------- | ----------- |
| category | operational |

#### Relationships

| Type        | Related Element                                          | Predicate         | Direction |
| ----------- | -------------------------------------------------------- | ----------------- | --------- |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects` | `influence`       | outbound  |
| intra-layer | `motivation.stakeholder.documentation-robotics-project`  | `associated-with` | inbound   |
| intra-layer | `motivation.stakeholder.house-project`                   | `associated-with` | inbound   |

### Review Is the Normal Workflow {#review-is-the-normal-workflow}

**ID**: `motivation.driver.review-is-the-normal-workflow`

**Type**: `driver`

Review is the key workflow for the maintainer: every agent, chat and pipeline change arrives as a proposal, and model-made extraction gold had never been checked by a person.

#### Attributes

| Name     | Value    |
| -------- | -------- |
| category | business |

#### Relationships

| Type        | Related Element                                                         | Predicate         | Direction |
| ----------- | ----------------------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `security.threat.prompt-injection-via-sources-or-client-plans`          | `references`      | inbound   |
| intra-layer | `motivation.assessment.benchmark-gold-is-thin-and-mostly-model-made`    | `associated-with` | inbound   |
| intra-layer | `motivation.assessment.relationship-extraction-is-unsolved`             | `associated-with` | inbound   |
| intra-layer | `motivation.assessment.splits-and-retypes-are-half-of-reviewer-changes` | `associated-with` | inbound   |
| intra-layer | `motivation.goal.every-decision-becomes-data`                           | `influence`       | outbound  |
| intra-layer | `motivation.goal.one-review-surface`                                    | `influence`       | outbound  |
| intra-layer | `motivation.goal.trustworthy-extraction-into-datasets`                  | `influence`       | outbound  |
| intra-layer | `motivation.stakeholder.ontology-owner-and-reviewer`                    | `associated-with` | inbound   |

### Unauthenticated Local Workspace API {#unauthenticated-local-workspace-api}

**ID**: `motivation.driver.unauthenticated-local-workspace-api`

**Type**: `driver`

The REST API has no login: anything that can reach the port can read and change the workspace. Safety rests on loopback binding, request checks, a bearer token for MCP and the human review gate for agent writes.

#### Attributes

| Name     | Value     |
| -------- | --------- |
| category | technical |

#### Relationships

| Type        | Related Element                                                              | Predicate         | Direction |
| ----------- | ---------------------------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `security.threat.arbitrary-file-read-via-mcp-sources`                        | `references`      | inbound   |
| inter-layer | `security.threat.cross-site-request-and-dns-rebinding-against-the-local-api` | `references`      | inbound   |
| inter-layer | `security.threat.lan-exposure-via-the-vite-dev-server`                       | `references`      | inbound   |
| inter-layer | `security.threat.server-side-request-forgery-via-url-sources`                | `references`      | inbound   |
| inter-layer | `security.threat.unauthorized-mcp-access`                                    | `references`      | inbound   |
| intra-layer | `motivation.assessment.security-posture-assessment`                          | `associated-with` | inbound   |
| intra-layer | `motivation.goal.safe-local-first-workspace`                                 | `influence`       | outbound  |

### Agents Ground on the Curated Model {#agents-ground-on-the-curated-model}

**ID**: `motivation.goal.agents-ground-on-the-curated-model`

**Type**: `goal`

Agents look up classes and relationship types in the curated model instead of inventing them, and propose what is missing.

#### Attributes

| Name     | Value |
| -------- | ----- |
| priority | high  |

#### Relationships

| Type        | Related Element                                            | Predicate   | Direction |
| ----------- | ---------------------------------------------------------- | ----------- | --------- |
| inter-layer | `business.businessservice.agent-context-service`           | `realizes`  | inbound   |
| inter-layer | `product.softwarecapability.agent-access-over-mcp`         | `supports`  | inbound   |
| inter-layer | `product.softwarecapability.chat-assistant`                | `supports`  | inbound   |
| intra-layer | `motivation.driver.agents-invent-vocabulary`               | `influence` | inbound   |
| intra-layer | `motivation.outcome.agents-use-the-curated-vocabulary`     | `realizes`  | inbound   |
| intra-layer | `motivation.principle.intent-travels-with-every-call`      | `influence` | inbound   |
| intra-layer | `motivation.principle.one-tool-registry-for-every-face`    | `influence` | inbound   |
| intra-layer | `motivation.stakeholder.agent-claude-code-and-in-app-chat` | `influence` | inbound   |

### Every Decision Becomes Data {#every-decision-becomes-data}

**ID**: `motivation.goal.every-decision-becomes-data`

**Type**: `goal`

Accepts, rejects, edits and claim verdicts are stored as gold and used to benchmark the pipelines and decision models that made the suggestion.

#### Attributes

| Name     | Value  |
| -------- | ------ |
| priority | medium |

#### Relationships

| Type        | Related Element                                                      | Predicate   | Direction |
| ----------- | -------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `business.businessservice.pipeline-benchmarking-service`             | `realizes`  | inbound   |
| inter-layer | `product.softwarecapability.extraction-benchmarking`                 | `supports`  | inbound   |
| intra-layer | `motivation.driver.review-is-the-normal-workflow`                    | `influence` | inbound   |
| intra-layer | `motivation.goal.trustworthy-extraction-into-datasets`               | `influence` | outbound  |
| intra-layer | `motivation.requirement.proposals-record-their-pipeline-and-version` | `realizes`  | inbound   |
| intra-layer | `motivation.requirement.reason-codes-for-every-reject`               | `realizes`  | inbound   |

### One Review Surface {#one-review-surface}

**ID**: `motivation.goal.one-review-surface`

**Type**: `goal`

#1635: /app/proposals/$id is the only place a proposal is reviewed. One list, one inspector for every operation kind, one header, one URL scheme; a source pane only when the proposal cites a passage. Compare stays a separate page using the same pills.

#### Attributes

| Name          | Value                                                                                                                                                                                                                                                          |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| documentation | Approved design: review-design-3 proposal (owner decisions 19 Nov 2026). Replaces the separate /review page and the proposal-detail table so every proposal (extraction, client plan, MCP, bundle, reflection, gold check, reversal) is reviewed the same way. |
| priority      | high                                                                                                                                                                                                                                                           |

#### Relationships

| Type        | Related Element                                                              | Predicate         | Direction |
| ----------- | ---------------------------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `business.businessservice.proposal-adjudication-service`                     | `realizes`        | inbound   |
| inter-layer | `product.softwarecapability.proposal-review-and-apply`                       | `supports`        | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                                               | `supports`        | inbound   |
| intra-layer | `motivation.driver.review-is-the-normal-workflow`                            | `influence`       | inbound   |
| intra-layer | `motivation.principle.reliability-and-simplicity-first-in-review`            | `influence`       | outbound  |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects`                     | `aggregates`      | inbound   |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`                      | `influence`       | inbound   |
| intra-layer | `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`      | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks` | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.focus-by-folding-panes-to-rails`                     | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each`     | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`          | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`  | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.only-the-content-pane-scrolls`                       | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.reason-codes-for-every-reject`                       | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.reversal-is-decided-like-any-proposal`               | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.reversal-restores-deleted-entities-with-their-ids`   | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.reversed-proposal-status`                            | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.review-columns-go-full-screen-together`              | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.wide-side-by-side-diff`                              | `realizes`        | inbound   |
| intra-layer | `motivation.stakeholder.ontology-owner-and-reviewer`                         | `influence`       | inbound   |
| intra-layer | `motivation.value.reviewer-time-goes-to-judgment-calls`                      | `associated-with` | inbound   |

### Ontology Workbench for Client Projects {#ontology-workbench-for-client-projects}

**ID**: `motivation.goal.ontology-workbench-for-client-projects`

**Type**: `goal`

Context Studio is the ontology workbench for its client projects (DR, House): clients propose, people decide in CS, and each client repo stays the release channel.

#### Attributes

| Name     | Value    |
| -------- | -------- |
| priority | critical |

#### Relationships

| Type        | Related Element                                                               | Predicate         | Direction |
| ----------- | ----------------------------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `business.businessservice.proposal-adjudication-service`                      | `realizes`        | inbound   |
| inter-layer | `product.softwarecapability.claims-triage`                                    | `supports`        | inbound   |
| inter-layer | `product.softwarecapability.client-interchange`                               | `supports`        | inbound   |
| inter-layer | `product.softwarecapability.graph-exploration`                                | `supports`        | inbound   |
| inter-layer | `product.softwarecapability.proposal-review-and-apply`                        | `supports`        | inbound   |
| inter-layer | `product.softwarecapability.reference-grounding`                              | `supports`        | inbound   |
| inter-layer | `product.softwarecapability.schema-and-data-curation`                         | `supports`        | inbound   |
| inter-layer | `product.softwarecapability.workspace-sync`                                   | `supports`        | inbound   |
| intra-layer | `motivation.driver.client-ontologies-refined-by-hand`                         | `influence`       | inbound   |
| intra-layer | `motivation.goal.one-review-surface`                                          | `aggregates`      | outbound  |
| intra-layer | `motivation.meaning.knowledge-as-infrastructure`                              | `associated-with` | inbound   |
| intra-layer | `motivation.outcome.client-changes-land-without-hand-edited-specs`            | `realizes`        | inbound   |
| intra-layer | `motivation.outcome.curated-domain-ontology`                                  | `realizes`        | inbound   |
| intra-layer | `motivation.outcome.every-reason-given-in-review-is-kept-judged-and-measured` | `realizes`        | inbound   |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`                       | `influence`       | inbound   |
| intra-layer | `motivation.principle.clients-drive-proposals`                                | `influence`       | inbound   |
| intra-layer | `motivation.principle.the-repo-releases-and-context-studio-refines`           | `influence`       | inbound   |
| intra-layer | `motivation.requirement.bundle-import-records-its-source-revision`            | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.bundle-renames-re-import-as-updates`                  | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`     | `realizes`        | inbound   |
| intra-layer | `motivation.stakeholder.documentation-robotics-project`                       | `influence`       | inbound   |
| intra-layer | `motivation.stakeholder.house-project`                                        | `influence`       | inbound   |
| intra-layer | `motivation.stakeholder.ontology-owner-and-reviewer`                          | `influence`       | inbound   |
| intra-layer | `motivation.value.reviewer-time-goes-to-judgment-calls`                       | `associated-with` | inbound   |

### Packaged Desktop Application {#packaged-desktop-application}

**ID**: `motivation.goal.packaged-desktop-application`

**Type**: `goal`

Ship Context Studio as an installable Tauri desktop app that packages /ux and the local server, so a user runs it without ./dev.sh, a browser or a Python install. The app builds as an ad-hoc signed DMG on macOS on Apple silicon; Developer ID signing and notarization are not built.

#### Attributes

| Name          | Value                                                                                                                   |
| ------------- | ----------------------------------------------------------------------------------------------------------------------- |
| documentation | Planned. /app holds only the default Tauri v2 starter and is not wired to /ux; no code-layer elements exist for it yet. |
| priority      | high                                                                                                                    |

#### Relationships

| Type        | Related Element                                              | Predicate   | Direction |
| ----------- | ------------------------------------------------------------ | ----------- | --------- |
| inter-layer | `product.softwarecapability.desktop-application-packaging`   | `supports`  | inbound   |
| inter-layer | `technology.technologyservice.desktop-application-runtime`   | `realizes`  | inbound   |
| intra-layer | `motivation.constraint.python-and-nodejs-runtime-versions`   | `influence` | inbound   |
| intra-layer | `motivation.constraint.sqlite-only-persistence`              | `influence` | inbound   |
| intra-layer | `motivation.requirement.desktop-app-bundles-its-own-runtime` | `realizes`  | inbound   |
| intra-layer | `motivation.requirement.desktop-size-and-start-up-budget`    | `realizes`  | inbound   |
| intra-layer | `motivation.stakeholder.desktop-application-user`            | `influence` | inbound   |

### Safe Local-First Workspace {#safe-local-first-workspace}

**ID**: `motivation.goal.safe-local-first-workspace`

**Type**: `goal`

The single-user workspace stays safe on its workstation: nothing off the machine, no foreign web page and no agent can read or change it beyond what the owner allows.

#### Attributes

| Name     | Value |
| -------- | ----- |
| priority | high  |

#### Relationships

| Type        | Related Element                                                       | Predicate   | Direction |
| ----------- | --------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `product.softwarecapability.workspace-administration`                 | `supports`  | inbound   |
| inter-layer | `security.countermeasure.parameterized-queries-via-orm`               | `realizes`  | inbound   |
| inter-layer | `security.countermeasure.source-size-limit`                           | `realizes`  | inbound   |
| intra-layer | `motivation.driver.unauthenticated-local-workspace-api`               | `influence` | inbound   |
| intra-layer | `motivation.requirement.agent-file-sources-limited-to-allowed-roots`  | `realizes`  | inbound   |
| intra-layer | `motivation.requirement.dev-server-not-reachable-from-the-lan`        | `realizes`  | inbound   |
| intra-layer | `motivation.requirement.local-api-refuses-foreign-origins`            | `realizes`  | inbound   |
| intra-layer | `motivation.requirement.mcp-requires-a-bearer-token-on-loopback`      | `realizes`  | inbound   |
| intra-layer | `motivation.requirement.secrets-stay-in-the-configuration-file`       | `realizes`  | inbound   |
| intra-layer | `motivation.requirement.url-sources-refuse-private-network-addresses` | `realizes`  | inbound   |

### Trustworthy Extraction into Datasets {#trustworthy-extraction-into-datasets}

**ID**: `motivation.goal.trustworthy-extraction-into-datasets`

**Type**: `goal`

Turn documents into cited individuals and relationships, typed by one schema, good enough that review is mostly quick accepts.

#### Attributes

| Name     | Value |
| -------- | ----- |
| priority | high  |

#### Relationships

| Type        | Related Element                                                                    | Predicate   | Direction |
| ----------- | ---------------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `business.businessservice.source-extraction-service`                               | `realizes`  | inbound   |
| inter-layer | `product.softwarecapability.decision-models`                                       | `supports`  | inbound   |
| inter-layer | `product.softwarecapability.pipeline-configuration-and-selection`                  | `supports`  | inbound   |
| inter-layer | `product.softwarecapability.source-extraction`                                     | `supports`  | inbound   |
| intra-layer | `motivation.constraint.external-llm-provider-required`                             | `influence` | inbound   |
| intra-layer | `motivation.driver.review-is-the-normal-workflow`                                  | `influence` | inbound   |
| intra-layer | `motivation.goal.every-decision-becomes-data`                                      | `influence` | inbound   |
| intra-layer | `motivation.outcome.extraction-proposals-worth-a-reviewers-time`                   | `realizes`  | inbound   |
| intra-layer | `motivation.principle.keep-several-implementations-and-garden-them`                | `influence` | inbound   |
| intra-layer | `motivation.requirement.extracted-facts-cite-their-source`                         | `realizes`  | inbound   |
| intra-layer | `motivation.requirement.individuals-belong-to-one-dataset`                         | `realizes`  | inbound   |
| intra-layer | `motivation.requirement.relationships-limited-to-allowed-types`                    | `realizes`  | inbound   |
| intra-layer | `motivation.requirement.the-boilerplate-skip-reports-a-language-it-doesnt-support` | `realizes`  | inbound   |

### Knowledge as Infrastructure {#knowledge-as-infrastructure}

**ID**: `motivation.meaning.knowledge-as-infrastructure`

**Type**: `meaning`

A curated ontology that changes only by reviewed proposal is the shared context that people and agents both rely on: agents propose, people decide, the graph becomes everyone's context.

#### Relationships

| Type        | Related Element                                          | Predicate         | Direction |
| ----------- | -------------------------------------------------------- | ----------------- | --------- |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects` | `associated-with` | outbound  |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`  | `associated-with` | outbound  |
| intra-layer | `motivation.value.knowledge-reusability`                 | `associated-with` | outbound  |

### Agents Use the Curated Vocabulary {#agents-use-the-curated-vocabulary}

**ID**: `motivation.outcome.agents-use-the-curated-vocabulary`

**Type**: `outcome`

Agents answer with the model's class and relationship names and propose new ones instead of inventing them.

#### Attributes

| Name   | Value       |
| ------ | ----------- |
| status | in-progress |

#### Relationships

| Type        | Related Element                                            | Predicate         | Direction |
| ----------- | ---------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `product.userworkflow.connect-an-agent`                    | `delivers`        | inbound   |
| intra-layer | `motivation.stakeholder.agent-claude-code-and-in-app-chat` | `associated-with` | outbound  |
| intra-layer | `motivation.goal.agents-ground-on-the-curated-model`       | `realizes`        | outbound  |
| intra-layer | `motivation.value.knowledge-reusability`                   | `associated-with` | inbound   |

### Client Changes Land Without Hand-Edited Specs {#client-changes-land-without-hand-edited-specs}

**ID**: `motivation.outcome.client-changes-land-without-hand-edited-specs`

**Type**: `outcome`

Gate C: 221/221 DR ops accepted unchanged and landed from CS's export; House pulls its structure from CS bundles instead of hand-copying the schema.

#### Attributes

| Name   | Value    |
| ------ | -------- |
| status | achieved |

#### Relationships

| Type        | Related Element                                                                   | Predicate         | Direction |
| ----------- | --------------------------------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `business.businessprocess.client-round-trip`                                      | `realizes`        | inbound   |
| inter-layer | `business.businessservice.client-interchange-service`                             | `realizes`        | inbound   |
| inter-layer | `product.userworkflow.adjudicate-a-client-plan`                                   | `delivers`        | inbound   |
| intra-layer | `motivation.stakeholder.documentation-robotics-project`                           | `associated-with` | outbound  |
| intra-layer | `motivation.stakeholder.house-project`                                            | `associated-with` | outbound  |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects`                          | `realizes`        | outbound  |
| intra-layer | `motivation.requirement.one-unexportable-operation-never-blocks-a-dr-spec-export` | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.unlanded-lists-only-proposals-with-something-to-land`     | `realizes`        | inbound   |

### Curated Domain Ontology {#curated-domain-ontology}

**ID**: `motivation.outcome.curated-domain-ontology`

**Type**: `outcome`

Reviewed, versioned schemas and datasets for the client projects (the DR spec as the mirrored taxonomy dr_spec, House, CS's own DR model as dataset context-studio), every change traceable to a proposal, a decision and, for extracted facts, a source passage.

#### Attributes

| Name   | Value    |
| ------ | -------- |
| status | achieved |

#### Relationships

| Type        | Related Element                                          | Predicate         | Direction |
| ----------- | -------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `product.userworkflow.review-and-decide-a-proposal`      | `delivers`        | inbound   |
| intra-layer | `motivation.stakeholder.ontology-owner-and-reviewer`     | `associated-with` | outbound  |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects` | `realizes`        | outbound  |
| intra-layer | `motivation.value.reduced-manual-curation-effort`        | `associated-with` | inbound   |

### Every reason given in review is kept, judged and measured {#every-reason-given-in-review-is-kept-judged-and-measured}

**ID**: `motivation.outcome.every-reason-given-in-review-is-kept-judged-and-measured`

**Type**: `outcome`

The reasons people and agents give about a taxonomy (decision reasons, proposers' notes, advocates' concerns, what a subject-matter expert says in a conversation) become claims that are triaged, judged and closed by the proposal that fixes them, instead of ending with the proposal or conversation that prompted them.

#### Attributes

| Name   | Value   |
| ------ | ------- |
| status | planned |

#### Relationships

| Type        | Related Element                                                     | Predicate         | Direction |
| ----------- | ------------------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `business.businessprocess.triage-claims`                            | `realizes`        | inbound   |
| inter-layer | `product.userworkflow.review-and-decide-a-proposal`                 | `delivers`        | inbound   |
| intra-layer | `motivation.stakeholder.ontology-owner-and-reviewer`                | `associated-with` | outbound  |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects`            | `realizes`        | outbound  |
| intra-layer | `motivation.requirement.a-claim-never-loses-a-judgment`             | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment` | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.agent-claims-stay-apart-from-peoples`       | `realizes`        | inbound   |

### Extraction Proposals Worth a Reviewer's Time {#extraction-proposals-worth-a-reviewer-s-time}

**ID**: `motivation.outcome.extraction-proposals-worth-a-reviewers-time`

**Type**: `outcome`

Extraction proposals are good enough that a reviewer's time on them is well spent: most candidates are quick accepts. Judged by the reviewer, with no numeric target (owner decision 2026-11-19); the benchmark numbers in the extraction README are context, not the target.

#### Attributes

| Name   | Value       |
| ------ | ----------- |
| status | in-progress |

#### Relationships

| Type        | Related Element                                                              | Predicate         | Direction |
| ----------- | ---------------------------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `business.businessprocess.extract-a-source-into-a-dataset`                   | `realizes`        | inbound   |
| inter-layer | `product.userworkflow.check-benchmark-gold-workflow`                         | `delivers`        | inbound   |
| inter-layer | `product.userworkflow.extract-a-document-into-a-dataset`                     | `delivers`        | inbound   |
| intra-layer | `motivation.assessment.benchmark-gold-is-thin-and-mostly-model-made`         | `influence`       | inbound   |
| intra-layer | `motivation.assessment.relationship-extraction-is-unsolved`                  | `influence`       | inbound   |
| intra-layer | `motivation.assessment.splits-and-retypes-are-half-of-reviewer-changes`      | `influence`       | inbound   |
| intra-layer | `motivation.stakeholder.ontology-owner-and-reviewer`                         | `associated-with` | outbound  |
| intra-layer | `motivation.goal.trustworthy-extraction-into-datasets`                       | `realizes`        | outbound  |
| intra-layer | `motivation.requirement.pre-review-is-adopted-only-by-a-rule-set-in-advance` | `realizes`        | inbound   |

### Agents Propose and People Decide {#agents-propose-and-people-decide}

**ID**: `motivation.principle.agents-propose-and-people-decide`

**Type**: `principle`

Every agent, chat or pipeline write lands as a proposal with source, rationale, evidence and probability; only a per-taxonomy approval policy may auto-apply routine changes.

#### Attributes

| Name     | Value       |
| -------- | ----------- |
| category | operational |

#### Relationships

| Type        | Related Element                                                                              | Predicate         | Direction |
| ----------- | -------------------------------------------------------------------------------------------- | ----------------- | --------- |
| intra-layer | `motivation.meaning.knowledge-as-infrastructure`                                             | `associated-with` | inbound   |
| intra-layer | `motivation.goal.one-review-surface`                                                         | `influence`       | outbound  |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects`                                     | `influence`       | outbound  |
| intra-layer | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`                     | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.a-proposal-document-names-distinguish-from-classes-by-identifier`    | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.a-proposal-operation-never-drops-a-key-silently`                     | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.a-proposer-amends-its-open-proposal-in-place`                        | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.a-proposer-withdraws-its-open-proposal`                              | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.a-required-attribute-on-a-new-class-is-additive`                     | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.a-review-only-proposal-is-never-auto-applied`                        | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.advocates-advise-and-people-decide`                                  | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.an-agent-finds-a-predicate-by-name-or-definition`                    | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.an-agent-reads-a-classs-attribute-ids-without-the-whole-class`       | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.an-operation-without-a-probability-never-meets-the-probability-rule` | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.breaking-changes-never-auto-apply`                                   | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.every-applied-proposal-is-revertible`                                | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`                  | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.new-classes-can-distinguish-from-each-other-in-one-proposal`         | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.new-classes-can-name-each-other-in-one-proposal`                     | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.proposals-link-to-each-other-through-one-link-model`                 | `realizes`        | inbound   |
| intra-layer | `motivation.requirement.reversal-is-decided-like-any-proposal`                               | `realizes`        | inbound   |

### Clients Drive Proposals {#clients-drive-proposals}

**ID**: `motivation.principle.clients-drive-proposals`

**Type**: `principle`

CS adjudicates; it does not originate proposals or run its own reflections on a client's taxonomy (catch-up after a re-import excepted).

#### Attributes

| Name     | Value       |
| -------- | ----------- |
| category | integration |

#### Relationships

| Type        | Related Element                                                                           | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------------------------- | ----------- | --------- |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects`                                  | `influence` | outbound  |
| intra-layer | `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client` | `realizes`  | inbound   |

### Hexagonal Domain Purity {#hexagonal-domain-purity}

**ID**: `motivation.principle.hexagonal-domain-purity`

**Type**: `principle`

domain/ has no infrastructure imports; adapters implement the domain's ports (checked by scripts/check_domain_imports.py).

#### Attributes

| Name     | Value        |
| -------- | ------------ |
| category | architecture |

#### Relationships

| Type        | Related Element                                                                      | Predicate         | Direction |
| ----------- | ------------------------------------------------------------------------------------ | ----------------- | --------- |
| intra-layer | `motivation.constraint.no-backwards-compatibility-with-legacy-server`                | `influence`       | inbound   |
| intra-layer | `motivation.requirement.contexts-depend-on-each-other-only-through-public-contracts` | `realizes`        | inbound   |
| intra-layer | `motivation.stakeholder.platform-developer`                                          | `associated-with` | inbound   |

### Intent Travels with Every Call {#intent-travels-with-every-call}

**ID**: `motivation.principle.intent-travels-with-every-call`

**Type**: `principle`

Taxonomy vision and summary, scheme scope notes and class definitions go into every agent's and pipeline's context.

#### Attributes

| Name     | Value |
| -------- | ----- |
| category | data  |

#### Relationships

| Type        | Related Element                                      | Predicate   | Direction |
| ----------- | ---------------------------------------------------- | ----------- | --------- |
| intra-layer | `motivation.goal.agents-ground-on-the-curated-model` | `influence` | outbound  |

### Keep Several Implementations and Garden Them {#keep-several-implementations-and-garden-them}

**ID**: `motivation.principle.keep-several-implementations-and-garden-them`

**Type**: `principle`

Each pipeline type keeps several selectable implementations; the registry names the default; dead ones are removed rather than one winner kept.

#### Attributes

| Name     | Value       |
| -------- | ----------- |
| category | development |

#### Relationships

| Type        | Related Element                                        | Predicate         | Direction |
| ----------- | ------------------------------------------------------ | ----------------- | --------- |
| intra-layer | `motivation.goal.trustworthy-extraction-into-datasets` | `influence`       | outbound  |
| intra-layer | `motivation.requirement.one-way-to-select-a-pipeline`  | `realizes`        | inbound   |
| intra-layer | `motivation.stakeholder.platform-developer`            | `associated-with` | inbound   |

### One Tool Registry for Every Face {#one-tool-registry-for-every-face}

**ID**: `motivation.principle.one-tool-registry-for-every-face`

**Type**: `principle`

Chat tools and MCP tools come from one registry, so anything the chat can do an agent can do.

#### Attributes

| Name     | Value        |
| -------- | ------------ |
| category | architecture |

#### Relationships

| Type        | Related Element                                                                 | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------------------- | ----------- | --------- |
| intra-layer | `motivation.goal.agents-ground-on-the-curated-model`                            | `influence` | outbound  |
| intra-layer | `motivation.requirement.list-tools-honour-limit-up-to-their-documented-maximum` | `realizes`  | inbound   |

### Reliability and Simplicity First in Review {#reliability-and-simplicity-first-in-review}

**ID**: `motivation.principle.reliability-and-simplicity-first-in-review`

**Type**: `principle`

In the review surface, reliability and simplicity come before a single mechanism: revert stays two-path (exact in-place undo while unlanded, a reviewed reversal proposal once landed) rather than an inverse proposal for everything.

#### Attributes

| Name          | Value                           |
| ------------- | ------------------------------- |
| category      | operational                     |
| documentation | Owner decision 8 (19 Nov 2026). |

#### Relationships

| Type        | Related Element                                                             | Predicate   | Direction |
| ----------- | --------------------------------------------------------------------------- | ----------- | --------- |
| intra-layer | `motivation.goal.one-review-surface`                                        | `influence` | inbound   |
| intra-layer | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`         | `influence` | outbound  |
| intra-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal` | `influence` | outbound  |

### The Repo Releases and Context Studio Refines {#the-repo-releases-and-context-studio-refines}

**ID**: `motivation.principle.the-repo-releases-and-context-studio-refines`

**Type**: `principle`

Client specs ship from their own repos, gated by their own evals; CS keeps claims, decisions, gold, provenance and history.

#### Attributes

| Name     | Value       |
| -------- | ----------- |
| category | integration |

#### Relationships

| Type        | Related Element                                          | Predicate   | Direction |
| ----------- | -------------------------------------------------------- | ----------- | --------- |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects` | `influence` | outbound  |

### A claim never loses a judgment {#a-claim-never-loses-a-judgment}

**ID**: `motivation.requirement.a-claim-never-loses-a-judgment`

**Type**: `requirement`

#2028: a claim's verdicts are kept as a history (who, when, what) when a verdict is changed or cleared; a re-split of its note marks a claim it no longer produces superseded, pointing at the note's new split, instead of deleting it. Only a claim never triaged or judged may be deleted outright. Triage keeps only its latest answer, since it can be re-run.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                               | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationprocess.notes-to-claims-pipeline`                     | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.claim-service`                                | `satisfies` | inbound   |
| inter-layer | `business.businessprocess.triage-claims`                                      | `satisfies` | inbound   |
| inter-layer | `data-model.objectschema.claim-verdict`                                       | `satisfies` | inbound   |
| inter-layer | `data-store.collection.claim-verdicts`                                        | `satisfies` | inbound   |
| inter-layer | `product.feature.claim-history`                                               | `satisfies` | inbound   |
| inter-layer | `product.milestone.review-keeps-its-reasons-as-judged-claims`                 | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.a-forced-re-split-supersedes-judged-claims`           | `satisfies` | inbound   |
| intra-layer | `motivation.outcome.every-reason-given-in-review-is-kept-judged-and-measured` | `realizes`  | outbound  |

### A litmus test is kept only when measured reliable {#a-litmus-test-is-kept-only-when-measured-reliable}

**ID**: `motivation.requirement.a-litmus-test-is-kept-only-when-measured-reliable`

**Type**: `requirement`

A test's state is draft, kept or retired. A proposal can make a test draft or retired but never kept: kept is set by measuring the test against its examples with the configured decision model (85% agreement on at least 10 examples to start, #1994). A new test starts as a draft with no measurement.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                           | Predicate   | Direction |
| ----------- | --------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.measure-litmus-test`                       | `satisfies` | inbound   |
| inter-layer | `application.applicationprocess.litmus-drafting-pipeline` | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.litmus-measurement`       | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.litmus-service`           | `satisfies` | inbound   |

### A long text field is proposed as anchored edits {#a-long-text-field-is-proposed-as-anchored-edits}

**ID**: `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits`

**Type**: `requirement`

#1630: a client changes part of a description, a taxonomy vision or a class's standard_reference (#1944) by edits anchored on the existing text (insert after an anchor, replace an anchor, delete an anchor), applied in order, instead of resending the whole value. The proposal is refused if an anchor is missing or appears more than once. Adding one bullet to a 7,000-character vision takes one short edit. The propose_changes tool description names the fields that take anchored edits.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                                     | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.amend-proposal`                                                      | `satisfies`  | inbound   |
| inter-layer | `api.operation.create-proposal`                                                     | `satisfies`  | inbound   |
| inter-layer | `application.applicationfunction.anchored-text-edits`                               | `satisfies`  | inbound   |
| inter-layer | `application.applicationservice.proposal-service`                                   | `satisfies`  | inbound   |
| inter-layer | `data-model.objectschema.text-edit`                                                 | `satisfies`  | inbound   |
| inter-layer | `data-store.collection.proposal-operations`                                         | `satisfies`  | inbound   |
| inter-layer | `product.feature.proposal-queue-and-detail`                                         | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.an-anchored-edit-applies-to-the-current-text-or-goes-stale` | `aggregates` | outbound  |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`                             | `realizes`   | outbound  |

### A proposal document names distinguish_from classes by identifier {#a-proposal-document-names-distinguish-from-classes-by-identifier}

**ID**: `motivation.requirement.a-proposal-document-names-distinguish-from-classes-by-identifier`

**Type**: `requirement`

A proposal document's distinguish_from entries name classes by identifier, both ways, including a class the same document creates; two new classes name each other by a create, a create, and an update of the first naming the second.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                     | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationfunction.proposal-document-export`          | `satisfies` | inbound   |
| inter-layer | `application.applicationfunction.proposal-document-import`          | `satisfies` | inbound   |
| inter-layer | `product.milestone.agents-propose-spec-changes-without-workarounds` | `satisfies` | inbound   |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`             | `realizes`  | outbound  |

### A proposal is found and opened by its short id {#a-proposal-is-found-and-opened-by-its-short-id}

**ID**: `motivation.requirement.a-proposal-is-found-and-opened-by-its-short-id`

**Type**: `requirement`

#1800: a proposal is quoted by the first 8 characters of its id (its short id). The proposal list and the proposal header show it as a control that copies it; GET /api/proposals?q= finds a proposal by words in its title or rationale or by the start of its id (4 or more hex characters); /app/proposals/&lt;short id&gt; opens the one proposal whose id starts with it, lists them when several do, and says so when none does.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                         | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.list-proposals`                                          | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.change-proposal-repository`             | `satisfies` | inbound   |
| inter-layer | `data-model.objectschema.proposal-filter`                               | `satisfies` | inbound   |
| inter-layer | `navigation.route.proposal-detail-route`                                | `satisfies` | inbound   |
| inter-layer | `product.feature.proposal-queue-and-detail`                             | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.proposal-list-searches-and-copies-short-ids`    | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.short-id-route-opens-the-one-matching-proposal` | `satisfies` | inbound   |
| inter-layer | `ux.actioncomponent.proposal-short-id`                                  | `satisfies` | inbound   |
| inter-layer | `ux.view.proposals-view`                                                | `satisfies` | inbound   |
| intra-layer | `motivation.goal.one-review-surface`                                    | `realizes`  | outbound  |

### A proposal operation never drops a key silently {#a-proposal-operation-never-drops-a-key-silently}

**ID**: `motivation.requirement.a-proposal-operation-never-drops-a-key-silently`

**Type**: `requirement`

#1962: propose_changes and amend_proposal refuse an operation with a key they don't take (such as a mapping rule's position sent beside fields instead of in it), naming the keys and saying entity fields go in fields. A mapping_rule create with fields.position lands at that position among its kind's rules (element rules are first match wins), so a guarded rule can be placed ahead of an unguarded one in one proposal.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                         | Predicate   | Direction |
| ----------- | ------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationcomponent.proposal-chat-tools`  | `satisfies` | inbound   |
| intra-layer | `motivation.principle.agents-propose-and-people-decide` | `realizes`  | outbound  |

### A proposer amends its open proposal in place {#a-proposer-amends-its-open-proposal-in-place}

**ID**: `motivation.requirement.a-proposer-amends-its-open-proposal-in-place`

**Type**: `requirement`

#1624: on a proposal that is still open, one call replaces a pending operation's fields (by seq), adds operations, or removes pending operations, with the same validation, scope check and dry_run as propose_changes. Applied and rejected operations never change. A one-sentence change to one of nine operations takes one call and leaves one proposal.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                      | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.amend-proposal`                                       | `satisfies`  | inbound   |
| inter-layer | `application.applicationfunction.proposal-amendment`                 | `satisfies`  | inbound   |
| inter-layer | `application.applicationservice.proposal-service`                    | `satisfies`  | inbound   |
| inter-layer | `product.feature.proposal-queue-and-detail`                          | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.an-amended-operation-shows-what-it-replaced` | `aggregates` | outbound  |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`              | `realizes`   | outbound  |

### A proposer withdraws its open proposal {#a-proposer-withdraws-its-open-proposal}

**ID**: `motivation.requirement.a-proposer-withdraws-its-open-proposal`

**Type**: `requirement`

#1624: a proposer withdraws an open proposal it no longer stands behind, optionally naming the proposal that supersedes it (a supersedes link). Withdrawing undoes it whole (owner, 2026-11-24): what it applied is rolled back as a revert does, its undecided operations become withdrawn (not a reviewer's decision, so not gold), and the proposal ends withdrawn, never half-applied. If the rollback conflicts with later changes, the withdraw is refused (409) naming what blocks it, as revert is. propose_changes can name the proposals a new one supersedes, which withdraws them in the same call.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                              | Predicate    | Direction |
| ----------- | ---------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.withdraw-proposal`                                            | `satisfies`  | inbound   |
| inter-layer | `application.applicationfunction.proposal-withdrawal`                        | `satisfies`  | inbound   |
| inter-layer | `application.applicationservice.proposal-service`                            | `satisfies`  | inbound   |
| inter-layer | `product.feature.proposal-queue-and-detail`                                  | `satisfies`  | inbound   |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`                      | `realizes`   | outbound  |
| intra-layer | `motivation.requirement.proposals-link-to-each-other-through-one-link-model` | `aggregates` | inbound   |

### A required attribute on a new class is additive {#a-required-attribute-on-a-new-class-is-additive}

**ID**: `motivation.requirement.a-required-attribute-on-a-new-class-is-additive`

**Type**: `requirement`

#1944: an attribute create with is_required true is breaking because every existing element of its owner lacks the value; when its owner (class_id or property_id) is a "$ref" to a create in the same proposal, nothing of that owner exists yet, so the create is scored additive. A claimed scope can still make it stricter.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                     | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.proposal-service`                   | `satisfies` | inbound   |
| inter-layer | `product.milestone.agents-propose-spec-changes-without-workarounds` | `satisfies` | inbound   |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`             | `realizes`  | outbound  |

### A review-only proposal is never auto-applied {#a-review-only-proposal-is-never-auto-applied}

**ID**: `motivation.requirement.a-review-only-proposal-is-never-auto-applied`

**Type**: `requirement`

#1628: a proposal created with review_only is left whole for a person to decide, whatever the taxonomy's approval policy says. Benchmark gold checks set it.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                         | Predicate   | Direction |
| ----------- | ------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.proposal-service`       | `satisfies` | inbound   |
| inter-layer | `product.feature.approval-policy`                       | `satisfies` | inbound   |
| intra-layer | `motivation.principle.agents-propose-and-people-decide` | `realizes`  | outbound  |

### A reviewer's why is proposed, never applied at once {#a-reviewer-s-why-is-proposed-never-applied-at-once}

**ID**: `motivation.requirement.a-reviewers-why-is-proposed-never-applied-at-once`

**Type**: `requirement`

A why captured in review becomes a proposal a person decides, whatever the taxonomy's approval policy allows, and it never retypes or decides the element it is about: in v1 litmus tests advise only.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                     | Predicate   | Direction |
| ----------- | --------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.review-why-service` | `satisfies` | inbound   |

### A verdict on a claim is a person's judgment {#a-verdict-on-a-claim-is-a-person-s-judgment}

**ID**: `motivation.requirement.a-verdict-on-a-claim-is-a-persons-judgment`

**Type**: `requirement`

#2021, #2023: a verdict names the person who gave it (adjudicated_by required, by name). An agent records a verdict only as a person stated it in the conversation, never its own; its own observations are claims with note source agent. Claims split from Austin's own decision reasons are not judged automatically: they wait on the Claims page for a one-click agree (decided by Austin 2026-12-05).

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                               | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.agree-with-claim`                                              | `satisfies` | inbound   |
| inter-layer | `application.applicationcomponent.claim-chat-tools`                           | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.claim-service`                                | `satisfies` | inbound   |
| inter-layer | `business.businessprocess.triage-claims`                                      | `satisfies` | inbound   |
| inter-layer | `product.feature.claims-from-conversations`                                   | `satisfies` | inbound   |
| inter-layer | `product.feature.proposal-review-splits-its-reasons-into-claims`              | `satisfies` | inbound   |
| inter-layer | `product.milestone.review-keeps-its-reasons-as-judged-claims`                 | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.sme-judgment-over-mcp-lands-on-the-existing-claim`    | `satisfies` | inbound   |
| inter-layer | `ux.actioncomponent.agree-with-my-reason`                                     | `satisfies` | inbound   |
| intra-layer | `motivation.outcome.every-reason-given-in-review-is-kept-judged-and-measured` | `realizes`  | outbound  |

### Advocates advise and people decide {#advocates-advise-and-people-decide}

**ID**: `motivation.requirement.advocates-advise-and-people-decide`

**Type**: `requirement`

An advocate's opinion changes nothing: it is not a decision, the approval policy does not read it (decided 2026-11-29: not in v1), and only a person accepts or rejects an operation. Agents read opinions to amend their proposals. The panel runs only when asked.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                           | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationprocess.advocate-review-pipeline`                 | `satisfies`  | inbound   |
| inter-layer | `product.feature.advocates-page`                                          | `satisfies`  | inbound   |
| inter-layer | `ux.view.advocates-view`                                                  | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.an-advocate-can-state-its-bar-for-oppose`         | `aggregates` | outbound  |
| intra-layer | `motivation.requirement.an-opinion-goes-stale-when-its-operation-changes` | `aggregates` | outbound  |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`                   | `realizes`   | outbound  |
| intra-layer | `motivation.requirement.starter-advocates-ship-as-demo-data`              | `aggregates` | inbound   |

### Agent claims stay apart from people's {#agent-claims-stay-apart-from-people-s}

**ID**: `motivation.requirement.agent-claims-stay-apart-from-peoples`

**Type**: `requirement`

#2024: a claim from an agent (an advocate and its persona version, or a client such as Claude Code) carries note source agent and names the agent, so agent concerns never mix with human ones in gold and measures, and any measure can include or exclude them.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                               | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationfunction.advocate-hit-rate`                           | `satisfies` | inbound   |
| inter-layer | `application.applicationprocess.notes-to-claims-pipeline`                     | `satisfies` | inbound   |
| inter-layer | `data-model.objectschema.claim-note`                                          | `satisfies` | inbound   |
| inter-layer | `product.feature.advocate-concerns-become-claims`                             | `satisfies` | inbound   |
| inter-layer | `product.feature.advocate-hit-rate`                                           | `satisfies` | inbound   |
| inter-layer | `product.milestone.review-keeps-its-reasons-as-judged-claims`                 | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.advocate-concerns-split-into-agent-claims`            | `satisfies` | inbound   |
| intra-layer | `motivation.outcome.every-reason-given-in-review-is-kept-judged-and-measured` | `realizes`  | outbound  |

### Agent File Sources Limited to Allowed Roots {#agent-file-sources-limited-to-allowed-roots}

**ID**: `motivation.requirement.agent-file-sources-limited-to-allowed-roots`

**Type**: `requirement`

An agent may add a local file as a source only from under the configured absolute sources.allowed_roots (empty by default).

#### Attributes

| Name            | Value          |
| --------------- | -------------- |
| priority        | high           |
| requirementType | non-functional |

#### Relationships

| Type        | Related Element                                 | Predicate   | Direction |
| ----------- | ----------------------------------------------- | ----------- | --------- |
| inter-layer | `security.countermeasure.source-path-allowlist` | `satisfies` | inbound   |
| intra-layer | `motivation.goal.safe-local-first-workspace`    | `realizes`  | outbound  |

### An advocate can state its bar for oppose {#an-advocate-can-state-its-bar-for-oppose}

**ID**: `motivation.requirement.an-advocate-can-state-its-bar-for-oppose`

**Type**: `requirement`

An advocate's persona may carry a stated bar: in its own words, when it should oppose an operation and when a doubt is only a concern. Optional; with no bar the advocate is briefed exactly as before. The starter advocates ship with no bar (decided 2026-12-04): bars are set from experience with real proposals, not by hypothesis. Measured need: documentation/extraction/experiments/2026-12-03-advocate-opinions.md (oppose precise but rare).

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                             | Predicate    | Direction |
| ----------- | ----------------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationprocess.advocate-review-pipeline`   | `satisfies`  | inbound   |
| inter-layer | `product.feature.advocates-page`                            | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.advocates-advise-and-people-decide` | `aggregates` | inbound   |

### An agent finds a predicate by name or definition {#an-agent-finds-a-predicate-by-name-or-definition}

**ID**: `motivation.requirement.an-agent-finds-a-predicate-by-name-or-definition`

**Type**: `requirement`

list_predicates takes an optional query, matched case-insensitively against each predicate's identifier, title and description, so an agent checks whether a taxonomy has a relation verb without paging its whole predicate catalog (#1979).

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                     | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationcomponent.ontology-chat-tools`              | `satisfies` | inbound   |
| inter-layer | `product.milestone.agents-propose-spec-changes-without-workarounds` | `satisfies` | inbound   |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`             | `realizes`  | outbound  |

### An agent reads a class's attribute ids without the whole class {#an-agent-reads-a-class-s-attribute-ids-without-the-whole-class}

**ID**: `motivation.requirement.an-agent-reads-a-classs-attribute-ids-without-the-whole-class`

**Type**: `requirement`

#1945: get_entity with attributes_only on a class returns only its id, title, attribute definitions (with their ids) and attribute count, so an agent updating or deleting an attribute doesn't pay for the whole class; any other kind is refused.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                         | Predicate   | Direction |
| ----------- | ------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationcomponent.ontology-chat-tools`  | `satisfies` | inbound   |
| intra-layer | `motivation.principle.agents-propose-and-people-decide` | `realizes`  | outbound  |

### An amended operation shows what it replaced {#an-amended-operation-shows-what-it-replaced}

**ID**: `motivation.requirement.an-amended-operation-shows-what-it-replaced`

**Type**: `requirement`

#1624: an operation amended after it was proposed says when (amended_at) and keeps each earlier version of its fields (amendments), so a reviewer who already read it knows to read it again and can see what changed. get_proposal and the review page show it.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                       | Predicate    | Direction |
| ----------- | --------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationfunction.proposal-amendment`                  | `satisfies`  | inbound   |
| inter-layer | `data-model.objectschema.operation-amendment`                         | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.a-proposer-amends-its-open-proposal-in-place` | `aggregates` | inbound   |

### An anchored edit applies to the current text or goes stale {#an-anchored-edit-applies-to-the-current-text-or-goes-stale}

**ID**: `motivation.requirement.an-anchored-edit-applies-to-the-current-text-or-goes-stale`

**Type**: `requirement`

#1630: at accept, an operation's edits are applied again to the field's text as it is then, so another change made since the proposal is kept. If an anchor no longer matches, the operation is stale (with the anchor named) instead of overwriting the text. No lost update.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                          | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------------ | ------------ | --------- |
| inter-layer | `api.operation.apply-proposal`                                           | `satisfies`  | inbound   |
| inter-layer | `application.applicationfunction.anchored-text-edits`                    | `satisfies`  | inbound   |
| inter-layer | `application.applicationservice.proposal-service`                        | `satisfies`  | inbound   |
| inter-layer | `product.feature.proposal-review-page`                                   | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.a-long-text-field-is-proposed-as-anchored-edits` | `aggregates` | inbound   |

### An operation without a probability never meets the probability rule {#an-operation-without-a-probability-never-meets-the-probability-rule}

**ID**: `motivation.requirement.an-operation-without-a-probability-never-meets-the-probability-rule`

**Type**: `requirement`

#1628: an operation that states no probability never satisfies a policy's min_probability (0 included), so it never auto-applies under a policy; a bundle import's operations stay exempt (the project's own released source).

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                          | Predicate   | Direction |
| ----------- | -------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.approval-policy-service` | `satisfies` | inbound   |
| inter-layer | `product.feature.approval-policy`                        | `satisfies` | inbound   |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`  | `realizes`  | outbound  |

### An opinion goes stale when its operation changes {#an-opinion-goes-stale-when-its-operation-changes}

**ID**: `motivation.requirement.an-opinion-goes-stale-when-its-operation-changes`

**Type**: `requirement`

An opinion records the operation as it was when given (its amended_at; for an opinion on the whole proposal, a digest of its operations) and the advocate's version. Once the operation is amended or withdrawn, the proposal's operations change, or the advocate's persona is edited, the opinion shows as stale with the reason; it is kept, never deleted. Staleness is worked out on read, never stored.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                             | Predicate    | Direction |
| ----------- | ----------------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationservice.advocate-service`           | `satisfies`  | inbound   |
| inter-layer | `data-model.objectschema.advocate-opinion`                  | `satisfies`  | inbound   |
| inter-layer | `product.feature.advocate-opinions-in-review`               | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.advocates-advise-and-people-decide` | `aggregates` | inbound   |

### Breaking Changes Never Auto-Apply {#breaking-changes-never-auto-apply}

**ID**: `motivation.requirement.breaking-changes-never-auto-apply`

**Type**: `requirement`

Breaking operations (deletes included), taxonomy creates, vision edits and extraction operations without a source passage are never applied by an approval policy.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | critical   |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                              | Predicate   | Direction |
| ----------- | ------------------------------------------------------------ | ----------- | --------- |
| inter-layer | `api.operation.set-approval-policy`                          | `satisfies` | inbound   |
| inter-layer | `application.applicationfunction.in-use-inspection`          | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.approval-policy-service`     | `satisfies` | inbound   |
| inter-layer | `business.businessservice.proposal-adjudication-service`     | `satisfies` | inbound   |
| inter-layer | `data-store.collection.approval-policies`                    | `satisfies` | inbound   |
| inter-layer | `product.feature.approval-policy`                            | `satisfies` | inbound   |
| inter-layer | `product.softwarecapability.proposal-review-and-apply`       | `satisfies` | inbound   |
| inter-layer | `security.countermeasure.human-review-gate-for-agent-writes` | `satisfies` | inbound   |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`      | `realizes`  | outbound  |

### Bulk Decisions on Every Proposal Except Gold Checks {#bulk-decisions-on-every-proposal-except-gold-checks}

**ID**: `motivation.requirement.bulk-decisions-on-every-proposal-except-gold-checks`

**Type**: `requirement`

Select ▾ (all ready · at threshold · all awaiting) and the bulk bar (Accept N ready, Reject all with one reason code) are available on every proposal, extractions included; gold checks hide them and mark checked rows correct one verdict each instead (see Gold Checks Mark Selected Rows One Verdict Each).

#### Attributes

| Name            | Value             |
| --------------- | ----------------- |
| documentation   | Owner decision 3. |
| priority        | medium            |
| requirementType | functional        |

#### Relationships

| Type        | Related Element                                        | Predicate   | Direction |
| ----------- | ------------------------------------------------------ | ----------- | --------- |
| inter-layer | `product.feature.proposal-review-page`                 | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.bulk-is-hidden-on-gold-checks` | `satisfies` | inbound   |
| inter-layer | `ux.actioncomponent.bulk-select`                       | `satisfies` | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                         | `satisfies` | inbound   |
| intra-layer | `motivation.goal.one-review-surface`                   | `realizes`  | outbound  |

### Bundle Import Records Its Source Revision {#bundle-import-records-its-source-revision}

**ID**: `motivation.requirement.bundle-import-records-its-source-revision`

**Type**: `requirement`

#1893: a bundle may name the source revision it was made from (top-level revision: repo, commit, version); the import proposal, dry runs included, records it as its source revision. Exports carry none.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                          | Predicate   | Direction |
| ----------- | -------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.import-bundle`                            | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.bundle-import-service`   | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.proposal-service`        | `satisfies` | inbound   |
| inter-layer | `business.businessservice.client-interchange-service`    | `satisfies` | inbound   |
| inter-layer | `data-store.collection.proposals-table`                  | `satisfies` | inbound   |
| inter-layer | `product.softwarecapability.client-interchange`          | `satisfies` | inbound   |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects` | `realizes`  | outbound  |

### Bundle Renames Re-import as Updates {#bundle-renames-re-import-as-updates}

**ID**: `motivation.requirement.bundle-renames-re-import-as-updates`

**Type**: `requirement`

#1893: a bundle v3 class, attribute (class or edge), relationship type or predicate may list its previous_identifiers; planning matches on the current identifier first, then on a previous one in the same scope, and plans an update that sets the new identifier (and a move for a class in another scheme) instead of a delete and a create, so the entity keeps its individuals, attributes, relationships and stored values. A previous identifier that matches more than one entity, or is another entry's current identifier, refuses the bundle. Context Studio stores no previous identifiers, so exports list none.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                          | Predicate   | Direction |
| ----------- | -------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.import-bundle`                            | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.bundle-export-service`   | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.bundle-import-service`   | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.ontology-service`        | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.proposal-service`        | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.revert-service`          | `satisfies` | inbound   |
| inter-layer | `business.businessservice.client-interchange-service`    | `satisfies` | inbound   |
| inter-layer | `data-store.collection.attribute-definitions`            | `satisfies` | inbound   |
| inter-layer | `product.feature.export-bundle`                          | `satisfies` | inbound   |
| inter-layer | `product.softwarecapability.client-interchange`          | `satisfies` | inbound   |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects` | `realizes`  | outbound  |

### Contexts depend on each other only through public contracts {#contexts-depend-on-each-other-only-through-public-contracts}

**ID**: `motivation.requirement.contexts-depend-on-each-other-only-through-public-contracts`

**Type**: `requirement`

A bounded context may depend on another context's ports, entities, value objects, exceptions, public functions and the public methods of its application service, which is injected at the composition root and never constructed. It never touches another context's adapters or private (_) members, and never shares state through ambient globals. scripts/check_domain_imports.py checks it (#1633).

#### Attributes

| Name            | Value          |
| --------------- | -------------- |
| priority        | high           |
| requirementType | non-functional |

#### Relationships

| Type        | Related Element                                       | Predicate   | Direction |
| ----------- | ----------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationfunction.domain-import-check` | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.extraction-service`   | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.import-run-service`   | `satisfies` | inbound   |
| inter-layer | `data-model.objectschema.operation-draft`             | `satisfies` | inbound   |
| intra-layer | `motivation.principle.hexagonal-domain-purity`        | `realizes`  | outbound  |

### Desktop App Bundles Its Own Runtime {#desktop-app-bundles-its-own-runtime}

**ID**: `motivation.requirement.desktop-app-bundles-its-own-runtime`

**Type**: `requirement`

The desktop app carries its own Python, server, UI and embedding model, so a user installs no Python, packages or model; the bundled server starts offline from them and a build of the payload is checked by running it (#1722).

#### Attributes

| Name            | Value          |
| --------------- | -------------- |
| priority        | high           |
| requirementType | non-functional |

#### Relationships

| Type        | Related Element                                      | Predicate   | Direction |
| ----------- | ---------------------------------------------------- | ----------- | --------- |
| inter-layer | `product.feature.installable-desktop-app`            | `satisfies` | inbound   |
| inter-layer | `technology.artifact.desktop-runtime-payload`        | `satisfies` | inbound   |
| inter-layer | `technology.technologyprocess.build-desktop-payload` | `satisfies` | inbound   |
| inter-layer | `technology.technologyprocess.build-desktop-release` | `satisfies` | inbound   |
| intra-layer | `motivation.goal.packaged-desktop-application`       | `realizes`  | outbound  |

### Desktop Size Practice and Start-up Time {#desktop-size-practice-and-start-up-time}

**ID**: `motivation.requirement.desktop-size-and-start-up-budget`

**Type**: `requirement`

There is no size limit. On each release, watch the app size and the download (DMG) size, and look for unused dependencies and files that can be removed; the main known saving is dropping PyTorch (#1880). The UI is usable within 10 s of a warm start (#1721). The first launch after install is allowed longer for Gatekeeper's first scan, migrations and the first reindex.

#### Attributes

| Name            | Value          |
| --------------- | -------------- |
| priority        | high           |
| requirementType | non-functional |

#### Relationships

| Type        | Related Element                                            | Predicate    | Direction |
| ----------- | ---------------------------------------------------------- | ------------ | --------- |
| inter-layer | `technology.technologyprocess.build-desktop-release`       | `satisfies`  | inbound   |
| inter-layer | `technology.technologyservice.desktop-application-runtime` | `satisfies`  | inbound   |
| intra-layer | `motivation.constraint.mac-os-on-apple-silicon-first`      | `constrains` | inbound   |
| intra-layer | `motivation.goal.packaged-desktop-application`             | `realizes`   | outbound  |

### Dev Server Not Reachable from the LAN {#dev-server-not-reachable-from-the-lan}

**ID**: `motivation.requirement.dev-server-not-reachable-from-the-lan`

**Type**: `requirement`

The Vite dev server must not expose /api (including the endpoint that returns the MCP token) to other machines on the network. Met by binding to loopback (#1655).

#### Attributes

| Name            | Value                                                                            |
| --------------- | -------------------------------------------------------------------------------- |
| documentation   | To fix: tinkermonkey/context-studio#1655 (LAN exposure via the Vite dev server). |
| priority        | high                                                                             |
| requirementType | non-functional                                                                   |

#### Relationships

| Type        | Related Element                                                                                    | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `security.countermeasure.vite-dev-server-loopback-binding`                                         | `satisfies`  | inbound   |
| inter-layer | `testing.testcasesketch.vite-config-does-not-open-the-dev-server-or-preview-to-the-network-mode-s` | `satisfies`  | inbound   |
| intra-layer | `motivation.assessment.security-posture-assessment`                                                | `influence`  | inbound   |
| intra-layer | `motivation.constraint.loopback-only-deployment`                                                   | `constrains` | inbound   |
| intra-layer | `motivation.goal.safe-local-first-workspace`                                                       | `realizes`   | outbound  |

### Every Applied Proposal Is Revertible {#every-applied-proposal-is-revertible}

**ID**: `motivation.requirement.every-applied-proposal-is-revertible`

**Type**: `requirement`

An applied proposal can be undone. While unlanded it reverts in place in one transaction, with conflicts and any later edits it would overwrite shown before anything is undone; once landed it is undone by a reversal proposal that is reviewed, applied and landed like any other.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                             | Predicate    | Direction |
| ----------- | --------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.revert-proposal`                                             | `satisfies`  | inbound   |
| inter-layer | `application.applicationservice.change-record-port`                         | `satisfies`  | inbound   |
| inter-layer | `application.applicationservice.revert-service`                             | `satisfies`  | inbound   |
| inter-layer | `business.businessservice.proposal-adjudication-service`                    | `satisfies`  | inbound   |
| inter-layer | `data-store.collection.change-events`                                       | `satisfies`  | inbound   |
| inter-layer | `product.feature.proposal-queue-and-detail`                                 | `satisfies`  | inbound   |
| inter-layer | `product.softwarecapability.proposal-review-and-apply`                      | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.in-place-revert-warns-of-overwritten-edits`         | `aggregates` | outbound  |
| intra-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal` | `aggregates` | outbound  |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`                     | `realizes`   | outbound  |

### Extracted Facts Cite Their Source {#extracted-facts-cite-their-source}

**ID**: `motivation.requirement.extracted-facts-cite-their-source`

**Type**: `requirement`

Each extracted individual and relationship keeps source, page and quote; citations survive source removal.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                            | Predicate         | Direction |
| ----------- | ---------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `api.operation.get-class-sources`                          | `satisfies`       | inbound   |
| inter-layer | `api.operation.get-individual-sources`                     | `satisfies`       | inbound   |
| inter-layer | `application.applicationservice.source-extraction-service` | `satisfies`       | inbound   |
| inter-layer | `application.applicationservice.source-file-store`         | `satisfies`       | inbound   |
| inter-layer | `business.businessservice.source-extraction-service`       | `satisfies`       | inbound   |
| inter-layer | `data-store.collection.entity-sources`                     | `satisfies`       | inbound   |
| inter-layer | `product.feature.source-citations-on-entity-pages`         | `satisfies`       | inbound   |
| inter-layer | `product.softwarecapability.source-extraction`             | `satisfies`       | inbound   |
| intra-layer | `motivation.goal.trustworthy-extraction-into-datasets`     | `realizes`        | outbound  |
| intra-layer | `motivation.value.every-fact-is-traceable`                 | `associated-with` | inbound   |

### Focus by Folding Panes to Rails {#focus-by-folding-panes-to-rails}

**ID**: `motivation.requirement.focus-by-folding-panes-to-rails`

**Type**: `requirement`

Either left pane (source or list) folds to a 40 px rail showing a map of its items, the selection notch, its name and key; \[ and \] fold and expand; J/K, A/X and Show in source keep working while folded; one rail at a time; the list never folds without source text; the choice is remembered per viewer.

#### Attributes

| Name            | Value                        |
| --------------- | ---------------------------- |
| documentation   | Owner decision 5 (board A2). |
| priority        | medium                       |
| requirementType | functional                   |

#### Relationships

| Type        | Related Element                                              | Predicate   | Direction |
| ----------- | ------------------------------------------------------------ | ----------- | --------- |
| inter-layer | `product.feature.proposal-review-page`                       | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.folded-list-keeps-jk-and-ax-working` | `satisfies` | inbound   |
| inter-layer | `ux.librarycomponent.pane-rail`                              | `satisfies` | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                               | `satisfies` | inbound   |
| intra-layer | `motivation.goal.one-review-surface`                         | `realizes`  | outbound  |

### Gold Checks Mark Selected Rows One Verdict Each {#gold-checks-mark-selected-rows-one-verdict-each}

**ID**: `motivation.requirement.gold-checks-mark-selected-rows-one-verdict-each`

**Type**: `requirement`

On a gold check, rows can be checked and marked correct together; each is accepted on its own apply with its own review time and gold notes, the same record a click on each would write. Select ▾ and bulk reject stay off on gold checks.

#### Attributes

| Name            | Value                     |
| --------------- | ------------------------- |
| documentation   | #1978 (owner, 2026-12-04) |
| priority        | medium                    |
| requirementType | functional                |

#### Relationships

| Type        | Related Element                                                | Predicate   | Direction |
| ----------- | -------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `product.feature.gold-mode`                                    | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.gold-marking-writes-one-apply-per-row` | `satisfies` | inbound   |
| inter-layer | `ux.actioncomponent.gold-mark-correct`                         | `satisfies` | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                                 | `satisfies` | inbound   |
| intra-layer | `motivation.goal.one-review-surface`                           | `realizes`  | outbound  |

### In-Place Revert Warns of Overwritten Edits {#in-place-revert-warns-of-overwritten-edits}

**ID**: `motivation.requirement.in-place-revert-warns-of-overwritten-edits`

**Type**: `requirement`

Reverting an unlanded proposal in place first lists every field edited since the apply that the revert would overwrite (current value differs from the change event's new_state) and shows them in the confirm dialog.

#### Attributes

| Name            | Value                                                                               |
| --------------- | ----------------------------------------------------------------------------------- |
| documentation   | Owner decision 2; closes the silent-overwrite gap in RevertService._inverse_update. |
| priority        | high                                                                                |
| requirementType | functional                                                                          |

#### Relationships

| Type        | Related Element                                                   | Predicate    | Direction |
| ----------- | ----------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.preview-revert`                                    | `satisfies`  | inbound   |
| inter-layer | `application.applicationfunction.revert-preview`                  | `satisfies`  | inbound   |
| inter-layer | `application.applicationservice.revert-service`                   | `satisfies`  | inbound   |
| inter-layer | `product.feature.proposal-queue-and-detail`                       | `satisfies`  | inbound   |
| inter-layer | `testing.testcasesketch.revert-preview-lists-a-later-edit`        | `satisfies`  | inbound   |
| inter-layer | `ux.view.revert-proposal-dialog`                                  | `satisfies`  | inbound   |
| intra-layer | `motivation.principle.reliability-and-simplicity-first-in-review` | `influence`  | inbound   |
| intra-layer | `motivation.requirement.every-applied-proposal-is-revertible`     | `aggregates` | inbound   |
| intra-layer | `motivation.goal.one-review-surface`                              | `realizes`   | outbound  |

### Individuals Belong to One Dataset {#individuals-belong-to-one-dataset}

**ID**: `motivation.requirement.individuals-belong-to-one-dataset`

**Type**: `requirement`

Every individual belongs to one dataset of one taxonomy; cross-dataset edges are refused.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                               | Predicate   | Direction |
| ----------- | ------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationfunction.individual-extraction-apply` | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.ontology-service`             | `satisfies` | inbound   |
| inter-layer | `business.businessprocess.extract-a-source-into-a-dataset`    | `satisfies` | inbound   |
| inter-layer | `data-store.collection.datasets`                              | `satisfies` | inbound   |
| inter-layer | `data-store.validationrule.uk-dataset-taxonomy-identifier`    | `satisfies` | inbound   |
| inter-layer | `product.feature.dataset-selector`                            | `satisfies` | inbound   |
| inter-layer | `product.feature.schema-and-data-pages`                       | `satisfies` | inbound   |
| inter-layer | `product.feature.sources-page-and-extract-flow`               | `satisfies` | inbound   |
| inter-layer | `product.softwarecapability.schema-and-data-curation`         | `satisfies` | inbound   |
| intra-layer | `motivation.goal.trustworthy-extraction-into-datasets`        | `realizes`  | outbound  |

### Landed Proposals Are Undone by a Reversal Proposal {#landed-proposals-are-undone-by-a-reversal-proposal}

**ID**: `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal`

**Type**: `requirement`

A landed proposal cannot be reverted in place; the Revert control offers 'Propose the reversal…', which explains why and creates a new proposal from the run's change events. Only one open reversal per proposal; the two proposals link each other (reverses / reversed_by) through #1624's proposal-link model.

#### Attributes

| Name            | Value                    |
| --------------- | ------------------------ |
| documentation   | Owner decisions 2 and 4. |
| priority        | high                     |
| requirementType | functional               |

#### Relationships

| Type        | Related Element                                                            | Predicate    | Direction |
| ----------- | -------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.propose-reversal`                                           | `satisfies`  | inbound   |
| inter-layer | `application.applicationfunction.reversal-planning`                        | `satisfies`  | inbound   |
| inter-layer | `application.applicationservice.proposal-service`                          | `satisfies`  | inbound   |
| inter-layer | `business.businessservice.proposal-adjudication-service`                   | `satisfies`  | inbound   |
| inter-layer | `data-store.collection.proposals-table`                                    | `satisfies`  | inbound   |
| inter-layer | `product.feature.reversal-proposals`                                       | `satisfies`  | inbound   |
| inter-layer | `product.softwarecapability.proposal-review-and-apply`                     | `satisfies`  | inbound   |
| inter-layer | `testing.testcasesketch.a-second-open-reversal-is-refused`                 | `satisfies`  | inbound   |
| inter-layer | `testing.testcasesketch.landed-proposal-offers-the-reversal`               | `satisfies`  | inbound   |
| inter-layer | `ux.actioncomponent.revert-control`                                        | `satisfies`  | inbound   |
| inter-layer | `ux.view.propose-reversal-dialog`                                          | `satisfies`  | inbound   |
| intra-layer | `motivation.principle.reliability-and-simplicity-first-in-review`          | `influence`  | inbound   |
| intra-layer | `motivation.requirement.every-applied-proposal-is-revertible`              | `aggregates` | inbound   |
| intra-layer | `motivation.requirement.reversal-is-decided-like-any-proposal`             | `aggregates` | outbound  |
| intra-layer | `motivation.requirement.reversal-restores-deleted-entities-with-their-ids` | `aggregates` | outbound  |
| intra-layer | `motivation.requirement.reversed-proposal-status`                          | `aggregates` | outbound  |
| intra-layer | `motivation.goal.one-review-surface`                                       | `realizes`   | outbound  |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`                    | `realizes`   | outbound  |

### List tools honour limit up to their documented maximum {#list-tools-honour-limit-up-to-their-documented-maximum}

**ID**: `motivation.requirement.list-tools-honour-limit-up-to-their-documented-maximum`

**Type**: `requirement`

#1945: an MCP list tool asked for up to its maximum (50) items of normal size returns them all; the size cap that cuts a list stays only as a safety net for unusually large items, and says so when it cuts.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                         | Predicate   | Direction |
| ----------- | ------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationcomponent.ontology-chat-tools`  | `satisfies` | inbound   |
| intra-layer | `motivation.principle.one-tool-registry-for-every-face` | `realizes`  | outbound  |

### Litmus tests advise extraction and never retype {#litmus-tests-advise-extraction-and-never-retype}

**ID**: `motivation.requirement.litmus-tests-advise-extraction-and-never-retype`

**Type**: `requirement`

When extraction types an individual, the kept litmus tests on its class and that class's siblings are asked against its passage, and their answers are shown to the reviewer with any class they point to. A test that contrasts two classes points somewhere only for an individual typed into one of them. The answers never change the class the extraction proposed: the reviewer (or an advocate) decides.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                | Predicate   | Direction |
| ----------- | ---------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.litmus-advice` | `satisfies` | inbound   |

### Litmus tests change only through proposals {#litmus-tests-change-only-through-proposals}

**ID**: `motivation.requirement.litmus-tests-change-only-through-proposals`

**Type**: `requirement`

Litmus tests, their attachments and examples are created, changed and deleted only by applying change proposal operations (kinds litmus_test, litmus_attachment, litmus_example) on the test's taxonomy, under its approval policy; each change is recorded under the proposal's run and reverts with it.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                           | Predicate   | Direction |
| ----------- | --------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationprocess.litmus-drafting-pipeline` | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.litmus-service`           | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.review-why-service`       | `satisfies` | inbound   |

### Local API Refuses Foreign Origins {#local-api-refuses-foreign-origins}

**ID**: `motivation.requirement.local-api-refuses-foreign-origins`

**Type**: `requirement`

The unauthenticated REST API refuses requests with a foreign Origin and, on loopback, a non-loopback Host header (cross-site requests and DNS rebinding).

#### Attributes

| Name            | Value          |
| --------------- | -------------- |
| priority        | high           |
| requirementType | non-functional |

#### Relationships

| Type        | Related Element                                         | Predicate   | Direction |
| ----------- | ------------------------------------------------------- | ----------- | --------- |
| inter-layer | `security.countermeasure.origin-and-host-request-guard` | `satisfies` | inbound   |
| intra-layer | `motivation.goal.safe-local-first-workspace`            | `realizes`  | outbound  |

### MCP Requires a Bearer Token on Loopback {#mcp-requires-a-bearer-token-on-loopback}

**ID**: `motivation.requirement.mcp-requires-a-bearer-token-on-loopback`

**Type**: `requirement`

The MCP endpoint starts only on a loopback host and every request must carry the configured bearer token.

#### Attributes

| Name            | Value          |
| --------------- | -------------- |
| priority        | high           |
| requirementType | non-functional |

#### Relationships

| Type        | Related Element                                     | Predicate    | Direction |
| ----------- | --------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.securityscheme.mcp-bearer-token`               | `satisfies`  | inbound   |
| inter-layer | `product.feature.mcp-integration-settings`          | `satisfies`  | inbound   |
| inter-layer | `product.softwarecapability.agent-access-over-mcp`  | `satisfies`  | inbound   |
| inter-layer | `security.countermeasure.loopback-only-mcp-startup` | `satisfies`  | inbound   |
| inter-layer | `security.countermeasure.mcp-bearer-token-check`    | `satisfies`  | inbound   |
| intra-layer | `motivation.constraint.loopback-only-deployment`    | `constrains` | inbound   |
| intra-layer | `motivation.goal.safe-local-first-workspace`        | `realizes`   | outbound  |

### Mirrored Taxonomies Accept Schema Changes Only from Their Client {#mirrored-taxonomies-accept-schema-changes-only-from-their-client}

**ID**: `motivation.requirement.mirrored-taxonomies-accept-schema-changes-only-from-their-client`

**Type**: `requirement`

A mirrored taxonomy (dr_spec) takes schema proposals and refinement runs only from its client (DR over MCP); landed proposals there cannot be reverted.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                       | Predicate    | Direction |
| ----------- | ----------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationservice.drift-import-service` | `satisfies`  | inbound   |
| inter-layer | `application.applicationservice.proposal-apply-rules` | `satisfies`  | inbound   |
| inter-layer | `application.applicationservice.proposal-service`     | `satisfies`  | inbound   |
| inter-layer | `business.businessservice.client-interchange-service` | `satisfies`  | inbound   |
| inter-layer | `product.feature.check-drift`                         | `satisfies`  | inbound   |
| inter-layer | `product.softwarecapability.client-interchange`       | `satisfies`  | inbound   |
| intra-layer | `motivation.constraint.loopback-only-deployment`      | `constrains` | inbound   |
| intra-layer | `motivation.principle.clients-drive-proposals`        | `realizes`   | outbound  |

### New classes can distinguish from each other in one proposal {#new-classes-can-distinguish-from-each-other-in-one-proposal}

**ID**: `motivation.requirement.new-classes-can-distinguish-from-each-other-in-one-proposal`

**Type**: `requirement`

#1944: a class's distinguish_from may name, by "$ref", a class an earlier create in the same proposal makes, as parent_class_id can; the ref resolves to the class's id when it applies, and the operation fails unresolved_ref if that create did not apply. Two sibling classes point at each other in one proposal: the second create names the first, and an update of the first (after the second) names the second.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                     | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.create-proposal`                                     | `satisfies` | inbound   |
| inter-layer | `application.applicationcomponent.dr-spec-changes-exporter`         | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.proposal-service`                   | `satisfies` | inbound   |
| inter-layer | `product.milestone.agents-propose-spec-changes-without-workarounds` | `satisfies` | inbound   |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`             | `realizes`  | outbound  |

### New classes can name each other in one proposal {#new-classes-can-name-each-other-in-one-proposal}

**ID**: `motivation.requirement.new-classes-can-name-each-other-in-one-proposal`

**Type**: `requirement`

#1983: two classes created in one proposal can each list the other in distinguish_from. A class update may target, by "$ref", a class an earlier create in the proposal makes, setting only distinguish_from; it waits for that create and for the classes it names, and takes its base from the class when it applies.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                     | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationcomponent.dr-spec-changes-exporter`         | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.proposal-service`                   | `satisfies` | inbound   |
| inter-layer | `product.milestone.agents-propose-spec-changes-without-workarounds` | `satisfies` | inbound   |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`             | `realizes`  | outbound  |

### One unexportable operation never blocks a DR spec export {#one-unexportable-operation-never-blocks-a-dr-spec-export}

**ID**: `motivation.requirement.one-unexportable-operation-never-blocks-a-dr-spec-export`

**Type**: `requirement`

#1623: a create without a DR reference takes the reference its entity has now; one with none at all is listed under skipped (with why and the fix) and the proposal's other operations still export.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                    | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------ | ----------- | --------- |
| inter-layer | `application.applicationfunction.spec-changes-for-a-proposal`      | `satisfies` | inbound   |
| intra-layer | `motivation.outcome.client-changes-land-without-hand-edited-specs` | `realizes`  | outbound  |

### One Way to Select a Pipeline {#one-way-to-select-a-pipeline}

**ID**: `motivation.requirement.one-way-to-select-a-pipeline`

**Type**: `requirement`

Every entry point selects a pipeline by (type, implementation, configuration) through one resolver; the registry owns defaults; the configuration owns the model.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                     | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.pipeline-selection-service`         | `satisfies` | inbound   |
| inter-layer | `product.feature.pipeline-run-wizard`                               | `satisfies` | inbound   |
| inter-layer | `product.softwarecapability.pipeline-configuration-and-selection`   | `satisfies` | inbound   |
| intra-layer | `motivation.principle.keep-several-implementations-and-garden-them` | `realizes`  | outbound  |

### Only the Content Pane Scrolls {#only-the-content-pane-scrolls}

**ID**: `motivation.requirement.only-the-content-pane-scrolls`

**Type**: `requirement`

The app shell never scrolls as a document: what the page positions stays inside the shell's canvas, which is the one scroller for page content.

#### Attributes

| Name            | Value          |
| --------------- | -------------- |
| documentation   | #1978          |
| priority        | high           |
| requirementType | non-functional |

#### Relationships

| Type        | Related Element                      | Predicate   | Direction |
| ----------- | ------------------------------------ | ----------- | --------- |
| inter-layer | `ux.view.proposal-detail-view`       | `satisfies` | inbound   |
| intra-layer | `motivation.goal.one-review-surface` | `realizes`  | outbound  |

### Pre-Review Is Adopted Only by a Rule Set in Advance {#pre-review-is-adopted-only-by-a-rule-set-in-advance}

**ID**: `motivation.requirement.pre-review-is-adopted-only-by-a-rule-set-in-advance`

**Type**: `requirement`

The pre-review stage stays off by default until a decision rule written on its experiment page before the first paid run adopts it: it must cut the reviewer's split and retype changes without losing typed F1, measured over three paired takes on human-checked gold, with its own changes' precision and its false-change rate on correct elements bounded.

#### Attributes

| Name            | Value   |
| --------------- | ------- |
| priority        | high    |
| requirementType | quality |

#### Relationships

| Type        | Related Element                                                      | Predicate   | Direction |
| ----------- | -------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `product.feature.extraction-pre-review`                              | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.seeded-errors-are-built-and-scored-offline`  | `satisfies` | inbound   |
| intra-layer | `motivation.assessment.benchmark-gold-is-thin-and-mostly-model-made` | `influence` | inbound   |
| intra-layer | `motivation.outcome.extraction-proposals-worth-a-reviewers-time`     | `realizes`  | outbound  |

### Predicates Carry Inverse and OWL Characteristics {#predicates-carry-inverse-and-owl-characteristics}

**ID**: `motivation.requirement.predicates-carry-inverse-and-owl-characteristics`

**Type**: `requirement`

#1900: a predicate holds its inverse (the verb that reads the relation the other way, or none) and the OWL property characteristics transitive, symmetric, reflexive and functional as first-class fields: persisted, editable by proposal, listed by the predicate API, carried in bundle v3 and exported to OWL (owl:inverseOf, owl:TransitiveProperty and the like). A client's other predicate fields (DR's category and ArchiMate alignment) stay opaque external-reference metadata, round-tripped and never checked. v0 to v2 bundles still import.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                            | Predicate   | Direction |
| ----------- | ---------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.export-bundle`                              | `satisfies` | inbound   |
| inter-layer | `api.operation.export-ontology`                            | `satisfies` | inbound   |
| inter-layer | `api.operation.import-bundle`                              | `satisfies` | inbound   |
| inter-layer | `api.operation.list-predicates-by-ids`                     | `satisfies` | inbound   |
| inter-layer | `api.operation.list-taxonomy-predicates`                   | `satisfies` | inbound   |
| inter-layer | `application.applicationcomponent.owl-interchange-adapter` | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.bundle-export-service`     | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.bundle-import-service`     | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.proposal-service`          | `satisfies` | inbound   |
| inter-layer | `business.businessservice.client-interchange-service`      | `satisfies` | inbound   |
| inter-layer | `data-model.objectschema.predicate-entity`                 | `satisfies` | inbound   |
| inter-layer | `data-store.collection.predicates`                         | `satisfies` | inbound   |
| inter-layer | `product.feature.export-bundle`                            | `satisfies` | inbound   |
| inter-layer | `product.feature.owl-skos-and-graph-ml-import-and-export`  | `satisfies` | inbound   |
| inter-layer | `product.softwarecapability.client-interchange`            | `satisfies` | inbound   |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects`   | `realizes`  | outbound  |

### Proposals link to each other through one link model {#proposals-link-to-each-other-through-one-link-model}

**ID**: `motivation.requirement.proposals-link-to-each-other-through-one-link-model`

**Type**: `requirement`

#1624 decision (2026-11-20): one proposal-to-proposal link model covers supersede (a withdrawn proposal and the one that replaces it) and #1667's reversal (a reversal proposal and the landed proposal it undoes). A link is (source proposal, kind, target proposal); kinds: supersedes, reverses. It replaces the separate change_proposals.reverses_id the one-review-surface plan staged. A proposal shows its links both ways: supersedes / superseded_by, reverses / reversed_by.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                 | Predicate    | Direction |
| ----------- | --------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationfunction.proposal-linking`              | `satisfies`  | inbound   |
| inter-layer | `application.applicationservice.proposal-service`               | `satisfies`  | inbound   |
| inter-layer | `data-model.objectschema.proposal-link`                         | `satisfies`  | inbound   |
| inter-layer | `data-store.collection.proposal-links`                          | `satisfies`  | inbound   |
| inter-layer | `product.feature.proposal-queue-and-detail`                     | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.a-proposer-withdraws-its-open-proposal` | `aggregates` | outbound  |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`         | `realizes`   | outbound  |

### Proposals Record Their Pipeline and Version {#proposals-record-their-pipeline-and-version}

**ID**: `motivation.requirement.proposals-record-their-pipeline-and-version`

**Type**: `requirement`

Every proposal records the pipeline implementation and version that produced it; supersession is per implementation.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                            | Predicate   | Direction |
| ----------- | ---------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationservice.source-extraction-service` | `satisfies` | inbound   |
| inter-layer | `data-store.collection.proposals-table`                    | `satisfies` | inbound   |
| inter-layer | `product.feature.gold-mode`                                | `satisfies` | inbound   |
| inter-layer | `product.softwarecapability.extraction-benchmarking`       | `satisfies` | inbound   |
| intra-layer | `motivation.goal.every-decision-becomes-data`              | `realizes`  | outbound  |

### Reason Codes for Every Reject {#reason-codes-for-every-reject}

**ID**: `motivation.requirement.reason-codes-for-every-reject`

**Type**: `requirement`

Every reject, of any operation kind and in bulk, takes one reason code from a single set (not_in_text, mentioned_only, too_generic, duplicate, out_of_scope, incorrect, keep_current, outdated, other) plus an optional note (required only for a gold element). Buttons are filtered by operation kind; outdated leads when the operation is stale. System rejections keep their text and no code.

#### Attributes

| Name            | Value                                                                                                          |
| --------------- | -------------------------------------------------------------------------------------------------------------- |
| documentation   | Owner decision 1. Three new codes: incorrect, keep_current, outdated. No migration: reason_code is String(20). |
| priority        | high                                                                                                           |
| requirementType | functional                                                                                                     |

#### Relationships

| Type        | Related Element                                          | Predicate   | Direction |
| ----------- | -------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.reject-proposal`                          | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.proposal-service`        | `satisfies` | inbound   |
| inter-layer | `business.businessservice.proposal-adjudication-service` | `satisfies` | inbound   |
| inter-layer | `data-model.objectschema.proposal-decision-entity`       | `satisfies` | inbound   |
| inter-layer | `data-store.collection.proposal-decisions`               | `satisfies` | inbound   |
| inter-layer | `product.feature.proposal-review-page`                   | `satisfies` | inbound   |
| inter-layer | `product.softwarecapability.proposal-review-and-apply`   | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.keep-current-rejects-an-update`  | `satisfies` | inbound   |
| inter-layer | `ux.actioncomponent.reject-reason-picker`                | `satisfies` | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                           | `satisfies` | inbound   |
| intra-layer | `motivation.goal.every-decision-becomes-data`            | `realizes`  | outbound  |
| intra-layer | `motivation.goal.one-review-surface`                     | `realizes`  | outbound  |

### Relationships Limited to Allowed Types {#relationships-limited-to-allowed-types}

**ID**: `motivation.requirement.relationships-limited-to-allowed-types`

**Type**: `requirement`

Extraction proposes only relationships whose (source class, predicate, target class) is an allowed relationship type; domain and range are enforced on write.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                        | Predicate   | Direction |
| ----------- | ------------------------------------------------------ | ----------- | --------- |
| inter-layer | `application.applicationservice.ontology-service`      | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.proposal-apply-rules`  | `satisfies` | inbound   |
| inter-layer | `business.businessservice.source-extraction-service`   | `satisfies` | inbound   |
| inter-layer | `data-model.objectschema.predicate-entity`             | `satisfies` | inbound   |
| inter-layer | `data-store.collection.predicates`                     | `satisfies` | inbound   |
| inter-layer | `data-store.validationrule.uk-relationship-triple`     | `satisfies` | inbound   |
| inter-layer | `product.feature.schema-and-data-pages`                | `satisfies` | inbound   |
| inter-layer | `product.softwarecapability.source-extraction`         | `satisfies` | inbound   |
| intra-layer | `motivation.goal.trustworthy-extraction-into-datasets` | `realizes`  | outbound  |

### Reversal Is Decided Like Any Proposal {#reversal-is-decided-like-any-proposal}

**ID**: `motivation.requirement.reversal-is-decided-like-any-proposal`

**Type**: `requirement`

A reversal proposal is reviewed, applied and landed like any other proposal: operation by operation or all at once, with reason codes and timing.

#### Attributes

| Name            | Value              |
| --------------- | ------------------ |
| documentation   | Owner decision 10. |
| priority        | medium             |
| requirementType | functional         |

#### Relationships

| Type        | Related Element                                                             | Predicate    | Direction |
| ----------- | --------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.apply-proposal`                                              | `satisfies`  | inbound   |
| inter-layer | `application.applicationservice.proposal-service`                           | `satisfies`  | inbound   |
| inter-layer | `business.businessservice.proposal-adjudication-service`                    | `satisfies`  | inbound   |
| inter-layer | `data-store.collection.proposals-table`                                     | `satisfies`  | inbound   |
| inter-layer | `product.feature.reversal-proposals`                                        | `satisfies`  | inbound   |
| inter-layer | `product.softwarecapability.proposal-review-and-apply`                      | `satisfies`  | inbound   |
| inter-layer | `testing.testcasesketch.partial-reversal-marks-the-original-reversed`       | `satisfies`  | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                                              | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal` | `aggregates` | inbound   |
| intra-layer | `motivation.goal.one-review-surface`                                        | `realizes`   | outbound  |
| intra-layer | `motivation.principle.agents-propose-and-people-decide`                     | `realizes`   | outbound  |

### Reversal Restores Deleted Entities with Their Ids {#reversal-restores-deleted-entities-with-their-ids}

**ID**: `motivation.requirement.reversal-restores-deleted-entities-with-their-ids`

**Type**: `requirement`

A reversal recreates an entity the original deleted with its old id, via a restore create that names the snapshot's id and checks it is free.

#### Attributes

| Name            | Value             |
| --------------- | ----------------- |
| documentation   | Owner decision 9. |
| priority        | high              |
| requirementType | functional        |

#### Relationships

| Type        | Related Element                                                             | Predicate    | Direction |
| ----------- | --------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `application.applicationfunction.reversal-planning`                         | `satisfies`  | inbound   |
| inter-layer | `product.feature.reversal-proposals`                                        | `satisfies`  | inbound   |
| inter-layer | `testing.testcasesketch.reversal-restores-a-deleted-entity-with-its-id`     | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal` | `aggregates` | inbound   |
| intra-layer | `motivation.goal.one-review-surface`                                        | `realizes`   | outbound  |

### Reversed Proposal Status {#reversed-proposal-status}

**ID**: `motivation.requirement.reversed-proposal-status`

**Type**: `requirement`

A proposal moves from done to reversed once its reversal lands, including a partial reversal; its status strip says how much was reversed ('38 of 41 changes reversed'). The status appears in the backend enum, list filters and chips.

#### Attributes

| Name            | Value                                                             |
| --------------- | ----------------------------------------------------------------- |
| documentation   | Owner decision 11. No migration: batch_runs.status is String(20). |
| priority        | medium                                                            |
| requirementType | functional                                                        |

#### Relationships

| Type        | Related Element                                                             | Predicate    | Direction |
| ----------- | --------------------------------------------------------------------------- | ------------ | --------- |
| inter-layer | `api.operation.list-proposals`                                              | `satisfies`  | inbound   |
| inter-layer | `application.applicationservice.proposal-service`                           | `satisfies`  | inbound   |
| inter-layer | `business.businessservice.proposal-adjudication-service`                    | `satisfies`  | inbound   |
| inter-layer | `data-model.objectschema.proposal-entity`                                   | `satisfies`  | inbound   |
| inter-layer | `data-store.collection.proposals-table`                                     | `satisfies`  | inbound   |
| inter-layer | `product.feature.proposal-queue-and-detail`                                 | `satisfies`  | inbound   |
| inter-layer | `product.feature.reversal-proposals`                                        | `satisfies`  | inbound   |
| inter-layer | `product.softwarecapability.proposal-review-and-apply`                      | `satisfies`  | inbound   |
| inter-layer | `testing.testcasesketch.partial-reversal-marks-the-original-reversed`       | `satisfies`  | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                                              | `satisfies`  | inbound   |
| inter-layer | `ux.view.proposals-view`                                                    | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.landed-proposals-are-undone-by-a-reversal-proposal` | `aggregates` | inbound   |
| intra-layer | `motivation.goal.one-review-surface`                                        | `realizes`   | outbound  |

### Review Columns Go Full Screen Together {#review-columns-go-full-screen-together}

**ID**: `motivation.requirement.review-columns-go-full-screen-together`

**Type**: `requirement`

The three columns a reviewer works in (source, operations, inspector) can cover the whole window together, so the decision buttons stay on screen on a laptop (1440x900, 1280x800). A Focus toggle in the operations pane or F enters and leaves it; Escape leaves it; focus stays on the toggle.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| documentation   | #1978      |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                         | Predicate   | Direction |
| ----------- | ----------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `product.feature.proposal-review-page`                                  | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.focus-mode-covers-the-window-and-escape-leaves` | `satisfies` | inbound   |
| inter-layer | `ux.actioncomponent.review-focus-toggle`                                | `satisfies` | inbound   |
| inter-layer | `ux.view.proposal-detail-view`                                          | `satisfies` | inbound   |
| intra-layer | `motivation.goal.one-review-surface`                                    | `realizes`  | outbound  |

### Secrets Stay in the Configuration File {#secrets-stay-in-the-configuration-file}

**ID**: `motivation.requirement.secrets-stay-in-the-configuration-file`

**Type**: `requirement`

API keys and tokens live only in the untracked config.json; keys read from the environment are never written back, and validation errors never echo secret values.

#### Attributes

| Name            | Value          |
| --------------- | -------------- |
| priority        | high           |
| requirementType | non-functional |

#### Relationships

| Type        | Related Element                                                    | Predicate    | Direction |
| ----------- | ------------------------------------------------------------------ | ------------ | --------- |
| inter-layer | `product.feature.configuration-settings`                           | `satisfies`  | inbound   |
| inter-layer | `product.softwarecapability.workspace-administration`              | `satisfies`  | inbound   |
| inter-layer | `security.countermeasure.secret-safe-configuration`                | `satisfies`  | inbound   |
| intra-layer | `motivation.constraint.configuration-only-through-the-config-file` | `constrains` | inbound   |
| intra-layer | `motivation.goal.safe-local-first-workspace`                       | `realizes`   | outbound  |

### Starter Advocates Ship as Demo Data {#starter-advocates-ship-as-demo-data}

**ID**: `motivation.requirement.starter-advocates-ship-as-demo-data`

**Type**: `requirement`

#1786, #1938: the five starter advocates (Senior Ontologist, Software Architect, Product Manager, Software Engineer, Quality Assurance Engineer) and the DR spec taxonomy ship as demo datasets a person loads on request. Nothing is seeded on first start and Context Studio has no DR-specific code path. A dataset names the panel for each taxonomy it loads; the Senior Ontologist joins every one. Loading again changes nothing and never undoes a person's edits.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                              | Predicate    | Direction |
| ----------- | ------------------------------------------------------------ | ------------ | --------- |
| inter-layer | `application.applicationcomponent.canon-demo-dataset-loader` | `satisfies`  | inbound   |
| intra-layer | `motivation.requirement.advocates-advise-and-people-decide`  | `aggregates` | outbound  |

### The boilerplate skip reports a language it doesn't support {#the-boilerplate-skip-reports-a-language-it-doesn-t-support}

**ID**: `motivation.requirement.the-boilerplate-skip-reports-a-language-it-doesnt-support`

**Type**: `requirement`

#1791: the boilerplate skip's patterns are English only. A source that isn't English (judged by its share of English stopwords, no new dependency) has none of its sections skipped, and the extraction says plainly that the skip doesn't support its language. It never passes silently.

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | medium     |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                       | Predicate   | Direction |
| ----------- | --------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `application.applicationfunction.boilerplate-section-skip`            | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.a-non-english-source-is-reported-not-skipped` | `satisfies` | inbound   |
| intra-layer | `motivation.goal.trustworthy-extraction-into-datasets`                | `realizes`  | outbound  |

### The proposals list filters in the query and has a summary form {#the-proposals-list-filters-in-the-query-and-has-a-summary-form}

**ID**: `motivation.requirement.the-proposals-list-filters-in-the-query-and-has-a-summary-form`

**Type**: `requirement`

#1626: GET /api/proposals filters by dataset_id, source_id and pipeline_type in the query, with a correct total, and fields=summary returns operation counts (by op, kind, status and scope) instead of operations, so pages that show counts download no operations.

#### Attributes

| Name            | Value          |
| --------------- | -------------- |
| priority        | medium         |
| requirementType | non-functional |

#### Relationships

| Type        | Related Element                                             | Predicate   | Direction |
| ----------- | ----------------------------------------------------------- | ----------- | --------- |
| inter-layer | `api.operation.list-proposals`                              | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.change-proposal-repository` | `satisfies` | inbound   |

### Unlanded lists only proposals with something to land {#unlanded-lists-only-proposals-with-something-to-land}

**ID**: `motivation.requirement.unlanded-lists-only-proposals-with-something-to-land`

**Type**: `requirement`

#1634: landed=false (REST and MCP alike) lists only proposals that have applied operations a client can land in its source: never one whose operations were all rejected or reverted, never a re-import (source bundle), never one about a dataset (dataset_id set).

#### Attributes

| Name            | Value      |
| --------------- | ---------- |
| priority        | high       |
| requirementType | functional |

#### Relationships

| Type        | Related Element                                                    | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------ | ----------- | --------- |
| inter-layer | `api.operation.list-proposals`                                     | `satisfies` | inbound   |
| inter-layer | `application.applicationservice.change-proposal-repository`        | `satisfies` | inbound   |
| intra-layer | `motivation.outcome.client-changes-land-without-hand-edited-specs` | `realizes`  | outbound  |

### URL Sources Refuse Private Network Addresses {#url-sources-refuse-private-network-addresses}

**ID**: `motivation.requirement.url-sources-refuse-private-network-addresses`

**Type**: `requirement`

Adding a URL source must refuse private, loopback and link-local addresses, including after redirects, so the server cannot be used to reach internal services (SSRF). Met by the connect-time address check (#1656); sources.allow_private_urls is the explicit exception.

#### Attributes

| Name            | Value                                                            |
| --------------- | ---------------------------------------------------------------- |
| documentation   | To fix: tinkermonkey/context-studio#1656 (SSRF via URL sources). |
| priority        | high                                                             |
| requirementType | non-functional                                                   |

#### Relationships

| Type        | Related Element                                                      | Predicate   | Direction |
| ----------- | -------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `security.countermeasure.connect-time-address-check-for-url-sources` | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.url-sources-refuse-private-addresses`        | `satisfies` | inbound   |
| intra-layer | `motivation.assessment.security-posture-assessment`                  | `influence` | inbound   |
| intra-layer | `motivation.goal.safe-local-first-workspace`                         | `realizes`  | outbound  |

### Wide Side-by-Side Diff {#wide-side-by-side-diff}

**ID**: `motivation.requirement.wide-side-by-side-diff`

**Type**: `requirement`

Any long-text change opens in a wide side-by-side overlay over the source and list panes (the inspector stays visible): changed fields as tabs, ↑↓/‹› between fields, J/K to the next long change, Esc/✕/Back return focus to the row; &diff=&lt;field&gt; in the URL.

#### Attributes

| Name            | Value                        |
| --------------- | ---------------------------- |
| documentation   | Owner decision 7 (board D5). |
| priority        | medium                       |
| requirementType | functional                   |

#### Relationships

| Type        | Related Element                                                     | Predicate   | Direction |
| ----------- | ------------------------------------------------------------------- | ----------- | --------- |
| inter-layer | `navigation.route.proposal-detail-route`                            | `satisfies` | inbound   |
| inter-layer | `product.feature.proposal-review-page`                              | `satisfies` | inbound   |
| inter-layer | `testing.testcasesketch.esc-closes-the-wide-diff-and-returns-focus` | `satisfies` | inbound   |
| inter-layer | `ux.actioncomponent.wide-diff-button`                               | `satisfies` | inbound   |
| inter-layer | `ux.librarycomponent.side-by-side-diff`                             | `satisfies` | inbound   |
| inter-layer | `ux.view.wide-diff-overlay`                                         | `satisfies` | inbound   |
| intra-layer | `motivation.goal.one-review-surface`                                | `realizes`  | outbound  |

### Agent (Claude Code and In-App Chat) {#agent-claude-code-and-in-app-chat}

**ID**: `motivation.stakeholder.agent-claude-code-and-in-app-chat`

**Type**: `stakeholder`

Agents that read the model through the shared tool registry (MCP tools and resources; the in-app chat uses the same tools) and suggest changes only as proposals.

#### Attributes

| Name | Value  |
| ---- | ------ |
| type | system |

#### Relationships

| Type        | Related Element                                        | Predicate         | Direction |
| ----------- | ------------------------------------------------------ | ----------------- | --------- |
| inter-layer | `business.businessrole.proposer`                       | `references`      | inbound   |
| intra-layer | `motivation.outcome.agents-use-the-curated-vocabulary` | `associated-with` | inbound   |
| intra-layer | `motivation.driver.agents-invent-vocabulary`           | `associated-with` | outbound  |
| intra-layer | `motivation.goal.agents-ground-on-the-curated-model`   | `influence`       | outbound  |

### Desktop Application User {#desktop-application-user}

**ID**: `motivation.stakeholder.desktop-application-user`

**Type**: `stakeholder`

People who run Context Studio as an installed local-first desktop application (Tauri, /app) on their own workstation.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | end-user |

#### Relationships

| Type        | Related Element                                | Predicate    | Direction |
| ----------- | ---------------------------------------------- | ------------ | --------- |
| inter-layer | `product.persona.ontology-curator`             | `references` | inbound   |
| intra-layer | `motivation.goal.packaged-desktop-application` | `influence`  | outbound  |

### Documentation Robotics Project {#documentation-robotics-project}

**ID**: `motivation.stakeholder.documentation-robotics-project`

**Type**: `stakeholder`

Client project whose spec is mirrored as the dr_spec taxonomy (and whose own model is the dataset context-studio); its maintainer agent submits reflection plans over MCP and lands decisions and spec changes in the DR repo.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | external |

#### Relationships

| Type        | Related Element                                                    | Predicate         | Direction |
| ----------- | ------------------------------------------------------------------ | ----------------- | --------- |
| inter-layer | `business.businessactor.documentation-robotics-project`            | `references`      | inbound   |
| inter-layer | `business.businessrole.client-lander`                              | `references`      | inbound   |
| inter-layer | `product.persona.client-maintainer`                                | `references`      | inbound   |
| intra-layer | `motivation.outcome.client-changes-land-without-hand-edited-specs` | `associated-with` | inbound   |
| intra-layer | `motivation.driver.client-ontologies-refined-by-hand`              | `associated-with` | outbound  |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects`           | `influence`       | outbound  |

### House Project {#house-project}

**ID**: `motivation.stakeholder.house-project`

**Type**: `stakeholder`

Client project that round-trips its schema through bundle v1 and a per-taxonomy approval policy, and generates its code from the CS bundle.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | external |

#### Relationships

| Type        | Related Element                                                    | Predicate         | Direction |
| ----------- | ------------------------------------------------------------------ | ----------------- | --------- |
| inter-layer | `business.businessactor.house-project`                             | `references`      | inbound   |
| inter-layer | `business.businessrole.client-lander`                              | `references`      | inbound   |
| inter-layer | `product.persona.client-maintainer`                                | `references`      | inbound   |
| intra-layer | `motivation.outcome.client-changes-land-without-hand-edited-specs` | `associated-with` | inbound   |
| intra-layer | `motivation.driver.client-ontologies-refined-by-hand`              | `associated-with` | outbound  |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects`           | `influence`       | outbound  |

### Ontology Owner and Reviewer {#ontology-owner-and-reviewer}

**ID**: `motivation.stakeholder.ontology-owner-and-reviewer`

**Type**: `stakeholder`

The person who writes taxonomy visions, adjudicates proposals (accept, edit, reject, revert), checks gold and decides extraction direction. Today one person (the maintainer) working local-first on their own workstation.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | end-user |

#### Relationships

| Type        | Related Element                                                               | Predicate         | Direction |
| ----------- | ----------------------------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `business.businessactor.ontology-maintainer`                                  | `references`      | inbound   |
| inter-layer | `business.businessrole.reviewer`                                              | `references`      | inbound   |
| inter-layer | `product.persona.ontology-curator`                                            | `references`      | inbound   |
| intra-layer | `motivation.outcome.curated-domain-ontology`                                  | `associated-with` | inbound   |
| intra-layer | `motivation.outcome.every-reason-given-in-review-is-kept-judged-and-measured` | `associated-with` | inbound   |
| intra-layer | `motivation.outcome.extraction-proposals-worth-a-reviewers-time`              | `associated-with` | inbound   |
| intra-layer | `motivation.driver.review-is-the-normal-workflow`                             | `associated-with` | outbound  |
| intra-layer | `motivation.goal.one-review-surface`                                          | `influence`       | outbound  |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects`                      | `influence`       | outbound  |

### Platform Developer {#platform-developer}

**ID**: `motivation.stakeholder.platform-developer`

**Type**: `stakeholder`

The developers who build and maintain Context Studio: the maintainer plus Claude Code subagent sessions, which are also the main users of the DR and CS tooling while building it.

#### Attributes

| Name | Value    |
| ---- | -------- |
| type | internal |

#### Relationships

| Type        | Related Element                                                     | Predicate         | Direction |
| ----------- | ------------------------------------------------------------------- | ----------------- | --------- |
| intra-layer | `motivation.principle.hexagonal-domain-purity`                      | `associated-with` | outbound  |
| intra-layer | `motivation.principle.keep-several-implementations-and-garden-them` | `associated-with` | outbound  |

### Every Fact Is Traceable {#every-fact-is-traceable}

**ID**: `motivation.value.every-fact-is-traceable`

**Type**: `value`

'Where did this come from?' is answerable for any fact from its page: source, passage, proposal and decision.

#### Attributes

| Name      | Value     |
| --------- | --------- |
| valueType | strategic |

#### Relationships

| Type        | Related Element                                            | Predicate         | Direction |
| ----------- | ---------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `business.businessservice.source-extraction-service`       | `delivers`        | inbound   |
| inter-layer | `product.feature.source-citations-on-entity-pages`         | `delivers`        | inbound   |
| intra-layer | `motivation.requirement.extracted-facts-cite-their-source` | `associated-with` | outbound  |

### Knowledge Reusability {#knowledge-reusability}

**ID**: `motivation.value.knowledge-reusability`

**Type**: `value`

One reviewed schema serves many datasets and client repos: House generates its code from the CS bundle instead of hand-copying the schema into about seven places, and agents read the same model over MCP.

#### Attributes

| Name      | Value     |
| --------- | --------- |
| valueType | strategic |

#### Relationships

| Type        | Related Element                                           | Predicate         | Direction |
| ----------- | --------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `business.businessservice.agent-context-service`          | `delivers`        | inbound   |
| inter-layer | `product.feature.export-bundle`                           | `delivers`        | inbound   |
| inter-layer | `product.feature.owl-skos-and-graph-ml-import-and-export` | `delivers`        | inbound   |
| intra-layer | `motivation.meaning.knowledge-as-infrastructure`          | `associated-with` | inbound   |
| intra-layer | `motivation.outcome.agents-use-the-curated-vocabulary`    | `associated-with` | outbound  |

### Reduced Manual Curation Effort {#reduced-manual-curation-effort}

**ID**: `motivation.value.reduced-manual-curation-effort`

**Type**: `value`

Proposals plus tiered review save curation time: the DR manual layer walk took 3h54m for 18 rows; through CS the ux layer took 41 min for 108 ops and the api layer about 2 min for 113 ops, and Gate C accepted 221/221 ops with no edits.

#### Attributes

| Name      | Value       |
| --------- | ----------- |
| valueType | operational |

#### Relationships

| Type        | Related Element                                          | Predicate         | Direction |
| ----------- | -------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `business.businessservice.proposal-adjudication-service` | `delivers`        | inbound   |
| intra-layer | `motivation.outcome.curated-domain-ontology`             | `associated-with` | outbound  |

### Reviewer Time Goes to Judgment Calls {#reviewer-time-goes-to-judgment-calls}

**ID**: `motivation.value.reviewer-time-goes-to-judgment-calls`

**Type**: `value`

Mechanical changes clear in bulk by threshold, so the reviewer's time goes to the rows that need judgment.

#### Attributes

| Name      | Value       |
| --------- | ----------- |
| valueType | operational |

#### Relationships

| Type        | Related Element                                          | Predicate         | Direction |
| ----------- | -------------------------------------------------------- | ----------------- | --------- |
| inter-layer | `business.businessservice.proposal-adjudication-service` | `delivers`        | inbound   |
| inter-layer | `product.feature.extraction-pre-review`                  | `delivers`        | inbound   |
| inter-layer | `product.feature.proposal-review-page`                   | `delivers`        | inbound   |
| intra-layer | `motivation.goal.one-review-surface`                     | `associated-with` | outbound  |
| intra-layer | `motivation.goal.ontology-workbench-for-client-projects` | `associated-with` | outbound  |

---

Generated: 2026-12-07T22:00:45.749Z | Model Version: 0.1.0
