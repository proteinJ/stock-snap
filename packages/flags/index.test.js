const flags = require('./index');

describe('hashUserId', () => {
  test('returns an integer between 0 and 99', () => {
    for (let i = 0; i < 200; i += 1) {
      // Act: 사용자 ID 해싱
      const hash = flags.hashUserId(`user-${i}`);

      // Assert: 0-99 사이 정수
      expect(Number.isInteger(hash)).toBe(true);
      expect(hash).toBeGreaterThanOrEqual(0);
      expect(hash).toBeLessThan(100);
    }
  });

  test('returns the same value for the same user', () => {
    expect(flags.hashUserId('proteinj')).toBe(flags.hashUserId('proteinj'));
  });

  test('spreads 1000 users evenly below and above 50', () => {
    // Act: 50 미만에 들어간 사용자 수 세기
    let low = 0;
    for (let i = 0; i < 1000; i += 1) {
      if (flags.hashUserId(`user-${i}`) < 50) low += 1;
    }

    // Assert: 한쪽으로 몰리지 않음
    expect(low).toBeGreaterThan(400);
    expect(low).toBeLessThan(600);
  });
});

describe('envOverride', () => {
  test("returns true when the FEATURE_ variable is 'true'", () => {
    const env = { FEATURE_SHOW_SCORECARD: 'true' };
    expect(flags.envOverride('show-scorecard', env)).toBe(true);
  });

  test("returns false when the FEATURE_ variable is 'false'", () => {
    const env = { FEATURE_ENABLE_RECOMMENDATION: 'false' };
    expect(flags.envOverride('enable-recommendation', env)).toBe(false);
  });

  test('returns undefined when the variable is missing or has another value', () => {
    expect(flags.envOverride('show-scorecard', {})).toBeUndefined();
    expect(flags.envOverride('show-scorecard')).toBeUndefined();
    expect(flags.envOverride('show-scorecard', { FEATURE_SHOW_SCORECARD: 'yes' })).toBeUndefined();
  });
});
