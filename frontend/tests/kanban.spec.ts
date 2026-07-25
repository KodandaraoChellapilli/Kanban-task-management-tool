import { expect, test, type APIRequestContext, type Locator, type Page } from "@playwright/test";

const baselineBoard = {
  columnOrder: ["backlog", "ready", "inProgress", "review", "done"],
  columns: {
    backlog: {
      id: "backlog",
      title: "Backlog",
      cardIds: ["card-1", "card-2"],
    },
    ready: {
      id: "ready",
      title: "Ready",
      cardIds: ["card-3"],
    },
    inProgress: {
      id: "inProgress",
      title: "In Progress",
      cardIds: ["card-4"],
    },
    review: {
      id: "review",
      title: "Review",
      cardIds: [],
    },
    done: {
      id: "done",
      title: "Done",
      cardIds: ["card-5"],
    },
  },
  cards: {
    "card-1": {
      id: "card-1",
      title: "Design board shell",
      details: "Create a clean layout with responsive columns and spacing.",
    },
    "card-2": {
      id: "card-2",
      title: "Define Kanban palette",
      details: "Apply accent yellow, blue, purple, navy, and gray text tokens.",
    },
    "card-3": {
      id: "card-3",
      title: "Plan drag interactions",
      details: "Keep movement intuitive with clear drag handle affordances.",
    },
    "card-4": {
      id: "card-4",
      title: "Build card form",
      details: "Support title and details only, with simple validation.",
    },
    "card-5": {
      id: "card-5",
      title: "MVP scope freeze",
      details: "Exclude archive, filters, persistence, and user management.",
    },
  },
} as const;

async function resetBoard(request: APIRequestContext) {
  const loginResponse = await request.post("/api/login", {
    data: { username: "user", password: "password" },
  });
  expect(loginResponse.ok()).toBeTruthy();

  const saveResponse = await request.post("/api/board/me", {
    data: baselineBoard,
  });
  expect(saveResponse.ok()).toBeTruthy();
}

async function loginViaUi(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Username").fill("user");
  await page.getByLabel("Password").fill("password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Kanban Project" })).toBeVisible();
}

async function dragCardToColumn(card: Locator, column: Locator) {
  const cardBox = await card.boundingBox();
  const columnBox = await column.boundingBox();

  if (!cardBox || !columnBox) {
    throw new Error("Unable to compute drag coordinates.");
  }

  await card.page().mouse.move(cardBox.x + cardBox.width / 2, cardBox.y + cardBox.height / 2);
  await card.page().mouse.down();
  await card.page().mouse.move(columnBox.x + columnBox.width / 2, columnBox.y + columnBox.height / 2, {
    steps: 12,
  });
  await card.page().mouse.up();
}

test("kanban MVP flows", async ({ page, request }) => {
  await resetBoard(request);
  await loginViaUi(page);

  await expect(page.locator("section[data-testid^='column-']")).toHaveCount(5);
  await expect(page.getByText("Design board shell")).toBeVisible();

  const backlogColumn = page.getByTestId("column-backlog");
  await backlogColumn.getByTestId("rename-column-backlog").click();
  await backlogColumn.locator(".rename-form input").fill("Ideas");
  await backlogColumn.getByRole("button", { name: "Save" }).click();
  await expect(backlogColumn.getByTestId("column-title-backlog")).toHaveText("Ideas");

  const readyColumn = page.getByTestId("column-ready");
  await readyColumn.getByTestId("add-card-ready").click();
  await readyColumn.locator("[data-testid='new-card-form-ready'] input").fill("Write tests");
  await readyColumn
    .locator("[data-testid='new-card-form-ready'] textarea")
    .fill("Cover core state transitions.");
  await readyColumn.locator("[data-testid='new-card-form-ready']").getByRole("button", { name: "Save" }).click();
  await expect(readyColumn.getByText("Write tests")).toBeVisible();
  await readyColumn.locator(".kanban-card", { hasText: "Write tests" }).getByRole("button", { name: "Delete" }).click();
  await expect(readyColumn.getByText("Write tests")).toHaveCount(0);

  const firstBacklogCard = backlogColumn.locator(".kanban-card", { hasText: "Design board shell" }).first();
  const secondBacklogCard = backlogColumn.locator(".kanban-card", { hasText: "Define Kanban palette" }).first();
  await dragCardToColumn(firstBacklogCard, secondBacklogCard);
  await expect(backlogColumn.locator(".kanban-card h3").first()).toHaveText("Define Kanban palette");

  const reviewColumn = page.getByTestId("column-review");
  const draggedCard = page.locator(".kanban-card", { hasText: "Define Kanban palette" }).first();
  await dragCardToColumn(draggedCard, reviewColumn);

  await expect(reviewColumn.getByText("Define Kanban palette")).toBeVisible();
});

test("ai insights are read-only and show board analysis", async ({ page, request }) => {
  await resetBoard(request);

  await page.route("**/api/ai/board", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        response: "The backlog is healthy, but the review column is overloaded. Consider moving one task to In Progress.",
        insights: {
          priorityRecommendation: "Review the oldest task in the Review column first.",
          blockedTaskCount: "2 tasks appear blocked in Review.",
          riskSummary: "Tasks in Review are at risk of slipping this sprint.",
        },
      }),
    });
  });

  await loginViaUi(page);

  await page.getByRole("button", { name: "AI Insights" }).click();
  await page.getByPlaceholder("Ask AI about board status...").fill("Which tasks appear blocked?");
  await page.getByRole("button", { name: "Send" }).click();

  await expect(page.getByText("The backlog is healthy, but the review column is overloaded. Consider moving one task to In Progress.")).toBeVisible();
  await expect(page.locator(".ai-insights").getByRole("heading", { name: "AI Insights" })).toBeVisible();
  await expect(page.getByText("Priority Recommendation:")).toBeVisible();
  await expect(page.getByText("Review the oldest task in the Review column first.")).toBeVisible();
});

