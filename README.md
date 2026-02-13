# Web Task Bot

Проста програма на Python, яка:

1. Відкриває посилання.
2. Аналізує короткий опис задачі (`--task`) **або** виконує явні кроки з JSON (`--actions`).
3. Виконує дії на сторінці (клік, заповнення, очікування, перехід).

## Встановлення

```bash
python -m venv .venv
source .venv/bin/activate
pip install playwright
playwright install chromium
```

## Швидкий запуск

```bash
python web_task_bot.py --url "https://example.com" --task "accept cookies and login"
```

Для логіну через евристики можна задати:

```bash
export BOT_EMAIL="you@example.com"
export BOT_PASSWORD="secret"
```

## Запуск з явним сценарієм

Створи `actions.json`:

```json
[
  {"type": "click_text", "text": ["Accept", "Прийняти"]},
  {"type": "fill", "selector": "input[name='email']", "value": "you@example.com"},
  {"type": "fill", "selector": "input[type='password']", "env": "BOT_PASSWORD"},
  {"type": "click_text", "text": ["Sign in", "Увійти"]}
]
```

Потім запусти:

```bash
python web_task_bot.py --url "https://example.com/login" --actions actions.json
```

## Підтримувані типи дій

- `navigate` (`url`)
- `wait` (`ms`)
- `click` (`selector`)
- `click_text` (`text`: масив рядків)
- `fill` (`selector` + `value` або `env`)
- `press` (`selector` + `key`)
- `noop`

## Обмеження

- Бот не обходить CAPTCHA/антибот-захист.
- Для складних сайтів краще використовувати явний JSON-сценарій.
