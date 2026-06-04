import inspect
import unittest
from typing import Protocol

from core.ports.ai import ChatModel, Embedder, SpeechToText, TextToSpeech


class AIPortContractsTests(unittest.TestCase):
    def test_ports_are_importable(self):
        self.assertTrue(ChatModel)
        self.assertTrue(Embedder)
        self.assertTrue(SpeechToText)
        self.assertTrue(TextToSpeech)

    def test_ports_are_protocols(self):
        for protocol in [ChatModel, Embedder, SpeechToText, TextToSpeech]:
            with self.subTest(protocol=protocol.__name__):
                self.assertTrue(issubclass(protocol, Protocol))

    def test_protocols_expose_expected_methods(self):
        self.assertTrue(hasattr(ChatModel, "complete"))
        self.assertTrue(hasattr(Embedder, "embed"))
        self.assertTrue(hasattr(SpeechToText, "transcribe"))
        self.assertTrue(hasattr(TextToSpeech, "synthesize"))

    def test_method_signatures(self):
        chat = inspect.signature(ChatModel.complete)
        embed = inspect.signature(Embedder.embed)
        stt = inspect.signature(SpeechToText.transcribe)
        tts = inspect.signature(TextToSpeech.synthesize)

        self.assertEqual(list(chat.parameters), ["self", "request"])
        self.assertEqual(chat.return_annotation, dict)

        self.assertEqual(list(embed.parameters), ["self", "texts", "task"])
        self.assertEqual(embed.parameters["task"].default, "retrieval")
        self.assertEqual(embed.return_annotation, list[list[float]])

        self.assertEqual(list(stt.parameters), ["self", "audio_path"])
        self.assertEqual(stt.return_annotation, dict)

        self.assertEqual(list(tts.parameters), ["self", "text", "voice"])
        self.assertIsNone(tts.parameters["voice"].default)
        self.assertEqual(tts.return_annotation, dict)

    def test_no_implementation_classes_are_added(self):
        import core.ports.ai as ai_ports

        public_classes = {
            name
            for name, value in vars(ai_ports).items()
            if inspect.isclass(value) and not name.startswith("_")
            and value.__module__ == ai_ports.__name__
        }

        self.assertEqual(
            public_classes,
            {"ChatModel", "Embedder", "SpeechToText", "TextToSpeech"},
        )


if __name__ == "__main__":
    unittest.main()
