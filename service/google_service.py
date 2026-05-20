# =========================
# FILE: services/google_service.py
# =========================

import webbrowser


class GoogleService:

    def search(self, query):

        webbrowser.open(
            f"https://www.google.com/search?q={query}"
        )

        return f"Searching Google for {query}"