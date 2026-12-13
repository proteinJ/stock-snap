// @ts-check
const { test, expect } = require('@playwright/test');

// 시나리오: 베타 참여자가 사이트를 열어 추천 근거를 펼쳐 본다
test('베타 참여자는 베타 카드와 B 화면을 보고, 근거를 펼치면 이벤트가 남는다', async ({ page }) => {
  await page.goto('/?user=proteinj');

  // Permission Flag: 대상 사용자에게만 베타 카드가 보인다
  await expect(page.locator('#show-beta-watchlist')).toBeVisible();
  // A/B 테스트: proteinj는 variant B라서 근거 미리 보기가 보인다
  await expect(page.locator('#reason-preview')).toBeVisible();
  await expect(page.locator('#reason-detail')).toBeHidden();

  await page.getByRole('button', { name: '근거 자세히 보기' }).click();

  await expect(page.locator('#reason-detail')).toBeVisible();
  const events = await page.evaluate(() => JSON.parse(localStorage.getItem('stock-snap-events') || '[]'));
  expect(events.map((e) => e.event)).toEqual(['experiment_viewed', 'experiment_converted']);
  expect(events[1]).toMatchObject({ experiment: 'experiment-reason-preview', variant: 'B', userId: 'proteinj' });
});
