// Checks every page in site/ before it is published. No dependencies: needs Node 18+.
// Usage: node tests/check-site.js        Exits with code 1 if any check fails.
const fs = require("fs");
const path = require("path");

const SITE = path.join(__dirname, "..", "site");
const pages = fs.readdirSync(SITE).filter((f) => f.endsWith(".html"));
let failures = 0;

function fail(page, message) {
  failures++;
  console.log(`  FAIL ${page}: ${message}`);
}

for (const page of pages) {
  const html = fs.readFileSync(path.join(SITE, page), "utf8");
  if (!/<title>[^<]+<\/title>/.test(html)) fail(page, "missing <title>");
  if (!html.includes('name="viewport"')) fail(page, "missing the mobile viewport tag");
  if (/TODO|lorem ipsum/i.test(html)) fail(page, "contains placeholder text");
  // Every local link and stylesheet must point to a file that exists.
  for (const [, target] of html.matchAll(/(?:href|src)="([^"#?]+)/g)) {
    if (/^(https?:|mailto:|tel:)/.test(target)) continue;
    if (!fs.existsSync(path.join(SITE, target))) fail(page, `broken link to ${target}`);
  }
  // Prices must look like "TSh 3,500".
  for (const [, price] of html.matchAll(/<td>(TSh[^<]*)<\/td>/g)) {
    if (!/^TSh \d{1,3}(,\d{3})*$/.test(price)) fail(page, `badly formatted price "${price}"`);
  }
}

console.log(`Checked ${pages.length} pages: ${failures === 0 ? "all checks passed" : failures + " problem(s)"}`);
process.exit(failures === 0 ? 0 : 1);
