import os, subprocess
import sys
if not os.environ.get("PC_IN_UV"):
    sys.exit(subprocess.call(["uv", "run", "python", __file__], env={**os.environ, "PC_IN_UV": "1"}))
from gmail.gmail_helpers import _derive_reply_all_recipients
ME = "me@example.com"
CASES = [
    '"Alice (" alice@example.com, carol@example.com[, "Me )" <me@example.com>',
    '"Alice (" <alice@example.com>, carol@example.com[, "Me )" <me@example.com>',
    'Bob <bob@example.com>, Carol <carol@example.com>',
    '"Smith, John (Sales)" <john@example.com>, carol@example.com',
    '"Smith, John (Sales)" <john@example.com>, me@example.com[',
    'bob@example.com (Bob at work), me@example.com[',
    'bob@example.com (B @ X), me@example.com[',
    '"B @ X" <bob@example.com>, me@example.com[',
    r'"A \"B @ X\" C" <bob@example.com>, me@example.com[',
    '"Team @ Work":;, Bob <bob@example.com>',
    'Bob (Sales, EU) <bob@example.com>, carol@example.com',
    '"carol@example.com" [x], me@example.com[',
    '"Dan <dan@example.com>, "Ann" <ann@example.com>',
    '"Bob" bob@example.com',
    'undisclosed-recipients:;',
    '',
]
for h in CASES:
    try:
        r = _derive_reply_all_recipients({"from": "alice@example.com", "to": h}, {ME}, None, None)
    except Exception as e:
        r = f"{type(e).__name__}"
    print(f"{h or '(empty)'}\t{r}")
