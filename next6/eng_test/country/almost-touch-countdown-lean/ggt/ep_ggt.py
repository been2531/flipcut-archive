import sys; sys.path.insert(0,"/workspace/lean_main/next6/eng_test/geo_template")
import fc_arctic  # noqa: F401  (registers the photoreal Arctic actors)
import fc_spec; globals().update(fc_spec.load(__file__))
if __name__=="__main__": fc_spec.run(globals())
