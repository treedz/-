#!/usr/bin/env python3
"""Simple web task bot.

Usage:
  python web_task_bot.py --url "https://example.com" --task "accept cookies and login"
  python web_task_bot.py --url "https://example.com" --actions actions.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


@dataclass
class BotConfig:
    url: str
    task: str | None
    actions_path: Path | None
    headless: bool
    timeout_ms: int


def parse_args() -> BotConfig:
    parser = argparse.ArgumentParser(description="Browser bot that opens a link and performs actions.")
    parser.add_argument("--url", required=True, help="Target URL")
    parser.add_argument("--task", help="Natural-language task (e.g. 'accept cookies and login')")
    parser.add_argument(
        "--actions",
        help="Path to JSON file with explicit actions (click/fill/wait/navigate).",
    )
    parser.add_argument("--headed", action="store_true", help="Run with visible browser")
    parser.add_argument("--timeout-ms", type=int, default=12_000, help="Action timeout in ms")
    args = parser.parse_args()

    if not args.task and not args.actions:
        parser.error("Provide either --task or --actions")

    return BotConfig(
        url=args.url,
        task=args.task,
        actions_path=Path(args.actions) if args.actions else None,
        headless=not args.headed,
        timeout_ms=args.timeout_ms,
    )


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def contains_any(text: str, variants: list[str]) -> bool:
    return any(v in text for v in variants)


def load_actions(path: Path) -> list[dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Actions file must contain a JSON array")
    return raw


def infer_actions(task: str) -> list[dict[str, Any]]:
    t = normalize(task)
    actions: list[dict[str, Any]] = []

    if contains_any(t, ["cookie", "cookies", "кукі", "згода", "accept"]):
        actions.append({"type": "click_text", "text": ["Accept", "I agree", "Прийняти", "Погоджуюсь"]})

    if contains_any(t, ["login", "log in", "sign in", "увійти", "вхід"]):
        actions.extend(
            [
                {"type": "fill", "selector": "input[type='email'], input[name*='email']", "env": "BOT_EMAIL"},
                {"type": "fill", "selector": "input[type='password']", "env": "BOT_PASSWORD"},
                {"type": "click_text", "text": ["Sign in", "Log in", "Увійти", "Вхід"]},
            ]
        )

    if contains_any(t, ["register", "sign up", "реєстр"]):
        actions.append({"type": "click_text", "text": ["Sign up", "Register", "Реєстрація"]})

    if contains_any(t, ["search", "find", "пошук", "знайди"]):
        actions.append(
            {
                "type": "fill",
                "selector": "input[type='search'], input[name*='search'], input[placeholder*='Search']",
                "value": os.getenv("BOT_SEARCH_QUERY", ""),
            }
        )

    if not actions:
        actions.append({"type": "noop", "reason": "No known intent in task"})

    return actions


def safe_click_by_text(page, texts: list[str], timeout_ms: int) -> bool:
    for text in texts:
        locator = page.get_by_text(text, exact=False).first
        if locator.count() > 0:
            locator.click(timeout=timeout_ms)
            return True
    return False


def execute_actions(page, actions: list[dict[str, Any]], timeout_ms: int) -> None:
    for i, action in enumerate(actions, start=1):
        action_type = action.get("type")
        print(f"[{i}] {action_type}")

        if action_type == "navigate":
            page.goto(action["url"], wait_until="domcontentloaded", timeout=timeout_ms)

        elif action_type == "wait":
            page.wait_for_timeout(int(action.get("ms", 1000)))

        elif action_type == "click":
            page.locator(action["selector"]).first.click(timeout=timeout_ms)

        elif action_type == "click_text":
            clicked = safe_click_by_text(page, list(action.get("text", [])), timeout_ms)
            if not clicked:
                print("  ! no text target matched")

        elif action_type == "fill":
            value = action.get("value")
            env_key = action.get("env")
            if env_key:
                value = os.getenv(env_key, "")
            if value is None:
                value = ""
            page.locator(action["selector"]).first.fill(str(value), timeout=timeout_ms)

        elif action_type == "press":
            page.locator(action["selector"]).first.press(action["key"], timeout=timeout_ms)

        elif action_type == "noop":
            print(f"  ! {action.get('reason', 'nothing to do')}")

        else:
            raise ValueError(f"Unsupported action type: {action_type}")


def main() -> int:
    cfg = parse_args()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=cfg.headless)
        page = browser.new_page()
        page.set_default_timeout(cfg.timeout_ms)

        try:
            page.goto(cfg.url, wait_until="domcontentloaded", timeout=cfg.timeout_ms)

            if cfg.actions_path:
                actions = load_actions(cfg.actions_path)
            else:
                actions = infer_actions(cfg.task or "")

            execute_actions(page, actions, cfg.timeout_ms)
            print("Done")

        except PlaywrightTimeoutError:
            print("Timed out while interacting with page", file=sys.stderr)
            return 2
        finally:
            browser.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
