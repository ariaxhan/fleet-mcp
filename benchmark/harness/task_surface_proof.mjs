// Exercise a committed task corpus on isolated personal infrastructure, without an agent.
import {reset, start} from './isolated_store.mjs';
import {readFileSync, writeFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';

const manifest = process.argv[2] || 'benchmark/tasks/manifests/ariaxhan_oss-contrib-7.json';
const output = process.argv[3] || 'benchmark/verification/issue-58-task-surface.json';
const task = JSON.parse(readFileSync(manifest, 'utf8'));
const empty = reset('task-readiness-58', undefined, 18759);
const connection = JSON.parse(readFileSync(empty.connection_file, 'utf8'));
let server;
try {
  server = await start(connection);
  const seeded = JSON.parse(execFileSync('node', ['benchmark/harness/seed_corpus.mjs', empty.connection_file, manifest], {encoding: 'utf8', timeout: 30000}));
  const response = await fetch(connection.origin + '/v1/docs/list', {headers: {authorization: `Bearer ${connection.token}`}});
  assert.equal(response.status, 200);
  const listed = await response.json();
  assert.ok(JSON.stringify(listed).includes('brief.md'));
  assert.equal(seeded.corpus_sha256, task.treatment_corpus_sha256);
  writeFileSync(output, JSON.stringify({
    purpose: 'committed task corpus preflight only, no agent arm or pilot',
    at: new Date().toISOString(), pass: true, task_id: task.task_id,
    empty_store_receipt: empty, corpus_receipt: seeded, resource_list: listed,
  }, null, 2) + '\n');
  console.log(output);
} finally {
  if (server && server.exitCode === null) {
    const ended = new Promise(resolve => server.once('exit', resolve));
    server.kill('SIGTERM');
    await ended;
  }
}
