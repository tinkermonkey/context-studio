// validate-selectors is a whole-project check (it scans all of src/ and e2e/),
// so we run it once via a function — ignoring the staged file list lint-staged
// would otherwise append — whenever a commit touches code or the registry.
// The selector registry is kept prettier-formatted: format it when staged, so edits by hand or
// by `validate-selectors --write` never leave it needing a reformat.
export default {
  "selector-registry.yaml": "prettier --write",
  "*.{ts,tsx,jsx,js,yaml,yml}": () => "npm run validate-selectors",
};
