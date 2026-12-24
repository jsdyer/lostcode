import { test } from "node:test";
import assert from "node:assert/strict";
import { comparePages } from "../web/visits.mjs";
const rev = ch => ({target_type:"revision",target:ch.repeat(40)});
const rel = ch => ({target_type:"release",target:ch.repeat(40)});

test("exact names and target types distinguish aliases, tag objects and revisions", () => {
  const a = {branches:{HEAD:{target_type:"alias",target:"refs/heads/main"},"refs/heads/main":rev("a"),"refs/tags/v1":rev("c")}};
  const b = {branches:{HEAD:{target_type:"alias",target:"refs/heads/main"},"refs/heads/main":rev("b"),"refs/tags/v1":rel("c")}};
  const x = comparePages(a,b,"");
  assert.deepEqual([x.changed,x.same,x.unresolved],[2,1,0]);
  assert.equal(comparePages(a,b,"refs/tags/").rows[0].name,"refs/tags/v1");
});

test("partial pages and unavailable targets cannot imply deletion or equality", () => {
  const a={branches:{a:rev("a"),b:null,c:rev("g"),E:null},next_branch:"f"};
  const b={branches:{b:null,c:rev("a"),e:rev("b")}};
  const x=comparePages(a,b,"");
  assert.deepEqual([x.changed,x.same,x.unresolved],[0,0,5]);
  assert.throws(()=>comparePages(a,{},""));
});
