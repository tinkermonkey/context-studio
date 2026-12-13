import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { APP_VERSION, APP_VERSION_LABEL } from "../appVersion";

const packageVersion = (
  JSON.parse(readFileSync(path.resolve(__dirname, "../../package.json"), "utf-8")) as {
    version: string;
  }
).version;

describe("app version", () => {
  it("is package.json's version", () => {
    expect(APP_VERSION).toBe(packageVersion);
  });

  it("is the header label, with the LOCAL suffix", () => {
    expect(APP_VERSION_LABEL).toBe(`v${packageVersion} · LOCAL`);
  });
});
