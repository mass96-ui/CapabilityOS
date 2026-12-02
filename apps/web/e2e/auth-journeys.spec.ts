import { type Page, expect, test } from "@playwright/test";

const apiBaseUrl = "http://localhost:8000/api/v1";
const learner = createUser("learner-1", "learner");

function createUser(id: string, role: string, isSuperuser = false) {
  return {
    id,
    email: `${id}@capabilityos.dev`,
    username: id,
    first_name: role === "learner" ? "Taylor" : role,
    last_name: "Test",
    is_active: true,
    is_verified: true,
    is_superuser: isSuperuser,
    role,
    created_at: "2026-01-01T00:00:00Z",
    updated_at: "2026-01-01T00:00:00Z",
  };
}

async function mockApi(page: Page, user: ReturnType<typeof createUser>) {
  let createdMission: Record<string, unknown> | null = null;
  await page.route(`${apiBaseUrl}/**`, async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname.replace("/api/v1", "");

    if (path === "/auth/register" && request.method() === "POST") {
      await route.fulfill({
        status: 201,
        json: {
          message: "Verification email sent",
          email: user.email,
          username: user.username,
          is_verified: false,
        },
      });
      return;
    }

    if ((path === "/auth/verify-email" || path === "/auth/login") && request.method() === "POST") {
      await route.fulfill({
        json: {
          access_token: "test-access-token",
          refresh_token: "test-refresh-token",
          token_type: "bearer",
          expires_in: 3600,
          user,
        },
      });
      return;
    }

    if (path === "/auth/me") {
      await route.fulfill({ json: user });
      return;
    }

    if (path === `/users/${user.id}/capabilities` || path === "/capabilities") {
      await route.fulfill({ json: [] });
      return;
    }

    if (path === "/projects" && request.method() === "GET") {
      await route.fulfill({ json: createdMission ? [createdMission] : [] });
      return;
    }

    if (path === "/projects" && request.method() === "POST") {
      createdMission = {
        ...request.postDataJSON(),
        id: "mission-1",
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      };
      await route.fulfill({
        status: 201,
        json: createdMission,
      });
      return;
    }

    if (path === "/projects/mission-1" && request.method() === "GET") {
      await route.fulfill({
        status: createdMission ? 200 : 404,
        json: createdMission || { detail: "Mission not found" },
      });
      return;
    }

    if (path === "/projects/mission-1/requirements") {
      await route.fulfill({ json: [] });
      return;
    }

    if (path === `/projects/owner/${user.id}`) {
      await route.fulfill({ json: [] });
      return;
    }

    if (path === "/learner/passport") {
      await route.fulfill({
        json: {
          user_id: user.id,
          generated_at: "2026-01-01T00:00:00Z",
          capabilities: [],
          assessment_history: [
            {
              attempt_id: "attempt-1",
              assessment_title: "API fundamentals",
              status: "submitted",
              percentage: 85,
              submitted_at: "2026-01-01T00:00:00Z",
            },
          ],
          project_experience: [],
        },
      });
      return;
    }

    await route.fulfill({
      status: 404,
      contentType: "application/json",
      body: JSON.stringify({ detail: "No browser mock for this endpoint" }),
    });
  });
}

async function signIn(page: Page, user: ReturnType<typeof createUser>) {
  await mockApi(page, user);
  await page.goto("/login");
  await page.locator('input[type="email"]').fill(user.email);
  await page.locator('input[type="password"]').fill("Password123!");
  await page.getByRole("button", { name: "Sign In to Workspace" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
}

test("learner registers, verifies email OTP, and reaches the dashboard", async ({ page }) => {
  await mockApi(page, learner);
  await page.goto("/register");
  await page.locator('input[placeholder="Alex"]').fill("Taylor");
  await page.locator('input[placeholder="Morgan"]').fill("Test");
  await page.locator('input[placeholder="alexm"]').fill(learner.username);
  await page.locator('input[placeholder="alex@capabilityos.dev"]').fill(learner.email);
  await page.locator('input[type="password"]').nth(0).fill("Password123!");
  await page.locator('input[type="password"]').nth(1).fill("Password123!");

  const registrationRequestPromise = page.waitForRequest(
    (request) => request.url().endsWith("/auth/register") && request.method() === "POST",
  );
  await page.getByRole("button", { name: "Register Account" }).click();
  const registrationRequest = await registrationRequestPromise;
  const registrationPayload = registrationRequest.postDataJSON() as Record<string, unknown>;
  expect(registrationPayload).not.toHaveProperty("role");
  expect(registrationPayload).not.toHaveProperty("is_superuser");

  await expect(page).toHaveURL(/\/verify-email/);
  await page.locator("#email").fill(learner.email);
  await page.locator("#otp").fill("123456");
  const verificationRequestPromise = page.waitForRequest(
    (request) => request.url().endsWith("/auth/verify-email") && request.method() === "POST",
  );
  await page.getByRole("button", { name: "Verify Email" }).click();
  const verificationRequest = await verificationRequestPromise;
  expect(verificationRequest.postDataJSON()).toMatchObject({
    email: learner.email,
    otp: "123456",
  });

  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("heading", { name: "Welcome back, Taylor!" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Assessment history" })).toBeVisible();
  await expect(page.getByText("API fundamentals")).toBeVisible();
});

for (const principal of [
  { title: "manager", user: createUser("manager-1", "manager") },
  { title: "platform admin", user: createUser("admin-1", "admin") },
  {
    title: "CEO platform superuser",
    user: createUser("ceo-1", "learner", true),
  },
]) {
  test(`${principal.title} can access the manager workspace`, async ({ page }) => {
    await signIn(page, principal.user);
    await page.goto("/manager/dashboard");
    await expect(page.getByRole("button", { name: /New Project/ })).toBeVisible();
    await expect(
      page.getByText(principal.user.role === "manager" ? "Manager" : "Platform admin"),
    ).toBeVisible();
  });
}

test("learner is redirected away from the manager workspace", async ({ page }) => {
  await signIn(page, learner);
  await page.goto("/manager/dashboard");
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("link", { name: /Adaptive Journey/ })).toBeVisible();
  await expect(page.getByRole("button", { name: /New Project/ })).toHaveCount(0);
});

test("manager can publish an engineering mission with a brief and evaluation criteria", async ({
  page,
}) => {
  const manager = createUser("mission-manager", "manager");
  await signIn(page, manager);
  await page.goto("/manager/dashboard");
  await page.getByRole("button", { name: /New Project/ }).click();

  await page.getByLabel("Mission title").fill("Ship an API integration");
  await page.locator("#create-project-deadline").fill("2026-12-30");
  await page.getByLabel("Task description").fill("Implement a reliable integration.");
  await page.getByLabel("Deliverables (one per line)").fill("Working integration\nAutomated tests");
  await page
    .getByLabel("Evaluation criteria (one per line)")
    .fill("Contract compliance\nRegression coverage");
  await page.locator("#create-project-status").selectOption("open");

  const createRequestPromise = page.waitForRequest(
    (request) => request.url().endsWith("/projects") && request.method() === "POST",
  );
  await page.getByRole("button", { name: "Create Mission" }).click();
  const createRequest = await createRequestPromise;

  expect(createRequest.postDataJSON()).toMatchObject({
    name: "Ship an API integration",
    description: "Implement a reliable integration.",
    deadline: "2026-12-30T23:59:59.000Z",
    deliverables: ["Working integration", "Automated tests"],
    evaluation_criteria: ["Contract compliance", "Regression coverage"],
    status: "open",
    owner_id: manager.id,
  });
  await expect(page.getByRole("heading", { name: "Create Engineering Mission" })).toHaveCount(0);

  await page.goto("/projects");
  await page.getByRole("link", { name: "View Details" }).click();
  await expect(page.getByRole("heading", { name: "Ship an API integration" })).toBeVisible();
  await expect(page.getByText("Working integration")).toBeVisible();
  await expect(page.getByText("Contract compliance")).toBeVisible();
  await expect(page.locator('time[datetime^="2026-12-30"]')).toBeVisible();
});
