// 단위 테스트 — DB 없이 돌아가는 부분만 검사한다.
// DB 주소를 "아무도 없는 포트"로 일부러 틀리게 줘서, DB 장애 상황도 함께 확인한다.
process.env.PGHOST = "127.0.0.1";
process.env.PGPORT = "1";
process.env.INSTANCE_NAME = "test";

const { test, before, after } = require("node:test");
const assert = require("node:assert/strict");
const pool = require("../src/db");
const { startServer } = require("./helpers");

let server;
let request;

before(async () => {
  ({ server, request } = await startServer());
});

after(async () => {
  server.close();
  await pool.end();
});

test("GET /health 는 DB가 없어도 200 (liveness)", async () => {
  const res = await request("/health");
  assert.equal(res.status, 200);
  assert.equal(res.body.status, "ok");
  assert.equal(res.body.instance, "test");
});

test("GET /ready 는 DB가 없으면 503 (readiness)", async () => {
  const res = await request("/ready");
  assert.equal(res.status, 503);
  assert.equal(res.body.status, "not ready");
});

test("GET / 는 인스턴스 이름을 돌려준다 (LB 분산 확인용)", async () => {
  const res = await request("/");
  assert.equal(res.status, 200);
  assert.equal(res.body.instance, "test");
});

test("GET /metrics 에 요청 수 지표가 들어 있다", async () => {
  await request("/health");
  const res = await request("/metrics");
  assert.equal(res.status, 200);
  assert.match(res.body, /http_requests_total\{[^}]*route="\/health"/);
  assert.match(res.body, /http_request_duration_seconds_bucket/);
});

test("없는 경로는 404 JSON", async () => {
  const res = await request("/no-such-page");
  assert.equal(res.status, 404);
  assert.deepEqual(res.body, { error: "Not Found" });
});

test("POST /api/posts 필수값이 없으면 DB까지 가지 않고 400", async () => {
  const res = await request("/api/posts", { method: "POST", body: { title: "제목만" } });
  assert.equal(res.status, 400);
});

test("POST /api/reservations 필수값이 없으면 400", async () => {
  const res = await request("/api/reservations", { method: "POST", body: { room_id: 1 } });
  assert.equal(res.status, 400);
});
