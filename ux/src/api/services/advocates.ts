import { BaseService } from "./base";
import type { components } from "@/api/types";

export type Advocate = components["schemas"]["AdvocateResponse"];
export type AdvocateCreate = components["schemas"]["AdvocateCreateRequest"];
export type AdvocateUpdate = components["schemas"]["AdvocateUpdateRequest"];
export type Panel = components["schemas"]["PanelResponse"];
export type Opinion = components["schemas"]["OpinionResponse"];
export type OperationOpinions = components["schemas"]["OperationOpinionsResponse"];
export type ProposalOpinions = components["schemas"]["ProposalOpinionsResponse"];
export type AskAdvocates = components["schemas"]["AskAdvocatesRequest"];
export type Stance = components["schemas"]["Stance"];
export type StaleReason = components["schemas"]["StaleReason"];
export type PipelineRun = components["schemas"]["PipelineRunResponse"];

class AdvocatesService extends BaseService {
  /** The workspace's advocates by name; retired ones too when asked. */
  async listAdvocates(includeRetired = false): Promise<Advocate[]> {
    const response = await this.get<components["schemas"]["AdvocateListResponse"]>(
      "/api/advocates",
      includeRetired ? { include_retired: true } : undefined,
    );
    return response.items;
  }

  /** Define an advocate, at version 1, on no panel. */
  async createAdvocate(data: AdvocateCreate): Promise<Advocate> {
    return this.post<Advocate>("/api/advocates", data);
  }

  /** Edit an advocate's persona: only the fields sent change; a change bumps its version. */
  async updateAdvocate(id: string, data: AdvocateUpdate): Promise<Advocate> {
    return this.patch<Advocate>(`/api/advocates/${encodeURIComponent(id)}`, data);
  }

  /** Retire an advocate: it leaves every panel; its opinions are kept. */
  async retireAdvocate(id: string): Promise<Advocate> {
    return this.delete<Advocate>(`/api/advocates/${encodeURIComponent(id)}`);
  }

  /** The advocates on a taxonomy's panel, by name. */
  async getPanel(taxonomyId: string): Promise<Panel> {
    return this.get<Panel>(`/api/taxonomies/${encodeURIComponent(taxonomyId)}/advocates`);
  }

  /** Replace a taxonomy's panel; an empty list clears it. */
  async setPanel(taxonomyId: string, advocateIds: string[]): Promise<Panel> {
    return this.put<Panel>(`/api/taxonomies/${encodeURIComponent(taxonomyId)}/advocates`, {
      advocate_ids: advocateIds,
    });
  }

  /** The advocates' opinions on a proposal, by operation; stale ones are marked, not dropped. */
  async getOpinions(proposalId: string): Promise<ProposalOpinions> {
    return this.get<ProposalOpinions>(`/api/proposals/${encodeURIComponent(proposalId)}/opinions`);
  }

  /** Start an advocate_review run: the panel is asked unless `request` names others. */
  async askAdvocates(proposalId: string, request?: AskAdvocates): Promise<PipelineRun> {
    return this.post<PipelineRun>(
      `/api/proposals/${encodeURIComponent(proposalId)}/opinions/runs`,
      request,
    );
  }
}

export const advocatesService = new AdvocatesService();
