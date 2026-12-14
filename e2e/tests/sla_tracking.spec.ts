import { expect, test } from "@playwright/test";

test("support agent reviews SLA dashboard, creates critical ticket, filters overdue, and comments", async ({
  page,
}) => {
  await page.goto("/");

  // 1. Login using synthetic demo agent button
  await page.getByRole("button", { name: "Demo Support Agent" }).click();

  // 2. Verify SLA Dashboard loads with counts
  await expect(page.getByRole("heading", { name: "SLA Tracking Dashboard" })).toBeVisible();
  const initialActive = Number(await page.getByTestId("metric-active").innerText());
  expect(initialActive).toBeGreaterThan(0);

  // 3. Create a new Critical ticket and check SLA policy hint + incremented active count
  const uniqueTitle = `E2E Critical Gateway Alert ${Date.now()}`;
  const createSection = page.getByRole("region", { name: "Submit Support Ticket" });
  await createSection.getByLabel("Title").fill(uniqueTitle);
  await createSection.getByLabel("Priority").selectOption("critical");
  await expect(createSection.getByText(/4 weekday hours/i)).toBeVisible();
  await createSection
    .getByLabel("Description")
    .fill("API gateway returning 503 for authentication callbacks.");
  await createSection.getByRole("button", { name: "Create Ticket" }).click();

  await expect(page.getByRole("heading", { name: uniqueTitle })).toBeVisible();
  await expect(page.getByTestId("metric-active")).toHaveText(String(initialActive + 1));

  // 4. Add a comment on the selected ticket
  await page.getByLabel("Add a comment").fill("Triaged by E2E test; checking upstream pods.");
  await page.getByRole("button", { name: "Post Comment" }).click();
  await expect(page.getByText("Triaged by E2E test; checking upstream pods.")).toBeVisible();

  // 5. Filter by Overdue Only via dashboard card
  await page.getByRole("button", { name: /Filter overdue tickets/i }).click();
  await expect(page.getByRole("button", { name: "Showing Overdue Only" })).toBeVisible();
  await expect(page.getByText("OVERDUE").first()).toBeVisible();
});
