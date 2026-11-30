"""Shared utilities: I/O, C/C++ lexer-based transformations, prompt templates, scorer."""
import json, re, math
from collections import Counter
from difflib import SequenceMatcher

HEADER = "I found security vulnerability in the following lines:"
HEALTHY = "No vulnerabilities in the code!"
QMARK = "#Code snippet to inspect (CPP):"
SYSTEM = ("You are a helpful assistant that helps developers locate vulnerable lines in the user input Code snippet. "
          "A context from a knowledge base may be provided; use it only if it helps.\n"
          "The output should be the vulnerable lines only, for example: \n"
          f"`{HEADER}\n<the vulnerable C++ lines>`\n"
          f"If the code snippet has no vulnerability, answer exactly: `{HEALTHY}`\n")

def load_json(p):
    with open(p, encoding="utf-8") as f: return json.load(f)
def save_json(o, p, indent=None):
    with open(p, "w", encoding="utf-8") as f: json.dump(o, f, ensure_ascii=False, indent=indent)
def load_jsonl(p):
    with open(p, encoding="utf-8") as f: return [json.loads(l) for l in f if l.strip()]
def norm(s): return " ".join(s.split())

# ------------------------------------------------------------------ lexer
_TOK = re.compile(r"""(?P<lc>//[^\n]*)|(?P<bc>/\*.*?\*/)|(?P<str>"(?:\\.|[^"\\\n])*")|(?P<chr>'(?:\\.|[^'\\\n])*')
    |(?P<id>[A-Za-z_][A-Za-z0-9_]*)|(?P<num>0[xX][0-9a-fA-F]+[uUlL]*|\d+\.?\d*(?:[eE][+-]?\d+)?[fFuUlL]*)|(?P<o>.)""", re.S | re.X)
KEEP = set("""auto break case char const continue default do double else enum extern float for goto if inline int long register restrict return
short signed sizeof static struct switch typedef union unsigned void volatile while bool true false NULL nullptr class public private protected
template typename namespace using new delete this operator virtual override final try catch throw noexcept constexpr static_assert nullptr_t
size_t ssize_t off_t ptrdiff_t intptr_t uintptr_t int8_t int16_t int32_t int64_t uint8_t uint16_t uint32_t uint64_t wchar_t FILE
malloc calloc realloc free memcpy memmove memset memcmp strlen strcpy strncpy strcat strncat strcmp strncmp strchr strrchr strstr strdup snprintf
sprintf printf fprintf sscanf scanf fgets fputs puts fopen fclose fread fwrite open close read write exit abort assert main errno stdin stdout stderr
std string vector map set list pair make_pair unique_ptr shared_ptr make_unique make_shared move size begin end push_back emplace_back cout cin cerr endl
min max abs atoi atol strtol strtoul qsort bsearch memchr toupper tolower isalpha isdigit isspace va_list va_start va_end va_arg""".split())
def _keep(name):
    return name in KEEP or (len(name) > 1 and name.upper() == name)       # keep keywords, libc/std names and ALL_CAPS macros

def comment_strip_lines(code):
    """returns lines aligned with code.split('\\n'): comments removed, line count preserved."""
    out = []
    for m in _TOK.finditer(code):
        k = m.lastgroup; t = m.group()
        if k == "lc": continue
        if k == "bc": out.append("\n" * t.count("\n")); continue
        out.append(t)
    return "".join(out).split("\n")

def neutralize_lines(code):
    """consistent per-function renaming of user identifiers -> var_i / func_i; preprocessor lines and strings untouched."""
    lines = code.split("\n"); maps = {}; cnt = Counter(); out = []
    in_bc = False
    for ln in lines:
        if ln.lstrip().startswith("#"): out.append(ln); continue
        res = []; pos = 0
        toks = list(_TOK.finditer(ln))
        for ti, m in enumerate(toks):
            k, t = m.lastgroup, m.group()
            if k == "id" and not _keep(t):
                if t not in maps:
                    rest = ln[m.end():].lstrip()
                    kind = "func" if rest.startswith("(") else "var"
                    cnt[kind] += 1; maps[t] = f"{kind}_{cnt[kind]}"
                res.append(maps[t])
            else: res.append(t)
        out.append("".join(res))
    return out

def linenum_lines(lines): return [f"{i+1}: {l}" for i, l in enumerate(lines)]

def map_gold(code_lines, gold):
    """indices of gold lines inside code_lines (whitespace-normalised, order-preserving when possible)."""
    nl = [norm(l) for l in code_lines]; idx = []; start = 0
    for g in gold:
        gn = norm(g)
        j = next((k for k in range(start, len(nl)) if nl[k] == gn and k not in idx), None)
        if j is None: j = next((k for k in range(len(nl)) if nl[k] == gn and k not in idx), None)
        if j is None: return None
        idx.append(j); start = j + 1
    return idx

# ------------------------------------------------------------------ prompts
def exemplar_code(code): return "\n".join(code.split("\n")[:__import__("config").MAX_EXEMPLAR_LINES])
def context_text(kind, ex=None):
    if kind == "null" or ex is None: return "No similar code found in the knowledge base."
    code = exemplar_code(ex["code"])
    if kind == "unannotated": return "Similar code found in the knowledge base:\n" + code
    if ex["vul"]:
        return ("Similar code from the knowledge base (known label: vulnerable). Its vulnerable lines:\n"
                + "\n".join(ex["gold_text"]) + "\nFull function:\n" + code)
    return "Similar code from the knowledge base (known label: not vulnerable). Full function:\n" + code
def user_prompt(ctx, code):
    return f"Find the vulnerable lines given this context from the knowledge base.\n\n#Context:\n\n{ctx}\n{QMARK}\n{code}"

# ------------------------------------------------------------------ scorer
LN = re.compile(r"^\s*(\d+)\s*[:.)]\s?")
def lines_of(resp, strip_ln=False):
    b = resp.strip()
    if b.startswith(HEADER): b = b[len(HEADER):]
    out = []
    for l in b.split("\n"):
        s = l.strip()
        if s.startswith("```"): continue
        if strip_ln: s = LN.sub("", s)
        s = norm(s)
        if s: out.append(s)
    return out
def is_vuln(resp, strip_ln=False): return HEADER in resp and len(lines_of(resp, strip_ln)) > 0
def ratio(a, b): return SequenceMatcher(None, a, b).ratio()
def bidir(G, P):
    if not G or not P: return 0.0
    a = sum(max(ratio(g, p) for p in P) for g in G) / len(G)
    b = sum(max(ratio(p, g) for g in G) for p in P) / len(P)
    return (a + b) / 2
def indexed_pairs(resp):
    b = resp.strip(); b = b[len(HEADER):] if b.startswith(HEADER) else b
    out = []
    for l in b.split("\n"):
        m = LN.match(l)
        if m: out.append((int(m.group(1)), norm(LN.sub("", l))))
    return Counter(out)
