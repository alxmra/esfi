# Shopping Mall Assistant (Rasa Open Source, PT-PT)

Dialogue system for a Portuguese shopping mall: interactive guide for floors/stores/zones, per-zone Q&A, button-based navigation with current-zone state, keyword NER, an alerts/notices channel, and text input.

## Stack

- Rasa Open Source 3.6.21 (Apache-2.0, 100% local, no LLM, no license)
- Python 3.10 (managed by `uv`)
- Action server (rasa-sdk) for dynamic NLG and logic
- Minimalist web front-end in `webui/` (Svelte 5 + Vite, REST channel)

## Installation

```bash
cd mall-assistant
uv venv --python 3.10          # uv downloads Python 3.10 if needed
uv sync                        # installs rasa
```

## Train

```bash
uv run rasa train              # generates a model in models/
```

## Run with Docker (recommended)

Full stack in containers: action server, Rasa (REST API) and web front-end.

```bash
docker compose run --rm rasa train     # trains the model (writes to ./models)
docker compose up                      # starts the 3 services
# open http://localhost:8080
```

Injecting a notice still works on the host (shared `alerts/` volume):

```bash
uv run python alerts/push_alert.py 12-AB-34
```


## Direct Run (3 terminals)

```bash
# Terminal A - action server (custom actions)
uv run rasa run actions

# Terminal B - Rasa server with HTTP API + CORS (port 5005)
uv run rasa run --enable-api --cors "*"

# Terminal C - Svelte front-end (port 8000)
cd webui && npm install && npm run dev
```

Open http://localhost:8000 in the browser. (`npm run build` produces
`webui/dist/` for serving in production; that is what the nginx container serves.)

Command-line testing alternative: `uv run rasa shell`.

```bash
uv run python alerts/push_alert.py 12-AB-34
uv run python alerts/push_alert.py --msg "Spill on Floor 2, avoid the central area." --tipo Aviso
uv run python alerts/push_alert.py --clear
```

## Structure

```
config.yml         NLU pipeline + policies
domain.yml         intents, entities, slots, responses, actions
data/              nlu.yml (examples + lookup/regex), rules.yml, stories.yml
actions/           actions.py (custom actions + purchase form) + mall_data.py (data + catalog)
alerts/            shared state: alerts.json (notices), occupancy.json (areas),
                   agenda.json (events) + push_alert.py
webui/             Svelte 5 + Vite front-end (src/ + components)
```
