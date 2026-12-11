'use strict';

// 실행: node --test experiments/week13-ab/
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const path = require('path');
const { simulate, toJsonl, visitProbability, clickProbability } = require('./simulate');
const { summarize, lift, variantsByUser, report } = require('./analyze');

test('summarize counts views and conversions per variant', () => {
  const events = [
    { event: 'experiment_viewed', variant: 'A', userId: 'u1' },
    { event: 'experiment_viewed', variant: 'A', userId: 'u1' },
    { event: 'experiment_converted', variant: 'A', userId: 'u1' },
    { event: 'experiment_viewed', variant: 'B', userId: 'u2' },
    { event: 'experiment_converted', variant: 'B', userId: 'u2' },
    { event: 'experiment_viewed', variant: 'B', userId: 'u3' },
  ];

  const result = summarize(events);

  assert.deepEqual(result.A, { users: 1, views: 2, conversions: 1, rate: 0.5 });
  assert.deepEqual(result.B, { users: 2, views: 2, conversions: 1, rate: 0.5 });
});

test('lift follows ((B - A) / A) * 100 and is null when it cannot be computed', () => {
  assert.equal(Math.round(lift({ rate: 0.4 }, { rate: 0.56 })), 40);
  assert.equal(lift({ rate: 0 }, { rate: 0.5 }), null);
  assert.equal(lift({ rate: 0.4 }, undefined), null);
});

test('probabilities follow the documented rules', () => {
  const persona = { daysDisclosure: 3, daysChart: 1, returnNextWeek: 3, evidenceConcerns: 1 };
  assert.equal(visitProbability(persona, 1), 0.6);
  assert.equal(visitProbability(persona, 2), 0.3);
  assert.equal(clickProbability(persona), 0.4);
});

test('simulate is reproducible and matches the committed log and report', () => {
  const first = simulate();
  const second = simulate();

  assert.deepEqual(first.events, second.events);
  assert.equal(toJsonl(first.events), fs.readFileSync(path.join(__dirname, 'events.jsonl'), 'utf8'));
  assert.equal(report(first.events), fs.readFileSync(path.join(__dirname, 'results.md'), 'utf8'));
});

test('every user keeps one variant for all 14 days', () => {
  const { events } = simulate();
  for (const variants of Object.values(variantsByUser(events))) {
    assert.equal(variants.length, 1);
  }
});
