import { test } from "node:test";
import assert from "node:assert/strict";
import { resolveTheme } from "../src/theme-preference.ts";

test("saved theme preference takes precedence over the system preference", () => {
  assert.equal(resolveTheme("dark", false), "dark");
  assert.equal(resolveTheme("light", true), "light");
});

test("system preference is used when no valid theme is saved", () => {
  assert.equal(resolveTheme(null, true), "dark");
  assert.equal(resolveTheme(null, false), "light");
  assert.equal(resolveTheme("unknown", true), "dark");
});
