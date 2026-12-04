import { BaseService } from "./base";
import type { components } from "@/api/types";

type PipelineTypeResponse = components["schemas"]["PipelineTypeResponse"];
/** An implementation of a pipeline type; `is_default` marks the one the server runs when none is named. */
export type PipelineImplementation = components["schemas"]["ImplementationResponse"];
/** A configuration of an implementation; `is_default` marks the one its implementation runs with when none is named. */
export type PipelineConfiguration = components["schemas"]["PipelineConfigurationResponse"];
type ImplementationResponse = PipelineImplementation;
type PipelineConfigurationResponse = PipelineConfiguration;
type PipelineConfigurationCreateRequest =
  components["schemas"]["PipelineConfigurationCreateRequest"];
type PipelineConfigurationUpdateRequest =
  components["schemas"]["PipelineConfigurationUpdateRequest"];
type PipelineRunRequest = components["schemas"]["PipelineRunRequest"];
type PipelineRunResponse = components["schemas"]["PipelineRunResponse"];
type ListPipelineRuns = components["schemas"]["ListResponse_PipelineRunResponse_"];
export type ApplyRunResponse = components["schemas"]["ApplyRunResponse"];
/** Why apply skipped a candidate (values of ApplyRunResponse.skip_reasons). */
export type SkipReason = NonNullable<ApplyRunResponse["skip_reasons"]>[string];
export type ApplyRunRequest = components["schemas"]["ApplyRunRequest"];
type RevertRunResponse = components["schemas"]["RevertRunResponse"];
type BatchResponse = components["schemas"]["BatchResponse"];
type EnqueueBatchRunsResponse = components["schemas"]["EnqueueBatchRunsResponse"];
type CancelBatchResponse = components["schemas"]["CancelBatchResponse"];
type ResumeBatchResponse = components["schemas"]["ResumeBatchResponse"];
type ListChangeEvents = components["schemas"]["ListResponse_VersioningChangeEventResponse_"];
export type SourceSpan = components["schemas"]["SourceSpanSchema"];
export type NodeReference = components["schemas"]["NodeReference"];
export type PredicateReference = components["schemas"]["PredicateReference"];
export type TripleCandidate = components["schemas"]["TripleCandidate"];
export type SchemaClassCandidate = components["schemas"]["SchemaClassCandidate"];
export type SchemaPropertyCandidate = components["schemas"]["SchemaPropertyCandidate"];
export type SchemaConnectionCandidate = components["schemas"]["SchemaConnectionCandidate"];
export type SchemaAttributeCandidate = components["schemas"]["SchemaAttributeCandidate"];
export type SchemaExtractionCandidate =
  | SchemaClassCandidate
  | SchemaPropertyCandidate
  | SchemaAttributeCandidate
  | SchemaConnectionCandidate;
/** Discriminated union returned by every /runs/{id}/*candidates endpoint. */
export type CandidateItem =
  | SchemaExtractionCandidate
  | TripleCandidate
  | components["schemas"]["GroundingCandidate"]
  | components["schemas"]["RefinementCandidate"];

/** What a configuration itself sets; a null temperature or max_tokens is left to the default configuration. */
export type ParameterSettings = components["schemas"]["PipelineConfigurationParameterSettings"];

/** The range the API accepts for one parameter, as its schema states it. */
export interface NumberBounds {
  minimum?: number;
  maximum?: number;
}
export type ParameterBounds = Partial<Record<keyof ParameterSettings, NumberBounds>>;

interface SchemaProperty extends NumberBounds {
  anyOf?: NumberBounds[];
}

export interface RunListParams {
  limit?: number;
  offset?: number;
  pipeline_type?: string;
  implementation_id?: string;
  status?: string;
  start_date?: string;
  end_date?: string;
  applied?: "applied" | "not-applied";
  /** Only runs started from this extraction example. */
  example_id?: string;
}

export interface ApplyParams {
  /** Ignored by the server when the body carries accepted_candidate_ids. */
  confidence_threshold?: number;
  node_id?: string;
}

class PipelineService extends BaseService {
  // Discovery
  async listTypes(): Promise<PipelineTypeResponse[]> {
    return this.get<PipelineTypeResponse[]>("/api/pipelines/types");
  }

  async listImplementations(type: string): Promise<ImplementationResponse[]> {
    return this.get<ImplementationResponse[]>(`/api/pipelines/types/${type}/implementations`);
  }

  async listConfigurations(type: string, implId: string): Promise<PipelineConfigurationResponse[]> {
    return this.get<PipelineConfigurationResponse[]>(
      `/api/pipelines/types/${type}/implementations/${implId}/configurations`,
    );
  }

  /**
   * The bounds the API puts on a configuration's parameters, read from the
   * schema the server publishes so the form and the server cannot disagree.
   */
  async getParameterBounds(): Promise<ParameterBounds> {
    const spec = await this.get<{
      components?: { schemas?: Record<string, { properties?: Record<string, SchemaProperty> }> };
    }>("/openapi.json");
    const properties =
      spec.components?.schemas?.PipelineConfigurationParameterSettings?.properties ?? {};
    const bounds: ParameterBounds = {};
    for (const [name, property] of Object.entries(properties)) {
      // An optional parameter is "a number or null": the number variant carries the range.
      const ranged = [property, ...(property.anyOf ?? [])].find(
        (p) => p.minimum !== undefined || p.maximum !== undefined,
      );
      if (ranged) {
        bounds[name as keyof ParameterSettings] = {
          minimum: ranged.minimum,
          maximum: ranged.maximum,
        };
      }
    }
    return bounds;
  }

  // Configuration CRUD
  async createConfiguration(
    type: string,
    implId: string,
    body: PipelineConfigurationCreateRequest,
  ): Promise<PipelineConfigurationResponse> {
    return this.post<PipelineConfigurationResponse>(
      `/api/pipelines/types/${type}/implementations/${implId}/configurations`,
      body,
    );
  }

  async getConfiguration(configId: string): Promise<PipelineConfigurationResponse> {
    return this.get<PipelineConfigurationResponse>(`/api/pipeline_configurations/${configId}`);
  }

  async updateConfiguration(
    configId: string,
    body: PipelineConfigurationUpdateRequest,
  ): Promise<PipelineConfigurationResponse> {
    return this.put<PipelineConfigurationResponse>(
      `/api/pipeline_configurations/${configId}`,
      body,
    );
  }

  async deleteConfiguration(configId: string): Promise<void> {
    return this.delete<void>(`/api/pipeline_configurations/${configId}`);
  }

  // Execution
  async runPipeline(type: string, request: PipelineRunRequest): Promise<PipelineRunResponse> {
    return this.post<PipelineRunResponse>(`/api/pipelines/${type}/run`, request, undefined, {
      timeout: 120_000,
    });
  }

  // Runs
  async getRun(runId: string): Promise<PipelineRunResponse> {
    return this.get<PipelineRunResponse>(`/api/pipelines/runs/${runId}`);
  }

  /** Cancel a pending or background run; poll it until its status is `cancelled`. */
  async cancelRun(runId: string): Promise<PipelineRunResponse> {
    return this.post<PipelineRunResponse>(`/api/pipelines/runs/${runId}/cancel`, undefined);
  }

  /** The library of example paragraphs for trying extraction. */

  async listRuns(params?: RunListParams): Promise<ListPipelineRuns> {
    return this.get<ListPipelineRuns>(
      "/api/pipelines/runs",
      params as unknown as Record<string, unknown>,
    );
  }

  async getCandidates(runId: string): Promise<CandidateItem[]> {
    return this.get<CandidateItem[]>(`/api/pipelines/runs/${runId}/candidates`);
  }

  async getRunChangeEvents(
    runId: string,
    offset: number = 0,
    limit: number = 100,
  ): Promise<ListChangeEvents> {
    return this.get<ListChangeEvents>(`/api/pipelines/runs/${runId}/change-events`, {
      offset,
      limit,
    });
  }

  // Materialization
  /**
   * Apply a node suggestion run (grounding or refinement). Query params carry the node
   * and threshold; the optional body carries the accepted candidate ids.
   */
  async applyRun(
    runId: string,
    params: ApplyParams,
    body?: ApplyRunRequest,
  ): Promise<ApplyRunResponse> {
    return this.post<ApplyRunResponse>(
      `/api/pipelines/runs/${runId}/apply`,
      body,
      params as unknown as Record<string, unknown>,
    );
  }

  async revertRun(runId: string): Promise<RevertRunResponse> {
    return this.post<RevertRunResponse>(`/api/pipelines/runs/${runId}/revert`, undefined);
  }

  // Batch (scaffolded, deferred)
  async createBatch(data: unknown): Promise<BatchResponse> {
    return this.post<BatchResponse>("/api/pipelines/batches", data);
  }

  async getBatch(batchId: string): Promise<BatchResponse> {
    return this.get<BatchResponse>(`/api/pipelines/batches/${batchId}`);
  }

  async enqueueBatchRuns(batchId: string, data: unknown): Promise<EnqueueBatchRunsResponse> {
    return this.post<EnqueueBatchRunsResponse>(`/api/pipelines/batches/${batchId}/runs`, data);
  }

  async cancelBatch(batchId: string): Promise<CancelBatchResponse> {
    return this.post<CancelBatchResponse>(`/api/pipelines/batches/${batchId}/cancel`, undefined);
  }

  async resumeBatch(batchId: string): Promise<ResumeBatchResponse> {
    return this.post<ResumeBatchResponse>(`/api/pipelines/batches/${batchId}/resume`, undefined);
  }
}

export const pipelineService = new PipelineService();
