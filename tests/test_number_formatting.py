import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import unittest
from number_formatting import format_numbers as fmt
from postprocess import process

class NumberFormattingTests(unittest.TestCase):
    def test_dates(self):
        cases = {
            'before the sixteenth.':'before the 16th.',
            'the twenty first':'the 21st',
            'sixteenth of December':'16 December',
            'December twenty first':'21 December',
            'the 16th of December':'16 December',
            'sixteenth of December twenty twenty six':'16 December 2026',
            '16 December two thousand and twenty six':'16 December 2026',
            'May fifth nineteen ninety nine':'5 May 1999',
            'December sixteenth, twenty twenty six':'16 December 2026',
            'on the first, at noon':'on the 1st, at noon',
        }
        for text, expected in cases.items():
            with self.subTest(text=text): self.assertEqual(fmt(text),expected)
    def test_times(self):
        cases = {
            'at two thirty tomorrow':'at 2:30 tomorrow',
            'two thirty':'2:30',
            'fourteen thirty':'14:30',
            'at twenty three forty five':'at 23:45',
            'at two oh five':'at 2:05',
            'two thirty p m':'14:30',
            'half past two in the afternoon':'14:30',
            'quarter to three in the afternoon':'14:45',
            'quarter past twelve a.m.':'00:15.',
            'at two p.m.':'at 14:00.',
            'at two p.m. tomorrow':'at 14:00 tomorrow',
            "at twelve o'clock":'at 12:00',
            'at 2 pm':'at 14:00',
            'at 2:30 pm':'at 14:30',
            'twelve a m':'00:00',
            'twelve p m':'12:00',
        }
        for text, expected in cases.items():
            with self.subTest(text=text): self.assertEqual(fmt(text),expected)
    def test_numbers(self):
        cases = {
            'one of my vacation days':'1 of my vacation days',
            'twenty five percent':'25%',
            '25 percent':'25%',
            'two hundred and fifty six':'256',
            'two thousand and twenty six':'2026',
            'five and six':'5 and 6',
            'twenty-five point zero six':'25.06',
            'three million two hundred thousand':'3200000',
        }
        for text, expected in cases.items():
            with self.subTest(text=text): self.assertEqual(fmt(text),expected)
    def test_preservation(self):
        for text in ['the first impression', 'the second time', 'no one knows', 'I for one agree', 'the one I chose', 'one another', 'I had had enough', 'next Friday', '14:30', '09/12/2026', '3.14', 'version2', 'https://example.com/twenty-five', '`twenty five`', '```python\ntwenty five\n```', '/home/twenty/five', 'twenty@example.com']:
            with self.subTest(text=text): self.assertEqual(fmt(text),text)
    def test_idempotent(self):
        text='December sixteenth twenty twenty six at half past two in the afternoon. Twenty five percent.'
        self.assertEqual(fmt(fmt(text)),fmt(text))
    def test_opt_in_and_replacements(self):
        self.assertEqual(process('twenty five',{}),'twenty five')
        self.assertEqual(process('twenty five',{'number_formatting':True}),'25')
        self.assertEqual(process('twenty five',{'number_formatting':True,'rules':{'twenty five':'Custom'}}),'Custom')
    def test_custom_output_is_preserved(self):
        self.assertEqual(process('my title',{'number_formatting':True,'rules':{'my title':'One More Thing'}}),'One More Thing')

    def test_split_year_after_full_date(self):
        for original in ['On 26 December 2020 6, I will be doing nothing.',
                         'On 26 December 2020 six, I will be doing nothing.',
                         'On 26 December twenty twenty 6, I will be doing nothing.']:
            with self.subTest(original=original):
                self.assertEqual(fmt(original),'On 26 December 2026, I will be doing nothing.')
        for original in ['Account 2020 6, please.', 'In 2020 6 people attended.',
                         'On 26 December 2020 6 people attended.',
                         '26 December 2020, 6',
                         '26 December 2020 16,', '26 December 2020 0,']:
            with self.subTest(original=original): self.assertEqual(fmt(original),original)

        self.assertEqual(fmt('On 26 December 2020 6 pm'), 'On 26 December 2020 18:00')

    def test_attached_meridiem(self):
        for original, expected in [('9am','09:00'),('9pm','21:00'),('12am','00:00'),
                                   ('12pm','12:00'),('09am','09:00'),('9a.m.','09:00.'),
                                   ('9:15pm','21:15'),('9am. Next appointment','09:00. Next appointment')]:
            with self.subTest(original=original): self.assertEqual(fmt(original),expected)
        for original in ['var9am', '9amigo', '99am', 'https://example.com/9am', '`9am`']:
            with self.subTest(original=original): self.assertEqual(fmt(original),original)

    def test_user_continuous_recording(self):
        original = "Okay, let's see how it goes. I have an appointment on Friday at around 9am. We'll see how that goes.Then at 10:15 I have another appointment.On 26 December 2020 6, I will be doing nothing."
        expected = "Okay, let's see how it goes. I have an appointment on Friday at around 09:00. We'll see how that goes. Then at 10:15 I have another appointment. On 26 December 2026, I will be doing nothing."
        self.assertEqual(process(original,{'number_formatting':True}),expected)
        self.assertEqual(process(expected,{'number_formatting':True}),expected)
        self.assertEqual(process("at 9a.m.We will meet",{'number_formatting':True}), 'at 09:00. We will meet')

    def test_mixed_digits_and_words(self):
        cases = {
            '1 thousand 1 hundred and 11.':'1111.',
            '1 million 2 hundred and 50 5 thousand 3 hundred and 90 2 point 6 5':'1255392.65',
            'one million 2 hundred and fifty five thousand three hundred and 92 point six 5':'1255392.65',
            '2 hundred and 50 5':'255',
            '3 hundred and 90 2':'392',
            '3 point 1 4':'3.14',
            '2 point zero 5':'2.05',
            '1 thousand and 6':'1006',
            '12 thousand':'12000',
            '1 million and more':'1000000 and more',
        }
        for original, expected in cases.items():
            with self.subTest(original=original):
                self.assertEqual(fmt(original), expected)
                self.assertEqual(fmt(expected), expected)
        for original in ['Account 50 5', '2020 6', '1.5 million', '1,000 thousand',
                         '1/2 million', 'v2 hundred', '`1 thousand`',
                         'https://example.com/1-thousand', '3 point 15', '1 point 6 5 point 2']:
            with self.subTest(original=original): self.assertEqual(fmt(original),original)

    def test_bound(self):
        text='one ' * 13000
        self.assertEqual(fmt(text),text)

if __name__ == '__main__': unittest.main()
