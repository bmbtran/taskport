import unittest
from taskport.diagnosis import diagnose_archive_contract


class DiagnosisTests(unittest.TestCase):
    def test_archive_mismatch_requires_action_observation_and_reward_criterion(self):
        source = "if email.get('folder') == 'archive': pass"
        before = [{'id':'e6','subject':'Trending near you','folder':'inbox'}]
        after = [{'id':'e6','subject':'Trending near you','folder':'all-mail'}]
        trace = [{'action':'archive','subject':'Trending near you','ok':True}]
        result = diagnose_archive_contract(source, before, after, trace)
        self.assertEqual(result['classification'], 'app_reward_contract_mismatch')
        self.assertEqual(result['evidence'][0], {'id':'e6','before':'inbox','after':'all-mail','expected':'archive'})

    def test_unrelated_action_is_not_falsely_attributed(self):
        result = diagnose_archive_contract("if email.get('folder') == 'archive': pass",
                     [{'id':'e6','subject':'Trending near you','folder':'inbox'}],
                     [{'id':'e6','subject':'Trending near you','folder':'all-mail'}],
                     [{'action':'star','subject':'Trending near you','ok':True}])
        self.assertEqual(result['classification'], 'insufficient_evidence')

    def test_no_reward_criterion_is_not_inferred(self):
        result = diagnose_archive_contract('print("REWARD: 0.0")',
                     [{'id':'e6','subject':'X','folder':'inbox'}],
                     [{'id':'e6','subject':'X','folder':'all-mail'}],
                     [{'action':'archive','subject':'X','ok':True}])
        self.assertEqual(result['classification'], 'insufficient_evidence')

    def test_duplicate_subject_does_not_identify_an_email(self):
        result = diagnose_archive_contract("if email.get('folder') == 'archive': pass",
                     [{'id':'e1','subject':'Budget','folder':'inbox'},
                      {'id':'e2','subject':'Budget','folder':'inbox'}],
                     [{'id':'e1','subject':'Budget','folder':'all-mail'},
                      {'id':'e2','subject':'Budget','folder':'inbox'}],
                     [{'action':'archive','subject':'Budget','ok':True}])
        self.assertEqual(result['classification'], 'insufficient_evidence')


if __name__ == '__main__': unittest.main()
