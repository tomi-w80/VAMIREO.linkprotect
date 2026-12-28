import { describe, it, expect } from "vitest";
import { getToken, messages } from "./api";
describe("Portal", () => {
  it("accepts only signed-token shape", () => {
    const token = "a".repeat(48) + "." + "b".repeat(64);
    expect(getToken("#token=" + token)).toBe(token);
    expect(getToken("#token=https://example.com")).toBeNull();
    expect(getToken("")).toBeNull();
  });
  it("never promises that a released page is safe", () => {
    expect(messages.approved.description).toMatch(/keine Garantie/);
    expect(messages.blocked.description).toMatch(/nicht geöffnet/);
  });
});
