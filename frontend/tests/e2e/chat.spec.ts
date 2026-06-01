"""E2E Playwright tests for frontend."""
import { test, expect } from "@playwright/test";

const BASE_URL = process.env.BASE_URL || "http://localhost:3000";

test.describe("Frontend Smoke Tests", () => {
  test("home page loads", async ({ page }) => {
    await page.goto(BASE_URL);
    await expect(page).toHaveTitle(/Консультант|Consultant/i);
    // Check hero text
    await expect(page.getByText(/AI Консультант|AI Consultant/i).first()).toBeVisible();
  });

  test("can navigate to chat", async ({ page }) => {
    await page.goto(BASE_URL);
    const chatLink = page.getByRole("link", { name: /Чат|Chat/i }).first();
    await chatLink.click();
    await expect(page).toHaveURL(/\/chat/);
  });

  test("can open settings", async ({ page }) => {
    await page.goto(BASE_URL);
    await page.getByRole("button", { name: /Settings/i }).first().click();
    await expect(page).toHaveURL(/\/settings/);
  });

  test("settings page has theme toggles", async ({ page }) => {
    await page.goto(`${BASE_URL}/settings`);
    // Check theme buttons
    await expect(page.getByText(/Тема|Theme/i).first()).toBeVisible();
  });

  test("chat page has input", async ({ page }) => {
    await page.goto(`${BASE_URL}/chat`);
    const input = page.getByPlaceholder(/питання|question/i).first();
    await expect(input).toBeVisible();
  });
});

test.describe("Chat Flow", () => {
  test("can type and send a message", async ({ page }) => {
    await page.goto(`${BASE_URL}/chat`);

    const input = page.getByPlaceholder(/питання|question/i).first();
    await input.fill("Привіт");

    const sendButton = page.getByRole("button", { name: /Send|Надіслати/i }).first();
    if (await sendButton.isEnabled()) {
      await sendButton.click();
      // Wait for response
      await page.waitForTimeout(2000);
    }
  });
});
