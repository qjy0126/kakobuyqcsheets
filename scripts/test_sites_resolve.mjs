import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "../js/sites.js");
const code = fs.readFileSync(root, "utf8");
const sandbox = { window: {}, console, location: { origin: "https://qc.kakobuyqcsheets.com" } };
vm.runInNewContext(code, sandbox);

const { resolveSiteProfile } = sandbox.window.KF;
assert.equal(resolveSiteProfile("qc.kakobuyqcsheets.com", "").id, "qc");
assert.equal(resolveSiteProfile("localhost", "?site=spreadsheet").id, "spreadsheet");
assert.equal(resolveSiteProfile("kakobuyqcsheets.com", "").id, "apex");
assert.equal(resolveSiteProfile("www.kakobuyqcsheets.com", "").id, "apex");
assert.equal(resolveSiteProfile("kakobuy.kakobuyqcsheets.com", "").id, "kakobuy");
console.log("ok");
