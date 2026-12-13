/**
 * The back end refuses a query parameter an endpoint does not declare (422, #2027), so
 * every query parameter the services send must be one the OpenAPI spec declares. Checks
 * the names, not which endpoint takes them: the `*Params` / `*Filters` interfaces of the
 * services and the `{ ... }` objects they pass as a request's query.
 */

import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const servicesDir = join(__dirname, "..", "services");
const specPath = join(
  __dirname,
  "..",
  "..",
  "..",
  "..",
  "local-server",
  "documentation",
  "openapi.json",
);

interface Operation {
  parameters?: { name: string; in: string }[];
}

function declaredQueryParams(): Set<string> {
  const spec = JSON.parse(readFileSync(specPath, "utf8")) as {
    paths: Record<string, Record<string, Operation>>;
  };
  const names = new Set<string>();
  for (const path of Object.values(spec.paths)) {
    for (const operation of Object.values(path)) {
      for (const parameter of operation.parameters ?? []) {
        if (parameter.in === "query") names.add(parameter.name);
      }
    }
  }
  return names;
}

/** Property names of every `interface XParams|XFilters|XQuery { ... }` in the source. */
function interfaceProperties(source: string): string[] {
  const names: string[] = [];
  for (const block of source.matchAll(
    /interface\s+\w*(?:Params|Filters|Query)\b[^{]*\{([^}]*)\}/g,
  )) {
    for (const property of block[1].matchAll(/^\s*(\w+)\??\s*:/gm)) names.push(property[1]);
  }
  return names;
}

/** Keys of an object literal passed as the query of `this.get(url, { a, b: 1 })`. */
function inlineQueryKeys(source: string): string[] {
  const names: string[] = [];
  for (const call of source.matchAll(/this\.get(?:<[^>]*>)?\(\s*[^,()]+,\s*\{([^}]*)\}/g)) {
    for (const key of call[1].matchAll(/(?:^|,)\s*(\w+)\s*(?=[:,}]|$)/g)) names.push(key[1]);
  }
  return names;
}

describe("query parameters the services send", () => {
  const declared = declaredQueryParams();
  const files = readdirSync(servicesDir).filter((f) => f.endsWith(".ts"));

  it("finds the spec and the services", () => {
    expect(declared.has("status")).toBe(true);
    expect(files.length).toBeGreaterThan(5);
  });

  it.each(files)("%s sends only parameters the API declares", (file) => {
    const source = readFileSync(join(servicesDir, file), "utf8");
    const sent = [...interfaceProperties(source), ...inlineQueryKeys(source)];

    expect(sent.filter((name) => !declared.has(name))).toEqual([]);
  });
});
