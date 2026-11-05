"""Local assistant helpers. No external engine is claimed."""

from __future__ import annotations

import unittest

from app.personal_assistant.assistant import (
    compute_placement,
    meeting_prep,
    notification_priority,
    session_link,
    split_commands,
    summarize_messages,
    suspicious_message,
)


class PersonalAssistantTests(unittest.TestCase):
    def test_several_commands_stay_separate(self) -> None:
        commands = split_commands("Ouvre le chat ; résume les messages puis prépare le dossier")
        self.assertEqual(
            commands,
            ["Ouvre le chat", "résume les messages", "prépare le dossier"],
        )

    def test_notification_priority_uses_the_supplied_text(self) -> None:
        self.assertEqual(notification_priority("Banque", "Paiement urgent"), "high")
        self.assertEqual(notification_priority("Boutique", "Promo du jour"), "low")
        self.assertEqual(notification_priority("Ami", "On se voit demain"), "normal")

    def test_summary_does_not_invent_a_model(self) -> None:
        summary = summarize_messages(["  Bonjour.  ", "", "Le dossier est prêt."], limit=1)
        self.assertEqual(summary["summary"], "Bonjour.")
        self.assertEqual(summary["count"], 2)
        self.assertEqual(summary["shown"], 1)
        self.assertFalse(summary["model_used"])

    def test_session_reports_gaps_without_reconstruction(self) -> None:
        link = session_link(packets_received=3, packets_expected=5, transcript="bonjour")
        self.assertEqual(link["missing_packets"], 2)
        self.assertEqual(link["captions"], "bonjour")
        self.assertFalse(link["media_reconstructed"])
        self.assertFalse(link["words_reconstructed"])
        self.assertEqual(link["translation"], "not_connected")

    def test_low_battery_stays_local(self) -> None:
        placement = compute_placement(online=True, battery_percent=10)
        self.assertEqual(placement["placement"], "local_edge")
        self.assertTrue(placement["low_battery"])
        self.assertFalse(placement["p2p"])
        self.assertFalse(placement["federated_learning"])

    def test_suspicious_text_is_only_a_flag(self) -> None:
        flagged = suspicious_message("Envoie ton mot de passe sur http://exemple.test")
        self.assertTrue(flagged["flagged"])
        self.assertIn("credential_request", flagged["reasons"])
        self.assertFalse(flagged["blocked_automatically"])
        self.assertFalse(flagged["security_guarantee"])

    def test_meeting_prep_is_not_medical(self) -> None:
        prep = meeting_prep("réunion")
        self.assertIn("relire le sujet", prep["checklist"])
        self.assertFalse(prep["medical_advice"])
        self.assertEqual(prep["scanner"], "not_connected")


if __name__ == "__main__":
    unittest.main()
