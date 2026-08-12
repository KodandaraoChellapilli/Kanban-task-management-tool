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

  const boardsResponse = await request.get("/api/boards");
  expect(boardsResponse.ok()).toBeTruthy();
  const boards = await boardsResponse.json();
  const mainBoardId = boards[0].id;

  // Delete every board except the seeded "Main Board" so each test starts
  // from a known, single-board state.
  for (const board of boards.slice(1)) {
    await request.delete(`/api/boards/${board.id}`);
  }

  const saveResponse = await request.post(`/api/boards/${mainBoardId}`, {
    data: baselineBoard,
  });
  expect(saveResponse.ok()).toBeTruthy();

  return mainBoardId;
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

test("multiple boards stay independent across switches and a reload", async ({ page, request }) => {
  await resetBoard(request);
  await loginViaUi(page);

  await expect(page.locator(".board-tab")).toHaveCount(1);
  await expect(page.getByText("Design board shell")).toBeVisible();

  await page.getByTestId("new-board-button").click();
  await page.locator(".new-board-form input").fill("Marketing");
  await page.locator(".new-board-form").getByRole("button", { name: "Save" }).click();

  await expect(page.locator(".board-tab")).toHaveCount(2);
  await expect(page.getByRole("button", { name: "Marketing", exact: true })).toBeVisible();
  // The newly created board becomes active and starts empty.
  await expect(page.getByText("Design board shell")).toHaveCount(0);

  const backlogColumn = page.getByTestId("column-backlog");
  await backlogColumn.getByTestId("add-card-backlog").click();
  await backlogColumn.locator("[data-testid='new-card-form-backlog'] input").fill("Marketing task");
  await backlogColumn.locator("[data-testid='new-card-form-backlog'] textarea").fill("Plan the launch.");
  await backlogColumn.locator("[data-testid='new-card-form-backlog']").getByRole("button", { name: "Save" }).click();
  await expect(page.getByText("Marketing task")).toBeVisible();

  await page.getByRole("button", { name: "Main Board", exact: true }).click();
  await expect(page.getByText("Design board shell")).toBeVisible();
  await expect(page.getByText("Marketing task")).toHaveCount(0);

  await page.getByRole("button", { name: "Marketing", exact: true }).click();
  await expect(page.getByText("Marketing task")).toBeVisible();
  await expect(page.getByText("Design board shell")).toHaveCount(0);

  await page.reload();
  await expect(page.locator(".board-tab")).toHaveCount(2);
  await page.getByRole("button", { name: "Marketing", exact: true }).click();
  await expect(page.getByText("Marketing task")).toBeVisible();

  const marketingTab = page.locator(".board-tab", { hasText: "Marketing" });
  await marketingTab.getByLabel("Rename Marketing").click();
  await marketingTab.locator(".rename-form input").fill("Growth");
  await marketingTab.locator(".rename-form").getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("button", { name: "Growth", exact: true })).toBeVisible();

  page.once("dialog", (dialog) => void dialog.accept());
  await page.locator(".board-tab", { hasText: "Growth" }).getByLabel("Delete Growth").click();
  await expect(page.locator(".board-tab")).toHaveCount(1);
  await expect(page.getByRole("button", { name: "Main Board", exact: true })).toBeVisible();
});

