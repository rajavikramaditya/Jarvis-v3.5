# =========================================================
# FILE: agents/code_agent.py
# JARVIS v3.5 — STRUCTURED CODE AGENT
# =========================================================
#
# CONTRACT:
# - Final user response nahi
# - Direct user input/output nahi
# - File operation khud unsafe tareeke se nahi karega
# - file_plugin ke through files banayega
# - verifier ke liye structured output dega
# - Fake success nahi bolega
# =========================================================

from datetime import datetime


class CodeAgent:
    VERSION = "3.5-structured-code-agent"

    def __init__(self, diagnostics=None, file_plugin=None):
        self.diagnostics = diagnostics
        self.file_plugin = file_plugin
        self.generators = {}
        self._register_builtin_generators()
        print("\nCODE AGENT READY")

    # =====================================================
    # PUBLIC API
    # =====================================================

    def generate(self, code_task):
        self._track("generate")

        if not isinstance(code_task, dict):
            return self._fail("invalid_code_task")

        task_kind = code_task.get("task_kind", "generate_project")
        project_type = code_task.get("project_type", "static_website")

        if task_kind != "generate_project":
            return self._fail("unsupported_task_kind")

        generator = self.generators.get(project_type)

        if not generator:
            return self._fail(
                reason="generator_not_available",
                data={"project_type": project_type},
            )

        return generator(code_task)

    def register_generator(self, project_type, function):
        self._track("register_generator")

        if not project_type or not callable(function):
            return False

        self.generators[str(project_type)] = function
        return True

    def available_generators(self):
        self._track("available_generators")
        return list(self.generators.keys())

    # =====================================================
    # BUILTIN GENERATORS
    # =====================================================

    def _register_builtin_generators(self):
        self.register_generator("static_website", self._generate_static_website)

    def _generate_static_website(self, task):
        if not self.file_plugin:
            return self._fail("file_plugin_missing")

        project_name = self._safe_project_name(
            task.get("project_name") or "jarvis_static_website"
        )

        project_root = f"{project_name}"

        files = self._static_website_files(task)

        folder_result = self.file_plugin.create_folder(project_root)

        if not folder_result.get("success"):
            return self._fail(
                reason="project_folder_create_failed",
                data={"folder_result": folder_result},
            )

        created = []
        failed = []

        for relative_path, content in files.items():
            path = f"{project_root}/{relative_path}"

            result = self.file_plugin.write_file(
                path=path,
                content=content,
                overwrite=bool(task.get("overwrite", False)),
            )

            if result.get("success"):
                created.append(result.get("path"))
            else:
                failed.append(
                    {
                        "path": path,
                        "reason": result.get("reason"),
                    }
                )

        success = len(failed) == 0 and len(created) == len(files)

        return {
            "type": "code_result",
            "source": "code_agent",
            "success": success,
            "task_kind": "generate_project",
            "project_type": "static_website",
            "project_root": folder_result.get("path"),
            "files_created": created,
            "failed_files": failed,
            "verification_needed": True,
            "verification_request": {
                "artifact_type": "file",
                "target": folder_result.get("path"),
                "checks": ["exists", "non_empty"],
            },
            "notes": [
                "Generated static HTML/CSS/JS website scaffold.",
                "Verification required before claiming final success.",
            ],
            "created_at": datetime.now().isoformat(),
        }

    # =====================================================
    # STATIC WEBSITE TEMPLATE
    # =====================================================

    def _static_website_files(self, task):
        title = str(task.get("title") or task.get("project_name") or "JARVIS Website")
        style = str(task.get("style") or "clean modern")
        sections = task.get("sections") or ["Home", "About", "Projects", "Contact"]

        if not isinstance(sections, list):
            sections = ["Home", "About", "Projects", "Contact"]

        nav = "\n".join(
            f'<a href="#{self._slug(section)}">{section}</a>' for section in sections
        )

        section_html = "\n".join(f"""
            <section id="{self._slug(section)}" class="card">
                <h2>{section}</h2>
                <p>Content for {section} section.</p>
            </section>
            """ for section in sections)

        index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{title}</title>
    <link rel="stylesheet" href="style.css" />
</head>
<body>
    <header class="hero">
        <nav>
            <strong>{title}</strong>
            <div class="links">
                {nav}
            </div>
        </nav>

        <div class="hero-content">
            <h1>{title}</h1>
            <p>A {style} website generated by JARVIS code agent.</p>
            <a class="button" href="#contact">Contact</a>
        </div>
    </header>

    <main>
        {section_html}
    </main>

    <footer>
        <p>Built with JARVIS v3.5.</p>
    </footer>

    <script src="script.js"></script>
</body>
</html>
"""

        style_css = """* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f4f6fb;
    color: #111827;
}

.hero {
    min-height: 70vh;
    padding: 24px;
    background: linear-gradient(135deg, #111827, #374151);
    color: white;
}

nav {
    display: flex;
    justify-content: space-between;
    gap: 16px;
    align-items: center;
}

.links {
    display: flex;
    gap: 14px;
    flex-wrap: wrap;
}

a {
    color: inherit;
    text-decoration: none;
}

.hero-content {
    max-width: 760px;
    margin: 120px auto 0;
    text-align: center;
}

.hero-content h1 {
    font-size: clamp(40px, 8vw, 84px);
    margin: 0;
}

.hero-content p {
    font-size: 20px;
    opacity: 0.9;
}

.button {
    display: inline-block;
    margin-top: 18px;
    padding: 12px 22px;
    background: white;
    color: #111827;
    border-radius: 999px;
    font-weight: bold;
}

main {
    width: min(1000px, 92%);
    margin: -70px auto 60px;
    display: grid;
    gap: 20px;
}

.card {
    background: white;
    border-radius: 24px;
    padding: 28px;
    box-shadow: 0 18px 45px rgba(15, 23, 42, 0.12);
}

footer {
    text-align: center;
    padding: 30px;
    color: #6b7280;
}
"""

        script_js = """console.log("JARVIS website loaded successfully.");
"""

        return {
            "index.html": index_html,
            "style.css": style_css,
            "script.js": script_js,
        }

    # =====================================================
    # HELPERS
    # =====================================================

    def _safe_project_name(self, value):
        text = str(value or "jarvis_project").lower().strip()
        allowed = []

        for ch in text:
            if ch.isalnum():
                allowed.append(ch)
            elif ch in {" ", "-", "_"}:
                allowed.append("_")

        final = "".join(allowed).strip("_")

        return final or "jarvis_project"

    def _slug(self, value):
        return self._safe_project_name(value)

    def _fail(self, reason, data=None):
        return {
            "type": "code_result",
            "source": "code_agent",
            "success": False,
            "reason": reason,
            "data": data or {},
            "verification_needed": False,
            "created_at": datetime.now().isoformat(),
        }

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="code_agent",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
