import { afterEach, describe, expect, it, vi } from "vitest";
import { apiRequest, setAuthCallbacks } from "./api";

function installBrowserStorage(values: Record<string, string>) {
  const store = new Map(Object.entries(values));
  const storage = {
    getItem: vi.fn((key: string) => store.get(key) ?? null),
    setItem: vi.fn((key: string, value: string) => store.set(key, value)),
    removeItem: vi.fn((key: string) => store.delete(key)),
  };

  vi.stubGlobal("window", {});
  vi.stubGlobal("localStorage", storage);
  return storage;
}

function jsonResponse(body: unknown, status: number) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

afterEach(() => {
  setAuthCallbacks(null, null);
  vi.unstubAllGlobals();
  vi.useRealTimers();
  vi.restoreAllMocks();
});

describe("apiRequest authentication", () => {
  it("does not recursively refresh when the refresh token is rejected", async () => {
    installBrowserStorage({ access_token: "expired-access" });
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse({ detail: "Access token expired" }, 401))
      .mockResolvedValueOnce(jsonResponse({ detail: "Refresh token expired" }, 401));
    const onUnauthorized = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    setAuthCallbacks("expired-refresh", onUnauthorized);

    await expect(apiRequest("/protected")).rejects.toThrow("Access token expired");

    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(onUnauthorized).toHaveBeenCalledOnce();
  });

  it("stores rotated tokens and notifies the auth provider after refresh", async () => {
    const storage = installBrowserStorage({
      access_token: "old-access",
      refresh_token: "old-refresh",
    });
    const refreshedSession = {
      access_token: "new-access",
      refresh_token: "new-refresh",
      token_type: "bearer",
      expires_in: 3600,
      user: {
        id: "user-id",
        email: "learner@example.com",
        username: "learner",
        first_name: "Test",
        last_name: "Learner",
        is_active: true,
        is_verified: true,
        is_superuser: false,
        role: "learner",
        created_at: "",
        updated_at: "",
      },
    };
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse({ detail: "Access token expired" }, 401))
      .mockResolvedValueOnce(jsonResponse(refreshedSession, 200))
      .mockResolvedValueOnce(jsonResponse({ success: true }, 200));
    const onTokensRefreshed = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    setAuthCallbacks("old-refresh", vi.fn(), onTokensRefreshed);

    await expect(apiRequest("/protected")).resolves.toEqual({ success: true });

    expect(storage.setItem).toHaveBeenCalledWith("access_token", "new-access");
    expect(storage.setItem).toHaveBeenCalledWith("refresh_token", "new-refresh");
    expect(onTokensRefreshed).toHaveBeenCalledWith(refreshedSession);
  });

  it("rejects requests that exceed the request timeout", async () => {
    vi.useFakeTimers();
    const fetchMock = vi.fn(
      (_input: RequestInfo | URL, init?: RequestInit) =>
        new Promise<Response>((_resolve, reject) => {
          init?.signal?.addEventListener(
            "abort",
            () => reject(new DOMException("Aborted", "AbortError")),
            { once: true },
          );
        }),
    );
    vi.stubGlobal("fetch", fetchMock);
    const request = apiRequest("/slow");
    const rejection = expect(request).rejects.toThrow("Request timed out. Please try again.");

    await vi.advanceTimersByTimeAsync(10_000);

    await rejection;
  });
});
