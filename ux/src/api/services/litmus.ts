import { BaseService } from "./base";
import type { components } from "@/api/types";

export type LitmusTestSummary = components["schemas"]["LitmusTestSummaryResponse"];
export type LitmusTest = components["schemas"]["LitmusTestResponse"];
export type LitmusAttachment = components["schemas"]["LitmusAttachmentResponse"];
export type LitmusMeasurement = components["schemas"]["LitmusMeasurementResponse"];
export type LitmusExampleAnswer = components["schemas"]["LitmusExampleAnswerResponse"];

class LitmusService extends BaseService {
  /** The litmus tests attached to an entity, by identifier. */
  async listTestsOn(entityId: string): Promise<LitmusTestSummary[]> {
    const response = await this.get<components["schemas"]["LitmusTestListResponse"]>(
      "/api/litmus-tests",
      { entity_id: entityId },
    );
    return response.items;
  }

  /** One litmus test, with its attachments and examples. */
  async getTest(testId: string): Promise<LitmusTest> {
    return this.get<LitmusTest>(`/api/litmus-tests/${encodeURIComponent(testId)}`);
  }

  /**
   * Measure a test against its examples with a decision model (the configured
   * one when none is named): records agreement, count and the state it earns.
   */
  async measureTest(testId: string, decisionModel?: string): Promise<LitmusMeasurement> {
    return this.post<LitmusMeasurement>(
      `/api/litmus-tests/${encodeURIComponent(testId)}/measure`,
      decisionModel ? { decision_model: decisionModel } : {},
    );
  }
}

export const litmusService = new LitmusService();
