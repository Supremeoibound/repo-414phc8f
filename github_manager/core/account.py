"""Account data model and management."""

import json
import os
from dataclasses import dataclass, field, asdict
from typing import List, Optional


@dataclass
class Account:
    """Represents a GitHub account."""

    email: str
    password: str
    secret_2fa: str
    status: str = "未登录"
    last_login: str = ""
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Account":
        return cls(
            email=data.get("email", ""),
            password=data.get("password", ""),
            secret_2fa=data.get("secret_2fa", ""),
            status=data.get("status", "未登录"),
            last_login=data.get("last_login", ""),
            notes=data.get("notes", ""),
        )

    @classmethod
    def from_line(cls, line: str) -> Optional["Account"]:
        """Parse account from format: email----password----2fa_secret"""
        line = line.strip()
        if not line:
            return None
        parts = line.split("----")
        if len(parts) < 3:
            return None
        return cls(
            email=parts[0].strip(),
            password=parts[1].strip(),
            secret_2fa=parts[2].strip(),
        )


class AccountManager:
    """Manages a collection of accounts with persistence."""

    def __init__(self, data_file: str = ""):
        if not data_file:
            data_dir = os.path.join(os.path.expanduser("~"), ".github_manager")
            os.makedirs(data_dir, exist_ok=True)
            data_file = os.path.join(data_dir, "accounts.json")
        self.data_file = data_file
        self.accounts: List[Account] = []
        self.load()

    def load(self):
        """Load accounts from JSON file."""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.accounts = [Account.from_dict(item) for item in data]
            except (json.JSONDecodeError, IOError):
                self.accounts = []

    def save(self):
        """Save accounts to JSON file."""
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        with open(self.data_file, "w", encoding="utf-8") as f:
            json.dump([acc.to_dict() for acc in self.accounts], f, ensure_ascii=False, indent=2)

    def add_account(self, account: Account) -> bool:
        """Add an account if not already exists."""
        for existing in self.accounts:
            if existing.email == account.email:
                return False
        self.accounts.append(account)
        self.save()
        return True

    def remove_account(self, email: str) -> bool:
        """Remove an account by email."""
        for i, acc in enumerate(self.accounts):
            if acc.email == email:
                self.accounts.pop(i)
                self.save()
                return True
        return False

    def update_account(self, email: str, **kwargs):
        """Update account fields."""
        for acc in self.accounts:
            if acc.email == email:
                for key, value in kwargs.items():
                    if hasattr(acc, key):
                        setattr(acc, key, value)
                self.save()
                return True
        return False

    def import_from_text(self, text: str) -> tuple:
        """Import accounts from multi-line text. Returns (success_count, fail_count)."""
        success = 0
        fail = 0
        for line in text.strip().split("\n"):
            account = Account.from_line(line)
            if account:
                if self.add_account(account):
                    success += 1
                else:
                    fail += 1
            elif line.strip():
                fail += 1
        return success, fail

    def import_from_file(self, file_path: str) -> tuple:
        """Import accounts from a text file."""
        with open(file_path, "r", encoding="utf-8") as f:
            return self.import_from_text(f.read())

    def get_account(self, email: str) -> Optional[Account]:
        """Get account by email."""
        for acc in self.accounts:
            if acc.email == email:
                return acc
        return None

    def get_all_accounts(self) -> List[Account]:
        """Get all accounts."""
        return self.accounts.copy()
