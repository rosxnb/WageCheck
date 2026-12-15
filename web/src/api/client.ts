import createClient from "openapi-fetch";
import type { components, paths } from "./schema";

type Schemas = components["schemas"];
export type Facts = Schemas["PayFacts-Output"];
export type Decision = Schemas["Decision"];
export type DecisionRecord = Schemas["DecisionRecord"];
export type Citations = Schemas["Citations"];
export type CheckResponse = Schemas["CheckResponse"];
export type ReplayResponse = Schemas["ReplayResponse"];
export type ExtractedDocument = Schemas["ExtractedDocument"];
export type Evidence = Schemas["Evidence"];
export type Sample = Schemas["Sample"];
export type Audit = Schemas["Audit"];
export type Verdict = Schemas["Verdict"];
export type Deployment = Schemas["Deployment"];

const http = createClient<paths>({
  baseUrl: globalThis.location?.origin,
  fetch: (request) => globalThis.fetch(request), // looked up per call, so tests can replace it
});

/** A message that is safe and useful to show to the person using the app. */
export class ApiError extends Error {}

type Result<T> = { data?: T; error?: unknown; response: Response };

async function unwrap<T>(request: Promise<Result<T>>): Promise<T> {
  let result: Result<T>;
  try {
    result = await request;
  } catch {
    throw new ApiError("The WageCheck server is not responding. Check that it is running.");
  }
  if (result.data !== undefined) return result.data;
  throw new ApiError(describe(result.error, result.response.status));
}

function describe(error: unknown, status: number): string {
  const detail = (error as { detail?: unknown } | undefined)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d: { loc?: unknown[]; msg?: string }) => `${d.loc?.at(-1) ?? "input"}: ${d.msg}`)
      .join(". ");
  }
  return `The server answered with an error (${status}).`;
}

function fileBody(file: File): FormData {
  const form = new FormData();
  form.append("file", file);
  return form;
}

export const api = {
  samples: () => unwrap(http.GET("/api/samples")),
  sample: (sample_id: string) =>
    unwrap(http.GET("/api/samples/{sample_id}", { params: { path: { sample_id } } })),
  extractText: (text: string) => unwrap(http.POST("/api/extract", { body: { text } })),
  extractFile: (file: File) =>
    unwrap(
      http.POST("/api/extract-file", {
        body: { file: "" },
        bodySerializer: () => fileBody(file),
      }),
    ),
  check: (facts: Facts, extraction?: ExtractedDocument["extraction"]) =>
    unwrap(
      http.POST("/api/check", {
        body: {
          facts,
          document_sha256: extraction?.document_sha256 ?? null,
          extraction_model: extraction?.model ?? null,
        },
      }),
    ),
  deployment: () => unwrap(http.GET("/api/deployment")),
  decisions: (ids?: string[]) =>
    unwrap(http.GET("/api/decisions", { params: { query: ids ? { ids } : {} } })),
  decision: (decision_id: string) =>
    unwrap(http.GET("/api/decisions/{decision_id}", { params: { path: { decision_id } } })),
  audit: (file: File) =>
    unwrap(
      http.POST("/api/audit", { body: { file: "" }, bodySerializer: () => fileBody(file) }),
    ),
  auditExport: (file: File) =>
    unwrap(
      http.POST("/api/audit/export", {
        body: { file: "" },
        bodySerializer: () => fileBody(file),
        parseAs: "blob",
      }) as Promise<Result<Blob>>,
    ),
  rates: () => unwrap(http.GET("/api/rates")),
};
