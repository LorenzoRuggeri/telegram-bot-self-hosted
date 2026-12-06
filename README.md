# TradingView → Telegram relay

Forward TradingView alerts to a Telegram chat, channel, or a **specific Topic**
of a forum group.

Most ready-made relays can only reach a group's *General* topic, because they
never send Telegram's `message_thread_id`. This one does — it is a single
parameter, and it is the reason this project exists.

## Requirements

Before anything else, check these four. The first two are TradingView's and
cannot be worked around.

| What | Why | Notes |
| --- | --- | --- |
| A paid TradingView plan | Webhooks start at **Essential**; the free Basic plan has none | from $12.95/month billed annually |
| Two-factor authentication on TradingView | Without 2FA the webhook field does not work, on any plan | enable it in account settings |
| A Telegram bot of your own | It posts the messages | free, created with [@BotFather](https://t.me/BotFather) |
| Somewhere to run a web process | TradingView must reach your server over HTTPS | Render, Railway, Fly.io or a VPS; free tiers are enough |

Python 3.10 or newer is needed only if you want to run it locally first.

The bot must be a member of the destination. In a group or channel add it as an
administrator with permission to send messages — in a group with restricted
Topics, administrator is mandatory.

> **Alert expiry.** TradingView alerts expire depending on your plan: typically
> two months from creation on Essential and Plus, open-ended on Premium and
> Ultimate. An expired alert stops calling the webhook silently, which looks
> like a broken bot but is not.

## Getting chat_id and message_thread_id

In Telegram **Desktop**, right-click the Topic name in the list, then *Copy
link*:

```
https://t.me/c/1234567890/42
       └ internal id ┘ └topic┘
```

- `chat_id` is that internal id with `-100` in front: `-1001234567890`
- `message_thread_id` is the number after it: `42`

Two edge cases. A link with three segments points at a message, not a Topic —
copy it from the Topic name instead. The *General* topic has id 1 but must be
omitted, because Telegram rejects `sendMessage` with that value; the code
already handles this.

For a chat without Topics, send it a message and read the id from
`https://api.telegram.org/bot<TOKEN>/getUpdates`.

## Configuration

Three environment variables, no secrets in the code. See `.env.example`.

```
TELEGRAM_BOT_TOKEN=123456789:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
WEBHOOK_SECRET=a-long-random-string
DESTINATIONS={"default":{"chat_id":-1001234567890,"message_thread_id":42}}
```

Generate the secret with `python -c "import secrets; print(secrets.token_urlsafe(24))"`.

`DESTINATIONS` holds as many targets as you like. `default` is required.

```
DESTINATIONS={"default":{"chat_id":-1001234567890,"message_thread_id":42},"scalping":{"chat_id":-1001234567890,"message_thread_id":43}}
```

Each entry also accepts `parse_mode` (`HTML` by default, or `Markdown`).

## Run locally

```bash
pip install -r requirements.txt
cp .env.example .env     # then fill in the values
set -a && . ./.env && set +a
python app.py
```

Send a fake alert from a second terminal:

```bash
curl -X POST "http://localhost:8080/webhook/$WEBHOOK_SECRET" \
     -H 'Content-Type: text/plain' \
     --data 'BUY EURUSD 1.2345'
```

If it lands in the right Topic, the hard part is done.

## Deploy

**→ [DEPLOY.md](DEPLOY.md) — step-by-step guide for Render, Fly.io and a VPS.**

Short version: use [Render](https://render.com). It is the only option that
needs no credit card and no command line — push this repository to GitHub,
connect it, paste the three environment variables, done in about ten minutes.

One warning that matters for alerts: free hosts sleep when idle, and a sleeping
service takes 30 to 60 seconds to wake. TradingView will not wait, so the first
alert after an idle period can be lost. DEPLOY.md explains how to keep the
service awake for free.

Never commit `.env`; it is already in `.gitignore`.

## TradingView alert setup

In the alert dialog, *Notifications* tab, tick **Webhook URL**:

```
https://your-service.onrender.com/webhook/YOUR_SECRET
```

In the message box, plain text works:

```
<b>{{ticker}}</b> {{strategy.order.action}} at {{close}}
Timeframe {{interval}} — {{timenow}}
```

To choose a destination, send JSON instead. `to` must match a key of
`DESTINATIONS`:

```json
{"to": "scalping", "text": "<b>{{ticker}}</b> long at {{close}}"}
```

TradingView sets `Content-Type: application/json` only when the message starts
with a brace. The relay handles both cases, so you do not have to care.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/webhook/<secret>` | receives the alert and forwards it |
| GET | `/health` | service status and loaded destinations |

## Troubleshooting

The error text comes from Telegram and shows in the service logs.

| Message | Cause | Fix |
| --- | --- | --- |
| `chat not found` | missing `-100` prefix, or bot not in the group | use `-100` + internal id; add the bot |
| `message thread not found` | the number is not a Topic, or it is General | re-copy from the Topic name; omit the field for General |
| `bot is not a member of the supergroup chat` | bot removed or never added | add it as administrator |
| `not enough rights to send text messages` | no write permission in the Topic | make the bot an administrator |
| `can't parse entities` | malformed HTML or Markdown | close the tags, or drop `parse_mode` |
| `Too Many Requests` | rate limit exceeded | the code retries; reduce alert frequency |
| nothing arrives, no error | TradingView never called | check the alert log and the URL |

To read the errors yourself, call the API by hand in a browser:

```
https://api.telegram.org/bot<TOKEN>/sendMessage?chat_id=-1001234567890&message_thread_id=42&text=test
```

It always answers in JSON, with a `description` explaining the refusal.

## License

Public domain, under the [Unlicense](LICENSE). Use it for anything, no
attribution required.
