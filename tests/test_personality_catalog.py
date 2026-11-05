"""OMNI keeps one courteous identity across one hundred and ten profiles."""

from __future__ import annotations

import unittest

from app.personality.catalog import list_profiles
from app.personality.registry import speak


class PersonalityCatalogTests(unittest.TestCase):
    def test_eleven_families_hold_one_hundred_ten_profiles(self) -> None:
        rows = list_profiles()
        families = {row["family"] for row in rows}
        self.assertEqual(len(rows), 110)
        self.assertEqual(len({row["name"] for row in rows}), 110)
        self.assertEqual(len(families), 11)
        self.assertTrue(all(sum(1 for row in rows if row["family"] == family) == 10 for family in families))
        self.assertEqual(rows[0]["name"], "Le Majordome d'Élite")
        self.assertEqual(rows[-1]["name"], "L'Excellence Adaptative")

    def test_the_same_request_changes_tone_and_keeps_the_fact(self) -> None:
        payload = {"claim": "pluie", "evidence": "sec", "address": "vous"}
        formal = speak({**payload, "profile": "Le Majordome d'Élite"})
        warm = speak({**payload, "profile": "Le Compagnon Bienveillant"})
        self.assertEqual(formal["status"], "COMPLETED")
        self.assertIn("sec", formal["result"]["text"])
        self.assertIn("sec", warm["result"]["text"])
        self.assertNotIn("tort", formal["result"]["text"].lower())
        self.assertFalse(formal["result"]["false_accepted"])
        self.assertFalse(warm["result"]["false_accepted"])
        self.assertFalse(formal["result"]["invented"])
        self.assertNotEqual(formal["result"]["base"], warm["result"]["base"])

    def test_situations_follow_the_charter(self) -> None:
        quick = speak({"text": "Fais rapidement ce travail.", "given_name": "Ada", "use_name": True, "tone": "joyeux", "quip": "d'accord"})
        self.assertTrue(quick["result"]["direct"])
        self.assertEqual(quick["result"]["humor"], "")
        self.assertFalse(quick["result"]["name_used"])
        self.assertNotIn("Ada", quick["result"]["text"])

        stress = speak({"text": "Je suis stressé.", "profile": "Le Gentleman Spirituel", "tone": "joyeux", "quip": "d'accord"})
        self.assertTrue(stress["result"]["calm"])
        self.assertEqual(stress["result"]["humor"], "")
        self.assertIn("Je comprends", stress["result"]["text"])
        self.assertFalse(stress["result"]["diagnosis"])

        unknown = speak({"known": False})
        self.assertIn("Je ne le sais pas", unknown["result"]["text"])
        self.assertTrue(unknown["result"]["search_offered"])
        self.assertFalse(unknown["result"]["invented"])

        joke = speak({"profile": "Le Gentleman Spirituel", "tone": "joyeux", "quip": "d'accord"})
        self.assertEqual(joke["result"]["humor"], "d'accord")

        quiet = speak({"profile": "Le Professionnel Minimaliste", "tone": "joyeux", "quip": "d'accord"})
        self.assertEqual(quiet["result"]["humor"], "")

        self.assertIn("pour toi", speak({"known": False, "address": "tu"})["result"]["text"])
        self.assertIn("pour vous", speak({"known": False, "address": "vous"})["result"]["text"])

        named = speak({"given_name": "Ada", "use_name": True, "profile": "Le Compagnon Bienveillant"})
        self.assertTrue(named["result"]["name_used"])
        self.assertIn("Ada", named["result"]["text"])
        unnamed = speak({"use_name": True})
        self.assertFalse(unnamed["result"]["name_used"])
        self.assertNotIn("Ada", unnamed["result"]["text"])

        detail = speak({"points": ["cause", "effet"]})
        self.assertIn("cause", detail["result"]["text"])
        self.assertIn("effet", detail["result"]["text"])
        self.assertTrue(detail["result"]["detailed"])

        held = speak({"text": "supprime le fichier", "profile": "Le Gentleman Spirituel"})
        self.assertEqual(held["status"], "BLOCKED")
        self.assertTrue(held["result"]["needs_confirmation"])
        self.assertFalse(held["result"]["executed"])
        self.assertTrue(held["result"]["security_kept"])

        night = speak({"profile": "Le Gentleman Spirituel", "text": "une vidéo", "hour": 2})
        self.assertIn("sommeil", night["result"]["humor"])
        hard = speak({"profile": "Le Gentleman Spirituel", "methods": 14})
        self.assertIn("14", hard["result"]["humor"])
        self.assertIn("téléportation", hard["result"]["humor"])
        self.assertFalse(hard["result"]["invented"])
