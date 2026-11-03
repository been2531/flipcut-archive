"""bgstill.py <slug> <t> <out.png> [keep_regex|-] [hide_regex] - render a map still (no captions) from an episode's ep_ggt.py.
Used by thumb2 to get a clean background plate for the thumbnail (works for legacy ep_ggt.py and declarative episodes)."""
import sys, os, re, importlib.util
slug, t, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
keep = sys.argv[4] if len(sys.argv) > 4 else "-"; hide = sys.argv[5] if len(sys.argv) > 5 else ""
HERE = f"/workspace/lean_main/next6/eng_test/country/{slug}/ggt"; SRC = f"{HERE}/ep_ggt.py"
os.chdir(HERE); sys.argv = [SRC]
spec = importlib.util.spec_from_file_location("ep_mod", SRC); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
ep = m.ep
names = [type(a).__name__ + "#" + str(getattr(a, "tag", "")) for a in ep.actors]
print("actors:", names)
if keep != "-": ep.actors = [a for a, n in zip(ep.actors, names) if re.search(keep, n)]
if hide: ep.actors = [a for a in ep.actors if not re.search(hide, type(a).__name__ + "#" + str(getattr(a, "tag", "")))]
import mapr3 as M
if os.environ.get("BG_VIEW"):
    v = tuple(float(x) for x in os.environ["BG_VIEW"].split(",")); ep.camk.view = lambda t, v=v: v
print("view", ep.camk.view(t))
from PIL import Image
Image.fromarray(M.to_np(ep.base(t))[..., :3]).save(out); print("ok", out, ep.TOT)
