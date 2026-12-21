/**
 * 渲染 docs/templates/*.html 为亮/暗双模式 2x 高清 PNG（输出至 docs/assets/）。
 * 由 dev-platform 统一浏览器入口调用：
 *   node ~/.local/share/dev-platform/current/tools/browser/browser.cjs \
 *     --issue MU-890 --headless --script <本文件绝对路径>
 */

const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

const REPO_ROOT = path.resolve(__dirname, "..");
const TEMPLATES_DIR = path.join(REPO_ROOT, "docs", "templates");
const ASSETS_DIR = path.join(REPO_ROOT, "docs", "assets");

const TARGETS = [
  { file: "hero.html", id: "hero-architecture" },
  { file: "cards.html", id: "card-01-ssh-agent-switcher" },
  { file: "cards.html", id: "card-02-quick-shot-to-mac" },
  { file: "cards.html", id: "card-03-app-screenshot-archive" },
  { file: "cards.html", id: "card-04-smart-collage" },
  { file: "cards.html", id: "card-05-tailscale-quick-portal" },
];

const THEMES = ["light", "dark"];

module.exports = async ({ page }) => {
  fs.mkdirSync(ASSETS_DIR, { recursive: true });
  const browser = page.context().browser();
  const hiDpiCtx = await browser.newContext({
    viewport: { width: 1040, height: 2200 },
    deviceScaleFactor: 2,
  });
  try {
    const hiPage = await hiDpiCtx.newPage();
    let count = 0;

    for (const tplFile of ["hero.html", "cards.html"]) {
      const fileUrl = pathToFileURL(path.join(TEMPLATES_DIR, tplFile)).href;
      await hiPage.goto(fileUrl, { waitUntil: "load" });
      await hiPage.evaluate(() => document.fonts.ready);

      const items = TARGETS.filter((t) => t.file === tplFile);
      for (const theme of THEMES) {
        await hiPage.evaluate((t) => {
          document.querySelectorAll(".mock-canvas").forEach((el) => {
            el.setAttribute("data-theme", t);
          });
        }, theme);
        // 等待样式重绘稳定
        await hiPage.waitForTimeout(80);

        for (const item of items) {
          const outPath = path.join(ASSETS_DIR, `${item.id}-${theme}.png`);
          const loc = hiPage.locator(`#${item.id}`);
          await loc.screenshot({ path: outPath, animations: "disabled" });
          const stat = fs.statSync(outPath);
          console.log(`[OK] ${path.relative(REPO_ROOT, outPath)} (${Math.round(stat.size / 1024)} KB)`);
          count += 1;
        }
      }
    }
    console.log(`渲染完成：共生成 ${count} 张 2x 高清 PNG。`);
  } finally {
    await hiDpiCtx.close();
  }
};
