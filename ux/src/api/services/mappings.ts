import { BaseService } from "./base";
import type { components } from "@/api/types";

export type MappingSummary = components["schemas"]["MappingSummaryResponse"];
export type Mapping = components["schemas"]["MappingResponse"];
export type MappingRule = components["schemas"]["MappingRuleResponse"];
export type RuleReference = components["schemas"]["RuleReferenceResponse"];
export type MappingCheck = components["schemas"]["MappingCheckResponse"];
export type MappingProblem = components["schemas"]["MappingProblemResponse"];
export type MappingUse = components["schemas"]["MappingUseResponse"];

class MappingsService extends BaseService {
  /** Every mapping, or those from or to one taxonomy. */
  async listMappings(taxonomyId?: string): Promise<MappingSummary[]> {
    const response = await this.get<components["schemas"]["MappingListResponse"]>(
      "/api/mappings",
      taxonomyId ? { taxonomy_id: taxonomyId } : undefined,
    );
    return response.items;
  }

  /** A mapping with its settings and its rules in the order they apply. */
  async getMapping(id: string): Promise<Mapping> {
    return this.get<Mapping>(`/api/mappings/${encodeURIComponent(id)}`);
  }

  /** What is wrong with a mapping: broken references, guard values, shadowed rules. */
  async checkMapping(id: string): Promise<MappingCheck> {
    return this.get<MappingCheck>(`/api/mappings/${encodeURIComponent(id)}/check`);
  }

  /** The mapping rules (and settings) that name any of these entities. */
  async listUses(entityIds: string[]): Promise<MappingUse[]> {
    const response = await this.get<components["schemas"]["MappingUsesResponse"]>(
      "/api/mappings/uses",
      { entity_id: entityIds },
    );
    return response.uses;
  }
}

export const mappingsService = new MappingsService();
