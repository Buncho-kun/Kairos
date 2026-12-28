// 管理者がアプリで行った「確認済み・差し戻し・元に戻す・内容を確認した」を、データに反映する。
// 決定は Firestore の kx_review に入る（管理者の端末だけが書ける）。反映したら applied を付ける。
import fs from "node:fs";
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
const req = createRequire(new URL("../codes/package.json", import.meta.url));
const { initializeApp, cert } = req("firebase-admin/app");
const { getFirestore, FieldValue } = req("firebase-admin/firestore");

const env = process.env;
if (!env.FIREBASE_SERVICE_ACCOUNT || !env.KAIROS_PASS) {
  console.log("Secrets がそろっていないので何もしません。");
  process.exit(0);
}
initializeApp({ credential: cert(JSON.parse(String(env.FIREBASE_SERVICE_ACCOUNT).trim())) });
const db = getFirestore();
const snap = await db.collection("kx_review").get();
const todo = snap.docs.filter((d) => !d.get("applied")).sort((a, b) => (a.get("at")?.toMillis?.() || 0) - (b.get("at")?.toMillis?.() || 0));
if (!todo.length) {
  console.log("新しい決定はありません。");
  process.exit(0);
}
const list = todo.map((d) => ({
  id: String(d.get("rid") || ""),
  st: String(d.get("st") || ""),
  key: String(d.get("key") || ""),
  role: String(d.get("role") || ""),
  memo: String(d.get("memo") || "").slice(0, 500),
  by: "管理者",
}));
fs.writeFileSync("/tmp/kx-decisions.json", JSON.stringify(list));
const run = (cmd, args) => execFileSync(cmd, args, { stdio: "inherit", env });
run("python3", ["tools/kdb.py", "open"]);
run("python3", ["tools/review.py", "decide", "/tmp/kx-decisions.json"]);
run("python3", ["tools/kdb.py", "seal"]);
const changed = execFileSync("git", ["status", "--porcelain", "data"], { encoding: "utf8" }).trim();
if (changed) {
  run("git", ["config", "user.name", "Kairos review"]);
  run("git", ["config", "user.email", "noreply@github.com"]);
  run("git", ["add", "data"]);
  run("git", ["commit", "-q", "-m", "確認待ちの更新：管理者の決定を反映（" + list.length + "件） [no-notify]"]);
  run("git", ["pull", "-q", "--rebase", "origin", "main"]);
  run("git", ["push", "-q", "origin", "HEAD:main"]);
}
for (const d of todo) await d.ref.update({ applied: FieldValue.serverTimestamp() });
console.log("反映しました：" + list.length + "件");
