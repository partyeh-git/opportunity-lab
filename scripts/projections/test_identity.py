import unittest
from identity import link_sleeper, norm_name, team_change


class IdentityTest(unittest.TestCase):
    def test_links_by_name_and_birth_date_when_gsis_missing(self):
        sleeper = {'1': dict(full_name='Jordyn Tyson', position='WR', team='NO', birth_date='2004-08-12'),
                   '2': dict(full_name='Jordyn Tyson', position='WR', team='KC', birth_date='1999-01-01')}
        links = link_sleeper([dict(id='00-1', name='Jordyn Tyson', position='WR', team='NO')], sleeper)
        self.assertEqual(links, {'00-1': '1'})

    def test_never_reuses_a_sleeper_id(self):
        sleeper = {'9': dict(full_name='Josh Williams', position='RB', team='ARI', gsis_id='00-7')}
        links = link_sleeper([dict(id='00-7', name='Josh Williams', position='RB', team='ARI'),
                              dict(id='00-8', name='Josh Williams', position='RB', team='ARI')], sleeper)
        self.assertEqual(links, {'00-7': '9'})

    def test_names_and_team_changes(self):
        self.assertEqual(norm_name("Marvin Harrison Jr."), norm_name('Marvin Harrison'))
        self.assertIsNone(team_change('LA', dict(team='LAR')))
        self.assertEqual(team_change('CLE', dict(team='LAC')), {'team': 'LAC'})
        self.assertEqual(team_change('MIN', dict(team=None)), {'team': None})


if __name__ == '__main__':
    unittest.main()
