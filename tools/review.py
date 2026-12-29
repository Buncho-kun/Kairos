#!/usr/bin/env python3
"""Kairos：用量・禁忌・身体対応などの「承認してから反映」する更新の管理。

自動更新（毎朝の予定タスク）は、ふだんどおり .plain/*.json を書き換えたあと、
seal の前に `scan` を実行する。scan は、前回公開した版（git の HEAD）と比べて、
安全に直結する箇所の変更を「確認待ち」（.plain/review.json）に移し、
.plain の中身は前回公開した内容に戻す。確認待ちの変更は、管理者がアプリで
確認するまで反映されない（アプリでは「改訂を検出・確認待ち」と変更点を表示する）。

  python3 tools/review.py scan            HEAD と比べて確認待ちを作る（.plain を元に戻す）
  python3 tools/review.py list            確認待ち・決定済みの一覧
  python3 tools/review.py apply ID        確認済み：after を反映する
  python3 tools/review.py reject ID       差し戻し：反映しない
  python3 tools/review.py undo ID         反映済みの変更を元に戻す（before に戻す）
  python3 tools/review.py decide FILE     アプリでの決定（JSON 配列）をまとめて処理する

対象（安全に直結する箇所）：
  tools.rx.list[*]     薬の検索（効能・用法用量・用量の注意・併用禁忌・併用注意・禁忌）
  tools.renal.drugs[*] CCr計算（腎機能の区分）
  tools.ix.rules[*]    相互作用の判定
  tools.organ.list[*]  身体疾患と禁忌
  manuals[*]           身体対応（急ぐサイン・夜間・日中・共通・計算・本文）
  tools.preg.drugs / cp.oral・lai・inj / bz.list / aed.list / kampo.list（要素ごと、src 以外）

kdb.py seal は封をする前にこの scan を自動で実行する（KX_DIRECT=1 は医師が直接指示した修正だけ）。
人の確認（verified・applied）は内容のハッシュを持ち、内容が変わると確認済みの表示が外れる（restale）。
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kdb  # noqa: E402

RX_F = ["ind", "dose", "dn", "ci", "cau", "ixnote", "nm", "form"]
MN_F = ["redFlags", "night", "day", "common", "calc", "sections"]


def now():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d")


def head(coll):
    try:
        blob = subprocess.run(["git", "show", "HEAD:data/%s.enc" % coll], cwd=kdb.ROOT, capture_output=True, check=True).stdout
    except subprocess.CalledProcessError:
        return {}
    return json.loads(kdb.dec_bytes(blob))


# 一覧型の対象（要素ごとに id で比較。出典 src は比較しない）
LISTS = {
    "preg": ("preg", "drugs", "妊娠・授乳"),
    "cpo": ("cp", "oral", "CP換算（内服）"),
    "cpl": ("cp", "lai", "CP換算（持効性注射）"),
    "cpi": ("cp", "inj", "CP換算（注射）"),
    "bz": ("bz", "list", "BZ換算"),
    "aed": ("aed", "list", "抗てんかん薬"),
    "kampo": ("kampo", "list", "漢方薬"),
}
SKIP = ("src", "src2")


def lget(tools, kind):
    a, b, _ = LISTS[kind]
    return tools.get(a, {}).get(b)


def ix_key(r):
    return "|".join([",".join(sorted(map(str, r.get("a", [])))), ",".join(sorted(map(str, r.get("b", [])))), str(r.get("tag", ""))])


def targets(tools, manuals):
    """(key, title, getter) を列挙する。値は比較・保存する部分だけ。"""
    out = {}
    for x in tools.get("rx", {}).get("list", []):
        out["rx:" + x["id"]] = ("薬の検索：" + x.get("g", "") + "（" + x.get("b", "") + "）", {k: x.get(k) for k in RX_F})
    for x in tools.get("renal", {}).get("drugs", []):
        out["renal:" + x["id"]] = ("CCr計算：" + x.get("n", ""), {"r": x.get("r")})
    for r in tools.get("ix", {}).get("rules", []):
        out["ix:" + ix_key(r)] = ("相互作用：" + "・".join(map(str, r.get("a", []))) + " × " + "・".join(map(str, r.get("b", []))) + "（" + str(r.get("tag", "")) + "）", {k: r.get(k) for k in ("lv", "t", "a", "b", "tag", "pk")})
    for x in tools.get("organ", {}).get("list", []):
        out["organ:" + x["id"]] = ("身体疾患と禁忌：" + x.get("n", ""), {k: v for k, v in x.items() if k not in ("src", "src2")})
    for kind, (a, b, lab) in LISTS.items():
        for x in (tools.get(a, {}).get(b) or []):
            if isinstance(x, dict) and x.get("id"):
                out[kind + ":" + str(x["id"])] = (lab + "：" + str(x.get("n", x["id"])) + ("（" + str(x.get("b")) + "）" if x.get("b") else ""), {k: v for k, v in x.items() if k not in SKIP})
    for mid, m in manuals.items():
        out["manual:" + mid] = ("身体対応：" + (m.get("title") or mid), {k: m.get(k) for k in MN_F})
    return out


def put_target(tools, manuals, key, val):
    """key の部分を val（None なら削除）にする。"""
    kind, ident = key.split(":", 1)
    if kind == "rx":
        L = tools["rx"]["list"]
        i = next((j for j, x in enumerate(L) if x["id"] == ident), None)
        if val is None:
            if i is not None:
                L.pop(i)
            return
        if i is None:
            return  # 追加の取り消し以外で元がないときは何もしない
        for k in RX_F:
            if val.get(k) is None:
                L[i].pop(k, None)
            else:
                L[i][k] = val[k]
    elif kind == "renal":
        L = tools["renal"]["drugs"]
        i = next((j for j, x in enumerate(L) if x["id"] == ident), None)
        if val is None:
            if i is not None:
                L.pop(i)
        elif i is not None:
            L[i]["r"] = val["r"]
    elif kind == "ix":
        L = tools["ix"]["rules"]
        i = next((j for j, r in enumerate(L) if ix_key(r) == ident), None)
        if val is None:
            if i is not None:
                L.pop(i)
        elif i is None:
            L.append({k: v for k, v in val.items() if v is not None})
        else:
            L[i] = {k: v for k, v in val.items() if v is not None}
    elif kind == "organ":
        L = tools["organ"]["list"]
        i = next((j for j, x in enumerate(L) if x["id"] == ident), None)
        if val is None:
            if i is not None:
                L.pop(i)
        elif i is not None:
            keep = {k: L[i][k] for k in ("src", "src2") if k in L[i]}
            L[i] = dict(val, **keep)
    elif kind in LISTS:
        L = lget(tools, kind)
        if L is None:
            return
        i = next((j for j, x in enumerate(L) if str(x.get("id")) == ident), None)
        if val is None:
            if i is not None:
                L.pop(i)
        elif i is None:
            L.append(dict(val))
        else:
            keep = {k: L[i][k] for k in SKIP if k in L[i]}
            L[i] = dict(val, **keep)
    elif kind == "manual":
        if val is None:
            manuals.pop(ident, None)
        elif ident in manuals:
            for k in MN_F:
                if val.get(k) is None:
                    manuals[ident].pop(k, None)
                else:
                    manuals[ident][k] = val[k]


NUM = re.compile(r"\d+(?:\.\d+)?\s*(?:mg|g|µg|μg|mEq|mL|ml|%|kg|回|日|週|時間|分)?")
NEG = re.compile(r"(禁忌|併用禁忌|投与しない|しないこと|避ける|中止|超えない|未満|以下|以上|超)")


def flat(v):
    return json.dumps(v, ensure_ascii=False, sort_keys=True) if v is not None else ""


def flags(before, after):
    b, a = flat(before), flat(after)
    f = []
    if before is None:
        f.append("追加")
    if after is None:
        f.append("削除")
    if sorted(NUM.findall(b)) != sorted(NUM.findall(a)):
        f.append("数値・単位の変更")
    if sorted(NEG.findall(b)) != sorted(NEG.findall(a)):
        f.append("禁忌・否定表現の変更")
    if b.count("禁忌") < a.count("禁忌"):
        f.append("禁忌の追加")
    if b.count("禁忌") > a.count("禁忌"):
        f.append("禁忌の削除")
    return f


def note_for(tools, manuals, key, t0=None, m0=None):
    """今回の変更で新しく書き足された changelog だけを根拠として添える（古い記録を流用しない）"""
    kind, ident = key.split(":", 1)

    def cl_of(T, M):
        if kind == "manual":
            return (M or {}).get(ident, {}).get("changelog") or []
        top = LISTS[kind][0] if kind in LISTS else {"rx": "rx", "renal": "renal", "ix": "ix", "organ": "organ"}[kind]
        return (T or {}).get(top, {}).get("changelog") or []

    try:
        olds = {json.dumps(c, sort_keys=True, ensure_ascii=False) for c in cl_of(t0, m0)}
        fresh = [c for c in cl_of(tools, manuals) if json.dumps(c, sort_keys=True, ensure_ascii=False) not in olds]
        return " / ".join((c.get("date", "") + " " + c.get("text", "")).strip() for c in fresh)
    except Exception:
        return ""


def hsh(v):
    return hashlib.sha1(flat(v).encode()).hexdigest()[:16]


def restale(rev, tools, manuals):
    """人の確認（verified・applied）のあとに内容が変わった項目は、確認済みの表示を外す（stale）。
    内容が確認したときと同じに戻れば（元に戻す等）また有効になる。"""
    cur = targets(tools, manuals)
    ch = 0
    for r in rev.values():
        if r.get("st") not in ("verified", "applied") or not r.get("h"):
            continue
        st = r["key"] not in cur or hsh(cur[r["key"]][1]) != r["h"]
        if bool(r.get("stale")) != st:
            r["stale"] = st
            ch += 1
    return ch


def check(tools, t0):
    """データ更新時の自動点検（警告のみ。公開の保留は scan の確認待ちが担う）"""
    W = []
    L, L0 = tools.get("rx", {}).get("list", []), (t0 or {}).get("rx", {}).get("list", [])
    if len(L) < len(L0):
        W.append("薬の検索の件数が減っています（%d → %d）" % (len(L0), len(L)))
    ids = [x.get("id") for x in L]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        W.append("薬の検索で id が重複：" + ", ".join(dup))
    seen = {}
    for x in L:
        for b in re.split(r"[、,]", str(x.get("b", ""))):
            b = b.strip()
            if b:
                seen.setdefault(b, []).append(x["id"])
    for b, xs in seen.items():
        if len(xs) > 1:
            W.append("商品名「%s」が複数の製剤に重複：%s" % (b, ", ".join(xs)))
    ixids = {d.get("id") for d in tools.get("ix", {}).get("drugs", [])}
    for x in L:
        if x.get("ix") and x["ix"] not in ixids:
            W.append("薬の検索 %s の相互作用ID %s が見つかりません" % (x["id"], x["ix"]))
        if not x.get("jc"):
            W.append("薬の検索 %s に原典（JAPICコード）がありません" % x["id"])
        if not x.get("dose"):
            W.append("薬の検索 %s に用量情報がありません" % x["id"])
    for lst in ("oral", "lai", "inj"):
        for r in tools.get("cp", {}).get(lst, []):
            if not isinstance(r.get("eq"), (int, float)) or r["eq"] <= 0:
                W.append("CP換算 %s の換算値が不正" % r.get("id"))
    for r in tools.get("bz", {}).get("list", []):
        if not isinstance(r.get("eq"), (int, float)) or r["eq"] <= 0:
            W.append("BZ換算 %s の換算値が不正" % r.get("id"))
    return W


def cmd_scan():
    tools, manuals, rev = kdb.load("tools"), kdb.load("manuals"), kdb.load("review") if os.path.exists(kdb.plain_path("review")) else {}
    t0, m0 = head("tools"), head("manuals")
    old, new = targets(t0, m0), targets(tools, manuals)
    # 承認ジョブが反映・取り消しした内容は、承認済みなので確認待ちにしない
    ok_h = {}
    for r in rev.values():
        if r.get("st") == "applied" and r.get("h"):
            ok_h.setdefault(r["key"], set()).add(r["h"])
        if r.get("st") == "undone" and r.get("hb"):
            ok_h.setdefault(r["key"], set()).add(r["hb"])
    n = 0
    for key in sorted(set(old) | set(new)):
        b = old.get(key, (None, None))[1]
        a = new.get(key, (None, None))[1]
        if flat(b) == flat(a):
            continue
        if a is not None and hsh(a) in ok_h.get(key, ()):
            continue
        if any(r.get("st") == "pending" and r.get("key") == key and flat(r.get("after")) == flat(a) for r in rev.values()):
            # 同じ変更がすでに確認待ち：重複して作らず、公開版に戻すだけ
            put_target(tools, manuals, key, b) if b is not None else put_target(tools, manuals, key, None)
            n += 1
            continue
        title = (new.get(key) or old.get(key))[0]
        rid = hashlib.sha1((key + flat(a) + now()).encode()).hexdigest()[:12]
        rev[rid] = {
            "id": rid, "key": key, "title": title, "before": b, "after": a,
            "flags": flags(b, a), "at": now(), "note": note_for(tools, manuals, key, t0, m0), "st": "pending",
        }
        # 公開版は前回のまま（追加は追加しない・削除は削除しない）
        if b is None:
            put_target(tools, manuals, key, None)
        elif a is None:
            kind, ident = key.split(":", 1)
            if kind == "rx":
                x = next((x for x in t0["rx"]["list"] if x["id"] == ident), None)
                tools["rx"]["list"].append(x)
            elif kind == "renal":
                tools["renal"]["drugs"].append(next(x for x in t0["renal"]["drugs"] if x["id"] == ident))
            elif kind == "ix":
                tools["ix"]["rules"].append(next(r for r in t0["ix"]["rules"] if ix_key(r) == ident))
            elif kind == "organ":
                tools["organ"]["list"].append(next(x for x in t0["organ"]["list"] if x["id"] == ident))
            elif kind == "manual":
                manuals[ident] = m0[ident]
            elif kind in LISTS:
                lget(tools, kind).append(next(x for x in lget(t0, kind) if str(x.get("id")) == ident))
        else:
            put_target(tools, manuals, key, b)
        n += 1
        print("確認待ち %s  %s  %s" % (rid, title, "・".join(rev[rid]["flags"])))
    for w in check(tools, t0):
        print("点検：" + w)
    st = restale(rev, tools, manuals)
    if n:
        # 追加された rx / organ / renal / manual は、元がないため put_target では入らない：確認待ちの after にだけ残す
        kdb.save("tools", tools)
        kdb.save("manuals", manuals)
    if n or st:
        kdb.save("review", rev)
    print("確認待ちにした変更：%d件" % n)
    return n


def verify(key, by="", role="", memo=""):
    """変更はないが、いまの内容を人が確認したという記録。"""
    cur = targets(kdb.load("tools"), kdb.load("manuals"))
    if key not in cur:
        print("対象がありません:", key)
        return False
    rev = kdb.load("review")
    rid = "v" + hashlib.sha1((key + now() + role).encode()).hexdigest()[:11]
    rev[rid] = {"id": rid, "key": key, "title": cur[key][0], "st": "verified", "at": now(), "decidedAt": now(), "by": by, "role": role, "memo": memo, "h": hsh(cur[key][1])}
    kdb.save("review", rev)
    print("verified", rid, key)
    return True


def decide(rid, st, by="", role="", memo="", key=""):
    if st == "verified":
        return verify(key, by, role, memo)
    tools, manuals, rev = kdb.load("tools"), kdb.load("manuals"), kdb.load("review")
    r = rev.get(rid)
    if not r:
        print("見つかりません:", rid)
        return False
    kind, ident = r["key"].split(":", 1)
    if st == "ok" and r["st"] == "pending":
        val = r["after"]
        if r["before"] is None and val is not None:
            # 追加：要素を作って入れる
            if kind == "rx":
                tools["rx"]["list"].append(dict({"id": ident}, **{k: v for k, v in val.items() if v is not None}))
            elif kind == "renal":
                tools["renal"]["drugs"].append({"id": ident, "n": r["title"].split("：", 1)[-1], "r": val["r"]})
            elif kind == "ix" or kind in LISTS:
                put_target(tools, manuals, r["key"], val)
            elif kind == "manual":
                print("身体対応の新規作成は自動では反映しません（Claude に依頼）:", rid)
                return False
        else:
            put_target(tools, manuals, r["key"], val)
        r["st"] = "applied"
        r["h"] = hsh(val)
    elif st == "ng" and r["st"] == "pending":
        r["st"] = "rejected"
    elif st == "undo" and r["st"] == "applied":
        put_target(tools, manuals, r["key"], r["before"])
        r["st"] = "undone"
        r["hb"] = hsh(r["before"])
    else:
        print("この状態では処理しません:", rid, r["st"], st)
        return False
    r["decidedAt"] = now()
    if by:
        r["by"] = by
    if role:
        r["role"] = role
    if memo:
        r["memo"] = memo
    restale(rev, tools, manuals)
    kdb.save("tools", tools)
    kdb.save("manuals", manuals)
    kdb.save("review", rev)
    print(r["st"], rid, r["title"])
    return True


def main(argv):
    if not argv:
        print(__doc__)
        return
    c = argv[0]
    if c == "scan":
        cmd_scan()
    elif c == "list":
        rev = kdb.load("review")
        for r in sorted(rev.values(), key=lambda x: (x["st"] != "pending", x["at"])):
            print(r["id"], r["st"], r["at"], r["title"], "・".join(r.get("flags", [])))
    elif c in ("apply", "reject", "undo"):
        decide(argv[1], {"apply": "ok", "reject": "ng", "undo": "undo"}[c])
    elif c == "decide":
        for d in json.load(open(argv[1], encoding="utf-8")):
            decide(d.get("id", ""), d["st"], d.get("by", ""), d.get("role", ""), d.get("memo", ""), d.get("key", ""))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
