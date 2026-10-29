"""kourou-rocket — declarative GGT episode (v16.0). Everything visual lives in episode.json; drawing lives in the shared
modules (fc_actors, fc_geo, ggt_cinema_skills). Hand-written v15.0 kept at /workspace/next6/_refactor_1029/kourou_ep_ggt_handwritten.py."""
import sys; sys.path.insert(0, "/workspace/next6/eng_test/geo_template")
import fc_spec; globals().update(fc_spec.load(__file__))
if __name__ == "__main__": fc_spec.run(globals())
