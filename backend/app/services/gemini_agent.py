"""Vision is disabled in the isolated demo. Never infer details from filenames."""

class GeminiItemAnalyzer:
    """Compatibility layer that deliberately performs no provider calls or uploads."""
    model = None

    @staticmethod
    def unknown_result():
        return {
            "status": "unknown",
            "source": "provider_disabled",
            "item_name": None,
            "category": None,
            "condition": None,
            "confidence": None,
            "suggested_wants": [],
            "message": "Vision inference is disabled for privacy. Confirm synthetic item details manually; no match or value inferred.",
        }

    async def analyze_item_photo(self, image_path: str):
        return self.unknown_result()

    async def generate_swap_proposal(self, match_data: dict):
        return "Synthetic category match proposal only. All participants must independently consent."

_analyzer = GeminiItemAnalyzer()

def get_gemini_analyzer():
    return _analyzer
