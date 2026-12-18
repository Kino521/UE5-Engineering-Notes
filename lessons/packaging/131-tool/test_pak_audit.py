import unittest
from pak_audit import parse_listing, compare

# Synthetic text fixtures; never claim these are UE5.8 output.
P = 'LogPakFile: Display: '
M = '../../../PakLab131/Content/PakLab/'
A = P + '"Version.txt" offset: 0, size: 9 bytes, sha1: ' + 'a'*40 + ', compression: None.\n'
B = P + '"Notice.txt" offset: 64, size: 1 bytes, sha1: ' + 'b'*40 + ', compression: None.\n'
HEADER = P + 'Mount point ' + M + '\n'
T1 = P + '1 files (9 bytes), (0 filtered bytes).\n'
T2 = P + '2 files (10 bytes), (0 filtered bytes).\n'
EXPECTED = [M+'Version.txt', M+'Notice.txt']

class Tests(unittest.TestCase):
    def test_match(self):
        self.assertEqual(compare(parse_listing(HEADER+A+B+T2), EXPECTED), {'missing': [], 'extra': []})
    def test_missing(self):
        self.assertEqual(compare(parse_listing(HEADER+A+T1), EXPECTED)['missing'], [M+'Notice.txt'])
    def test_same_name_changed_digest(self):
        x = parse_listing(HEADER+A+T1)
        y = parse_listing(HEADER+A.replace('a'*40, 'c'*40)+T1)
        self.assertEqual(compare(y, list(x))['missing'], [])
        self.assertNotEqual(x[M+'Version.txt']['sha1'], y[M+'Version.txt']['sha1'])
    def test_bad_output(self):
        for s in [HEADER+A+T2, HEADER+A, HEADER+A+A+T2, HEADER+A+T1+'LogPakFile: Error: bad', HEADER+A+T1.replace('0 filtered','1 filtered'), HEADER+A.replace('offset:', 'position:')+T1]:
            with self.subTest(s=s), self.assertRaises(ValueError):
                parse_listing(s)

if __name__ == '__main__':
    unittest.main()
