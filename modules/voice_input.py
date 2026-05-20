# =========================================================
# FILE: modules/voice_input.py
# JARVIS v3.5 — VOICE INPUT
# =========================================================

import speech_recognition as sr


class VoiceInput:

    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.recognizer.energy_threshold = 250
        self.recognizer.pause_threshold = 1.5
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.non_speaking_duration = 0.8
        self.recognizer.operation_timeout = None
        print("\nVOICE INPUT SYSTEM READY")

    def calibrate(self):
        try:
            with self.microphone as source:
                print("\nCalibrating microphone...")
                self.recognizer.adjust_for_ambient_noise(source, duration=2)
                print("\nCalibration complete.")
        except Exception as e:
            print(f"\nCALIBRATION ERROR: {e}")

    def listen(self):
        try:
            with self.microphone as source:
                print("\nListening...")
                audio = self.recognizer.listen(source, timeout=8, phrase_time_limit=15)

            text = self.recognizer.recognize_google(audio).lower().strip()
            return text

        except sr.WaitTimeoutError:
            return ""

        except sr.UnknownValueError:
            return ""

        except OSError as e:
            print(f"\nVOICE STREAM ERROR: {e}")

            try:
                self.microphone = sr.Microphone()
            except Exception:
                pass

            return ""

        except Exception as e:
            print(f"\nVOICE INPUT ERROR: {e}")
            return ""
