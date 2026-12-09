import unittest
from postprocess import clean_punctuation, process


class PunctuationTests(unittest.TestCase):
    def test_emoji_punctuation(self):
        cases = [
            ('Thanks 😀.', 'Thanks 😀'),
            ('Great 👍🏽 ! !.', 'Great 👍🏽'),
            ('Love ❤️, next sentence.', 'Love ❤️ next sentence.'),
            ('Oops 🤦‍♂️?!', 'Oops 🤦‍♂️'),
            ('Family 👨‍👩‍👧‍👦…', 'Family 👨‍👩‍👧‍👦'),
            ('Namibia 🇳🇦。', 'Namibia 🇳🇦'),
            ('First 1️⃣; second 2️⃣.', 'First 1️⃣ second 2️⃣'),
            ('😀. #️⃣!', '😀 #️⃣'),
            ('😀! 🥳.', '😀 🥳'),
            ('😀\n. Next.', '😀\n. Next.'),
            ('Numbers 1. 2. 3.', 'Numbers 1. 2. 3.'),
            ('😀 — next', '😀 next'),
            ('😀؟！', '😀'),
            ('`😀!` https://example.com/😀!', '`😀!` https://example.com/😀!'),
        ]
        for original, expected in cases:
            with self.subTest(original=original):
                self.assertEqual(clean_punctuation(original), expected)
                self.assertEqual(clean_punctuation(expected), expected)
        self.assertEqual(process('Um, 😀.', {'ignore': ['um']}), '😀')

    def test_surplus(self):
        cases = [
            ('Hey Tyron! !.', 'Hey Tyron!'),
            ('Hello !', 'Hello!'),
            ('Really ? ?.', 'Really?'),
            ('Hello , , world ; ; next : : yes.', 'Hello, world; next: yes.'),
            ('Done, .', 'Done.'),
            ('Done..', 'Done.'),
            ('What??!!.', 'What?!'),
            ('"Hey! !."', '"Hey!"'),
            ('Hello ! !.\nNext ? ?.', 'Hello!\nNext?'),
        ]
        for original, expected in cases:
            with self.subTest(original=original):
                self.assertEqual(clean_punctuation(original), expected)
                self.assertEqual(clean_punctuation(expected), expected)

    def test_preserve_meaningful_punctuation(self):
        for original in [
            'Wait... Really?! Yes!?', 'Wait…',
            'Price 1,234.56 at 12:30, version 1.2.3.',
            'https://example.com/a?q=wow!! www.example.com/a..b',
            'Email a.b@example.com.', "Don't change hyphen-words or (nested (brackets)).",
            '`x!!; a::b; 3..4`', '```\nx!!; a::b;\n```',
            'Line one.\n\nLine two.', '', '  indented text  ',
        ]:
            with self.subTest(original=original):
                self.assertEqual(clean_punctuation(original), original)

    def test_missing_sentence_spaces(self):
        self.assertEqual(clean_punctuation('goes.Then at 10:15. On Friday'), 'goes. Then at 10:15. On Friday')
        self.assertEqual(clean_punctuation('appointment.On Friday'), 'appointment. On Friday')
        for original in ['System.Text', 'Mr.Smith', 'U.S.A.', 'v1.2.3', '3.14',
                         'https://example.com/goes.Then', 'goes.Then@example.com',
                         '`goes.Then`', '```goes.Then```', '/home/goes.Then',
                         '```goes.Then', '`goes.Then']:
            with self.subTest(original=original): self.assertEqual(clean_punctuation(original),original)

    def test_always_runs_after_other_processing(self):
        self.assertEqual(process('Hey Tyron! !.', {}), 'Hey Tyron!')
        self.assertEqual(process('Um, Hey Tyran! !.', {
            'rules': {'Tyra?': 'Tyron'}, 'ignore': ['um']}), 'Hey Tyron!')


if __name__ == '__main__':
    unittest.main()
