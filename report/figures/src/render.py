import sys, importlib, json, os
sys.path.insert(0, os.path.dirname(__file__))
which = sys.argv[1:]
mods = ["fig_ch1", "fig_ch2", "fig_ch2b", "fig_ch2c", "fig_ch3"]
res = {}
for m in mods:
    if not os.path.exists(os.path.join(os.path.dirname(__file__), m + ".py")):
        continue
    mod = importlib.import_module(m)
    for k, fn in mod.ALL.items():
        if which and k not in which:
            continue
        out = os.path.join(os.path.dirname(__file__), "out", "hinh_" + k.replace(".", "_"))
        res[k] = fn(out)
        print(k, [round(v, 2) for v in res[k]])
