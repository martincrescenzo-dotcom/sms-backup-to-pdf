#!/usr/bin/env python3
"""Turn an Android "SMS Backup & Restore" XML file into printable HTML. Offline, no dependencies.

  python3 sms_to_html.py sms-20240301.xml --list                 # list conversations
  python3 sms_to_html.py sms-20240301.xml --with 612345678 > chat.html
  python3 sms_to_html.py sms-20240301.xml > all.html

Then open the HTML file in a browser and use Print > Save as PDF.
"""
import argparse, datetime, hashlib, html, re, sys
import xml.etree.ElementTree as ET

NOTE = {"3": "[draft, not sent] ", "4": "[in outbox, not confirmed sent] ", "5": "[sending failed] ", "6": "[queued, not confirmed sent] "}
SELF = "insert-address-token"


def fix_refs(raw):
    """The app writes emoji as two surrogate references (&#55357;&#56832;), which XML parsers reject."""
    def pair(m):
        hi, lo = int(m[1]), int(m[2])
        if 0xD800 <= hi < 0xDC00 <= lo < 0xE000:
            return chr(0x10000 + ((hi - 0xD800) << 10) + (lo - 0xDC00))
        return m[0]
    raw = re.sub(r"&#(5[5-7]\d{3});&#(5[5-7]\d{3});", pair, raw)

    def bad(m):  # lone surrogates and control characters are not allowed in XML
        c = int(m[1])
        return "\ufffd" if c < 32 and c not in (9, 10, 13) or 0xD800 <= c < 0xE000 or c in (0xFFFE, 0xFFFF) or c > 0x10FFFF else m[0]
    return re.sub(r"&#(\d+);", bad, raw)


def val(node, key):
    v = node.get(key) or ""
    return "" if v == "null" else v


def key(addr):
    digits = re.sub(r"\D", "", addr)
    return addr.strip().lower() if not digits or re.search(r"[A-Za-z@]", addr) else digits[-9:]


def load(raw):
    names, numbers, threads, skipped = {}, {}, {}, 0
    records = []
    for n in ET.fromstring(fix_refs(raw)):
        if n.tag not in ("sms", "mms"):
            continue
        to = [a.strip() for a in val(n, "address").split("~") if a.strip() and a.strip() != SELF]
        name = val(n, "contact_name").strip()
        if len(to) == 1 and name and name.lower() != "(unknown)":
            names.setdefault(key(to[0]), name)
        r = {"date": val(n, "date"), "to": to, "from": "", "files": [], "missing": 0}
        if n.tag == "sms":
            r.update(box=val(n, "type"), subject=val(n, "subject"), text=val(n, "body"))
        else:
            r.update(box=val(n, "msg_box"), subject=val(n, "sub"))
            texts = []
            for p in n.iter("part"):
                ct = val(p, "ct").lower()
                if ct == "application/smil":
                    continue
                if ct == "text/plain" and not p.get("data"):
                    texts.append(val(p, "text"))
                elif p.get("data"):
                    r["files"].append((val(p, "cl") or val(p, "name") or "attachment", "image/jpeg" if ct == "image/jpg" else ct, p.get("data")))
                else:
                    r["missing"] += 1
            r["text"] = "\n".join(t for t in texts if t)
            for a in n.iter("addr"):
                if a.get("type") == "137" and val(a, "address") not in ("", SELF):
                    r["from"] = val(a, "address")
        for a in to + [r["from"]]:
            if a:
                numbers.setdefault(key(a), a)
        records.append(r)

    def who(a):
        k = key(a)
        num = numbers.get(k, a)
        return f"{names[k]} ({num})" if k in names else num or "Unknown"

    for r in records:
        try:
            ms = int(r["date"])
        except ValueError:
            ms = 0
        if not ms:
            skipped += 1
            continue
        r["when"] = datetime.datetime.fromtimestamp(ms / 1000 if ms > 1e11 else ms).astimezone()
        r["sender"] = "Me" if r["box"] != "1" else who(r["from"] or (r["to"][0] if len(r["to"]) == 1 else ""))
        people = r["to"] or [r["from"]]
        tid = "~".join(sorted({key(a) for a in people}))
        t = threads.setdefault(tid, {"title": ", ".join(dict.fromkeys(who(a) for a in people)), "msgs": []})
        t["msgs"].append(r)
    for t in threads.values():
        t["msgs"].sort(key=lambda r: r["when"])
    return sorted(threads.values(), key=lambda t: t["msgs"][-1]["when"], reverse=True), skipped


def render(threads, name, digest):
    e = html.escape
    yield ("<!doctype html><meta charset='utf-8'><title>Text messages</title><style>body{font:14px/1.45 system-ui,sans-serif;"
           "max-width:800px;margin:2em auto}.m{margin:.4em 0;page-break-inside:avoid}.d{color:#666;font-size:12px}.n{font-weight:600}"
           "img{display:block;max-width:300px;max-height:360px;margin:.3em 0}.f{color:#666}code{word-break:break-all}</style>")
    yield f"<p class='d'>Source file: {e(name)}<br>SHA-256: <code>{digest}</code></p>"
    for t in threads:
        yield f"<h2>{e(t['title'])}</h2>"
        for r in t["msgs"]:
            subject = f"Subject: {r['subject']}\n" if r["subject"] else ""
            body = e(NOTE.get(r["box"], "") + subject + r["text"]).replace("\n", "<br>")
            for fname, ct, data in r["files"]:
                if re.fullmatch(r"image/(jpeg|png|gif|webp)", ct):
                    body += f"<img alt='' src='data:{ct};base64,{e(re.sub(chr(92) + 's', '', data), quote=True)}'>"
                body += f" <span class='f'>[attachment: {e(fname)}]</span>"
            if r["missing"]:
                body += " <span class='f'>[attachment not included in the backup]</span>"
            yield f"<div class='m'><span class='d'>{r['when']:%Y-%m-%d %H:%M:%S %z}</span> <span class='n'>{e(r['sender'])}:</span> {body}</div>"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--list", action="store_true", help="list conversations and stop")
    ap.add_argument("--with", dest="person", metavar="TEXT", help="only conversations whose name or number contains TEXT")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    blob = open(a.file, "rb").read()
    threads, skipped = load(blob.decode("utf-8-sig"))
    if a.person:
        threads = [t for t in threads if a.person.lower() in t["title"].lower()]
    if skipped:
        print(f"{skipped} message(s) left out: no readable date", file=sys.stderr)
    if not threads:
        sys.exit("No matching conversation found.")
    if a.list:
        for t in threads:
            print(f"{len(t['msgs']):6}  {t['msgs'][-1]['when']:%Y-%m-%d}  {t['title']}")
        return
    for line in render(threads, a.file.replace("\\", "/").split("/")[-1], hashlib.sha256(blob).hexdigest()):
        print(line)


if __name__ == "__main__":
    main()
