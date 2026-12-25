import os, subprocess, sys
if "UV_DONE" not in os.environ:
    sys.exit(subprocess.call(["uv", "run", "python", __file__], env={**os.environ, "UV_DONE": "1", "PYTHONPATH": "."}))
import random, re, time
from collections import Counter
from pathlib import Path
from core.utils import UserInputError
from gmail.gmail_helpers import _derive_reply_all_recipients as derive

ME = "me@x.com"
def run(to, cc=None):
    try:
        t, c = derive({"from": "alice@x.com", "to": to, "cc": cc or ""}, {ME}, None, None)
    except UserInputError:
        return "error"
    except Exception as e:
        return "EXC " + type(e).__name__
    return f"Cc: {c}"

HEADERS = [
 "", ME, 'me@x.com, "Smith, Jane" <jane@x.com>', "bob@x.com, ", "bob@x.com,, carol@x.com",
 "Bob (Sales, EU) <bob@x.com>, carol@x.com", "bob@x.com <bob@x.com>, carol@x.com", "Bob [EXT] <bob@x.com>, carol@x.com",
 "bob@x.com, carol@x.com[", "bob@x.com, carol@[x.com", '"C @ X" <carol@x.com[, bob@x.com', "bob@x.com[, carol@x.com[",
 "undisclosed-recipients:;", '"Team @ Work":;, Bob <bob@x.com>', "Team @ Work:;, Bob <bob@x.com>", '"Team @ Work": bob@x.com, carol@x.com;',
 "Team: bob@x.com, carol@x.com;, dan@x.com", "Team: Bob (a, b) <bob@x.com>, carol@x.com;",
 '"B @ X" <bob@x.com>, me@x.com[', "bob@x.com (B @ X), me@x.com[", '"A \\"B@X\\" C" <bob@x.com>, me@x.com[',
 '"Alice (" alice@x.com, carol@x.com[, "Me )" <me@x.com>', '"Alice (" <alice@x.com>, carol@x.com[, "Me )" <me@x.com>',
 "Bob :( <bob@x.com>, carol@x.com, Me :) <me@x.com>", 'Bob ( <bob@x.com>, carol@x.com, "Me )" <me@x.com>',
 "=?utf-8?q?Bob?= ( <bob@x.com>, carol@x.com, =?utf-8?q?Me?= ) <me@x.com>",
 "=?utf-8?q?Bob_=28?= <bob@x.com>, carol@x.com, =?utf-8?q?Me_=29?= <me@x.com>",
 "=?utf-8?q?N=C3=BA=2C_J?= <jose@x.com>, carol@x.com", "=?utf-8?q?N=C3=BA=2C_J?= <jose@x.com>, bob@x.com <bob@x.com>",
 'Bob 5" <bob@x.com>, carol@x.com, Me 6" <me@x.com>', '"bob@x.com" <>, me@x.com',
 '"Dan <dan@x.com>, "Ann" <ann@x.com>', '"Dan <dan@x.com>, Ann <ann@x.com>, "Eve" <eve@x.com>', '"Dan <dan@x.com>, Ann <ann@x.com>',
 '"Dan <dan@x.com>, "Me <me@x.com>', '"Eve <eve@x.com>, "Dan <dan@x.com>, "T @ W":;, carol@x.com',
 '"Bob" bob@x.com', "me@x.com <me@x.com>", "'me@x.com' <me@x.com>", "Dave @ Acme <me@x.com>",
 '"Me @ Acme" <me@x.com>, alice@x.com <alice@x.com>', '"B @ X" <me@x.com[', '"Team @ Work":;, me@x.com[',
 "Me (Sales, B @ X) <me@x.com>", "bob@x.com; carol@x.com", "bob@x.com carol@x.com", "Bob <mailto:bob@x.com>",
 "<@relay.x.com:bob@x.com>, carol@x.com", '"b ob"@x.com, carol@x.com', "Bob (carol@x.com) <bob@x.com>", '"carol@x.com via List" <list@x.com>, bob@x.com',
 '"Carol <carol@x.com>" <bob@x.com>, me@x.com[', '"q carol@x.com" <bob@x.com>, carol@x.com[', "bob@x.com <bob@x.com>, me@x.com[",
 "Bob <bob@x.com>, Müller, Eva <eva@münchen.de>", '"Müller, Eva" <eva@münchen.de>, me@x.com', "bob@x.com,\r\n carol@x.com",
 "Carol (carol@x.com), Bob <bob@x.com>", "bob@x.com, carol@[ ", "Smith, John <john@x.com>, bob@x.com", '"Me <me@x.com>', '"Ann ann@x.com", bob@x.com', "Bob <bob@x.com> (via list@x.com), carol@x.com",
 "(" * 900 + "bob@x.com", "(" * 20000 + "bob@x.com",
]
for h in HEADERS:
    shown = repr(h) if len(h) < 200 else f"{len(h)} chars of {h[0]!r} then bob"
    print(f"To {shown}\t{run(h)}")
print(f"Cc only 'bob@x.com, carol@x.com['\t{run(ME, 'bob@x.com, carol@x.com[')}")
print(f"To broken, Cc fine\t{run('bob@x.com <bob@x.com>', 'carol@x.com')}")
people = ", ".join(f'"N {i}" <u{i}@x.com>' for i in range(3000))
for name, h, n in (("3000 people, all fine", people, 3000), ("3000 people and carol@x.com[", people + ", carol@x.com[", 0),
                   ("3000 people and '\"Team @ Work\":;'", people + ', "Team @ Work":;', 3000),
                   ("60 people and '\"Team @ Work\":;'", ", ".join(f"u{i}@x.com" for i in range(60)) + ', "Team @ Work":;', 60), ("2000 characters and a comment with an @", "Bob <bob@x.com> (via list@x.com), " + ", ".join(f"u{i}@example.com" for i in range(100)), 101)):
    r = run(h)
    print(f"{name}\t" + (r if not r.startswith("Cc") else f"{r.count('@')} in Cc"))
for name, h in (("comments", "(a@b)" * 20000), ("at signs", "@ " * 50000), ("quotes", '"' * 99999 + "a@b"), ("backslashes", '"' + "\\" * 99999 + "a@b"),
                ("commas", "," * 99999 + "a@b["), ("spaces", "a@b[" + " " * 99999 + "c@d["), ("one word", "a" * 99999 + "@b[")):
    t = time.time(); run(h)
    print(f"100 kB of {name}, under 5 s\t{time.time() - t < 5}")

random.seed(37)
def entry(p):
    a = f"{p}@x.com"; N = p.title()
    return random.choice([a, f"{N} <{a}>", f'"{N}, Jr" <{a}>', f"{N} (S, EU) <{a}>", f"{N} (S) <{a}>", f"{a} <{a}>", f"{N} [E] <{a}>", f'"{N} @ X" <{a}>',
        f"{a}[", f'"{N} (" <{a}>', f'"{N} )" <{a}>', f'"{N} (" {a}', f'"{N} <{a}>', f"=?utf-8?q?{N}?= <{a}>", f"{a} ({N})", f'"{N} \\"J\\"" <{a}>',
        f'"{a}" <{a}>', f"{N} :( <{a}>", f"{N} :) <{a}>", f'{N} 5" <{a}>', f"G: {a};", "U:;", f'"T @ W":;, {a}'])
seen = Counter()
for _ in range(20000):
    ps = random.sample(["bob", "carol", "dan", "eve", "me"], random.randint(1, 4))
    es = [(p, entry(p)) for p in ps]
    r = run(", ".join(e for _, e in es)).lower()
    want = [f"{p}@x.com" for p, e in es if p != "me" and "@x" in e]
    seen["error" if r == "error" else "EXC" if r.startswith("exc") else "somebody lost, no error" if any(w not in r for w in want) else "everybody"] += 1
for k in ("everybody", "error", "somebody lost, no error", "EXC"):
    print(f"20000 made-up lists: {k}\t{seen[k]}")

src = Path("gmail/gmail_helpers.py"); code = src.read_text(encoding="utf-8")
if "_words_with_at_sign" in code:
    M = {
     "count each word once": ('return Counter(word.strip("\'").lower() for word in words if "@" in word)', 'return Counter({word.strip("\'").lower() for word in words if "@" in word})'),
     "names without an address count as read": ("for name, addr in recipients if \"@\" in addr)\n    )", "for name, addr in recipients)\n    )"),
     "no length limit": ("if unread and len(header) <= 4096:", "if unread:"),
     "no strict parser": ("if unread and len(header) <= 4096:", "if False:"),
     "only ValueError caught": ("        except Exception:\n            # Not a", "        except ValueError:\n            # Not a"),
     "ValueError not caught": ("        except Exception:\n            # Not a", "        except AttributeError:\n            # Not a"),
     "empty address test only": ('if "@" in addr)\n    )', "if addr)\n    )"),
     "no comma in the split": (',;:"\\\\]+\', text)', ';:"\\\\]+\', text)'),
     "case kept in the words": ('word.strip("\'").lower()', 'word.strip("\'")'),
     "case kept from the strict parser": ("missing = {addr.lower() for", "missing = {addr for"),
     "case kept in the read people": ("if missing - known - {addr.lower() for", "if missing - known - {addr for"),
     "no backslash in the split": (',;:"\\\\]+\', text)', ',;:"]+\', text)'),
     "single quotes stay": ('word.strip("\'").lower()', "word.lower()"),
     "known people not taken out": ("if missing - known - {", "if missing - {"),
     "read people not taken out": ("if missing - known - {addr.lower() for _name, addr in recipients}:", "if missing - known:"),
    }
    try:
        for name, (a, b) in M.items():
            assert code.count(a) == 1, name
            src.write_text(code.replace(a, b), encoding="utf-8")
            p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/gmail/test_reply_all_recipients.py"], capture_output=True, text=True)
            hit = re.search(r"^FAILED \S+::(.*?)(?: - |$)", p.stdout, re.M)
            print(f"mutant: {name}\t" + ("killed by " + hit[1] if hit else f"NOT KILLED, exit {p.returncode}"))
    finally:
        src.write_text(code, encoding="utf-8")
