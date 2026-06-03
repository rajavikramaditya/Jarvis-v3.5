# =========================================================
# FILE: main.py
# JARVIS v3.5 — APP WIRING / STARTUP ONLY
# =========================================================
from core.diagnostics import Diagnostics
from core.intent_engine import IntentEngine
from core.request_router import RequestRouter
from ai.embedding_provider import EmbeddingProvider
from core.semantic_engine import SemanticEngine
from core.memory_retriever import MemoryRetriever
from core.context_assembler import ContextAssembler
from core.memory_validator import MemoryValidator
from core.knowledge_base import KnowledgeBase
from ai.learning_engine import LearningEngine
from ai.response_generator import ResponseGenerator
from dotenv import load_dotenv

load_dotenv(override=True)

import os

key = os.getenv("GROQ_API_KEY", "")
print("DEBUG GROQ PREFIX:", key[:12] if key else "NONE")
print("DEBUG GROQ LENGTH:", len(key))

from ai.reasoning_engine import ReasoningEngine
from ai.local_llm_provider import LocalLLMProvider, CloudLLMProvider
from core.conversation_state import ConversationState
from core.capability_registry import CapabilityRegistry
from ai.planner import Planner
from core.verifier import Verifier
from plugins.file_plugin import FilePlugin
from agents.code_agent import CodeAgent

from core.executor import Executor
from core.cognitive_selector import CognitiveSelector
from core.orchestrator import Orchestrator
from core.system_tester import SystemTester
from ai.ai_understanding import AIUnderstanding
from ai.self_awareness import SelfAwareness
from modules.memory_system import MemorySystem
from modules.system_controller import SystemController
from modules.voice_input import VoiceInput
from modules.voice_output import VoiceOutput
from core.background_tasks import BackgroundTasks
from core.input_normalizer import InputNormalizer


class JarvisSystem:
    VERSION = "3.5-clean-wiring"

    def __init__(self):
        # Core foundation
        self.diagnostics = Diagnostics()
        self.capability_registry = CapabilityRegistry(diagnostics=self.diagnostics)
        self.planner = Planner(
            diagnostics=self.diagnostics,
            capability_registry=self.capability_registry,
        )
        self.verifier = Verifier(diagnostics=self.diagnostics)
        self.file_plugin = FilePlugin(diagnostics=self.diagnostics)
        self.code_agent = CodeAgent(
            diagnostics=self.diagnostics,
            file_plugin=self.file_plugin,
        )
        self.input_normalizer = InputNormalizer(diagnostics=self.diagnostics)
        # Engines
        self.intent_engine = IntentEngine(diagnostics=self.diagnostics)
        self.request_router = RequestRouter(diagnostics=self.diagnostics)
        self.embedding_provider = EmbeddingProvider(
            diagnostics=self.diagnostics,
        )
        self.semantic_engine = SemanticEngine(
            diagnostics=self.diagnostics,
            embedding_model=self.embedding_provider,
        )
        self.local_llm_provider = LocalLLMProvider()
        self.cloud_llm_provider = CloudLLMProvider(provider_name="groq")
        # Memory layer
        self.knowledge_base = KnowledgeBase(diagnostics=self.diagnostics)
        self.memory_validator = MemoryValidator(diagnostics=self.diagnostics)
        self.learning_engine = LearningEngine(
            diagnostics=self.diagnostics,
            knowledge_base=self.knowledge_base,
        )
        self.reasoning_engine = ReasoningEngine(
            diagnostics=self.diagnostics,
            semantic_engine=self.semantic_engine,
            local_llm_provider=self.local_llm_provider,
            teacher_model=self.cloud_llm_provider,
            knowledge_base=self.knowledge_base,
            learning_engine=self.learning_engine,
        )

        self.self_awareness = SelfAwareness(diagnostics=self.diagnostics)
        self.response_generator = ResponseGenerator(
            diagnostics=self.diagnostics,
            knowledge_base=self.knowledge_base,
            learning_engine=self.learning_engine,
        )

        self.memory = MemorySystem(diagnostics=self.diagnostics)

        # State
        self.conversation_state = ConversationState(diagnostics=self.diagnostics)

        self.memory_retriever = MemoryRetriever(
            memory=self.memory,
            semantic_engine=self.semantic_engine,
            diagnostics=self.diagnostics,
        )

        self.context_assembler = ContextAssembler(
            diagnostics=self.diagnostics,
            memory_retriever=self.memory_retriever,
            knowledge_base=self.knowledge_base,
            conversation_state=self.conversation_state,
        )
        self.ai = AIUnderstanding(
            diagnostics=self.diagnostics,
            semantic_engine=self.semantic_engine,
            reasoning_engine=self.reasoning_engine,
            context_assembler=self.context_assembler,
            conversation_state=self.conversation_state,
        )

        # Action layer
        self.system = SystemController(diagnostics=self.diagnostics)

        self.executor = Executor(
            system_controller=self.system,
            diagnostics=self.diagnostics,
        )

        # Output selector
        self.selector = CognitiveSelector(
            diagnostics=self.diagnostics,
            response_generator=self.response_generator,
        )

        # Tester
        self.system_tester = SystemTester(
            diagnostics=self.diagnostics,
            modules={
                "diagnostics": self.diagnostics,
                "capability_registry": self.capability_registry,
                "planner": self.planner,
                "verifier": self.verifier,
                "file_plugin": self.file_plugin,
                "code_agent": self.code_agent,
                "input_normalizer": self.input_normalizer,
                "intent_engine": self.intent_engine,
                "ai_understanding": self.ai,
                "context_assembler": self.context_assembler,
                "memory_retriever": self.memory_retriever,
                "conversation_state": self.conversation_state,
                "memory_validator": self.memory_validator,
                "learning_engine": self.learning_engine,
                "response_generator": self.response_generator,
                "knowledge_base": self.knowledge_base,
                "memory_system": self.memory,
                "embedding_provider": self.embedding_provider,
                "semantic_engine": self.semantic_engine,
                "reasoning_engine": self.reasoning_engine,
                "local_llm_provider": self.local_llm_provider,
                "executor": self.executor,
                "self_awareness": self.self_awareness,
                "cognitive_selector": self.selector,
            },
        )

        # Central router
        self.orchestrator = Orchestrator(
            intent_engine=self.intent_engine,
            executor=self.executor,
            ai=self.ai,
            memory_retriever=self.memory_retriever,
            self_awareness=self.self_awareness,
            selector=self.selector,
            memory=self.memory,
            request_router=self.request_router,
            memory_validator=self.memory_validator,
            conversation_state=self.conversation_state,
            diagnostics=self.diagnostics,
            system_tester=self.system_tester,
            planner=self.planner,
            verifier=self.verifier,
            capability_registry=self.capability_registry,
            code_agent=self.code_agent,
            file_plugin=self.file_plugin,
            knowledge_base=self.knowledge_base,
            learning_engine=self.learning_engine,
            input_normalizer=self.input_normalizer,
        )

        # Voice layer old files
        self.voice_input = VoiceInput()
        self.voice_output = VoiceOutput()

        # Optional old background tasks
        self.background_tasks = BackgroundTasks(diagnostics=self.diagnostics)

        self._register_modules()

        print("\nJARVIS SYSTEM READY")

    # =====================================================
    # MODULE REGISTRATION
    # =====================================================

    def _register_modules(self):
        modules = [
            "diagnostics",
            "capability_registry",
            "planner",
            "verifier",
            "file_plugin",
            "code_agent",
            "input_normalizer",
            "intent_engine",
            "ai_understanding",
            "self_awareness",
            "memory_validator",
            "knowledge_base",
            "learning_engine",
            "response_generator",
            "embedding_provider",
            "semantic_engine",
            "memory_retriever",
            "context_assembler",
            "reasoning_engine",
            "memory_system",
            "conversation_state",
            "system_controller",
            "executor",
            "cognitive_selector",
            "system_tester",
            "voice_input",
            "voice_output",
            "orchestrator",
        ]

        if self.background_tasks:
            modules.append("background_tasks")

        for module in modules:
            self.diagnostics.register_module(module, active=True)

    def _get_user_input(self):
        typed = input("\nPress Enter for voice, or type command: ").strip()

        if typed:
            return typed, "text"

        voice_text = self._listen()
        return voice_text, "voice"

    # =====================================================
    # MAIN LOOP
    # =====================================================

    def run(self):
        self._speak("Welcome back sir. Jarvis online and ready to assist you.")

        try:
            while True:
                self.background_tasks.tick()

                try:
                    user_input, input_source = self._get_user_input()

                    if not user_input:
                        continue

                    print(f"\nUSER: {user_input}")

                    response = self.orchestrator.process_command(
                        user_input=user_input,
                        input_source=input_source,
                    )

                    print(f"\nJARVIS: {response}")

                    self.diagnostics.track_function(
                        module="main",
                        function="run",
                        success=True,
                    )

                    self._speak(response)

                    if self._should_exit(user_input):
                        break

                except KeyboardInterrupt:
                    print("\nJARVIS: Shutdown requested.")
                    break

                except Exception as e:
                    self.diagnostics.track_function(
                        module="main",
                        function="run",
                        success=False,
                        error=str(e),
                    )
                    print(f"\nMAIN LOOP ERROR: {e}")

        finally:
            try:
                self.voice_output.close()
            except Exception:
                pass

    # =====================================================
    # VOICE COMPATIBILITY
    # =====================================================
    def shutdown(self):
        try:
            if self.voice_output:
                self.voice_output.close()
        except Exception:
            pass

    def _listen(self):
        if hasattr(self.voice_input, "listen"):
            return self.voice_input.listen()

        if hasattr(self.voice_input, "get_input"):
            return self.voice_input.get_input()

        if hasattr(self.voice_input, "take_command"):
            return self.voice_input.take_command()

        return input("You: ")

    def _speak(self, text):
        if not text:
            return

        if hasattr(self.voice_output, "speak"):
            return self.voice_output.speak(text)

        if hasattr(self.voice_output, "say"):
            return self.voice_output.say(text)

        print(text)

    def _should_exit(self, text):
        q = str(text or "").lower().strip()
        return q in {
            "exit",
            "quit",
            "shutdown",
            "shut down",
            "jarvis shutdown",
            "jarvis shut down",
            "band ho jao",
            "band ho ja",
            "close jarvis",
            "shutdown ho jao",
            "shutdown karo",
            "exit karo",
            "band kar do",
            "chalo exit karo",
            "disconnected",
            "disconnect",
        }


if __name__ == "__main__":
    jarvis = JarvisSystem()
    jarvis.run()
