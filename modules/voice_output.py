# =========================================================
# FILE: modules/voice_output.py
# JARVIS v3.5 — SAFE VOICE OUTPUT ENGINE
# =========================================================

import asyncio
import edge_tts
import pygame
import uuid
import os
import threading
import queue


class VoiceOutput:
    """
    Voice output lifecycle owner.

    IMPORTANT CONTRACT:
    - No final response decision here.
    - This module only speaks text given by cognitive_selector/main pipeline.
    - No asyncio task is created on caller event loops.
    - One internal worker handles TTS sequentially to avoid pending task leaks.
    """

    def __init__(self):
        self.voice = "en-GB-RyanNeural"
        self.cache_dir = "data/cache"
        os.makedirs(self.cache_dir, exist_ok=True)

        pygame.mixer.init()

        self._queue = queue.Queue()
        self._closed = False
        self._worker = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker.start()

        print("\nEDGE TTS ENGINE READY")

    def _worker_loop(self):
        while True:
            text = self._queue.get()

            if text is None:
                self._queue.task_done()
                break

            try:
                asyncio.run(self._async_speak(text))
            except Exception as e:
                print(f"\nVOICE OUTPUT ERROR: {e}")
            finally:
                self._queue.task_done()

    async def _async_speak(self, text):
        filename = os.path.join(self.cache_dir, f"{uuid.uuid4()}.mp3")

        try:
            communicate = edge_tts.Communicate(text=str(text), voice=self.voice)
            await communicate.save(filename)

            pygame.mixer.music.load(filename)
            pygame.mixer.music.play()

            while pygame.mixer.music.get_busy():
                await asyncio.sleep(0.1)

            pygame.mixer.music.unload()

        finally:
            try:
                pygame.mixer.music.unload()
            except Exception:
                pass

            if os.path.exists(filename):
                try:
                    os.remove(filename)
                except Exception:
                    pass

    def speak(self, text):
        try:
            if not text or self._closed:
                return

            print("\nJARVIS SPEAKING:")
            self._queue.put(str(text))

        except Exception as e:
            print(f"\nVOICE OUTPUT QUEUE ERROR: {e}")

    def close(self):
        self._closed = True

        try:
            self._queue.put(None)
        except Exception:
            pass

        try:
            if self._worker.is_alive():
                self._worker.join(timeout=3)
        except Exception:
            pass

        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

        try:
            pygame.mixer.quit()
        except Exception:
            pass
