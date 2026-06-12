"""Two-factor authentication module."""

import requests
import pyotp


class TwoFactorAuth:
    """Handles 2FA code generation via built-in API or local TOTP."""

    BUILTIN_API_URL = "https://kloping.top/api/2fa0"

    def __init__(self, method: str = "builtin"):
        """
        Initialize 2FA handler.

        Args:
            method: 'builtin' for API-based, 'local' for pyotp-based
        """
        self.method = method

    def get_code(self, secret: str) -> str:
        """
        Get 2FA verification code.

        Args:
            secret: 16-character secret key

        Returns:
            6-digit verification code string, or empty string on failure
        """
        if self.method == "builtin":
            return self._get_code_from_api(secret)
        else:
            return self._get_code_local(secret)

    def _get_code_from_api(self, secret: str) -> str:
        """Get 2FA code from built-in API."""
        try:
            url = f"{self.BUILTIN_API_URL}?secret={secret}"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.text.strip()
                # Try to parse as JSON first
                try:
                    import json
                    result = json.loads(data)
                    if isinstance(result, dict):
                        # Try common response fields
                        for key in ("code", "otp", "token", "data", "result"):
                            if key in result:
                                return str(result[key]).strip()
                    return str(result).strip()
                except (json.JSONDecodeError, ValueError):
                    # Plain text response
                    return data
            return ""
        except requests.RequestException:
            return ""

    def _get_code_local(self, secret: str) -> str:
        """Get 2FA code using local pyotp library."""
        try:
            totp = pyotp.TOTP(secret)
            return totp.now()
        except Exception:
            return ""

    @staticmethod
    def validate_secret(secret: str) -> bool:
        """Validate if a secret key is valid for TOTP."""
        if not secret:
            return False
        # Base32 characters
        valid_chars = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567")
        return all(c in valid_chars for c in secret.upper())
