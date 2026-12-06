# Relay TradingView -> Telegram

Inoltra gli alert di TradingView a una chat, un canale o uno specifico **Topic**
di un gruppo forum Telegram.

## Avvio in locale

```bash
pip install -r requirements.txt
cp .env.example .env     # poi compila i valori
set -a && . ./.env && set +a
python app.py
```

Prova senza TradingView:

```bash
curl -X POST http://localhost:8080/webhook/$WEBHOOK_SECRET \
     --form-string 'x=BUY EURUSD 1.2345'
# oppure, per scegliere la destinazione:
curl -X POST http://localhost:8080/webhook/$WEBHOOK_SECRET \
     -H 'Content-Type: application/json' \
     -d '{"to":"default","text":"<b>BUY</b> EURUSD"}'
```

## Deploy

Qualsiasi host che esegua un processo web (Render, Railway, Fly.io, un VPS).
Imposta le tre variabili d'ambiente del file `.env.example` nel pannello
dell'host, non nel codice. Il comando di avvio e' nel `Procfile`.

## Uso su TradingView

- **Webhook URL:** `https://tuo-dominio/webhook/IL_TUO_SEGRETO`
- **Messaggio:** testo libero (anche con `{{ticker}}`, `{{close}}`, HTML),
  oppure JSON `{"to":"nome-destinazione","text":"..."}` per scegliere il Topic.

## Endpoint

| Metodo | Path | Cosa fa |
| --- | --- | --- |
| POST | `/webhook/<segreto>` | riceve l'alert e lo inoltra |
| GET | `/health` | stato del servizio e destinazioni caricate |
