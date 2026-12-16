import json, sys

def diff(a, b, path="", out=None, maxout=60):
    if out is None:
        out = []
    if len(out) >= maxout:
        return out
    if type(a) != type(b):
        out.append(f"{path}: TYPE {type(a).__name__} vs {type(b).__name__} :: {str(a)[:120]} vs {str(b)[:120]}")
        return out
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append(f"{path}.{k}: MISSING in orig (rt={str(b[k])[:100]})")
            elif k not in b:
                out.append(f"{path}.{k}: MISSING in rt (orig={str(a[k])[:100]})")
            else:
                diff(a[k], b[k], f"{path}.{k}", out, maxout)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append(f"{path}: LIST LEN {len(a)} vs {len(b)}")
        for i in range(min(len(a), len(b))):
            diff(a[i], b[i], f"{path}[{i}]", out, maxout)
    else:
        if a != b:
            out.append(f"{path}: {str(a)[:150]} != {str(b)[:150]}")
    return out

if __name__ == "__main__":
    a = json.load(open(sys.argv[1], encoding="utf-8-sig"))
    b = json.load(open(sys.argv[2], encoding="utf-8-sig"))
    d = diff(a, b)
    print("diffs:", len(d))
    for line in d:
        print(line)
