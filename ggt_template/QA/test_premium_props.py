"""Fast offline checks: python3 -m unittest QA.test_premium_props -v"""
import sys, unittest, json, math
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1]/'v2core')]
import premium_props as pp

class PremiumProps(unittest.TestCase):
    def test_catalogue_resolves_and_permitted_licenses(self):
        for n,v in pp.CATALOG.items():
            with self.subTest(prop=n):
                self.assertIn(v['license'],('CC0 1.0','CC0 1.0 Universal','MIT','Apache-2.0','OFL-1.1'))
                self.assertTrue(pp.path(n).is_file())
                self.assertTrue(pp.quality(n)['ok'],pp.quality(n))
                self.assertIsNotNone(pp.sprite(n,180))
    def test_signs_have_symbols_not_plain_discs(self):
        for n in ('ban','no_entry','warning'):
            q=pp.quality(n)
            self.assertTrue(q['ok'],q)
            self.assertGreater(q['detail_std'],30,q)
    def test_replaces_legacy_materials(self):
        for n in ('model:pp_tank','model:pp_warship','art:palm_tree','art:soldier_rifle_oc','character'):
            self.assertIsNotNone(pp.path(n),n)
        self.assertEqual(pp.canonical('model:pp_cargo_ship'),'container_ship')
    def test_keywords_are_nouns_not_substrings(self):
        for text,want in [('jungle','jungle_canopy_a'),('rain','fl:cloud_with_rain'),('billions of dollars','cash_stack'),('gangs','armed_figure'),('oil','oil_drum'),('landing craft','landing_craft')]:
            self.assertIn(want,pp.matches(text),text)
        self.assertNotIn('oil_drum',pp.matches('soil and spoil'))
    def test_plain_and_tiny_props_fail_gate(self):
        s={'beats':[{'id':'x','overlays':[{'kind':'prop','icon':'unlicensed_missing','h':.1}]}]}
        self.assertFalse(pp.gate_prop_quality(s)['ok'])
        s['beats'][0]['overlays'][0].update(icon='warning',h=.09,region='x')
        self.assertFalse(pp.gate_prop_quality(s)['ok'])  # Fluent emoji is not a scene prop
        s['beats'][0]['overlays'][0].update(icon='tanker',h=.02)
        self.assertFalse(pp.gate_prop_quality(s)['ok'])  # too small
        s['beats'][0]['overlays'][0]['h']=.09
        self.assertTrue(pp.gate_prop_quality(s)['ok'])
    def test_density_does_not_count_lines_text(self):
        self.assertEqual(pp._count([{'kind':'route','a':0,'b':4},{'kind':'label','a':0,'b':4}],0,3),0)
        self.assertEqual(pp._count([{'kind':'prop','a':0,'b':4}],0,3),1)
    def test_bounce_stays_finite(self):
        for t in [i/30 for i in range(300)]:
            s,b=pp.entrance(t,0)
            self.assertTrue(.69<=s<=1.06)
            self.assertTrue(abs(b)<=2.51)
    def test_flags(self):
        for cc in ('KR','KP','US','GB','SA','YE','IR','PA','CO','EG','CN','RU'):
            self.assertTrue(pp.path('flag:'+cc).is_file())

if __name__=='__main__':unittest.main()
