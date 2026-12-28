import { expect, test } from '@playwright/test'

test('signed-out visitors see the sign-in form', async ({ page }) => {
  await page.goto('/')

  await expect(page.getByRole('heading', { name: /project template/i })).toBeVisible()
  await expect(page.getByRole('button', { name: /sign in/i })).toBeVisible()
})
