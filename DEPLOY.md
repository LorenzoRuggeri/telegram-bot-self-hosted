# Deployment guide

TradingView must reach your relay over HTTPS from the public internet, so it has
to run somewhere that is always addressable. This guide covers three options.

**Use Render.** It is the only one of the three that can be done entirely from a
browser, with no credit card and no command line. The other two are here for
people who already know they want them.

| | Render | Fly.io | VPS |
| --- | --- | --- | --- |
| Credit card | not required | required | required |
| Tools needed | browser only | `flyctl` CLI | SSH, nginx, certbot |
| HTTPS | automatic | automatic | you set it up |
| Deploy on `git push` | yes | no, CLI command | no |
| Time, first attempt | ~10 minutes | ~20 minutes | 1 hour or more |
| Always on | no, sleeps when idle | yes | yes |
| Cost | free | from ~$3/month | from ~$4/month |

---

## Render

### 1. Put the repository on GitHub

Render deploys from a Git repository. Push this project to GitHub first.

### 2. Create the service

1. Sign up at [render.com](https://render.com) with your GitHub account.
2. **New** → **Web Service**, then pick this repository.
3. Fill in the settings:

| Field | Value |
| --- | --- |
| Language | `Python 3` |
| Build command | `pip install -r requirements.txt` |
| Start command | `gunicorn app:app --bind 0.0.0.0:$PORT` |
| Instance type | `Free` |

### 3. Add the environment variables

Still on the creation page, open **Environment Variables** and add the three
from `.env.example`:

| Key | Value |
| --- | --- |
| `TELEGRAM_BOT_TOKEN` | the token from BotFather |
| `WEBHOOK_SECRET` | your random string |
| `DESTINATIONS` | the JSON with chat_id and message_thread_id |

Paste `DESTINATIONS` as a single line, with no line breaks. It must be valid
JSON or the service will not start.

### 4. Deploy and verify

Click **Create Web Service** and wait for the first build. Render gives you a
URL like `https://your-service.onrender.com`. Open:

```
https://your-service.onrender.com/health
```

It should answer with the loaded destinations. If it does, the relay is live and
your webhook URL is:

```
https://your-service.onrender.com/webhook/YOUR_SECRET
```

### The one thing that will bite you

Render spins a free web service down after **15 minutes without inbound
traffic**, and waking it takes roughly 30 to 60 seconds. TradingView will not
wait that long: the first alert after an idle period can be lost without any
error on either side.

So for this particular use, keeping the service awake is not an optimisation, it
is part of the setup. Free web services get **750 instance hours per month** and
a service that never sleeps uses about 744, so staying awake fits — but only
just, and only for one service.

Two ways to do it:

- **A free cron service.** Sign up at [cron-job.org](https://cron-job.org) and
  schedule a GET to your `/health` every 10 minutes.
- **Render's own cron job**, if you prefer to keep everything in one place.

If the alerts matter and you would rather not depend on a ping, Render's paid
instances have no spin-down.

Note also that Render may restart a free service at any time, and its filesystem
is ephemeral. Neither matters here: the relay keeps no state on disk.

---

## Fly.io

Fly runs real always-on machines with no cold start, which removes the spin-down
problem entirely. The cost is a credit card and a command line.

Fly removed its monthly free allowance for new accounts; what remains is a short
starter credit, after which a card is required. Expect a few dollars a month for
the smallest machine.

```bash
curl -L https://fly.io/install.sh | sh
fly auth login
fly launch           # detects Python, writes fly.toml, asks a few questions
fly secrets set TELEGRAM_BOT_TOKEN=... WEBHOOK_SECRET=... DESTINATIONS='{...}'
fly deploy
```

Use `fly secrets`, never environment variables in `fly.toml`: secrets are
encrypted and are not committed to the repository.

---

## VPS

Full control, no sleeping, no platform limits — and everything is yours to
maintain, including the TLS certificate and the restart-on-boot behaviour. Worth
it only if you already run a server.

The shape of it, on Debian or Ubuntu:

1. Create a user and clone the repository.
2. Create a virtualenv and `pip install -r requirements.txt`.
3. Write a `systemd` unit that runs
   `gunicorn app:app --bind 127.0.0.1:8080`, with the three variables in its
   `Environment=` lines or an `EnvironmentFile=`.
4. Put nginx in front as a reverse proxy to `127.0.0.1:8080`.
5. Issue a certificate with `certbot --nginx`.
6. `systemctl enable --now` the unit so it survives reboots.

Do not expose gunicorn directly to the internet: bind it to localhost and let
nginx terminate TLS.

---

## After deploying, wherever you deployed

1. `GET /health` answers with your destinations.
2. A manual `POST` to `/webhook/<secret>` lands in the right Topic.
3. The webhook URL is set in the TradingView alert, and the alert is saved.
4. Trigger the alert once for real, and check it arrives.

If something fails, the error almost always comes from Telegram and appears in
the service logs. The troubleshooting table in the [README](README.md#troubleshooting)
maps each message to its cause.
