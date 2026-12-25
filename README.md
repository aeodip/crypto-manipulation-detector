# Crypto Manipulation Detector — MVP sperimentale
Python 3.10+. Installare: `pip install -r requirements.txt`. Copiare `.env.example` in `.env`, quindi `python bot.py`. Per statistiche: `python report.py`.

Telegram: creare un bot con @BotFather, copiare il token in TELEGRAM_BOT_TOKEN, inviare /start al proprio bot, recuperare il chat ID tramite il metodo getUpdates della Bot API e impostare TELEGRAM_CHAT_ID. Non pubblicare il token.

Railway: caricare questi file in un repository privato GitHub, collegarlo a Railway, impostare le variabili e montare un volume su /data con DB_PATH=/data/detector.db. Railway può avere costi. Non caricare .env.

Il feed dei profili recenti non è un censimento completo di Solana. Il bot usa volume mobile 5 minuti confrontato con la mediana delle osservazioni precedenti e prezzo a 1 ora. Occorrono almeno 20 osservazioni storiche. Lo score provvisorio vale 50 per volume >=3x e 30 per prezzo tra -2% e +3%; gli alert scattano a 80. Non è una probabilità. La concentrazione dei primi 5 conti token include pool e custodi: non misura proprietari reali né accumulo. Età della coppia, non del token. Le API e quote vanno verificate in esecuzione. Il report registra rendimenti lordi indicativi a orizzonti fissi, non prezzi eseguibili; dati mancanti non vengono inventati. Non implementa ancora rilevamento wash trading, accumulo storico wallet, controllo token non rivendibili, commissioni/slippage o gruppo di controllo. Nessun acquisto. Prima di qualsiasi uso finanziario servono questi moduli e validazione fuori campione.
