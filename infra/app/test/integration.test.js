// 통합 테스트 — 실제 PostgreSQL(스키마 + 샘플 데이터)이 있어야 한다.
// 접속 정보는 PGHOST/PGPORT/PGUSER/PGPASSWORD/PGDATABASE 환경변수로 받는다.
// CI(GitHub Actions)에서는 Postgres 서비스 컨테이너를 띄워서 실행한다.
const { test, before, after } = require("node:test");
const assert = require("node:assert/strict");
const pool = require("../src/db");
const { startServer } = require("./helpers");

let server;
let request;
const createdPostIds = [];
const createdReservationIds = [];

before(async () => {
  ({ server, request } = await startServer());
});

after(async () => {
  // 테스트가 만든 데이터는 지워서 다음 실행에 영향을 주지 않게 한다
  if (createdReservationIds.length) {
    await pool.query("DELETE FROM reservations WHERE id = ANY($1)", [createdReservationIds]);
  }
  if (createdPostIds.length) {
    await pool.query("DELETE FROM posts WHERE id = ANY($1)", [createdPostIds]);
  }
  server.close();
  await pool.end();
});

test("GET /ready 는 DB가 있으면 200", async () => {
  const res = await request("/ready");
  assert.equal(res.status, 200);
});

test("GET /api/rooms 는 샘플 회의실 4개를 돌려준다", async () => {
  const res = await request("/api/rooms");
  assert.equal(res.status, 200);
  assert.equal(res.body.length, 4);
});

test("게시글 작성 → 조회 시 조회수가 1 오른다", async () => {
  const created = await request("/api/posts", {
    method: "POST",
    body: { author_id: 1, title: "CI 테스트 글", content: "자동 테스트가 쓴 글" },
  });
  assert.equal(created.status, 201);
  createdPostIds.push(created.body.id);
  assert.equal(created.body.view_count, 0);

  const read = await request(`/api/posts/${created.body.id}`);
  assert.equal(read.status, 200);
  assert.equal(read.body.view_count, 1);
  assert.deepEqual(read.body.comments, []);
});

test("없는 게시글은 404", async () => {
  const res = await request("/api/posts/999999999");
  assert.equal(res.status, 404);
});

test("같은 회의실·겹치는 시간 예약은 409로 막힌다", async () => {
  // 다른 데이터와 겹치지 않도록 먼 미래 시간을 쓴다
  const base = { room_id: 1, user_id: 1, title: "CI 테스트 회의" };
  const first = await request("/api/reservations", {
    method: "POST",
    body: { ...base, start_time: "2099-01-01T10:00:00Z", end_time: "2099-01-01T11:00:00Z" },
  });
  assert.equal(first.status, 201);
  createdReservationIds.push(first.body.id);

  const overlap = await request("/api/reservations", {
    method: "POST",
    body: { ...base, start_time: "2099-01-01T10:30:00Z", end_time: "2099-01-01T11:30:00Z" },
  });
  assert.equal(overlap.status, 409);

  // 끝나는 시각에 바로 이어서 시작하는 예약은 허용 (tstzrange는 [시작, 끝) 범위)
  const next = await request("/api/reservations", {
    method: "POST",
    body: { ...base, start_time: "2099-01-01T11:00:00Z", end_time: "2099-01-01T12:00:00Z" },
  });
  assert.equal(next.status, 201);
  createdReservationIds.push(next.body.id);
});
