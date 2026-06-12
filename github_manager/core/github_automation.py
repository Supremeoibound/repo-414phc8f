"""GitHub automation module using Playwright for login and password change."""

import asyncio
import time
from typing import Optional, Callable

from playwright.async_api import async_playwright, Browser, Page, BrowserContext

from github_manager.core.account import Account
from github_manager.core.two_factor import TwoFactorAuth


class GitHubAutomation:
    """Automates GitHub login and password change operations."""

    GITHUB_LOGIN_URL = "https://github.com/login"
    GITHUB_PASSWORD_URL = "https://github.com/settings/security"
    GITHUB_SESSION_URL = "https://github.com/sessions/two-factor/app"

    def __init__(self, two_factor: Optional[TwoFactorAuth] = None, headless: bool = True):
        self.two_factor = two_factor or TwoFactorAuth(method="builtin")
        self.headless = headless
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        self._playwright = None
        self._log_callback: Optional[Callable[[str], None]] = None

    def set_log_callback(self, callback: Callable[[str], None]):
        """Set callback for logging messages."""
        self._log_callback = callback

    def _log(self, message: str):
        """Log a message."""
        if self._log_callback:
            self._log_callback(message)

    async def _init_browser(self):
        """Initialize browser."""
        if not self._playwright:
            self._playwright = await async_playwright().start()
        if not self._browser:
            self._browser = await self._playwright.chromium.launch(headless=self.headless)
        self._context = await self._browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        self._page = await self._context.new_page()

    async def _close_browser(self):
        """Close browser."""
        if self._context:
            await self._context.close()
            self._context = None
            self._page = None
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None

    async def login(self, account: Account) -> tuple:
        """
        Login to GitHub account.

        Returns:
            (success: bool, message: str)
        """
        try:
            await self._init_browser()
            page = self._page

            self._log(f"正在登录: {account.email}")

            # Navigate to login page
            await page.goto(self.GITHUB_LOGIN_URL, wait_until="networkidle")
            await asyncio.sleep(1)

            # Fill login form
            login_field = page.locator("#login_field")
            await login_field.fill(account.email)

            password_field = page.locator("#password")
            await password_field.fill(account.password)

            # Click sign in
            sign_in_btn = page.locator("input[type='submit'][value='Sign in']")
            await sign_in_btn.click()
            await asyncio.sleep(3)

            # Check if 2FA is required
            current_url = page.url
            if "two-factor" in current_url or "app_totp" in current_url:
                self._log("需要2FA验证，正在获取验证码...")
                code = self.two_factor.get_code(account.secret_2fa)
                if not code:
                    return False, "无法获取2FA验证码"

                self._log(f"获取到验证码: {code}")

                # Try to find OTP input field
                otp_input = page.locator("#app_totp")
                if await otp_input.count() == 0:
                    otp_input = page.locator("input[name='app_totp']")
                if await otp_input.count() == 0:
                    otp_input = page.locator("input[type='text']").first

                await otp_input.fill(code)
                await asyncio.sleep(1)

                # Try to submit 2FA form
                verify_btn = page.locator("button:has-text('Verify')")
                if await verify_btn.count() > 0:
                    await verify_btn.click()
                else:
                    await otp_input.press("Enter")

                await asyncio.sleep(3)

            # Check login result
            current_url = page.url
            if "github.com/login" in current_url or "session" in current_url:
                # Check for error messages
                error_el = page.locator(".flash-error, .js-flash-alert")
                if await error_el.count() > 0:
                    error_text = await error_el.first.text_content()
                    return False, f"登录失败: {error_text}"
                return False, "登录失败: 未知错误"

            self._log("登录成功!")
            return True, "登录成功"

        except Exception as e:
            return False, f"登录异常: {str(e)}"
        finally:
            await self._close_browser()

    async def change_password(self, account: Account, new_password: str) -> tuple:
        """
        Change GitHub account password.

        Returns:
            (success: bool, message: str)
        """
        try:
            # First login
            await self._init_browser()
            page = self._page

            self._log(f"正在登录以修改密码: {account.email}")

            # Login first
            await page.goto(self.GITHUB_LOGIN_URL, wait_until="networkidle")
            await asyncio.sleep(1)

            login_field = page.locator("#login_field")
            await login_field.fill(account.email)

            password_field = page.locator("#password")
            await password_field.fill(account.password)

            sign_in_btn = page.locator("input[type='submit'][value='Sign in']")
            await sign_in_btn.click()
            await asyncio.sleep(3)

            # Handle 2FA
            current_url = page.url
            if "two-factor" in current_url or "app_totp" in current_url:
                self._log("需要2FA验证...")
                code = self.two_factor.get_code(account.secret_2fa)
                if not code:
                    return False, "无法获取2FA验证码"

                otp_input = page.locator("#app_totp")
                if await otp_input.count() == 0:
                    otp_input = page.locator("input[name='app_totp']")
                if await otp_input.count() == 0:
                    otp_input = page.locator("input[type='text']").first

                await otp_input.fill(code)
                await asyncio.sleep(1)

                verify_btn = page.locator("button:has-text('Verify')")
                if await verify_btn.count() > 0:
                    await verify_btn.click()
                else:
                    await otp_input.press("Enter")
                await asyncio.sleep(3)

            # Navigate to password change page
            self._log("导航到密码修改页面...")
            await page.goto("https://github.com/settings/security", wait_until="networkidle")
            await asyncio.sleep(2)

            # Look for change password section
            change_pw_link = page.locator("a:has-text('Change password')")
            if await change_pw_link.count() > 0:
                await change_pw_link.click()
                await asyncio.sleep(2)

            # Fill password change form
            old_pw_field = page.locator("#old_password, input[name='old_password']")
            new_pw_field = page.locator("#new_password, input[name='new_password']")
            confirm_pw_field = page.locator("#confirm_new_password, input[name='new_password_confirmation']")

            if await old_pw_field.count() > 0:
                await old_pw_field.fill(account.password)
                await new_pw_field.fill(new_password)
                await confirm_pw_field.fill(new_password)

                # Submit
                update_btn = page.locator("button:has-text('Update password'), input[type='submit']")
                if await update_btn.count() > 0:
                    await update_btn.first.click()
                    await asyncio.sleep(3)

                # Check result
                success_msg = page.locator(".flash-success, .flash-notice")
                if await success_msg.count() > 0:
                    self._log("密码修改成功!")
                    return True, "密码修改成功"

                error_msg = page.locator(".flash-error")
                if await error_msg.count() > 0:
                    error_text = await error_msg.first.text_content()
                    return False, f"密码修改失败: {error_text}"

                return True, "密码修改请求已提交"
            else:
                return False, "无法找到密码修改表单"

        except Exception as e:
            return False, f"修改密码异常: {str(e)}"
        finally:
            await self._close_browser()


def run_login(account: Account, two_factor: Optional[TwoFactorAuth] = None,
              headless: bool = True, log_callback: Optional[Callable] = None) -> tuple:
    """Synchronous wrapper for login."""
    automation = GitHubAutomation(two_factor=two_factor, headless=headless)
    if log_callback:
        automation.set_log_callback(log_callback)
    return asyncio.run(automation.login(account))


def run_change_password(account: Account, new_password: str,
                        two_factor: Optional[TwoFactorAuth] = None,
                        headless: bool = True, log_callback: Optional[Callable] = None) -> tuple:
    """Synchronous wrapper for password change."""
    automation = GitHubAutomation(two_factor=two_factor, headless=headless)
    if log_callback:
        automation.set_log_callback(log_callback)
    return asyncio.run(automation.change_password(account, new_password))
