// A snapshot records named pointers. Only compare targets observed under exactly the same name.
import { archiveObject } from "./model.mjs";

export function targetKind(ref) {
  if (ref?.target_type === "alias" && typeof ref.target === "string" && ref.target) return "alias";
  return archiveObject(ref?.target_type, ref?.target) ? ref.target_type : null;
}

export function comparePages(left, right, prefix) {
  function page(data) {
    if (!data.branches || typeof data.branches !== "object" || Array.isArray(data.branches)) {
      throw new Error("The archive response did not include a reference list.");
    }
    return new Map(Object.entries(data.branches).slice(0, 24).filter(([name]) => name.startsWith(prefix)));
  }
  const a = page(left), b = page(right);
  const rows = [];
  for (const name of new Set([...a.keys(),...b.keys()])) {
    const x = a.get(name), y = b.get(name);
    const different = targetKind(x) && targetKind(y)
      ? x.target_type !== y.target_type || x.target !== y.target : null;
    rows.push({name, x, y, different});
  }
  const changed = rows.filter(r => r.different).length;
  const same = rows.filter(r => r.different === false).length;
  return {rows, changed, same, unresolved: rows.length - changed - same};
}
