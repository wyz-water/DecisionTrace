import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import en from "../frontend/src/i18n/en.js";
import zh from "../frontend/src/i18n/zh-CN.js";

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const source = join(root, "frontend/src");
function files(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap(item =>
    item.isDirectory() ? (item.name === "i18n" ? [] : files(join(dir,item.name))) :
    /\.(jsx|js)$/.test(item.name) ? [join(dir,item.name)] : []);
}
const required = new Set();
for (const path of files(source)) {
  const text = readFileSync(path,"utf8");
  for (const m of text.matchAll(/\bt\(\s*["']([^"']+)["']/g)) required.add(m[1]);
  for (const m of text.matchAll(/\btp\(\s*["']([^"']+)["']/g)) {
    required.add(m[1]+".one"); required.add(m[1]+".other");
  }
  for (const m of text.matchAll(/labelKey:\s*["']([^"']+)["']/g)) required.add(m[1]);
}
for (const status of ["PENDING","CONFIRMED","REJECTED","SUPERSEDED","REVOKED","OPEN","IN_PROGRESS","DELAYED","BLOCKED","COMPLETED","APPROVED","HELD","DRAFT","DONE","READY","WAITING","CYCLIC"])
  required.add("status."+status);
for (const status of ["PENDING","DRAFT","APPROVED","REJECTED","HELD"])
  required.add("chains.status."+status);
for (const state of ["DONE","READY","WAITING","BLOCKED","CYCLIC","unknown"])
  required.add("execution.readiness."+state);
for (const type of ["DECISION","COMMITMENT","DEPENDENCY","ARGUMENT"]) required.add("candidates.type."+type);
for (const type of ["cycle","blocked","out_of_order"]) required.add("execution.check."+type);
for (const error of ["Dependency would create a cycle","Dependency already exists","Submit the chain before giving a verdict","Approved decision chains are locked",
  "Project still has legacy records", "Only confirmed decisions can be approved or executed"])
  required.add("errors."+error);
const keys = Object.keys(en).sort();
assert.deepEqual(keys,Object.keys(zh).sort(),"Locale key sets differ");
for (const k of required) {
  assert.ok(Object.hasOwn(en,k) && Object.hasOwn(zh,k), "Missing "+k);
  assert.ok(typeof en[k] === "string" && en[k].trim() && typeof zh[k] === "string" && zh[k].trim(), "Empty "+k);
}
const placeholders = value => [...value.matchAll(/\{(\w+)\}/g)].map(x=>x[1]).sort();
for (const k of keys) assert.deepEqual(placeholders(en[k]),placeholders(zh[k]),"Placeholder mismatch "+k);
for (const [locale,dict] of [["en",en],["zh-CN",zh]]) {
  const category = n=>new Intl.PluralRules(locale).select(n)==="one"?"one":"other";
  for (const n of [0,1,2]) {
    const label=dict["intake.importedCreated."+category(n)];
    const result=label.replace(/\{(\w+)\}/g,(_,k)=>({name:"C02.txt",encoding:"UTF-8",count:n,skipped:""})[k]);
    assert.ok(result.includes("C02.txt") && result.includes(String(n)) && !result.includes("{"));
  }
}
assert.equal(zh["candidates.field.title"],"标题");
assert.equal(zh["status.CONFIRMED"],"已确认");
assert.equal(zh["status.COMPLETED"],"已完成");
assert.ok(zh["errors.Dependency would create a cycle"].includes("循环"));
const graph = readFileSync(join(source,"components/ExecutionBoard.jsx"),"utf8");
assert.ok(graph.includes("`status.${task.status}`") && graph.includes("`execution.readiness.${task.state}`"));
console.log(`PASS: ${keys.length} matching locale keys; ${required.size} required call-site/status/error keys; interpolation, plural forms and graph label wiring.`);
