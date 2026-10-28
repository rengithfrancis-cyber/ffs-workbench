"""0.99.48 (Codex finder review, .work/finder-crack-review): 'crack' returned 0 results, with or without a confirmed component, because
generic words count as no hit and the confirmed facts were not consulted. Generic words alone now read as no words: the confirmed facts
filter the catalog, and with none the assessment routes are listed with the question that narrows them."""
import unittest

from backend.finder import GENERIC, search


class GenericWordsTests(unittest.TestCase):
    def test_generic_words_alone_list_the_routes_and_ask(self):
        for q in ('crack', 'cracks', 'flaw', 'Crack', 'a crack', 'cracked defect'):
            with self.subTest(q=q):
                r = search(q)
                self.assertGreater(r['total'], 20)                                   # 0.99.47: 0, "Nothing in the catalog matches"
                self.assertTrue(all(x['kind'] == 'route' for x in r['results']))
                self.assertEqual(r['questions'][0]['facet'], 'component')
                self.assertIn('does not narrow', r['broad'])

    def test_generic_words_with_a_confirmed_fact_follow_the_fact(self):
        for facts in ({'component': 'cylinder'}, {'component': 'sphere'}, {'crack': 'embedded'}, {'component': 'plate', 'crack': 'surface'}):
            with self.subTest(facts=facts):
                a, b = search('crack', facts), search('', facts)
                self.assertGreater(a['total'], 0)                                    # 0.99.47: 0
                self.assertEqual([x['id'] for x in a['results']], [x['id'] for x in b['results']])
                self.assertEqual(a['total'], b['total'])
                self.assertIn('confirmed facts', a['broad'])

    def test_specific_words_are_unchanged(self):
        self.assertEqual(search('cylinder')['broad'], '')
        self.assertGreater(search('cylinder')['total'], 20)
        self.assertTrue(search('KCSCLE1')['exact'])
        self.assertEqual(search('crack xyzzy')['total'], 0)                         # a specific word that matches nothing still finds nothing
        self.assertEqual(search('')['total'], 0)                                    # nothing entered: nothing listed yet
        self.assertIn('crack', GENERIC)


if __name__ == '__main__':
    unittest.main()
