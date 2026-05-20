# =========================
# FILE: services/youtube_service.py
# =========================

import webbrowser


class YouTubeService:

    def search(self, query):

        webbrowser.open(
            f"https://www.youtube.com/results?search_query={query}"
        )

        return f"Searching YouTube for {query}"