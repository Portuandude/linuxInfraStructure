// 테스트용 도우미: 앱을 임의의 빈 포트(0)로 띄우고, 요청을 보내는 함수를 돌려준다.
const app = require("../src/app");

async function startServer() {
  const server = await new Promise((resolve) => {
    const s = app.listen(0, () => resolve(s));
  });
  const { port } = server.address();
  const baseUrl = `http://127.0.0.1:${port}`;

  async function request(path, options = {}) {
    const res = await fetch(baseUrl + path, {
      ...options,
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      body: options.body ? JSON.stringify(options.body) : undefined,
    });
    const text = await res.text();
    let body = text;
    try {
      body = JSON.parse(text);
    } catch {
      // JSON이 아니면(/metrics 등) 문자열 그대로 둔다
    }
    return { status: res.status, body };
  }

  return { server, request };
}

module.exports = { startServer };
