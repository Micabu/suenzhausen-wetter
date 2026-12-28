import sys, unittest, os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
from webseiten_waechter import bewerte

B = ZoneInfo("Europe/Berlin")


def st(min_alt, jetzt):
    return {"timestamp_iso": (jetzt - timedelta(minutes=min_alt)).astimezone(B).replace(tzinfo=None).isoformat(), "aktualisiert": "x"}


class T(unittest.TestCase):
    j = datetime(2026, 12, 22, 15, 0, tzinfo=ZoneInfo("UTC"))
    def test_frisch(self): self.assertFalse(bewerte(True, st(10, self.j), self.j)[0])
    def test_veraltet(self): self.assertTrue(bewerte(True, st(50, self.j), self.j)[0])
    def test_auch_spaeter_gemeldet(self): self.assertTrue(bewerte(True, st(400, self.j), self.j)[0])
    def test_nach_einem_tag_still(self): self.assertFalse(bewerte(True, st(1500, self.j), self.j)[0])
    def test_seite_weg(self): self.assertTrue(bewerte(False, {}, self.j)[0])
    def test_kaputt(self): self.assertTrue(bewerte(True, {"timestamp_iso": "quatsch"}, self.j)[0])


if __name__ == "__main__":
    unittest.main()
