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

  test('hashes a numeric user id the same as its string form', () => {
    expect(flags.hashUserId(12345)).toBe(flags.hashUserId('12345'));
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

describe('isTargeted', () => {
  const flag = { enabled: false, users: ['proteinj', 'tester01'] };

  test('returns true for a user in the users list', () => {
    expect(flags.isTargeted(flag, 'proteinj')).toBe(true);
  });

  test('returns false for other users or when there is no user id', () => {
    expect(flags.isTargeted(flag, 'someone')).toBe(false);
    expect(flags.isTargeted(flag, undefined)).toBe(false);
  });

  test('returns false when the flag has no users list', () => {
    expect(flags.isTargeted({ enabled: true }, 'proteinj')).toBe(false);
  });
});

describe('isEnabled', () => {
  const config = {
    'show-scorecard': { enabled: false },
    'enable-recommendation': { enabled: true },
    'show-beta-watchlist': { enabled: false, users: ['proteinj'] },
  };

  test('follows the enabled value when nothing else applies', () => {
    expect(flags.isEnabled(config, 'enable-recommendation')).toBe(true);
    expect(flags.isEnabled(config, 'show-scorecard')).toBe(false);
  });

  test('treats an unknown flag as off', () => {
    expect(flags.isEnabled(config, 'no-such-flag')).toBe(false);
  });

  test('turns on only for targeted users', () => {
    expect(flags.isEnabled(config, 'show-beta-watchlist', { userId: 'proteinj' })).toBe(true);
    expect(flags.isEnabled(config, 'show-beta-watchlist', { userId: 'someone' })).toBe(false);
  });

  test('turns a flag on with an environment variable', () => {
    // Arrange: 꺼져 있는 플래그와 켜는 환경 변수
    const env = { FEATURE_SHOW_SCORECARD: 'true' };

    // Act
    const enabled = flags.isEnabled(config, 'show-scorecard', { env });

    // Assert
    expect(enabled).toBe(true);
  });

  test('turns a flag off with an environment variable even for targeted users', () => {
    // Arrange: 대상 사용자와 끄는 환경 변수 (킬 스위치)
    const env = { FEATURE_SHOW_BETA_WATCHLIST: 'false' };

    // Act
    const enabled = flags.isEnabled(config, 'show-beta-watchlist', { userId: 'proteinj', env });

    // Assert
    expect(enabled).toBe(false);
  });
});

describe('getVariant', () => {
  const experiments = {
    'experiment-reason-preview': { variants: ['A', 'B'], weights: [50, 50] },
  };

  test('returns one of the variants', () => {
    const variant = flags.getVariant(experiments, 'experiment-reason-preview', 'proteinj');
    expect(['A', 'B']).toContain(variant);
  });

  test('always assigns the same user to the same variant', () => {
    // Arrange: 첫 할당 결과
    const first = flags.getVariant(experiments, 'experiment-reason-preview', 'user-42');

    for (let i = 0; i < 20; i += 1) {
      // Act: 같은 사용자로 다시 할당
      const again = flags.getVariant(experiments, 'experiment-reason-preview', 'user-42');

      // Assert: 처음과 같은 variant
      expect(again).toBe(first);
    }
  });

  test('splits 1000 users close to the 50:50 weights', () => {
    // Act: A에 할당된 사용자 수 세기
    let a = 0;
    for (let i = 0; i < 1000; i += 1) {
      if (flags.getVariant(experiments, 'experiment-reason-preview', `user-${i}`) === 'A') a += 1;
    }

    // Assert
    expect(a).toBeGreaterThan(400);
    expect(a).toBeLessThan(600);
  });

  test('follows the weights when they are not equal', () => {
    const all = { 'experiment-all-b': { variants: ['A', 'B'], weights: [0, 100] } };
    for (let i = 0; i < 100; i += 1) {
      expect(flags.getVariant(all, 'experiment-all-b', `user-${i}`)).toBe('B');
    }
  });

  test("returns 'A' for an unknown experiment", () => {
    expect(flags.getVariant(experiments, 'no-such-experiment', 'proteinj')).toBe('A');
  });

  test('falls back to the first variant when the weights do not cover the hash', () => {
    const partial = { 'experiment-partial': { variants: ['A', 'B'], weights: [0, 0] } };
    expect(flags.getVariant(partial, 'experiment-partial', 'proteinj')).toBe('A');
  });
});

describe('createAnalytics', () => {
  test('records an event with its properties and a timestamp', () => {
    // Arrange
    const analytics = flags.createAnalytics();

    // Act: 실험 노출 이벤트 기록
    const record = analytics.track('experiment_viewed', {
      experiment: 'experiment-reason-preview',
      variant: 'B',
      userId: 'proteinj',
    });

    // Assert
    expect(record).toMatchObject({
      event: 'experiment_viewed',
      experiment: 'experiment-reason-preview',
      variant: 'B',
      userId: 'proteinj',
    });
    expect(typeof record.timestamp).toBe('number');
    expect(analytics.events).toEqual([record]);
  });

  test('passes every event to the sink function', () => {
    // Arrange: 저장을 맡을 가짜 함수
    const sink = jest.fn();
    const analytics = flags.createAnalytics(sink);

    // Act
    analytics.track('experiment_viewed', { userId: 'user-1' });
    analytics.track('experiment_converted', { userId: 'user-1' });

    // Assert
    expect(sink).toHaveBeenCalledTimes(2);
    expect(sink).toHaveBeenLastCalledWith(analytics.events[1]);
  });

  test('uses the given timestamp instead of the current time', () => {
    const analytics = flags.createAnalytics();
    const record = analytics.track('experiment_viewed', { userId: 'user-1', timestamp: 1796083200000 });
    expect(record.timestamp).toBe(1796083200000);
  });

  test('records an event without properties', () => {
    const analytics = flags.createAnalytics();
    expect(analytics.track('page_viewed').event).toBe('page_viewed');
  });
});

describe('site copy and rollout config', () => {
  const fs = require('fs');
  const path = require('path');
  const read = (file) => fs.readFileSync(path.join(__dirname, file), 'utf8');

  test('keeps site/flags.js identical to index.js (run npm run sync-site)', () => {
    expect(read('../../site/flags.js')).toBe(read('index.js'));
  });

  test('defines at least 3 flags and experiments with matching weights', () => {
    const config = require('../../site/flags.config.js');

    expect(Object.keys(config.flags).length).toBeGreaterThanOrEqual(3);
    for (const flag of Object.values(config.flags)) {
      expect(typeof flag.enabled).toBe('boolean');
      expect(['release', 'ops', 'permission']).toContain(flag.type);
    }
    for (const experiment of Object.values(config.experiments)) {
      expect(experiment.variants.length).toBeGreaterThanOrEqual(2);
      expect(experiment.weights).toHaveLength(experiment.variants.length);
    }
  });
});
