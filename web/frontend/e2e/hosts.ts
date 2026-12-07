// WEB-149 (and WEB-45 in a browser): every end-to-end test fails when its page makes a request to a host other than
// its own server. Such a request is also aborted before it leaves the machine.
import { expect, test as base } from "@playwright/test";

export const test = base.extend<{ foreign: string[] }>({
  foreign: [async ({ page, baseURL }, use) => {
    const own = new URL(baseURL ?? "http://127.0.0.1").host;
    const foreign: string[] = [];
    await page.route((url) => /^https?:$/.test(url.protocol) && url.host !== own, (route) => {
      foreign.push(route.request().url());
      return route.abort();
    });
    page.on("websocket", (ws) => foreign.push(ws.url()));
    await use(foreign);
    expect(foreign, "requests to another host (WEB-149)").toEqual([]);
  }, { auto: true }],
});

export { expect };
