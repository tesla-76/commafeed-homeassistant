# CommaFeed for Home Assistant

Lightweight HACS integration to monitor CommaFeed: unread count, feeds, categories, starred and latest article. Read-only via API key.

## Why this design (efficient + light)

- **API key, GET-only**: the key is sent as `?apiKey=` and the server honors it on GET requests. No session handling, no refresh.
- **~4 tiny GETs per cycle**: `server/get` (public) + `category/get` (tree with unread) + latest 5 entries + starred ids only (capped at 1000). Default every 5 min, configurable 1–60.
- **No extra dependencies**: only HA-provided `aiohttp`.
- **Coordinator with `always_update=False`**: no state writes when data is unchanged.

Write actions (mark as read, star, subscribe) need session-cookie auth and are out of scope for v1.

## Prerequisites (CommaFeed side)

1. Copy the API key from the user profile page in CommaFeed.
2. CommaFeed reachable over HTTP(S) (e.g. `https://commafeed.example.com`). For self-signed certs, untick "Verify SSL" during setup.

## Install via HACS (custom repo)

1. HACS → Integrations → ⋮ → Custom repositories → add this repo URL, category Integration.
2. Install, restart HA, Settings → Devices & Services → Add Integration → CommaFeed.
3. Enter base URL and API key. Set polling in Options (default 5 min).

## Entities

Single `CommaFeed <host>` device.

Sensors: unread total, feeds total, categories total, starred total (capped at 1000), version, latest article (timestamp; title, author, feed name, URL and entry id as attributes). Binary `online`.

Automate on latest-article change, e.g. notify "New article: {title} from {feed}".

## Known limitations

- Read-only: marking as read, starring and subscribing need password session auth (planned for v2).
- Starred count is exact up to 1000 favorites.
- Latest-article delay equals the polling interval.

## Translations

UI and entity names ship in English and Italian and follow the HA language. To add a language, copy `custom_components/commafeed/translations/en.json` to `<code>.json` (e.g. `fr.json`), translate the values keeping all keys, and open a PR.

## Tests

```bash
pip install pytest-homeassistant-custom-component==<for-your-HA>
pytest tests/ -v
```

`test_helpers.py` covers tree walk and latest pick; `test_config_flow.py` covers success, `cannot_connect` and `invalid_auth`. The suite needs HA 2025+ (Python 3.13) and runs in CI. Locally without HA, at minimum run `py_compile` on all files plus JSON validation of the manifests.

## Removal

Settings → Devices & Services → CommaFeed → Delete. The API key can additionally be regenerated in the CommaFeed profile.

---

# CommaFeed per Home Assistant (Italiano)

Integrazione HACS leggera per monitorare CommaFeed: non letti, feed, categorie, preferiti e ultimo articolo. Sola lettura via API key.

## Perché questo design (efficiente e leggero)

- **API key, solo GET**: la chiave viaggia come `?apiKey=` e il server la accetta sulle GET. Nessuna sessione, nessun refresh.
- **~4 piccole GET per ciclo**: `server/get` (pubblico) + `category/get` (albero con non letti) + ultimi 5 articoli + soli ID preferiti (max 1000). Default ogni 5 min, configurabile 1–60.
- **Nessuna dipendenza extra**: solo `aiohttp` già fornito da HA.
- **Coordinator con `always_update=False`**: nessuno stato scritto se i dati non cambiano.

Le azioni di scrittura (segna letto, preferiti, sottoscrizioni) richiedono sessione con password: fuori scope v1.

## Prerequisiti (lato CommaFeed)

1. Copia l'API key dalla pagina profilo utente in CommaFeed.
2. CommaFeed raggiungibile via HTTP(S) (es. `https://commafeed.example.com`). Con certificati self-signed togli la spunta "Verifica SSL" nel setup.

## Installazione via HACS (repo personalizzato)

1. HACS → Integrazioni → ⋮ → Repository personalizzati → aggiungi l'URL di questo repo, categoria Integrazione.
2. Installa, riavvia HA, Impostazioni → Dispositivi e servizi → Aggiungi integrazione → CommaFeed.
3. Inserisci URL base e API key. Imposta il polling in Opzioni (default 5 min).

## Entità

Unico device `CommaFeed <host>`.

Sensori: non letti totali, feed totali, categorie totali, preferiti totali (max 1000), versione, ultimo articolo (timestamp; titolo, autore, feed, URL e ID negli attributi). Binary `online`.

Automatizza sul cambio dell'ultimo articolo, es. notifica "Nuovo articolo: {titolo} da {feed}".

## Limiti noti

- Sola lettura: segno letto, preferiti e sottoscrizioni richiedono sessione con password (previsto in v2).
- Conteggio preferiti esatto fino a 1000.
- Il ritardo sull'ultimo articolo è pari al polling.

## Traduzioni

UI e nomi entità in inglese e italiano, seguono la lingua di HA. Per altre lingue copia `custom_components/commafeed/translations/en.json` in `<codice>.json` (es. `fr.json`), traduci i valori mantenendo le chiavi e apri una PR.

## Test

```bash
pip install pytest-homeassistant-custom-component==<for-your-HA>
pytest tests/ -v
```

Come sopra per la suite inglese; stessi requisiti (HA 2025+, Python 3.13, CI).

## Rimozione

Impostazioni → Dispositivi e servizi → CommaFeed → Elimina. Rigenera inoltre l'API key nel profilo CommaFeed.
