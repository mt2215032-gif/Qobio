import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "@/lib/api";
import { safeNext } from "@/app/(public)/login/form";

const json = (status: number, body: unknown) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

describe("api client", () => {
  const fetchMock = vi.fn();
  beforeEach(() => {
    vi.stubGlobal("fetch", fetchMock);
    document.cookie = "qubico_csrf=; max-age=0; path=/";
  });
  afterEach(() => {
    fetchMock.mockReset();
    vi.unstubAllGlobals();
  });

  it("does not send a CSRF token on GET", async () => {
    fetchMock.mockResolvedValueOnce(json(200, { ok: true }));
    await api("/x");
    expect(fetchMock.mock.calls[0][1].headers["X-CSRF-Token"]).toBeUndefined();
  });

  it("sends the CSRF cookie value on unsafe methods", async () => {
    document.cookie = "qubico_csrf=tok123; path=/";
    fetchMock.mockResolvedValueOnce(json(200, {}));
    await api("/x", { method: "POST", body: { a: 1 } });
    const init = fetchMock.mock.calls[0][1];
    expect(init.headers["X-CSRF-Token"]).toBe("tok123");
    expect(init.body).toBe('{"a":1}');
    expect(init.credentials).toBe("same-origin");
  });

  it("fetches a CSRF token when the cookie is missing", async () => {
    fetchMock.mockResolvedValueOnce(json(200, { csrf_token: "fresh" })).mockResolvedValueOnce(json(200, {}));
    await api("/x", { method: "DELETE" });
    expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/auth/csrf");
    expect(fetchMock.mock.calls[1][1].headers["X-CSRF-Token"]).toBe("fresh");
  });

  it("turns the error envelope into ApiError", async () => {
    fetchMock.mockResolvedValueOnce(json(422, { error: { code: "validation_error", message: "bad", request_id: "r1", details: { fields: [] } } }));
    const err = (await api("/x").catch((e) => e)) as ApiError;
    expect(err).toBeInstanceOf(ApiError);
    expect([err.status, err.code, err.requestId]).toEqual([422, "validation_error", "r1"]);
    expect(err.details).toEqual({ fields: [] });
  });

  it("returns null for 204 and maps network failures", async () => {
    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));
    expect(await api("/x")).toBeNull();
    fetchMock.mockRejectedValueOnce(new TypeError("offline"));
    expect(((await api("/x").catch((e) => e)) as ApiError).code).toBe("network");
  });
});

describe("safeNext (open-redirect guard)", () => {
  it.each([
    ["/career?tab=plan", "/career?tab=plan"],
    [null, "/dashboard"],
    ["https://evil.example", "/dashboard"],
    ["//evil.example", "/dashboard"],
    ["/\\evil.example", "/dashboard"],
    ["javascript:alert(1)", "/dashboard"],
  ])("%s → %s", (input, expected) => {
    expect(safeNext(input)).toBe(expected);
  });
});
