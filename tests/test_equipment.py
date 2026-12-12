"""Offline regression coverage for explicitly approved scene equipment."""
import copy
import json
from pathlib import Path
import unittest

import elysian_engine as engine

ROOT = Path(__file__).resolve().parents[1]


class SceneEquipment(unittest.TestCase):
    def setUp(self):
        self.brief = json.loads((ROOT / 'examples/still.json').read_text())
        self.equipment = {'right_hand': 'empty', 'approved': True,
                          'evidence': 'User approved an empty right hand for this scene.'}

    def test_canonical_default_unchanged(self):
        bundle = engine.package(engine.validate(self.brief))
        self.assertIn(engine.IDENTITY, bundle['prompt'])
        self.assertIn('spear in RIGHT hand', bundle['prompt'])
        self.assertIn('bronze shield on LEFT arm', bundle['prompt'])
        self.assertNotIn('scene_equipment', bundle)

    def test_prose_alone_does_not_change_canonical_equipment(self):
        self.brief['idea'] = 'The Warden stands with an empty right hand.'
        bundle = engine.package(engine.validate(self.brief))
        self.assertIn(engine.IDENTITY, bundle['prompt'])
        self.assertNotIn('scene_equipment', bundle)

    def test_approved_empty_hand_in_still_and_motion(self):
        for mode in ('IMAGE', 'MINI', 'SCENE', 'BUMPER'):
            with self.subTest(mode=mode):
                brief = dict(self.brief, mode=mode, scene_equipment=self.equipment)
                bundle = engine.package(engine.validate(brief))
                self.assertIn('RIGHT hand empty', bundle['prompt'])
                self.assertNotIn('spear in RIGHT hand', bundle['prompt'])
                self.assertIn('bronze shield on LEFT arm', bundle['prompt'])
                self.assertIn('readable dark pupils', bundle['prompt'])
                self.assertIn(engine.NO_TEXT, bundle['prompt'])
                self.assertEqual(bundle['scene_equipment'], self.equipment)
                self.assertFalse(bundle['ready_for_submission'])
                self.assertFalse(bundle['identity_lock']['approved'])
                self.assertEqual('first_frame_approved' in bundle, mode != 'IMAGE')
                self.assertEqual(bundle['quality_review']['status'], 'not_reviewed')
                if mode != 'IMAGE':
                    self.assertIn('First-frame approval required before animation.', bundle['blockers'])

    def test_explicit_canonical_equipment(self):
        self.brief['scene_equipment'] = dict(self.equipment, right_hand='spear')
        self.assertIn(engine.IDENTITY, engine.package(engine.validate(self.brief))['prompt'])

    def test_equipment_does_not_opt_in_text(self):
        self.brief['scene_equipment'] = self.equipment
        self.brief['text'] = {'enabled': True, 'content': 'Approved caption'}
        bundle = engine.package(engine.validate(self.brief))
        self.assertIn('Only this explicitly requested visible text', bundle['prompt'])
        self.assertIn('RIGHT hand empty', bundle['prompt'])
        self.assertFalse(bundle['ready_for_submission'])

    def test_unapproved_or_malformed_equipment_rejected(self):
        cases = [None, {}, dict(self.equipment, approved=False),
                 dict(self.equipment, approved=1), dict(self.equipment, approved='true'),
                 dict(self.equipment, evidence=''), dict(self.equipment, evidence=None),
                 dict(self.equipment, right_hand='sword'), dict(self.equipment, right_hand=[]),
                 dict(self.equipment, left_arm='empty')]
        for key in self.equipment:
            value = copy.deepcopy(self.equipment)
            del value[key]
            cases.append(value)
        for value in cases:
            with self.subTest(equipment=value), self.assertRaises(ValueError):
                engine.validate(dict(self.brief, scene_equipment=value))


if __name__ == '__main__':
    unittest.main()
