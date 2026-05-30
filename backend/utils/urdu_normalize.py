"""Urdu and Roman Urdu text preprocessing utilities."""
import re
import unicodedata


class UrduNormalizer:
    """Normalize Urdu-script and Roman-Urdu text for embedding and LLM processing."""
    
    # Roman Urdu spelling variations → standard forms
    ROMAN_URDU_MAP = {
        # Common variations
        "kiya": "kya",
        "kia": "kya",
        "kiya hai": "kya hai",
        "hal": "haal",
        "mein": "main",
        "mn": "main",
        "nahi": "nahi",
        "nai": "nahi",
        "nhi": "nahi",
        "kyun": "kyu",
        "kyoon": "kyu",
        "kahan": "kaha",
        "kahaa": "kaha",
        "acha": "acha",
        "acha hai": "acha hai",
        "bohat": "bohot",
        "bht": "bohot",
        "zyada": "ziyada",
        "ziada": "ziyada",
        "sb": "sab",
        "sary": "sare",
        "sarey": "sare",
        "kuch": "kuch",
        "koi": "koi",
        "kisi": "kisi",
        "ks": "kisi",
        "mgr": "magar",
        "lkn": "lekin",
        "lekin": "lekin",
        "magar": "magar",
        "ab": "ab",
        "abi": "abhi",
        "abhi": "abhi",
        "to": "to",
        "tou": "to",
        "tu": "to",
        "phr": "phir",
        "phir": "phir",
        "tb": "tab",
        "tab": "tab",
        "agr": "agar",
        "agar": "agar",
        "k": "ka",
        "ki": "ki",
        "ke": "ke",
        "ko": "ko",
        "se": "se",
        "ne": "ne",
        "ka": "ka",
    }
    
    # Urdu stop words (particles, conjunctions, etc.)
    URDU_STOP_WORDS = {
        "کا", "کی", "کے", "میں", "اور", "سے", "کو", "نے", "پر", "بھی",
        "کہ", "ہے", "تھا", "تھی", "تھے", "یہ", "وہ", "ایک", "کی", "کا",
        "بہت", "نہیں", "صرف", "اب", "تک", "بعد", "وقت", "دن", "طریقے",
    }
    
    def normalize(self, text: str) -> str:
        """Full normalization pipeline for mixed Urdu/English text."""
        if not text:
            return ""
        
        # Step 1: Unicode normalization (NFKC)
        text = unicodedata.normalize("NFKC", text)
        
        # Step 2: Standardize whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Step 3: Remove Urdu diacritics (kasra, fatha, damma, sukun)
        # These are combining characters that make spelling inconsistent
        text = self._remove_urdu_diacritics(text)
        
        # Step 4: Standardize Roman Urdu spellings
        text = self._standardize_roman_urdu(text)
        
        # Step 5: Clean punctuation spacing
        text = re.sub(r'\s+([.,!?;:])', r'\1', text)
        
        # Step 6: Remove excessive repeated characters (e.g., "kyaaaa" → "kya")
        text = self._remove_repeated_chars(text)
        
        return text.strip()
    
    def _remove_urdu_diacritics(self, text: str) -> str:
        """Remove Urdu vowel diacritics for consistent embedding."""
        # Arabic diacritic range (fatha, kasra, damma, sukun, etc.)
        diacritics = '\u064B\u064C\u064D\u064E\u064F\u0650\u0651\u0652\u0653\u0654\u0655\u0670'
        for d in diacritics:
            text = text.replace(d, '')
        return text
    
    def _standardize_roman_urdu(self, text: str) -> str:
        """Replace common Roman Urdu misspellings with standard forms."""
        words = text.split()
        normalized = []
        
        for word in words:
            lower_word = word.lower()
            # Check if word (without punctuation) matches a known variant
            clean = re.sub(r'[^a-zA-Z]', '', lower_word)
            if clean in self.ROMAN_URDU_MAP:
                # Preserve original casing and punctuation
                if word[0].isupper():
                    replacement = self.ROMAN_URDU_MAP[clean].capitalize()
                else:
                    replacement = self.ROMAN_URDU_MAP[clean]
                # Reattach any trailing punctuation
                trailing = re.sub(r'[a-zA-Z]', '', word)
                normalized.append(replacement + trailing)
            else:
                normalized.append(word)
        
        return ' '.join(normalized)
    
    def _remove_repeated_chars(self, text: str, max_repeat: int = 2) -> str:
        """Remove excessive character repetition (e.g., 'kyaaaa' → 'kya')."""
        result = []
        for char in text:
            if len(result) >= max_repeat and all(c == char for c in result[-max_repeat:]):
                continue
            result.append(char)
        return ''.join(result)
    
    def is_urdu_script(self, text: str) -> bool:
        """Check if text contains Urdu/Arabic script characters."""
        for char in text:
            if '\u0600' <= char <= '\u06FF' or '\u0750' <= char <= '\u077F':
                return True
        return False
    
    def is_roman_urdu(self, text: str) -> bool:
        """Check if text appears to be Roman Urdu (Latin script with Urdu-like words)."""
        text_lower = text.lower()
        roman_urdu_markers = [
            'kya', 'haal', 'main', 'nahi', 'acha', 'bohot', 'kuch', 'koi',
            'magar', 'lekin', 'kyu', 'kaha', 'sab', 'ziyada', 'abhi', 'phir',
            'agar', 'tab', 'tou', 'to'
        ]
        return any(marker in text_lower for marker in roman_urdu_markers)
    
    def detect_language_mix(self, text: str) -> str:
        """Detect the language composition of text."""
        has_urdu = self.is_urdu_script(text)
        has_roman = self.is_roman_urdu(text)
        has_english = bool(re.search(r'[a-zA-Z]{3,}', text))
        
        if has_urdu and has_english:
            return "urdu_english_mixed"
        elif has_roman and has_english:
            return "roman_urdu_english_mixed"
        elif has_urdu:
            return "urdu"
        elif has_roman:
            return "roman_urdu"
        elif has_english:
            return "english"
        else:
            return "unknown"


# Global instance
urdu_normalizer = UrduNormalizer()
