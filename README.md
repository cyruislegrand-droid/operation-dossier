# Operation Dossier

A WWII-style classified intelligence dossier generator. Enter any target entity — nation-state, corporation, armed group, social movement, individual — and receive a full operational dossier rendered as a period-authentic classified file.

## What it generates

| Tab | Contents |
|---|---|
| **I. OPORD** | Situation · Mission · Execution · Sustainment · Command & Signal |
| **II. Intel Annex** | Summary · Order of Battle · Recent Activity · Vulnerabilities · Hidden Links |
| **III. Key Actors** | Personnel profiles with threat assessments |
| **IV. Terrain** | Geographic · Political · Economic · Informational terrain |
| **V. Assessment** | SWOT · Doctrinal analysis · Prioritized recommendations · Final judgement |

## Doctrinal frameworks

- **Graham Allison** — Essence of Decision (Rational Actor, Organizational Process, Governmental Politics)
- **Zbigniew Brzezinski** — The Grand Chessboard (Eurasian pivots, buffer states, geopolitical primacy)
- **Sun Tzu** — The Art of War (deception, terrain, knowing the enemy, winning without fighting)
- **Rommel** — La Guerre Sans Haine (speed, initiative, gap exploitation, mobile warfare)

## Deploy in 5 minutes

### 1. Fork and push

```bash
git clone https://github.com/YOUR_USERNAME/operation-dossier
cd operation-dossier
git remote set-url origin https://github.com/YOUR_USERNAME/operation-dossier
git push
```

### 2. Get a free Groq API key

Go to **https://console.groq.com/keys** → Create API Key → copy the `gsk_...` string.

### 3. Deploy to Streamlit Cloud

1. Go to **https://share.streamlit.io** → sign in with GitHub
2. **Create app** → **Yup, I have an app**
3. Repository: `YOUR_USERNAME/operation-dossier`
4. Branch: `main`
5. Main file: `app.py`
6. **Advanced settings** → Python `3.11`
7. **Secrets** → add:
   ```toml
   GROQ_API_KEY = "gsk_..."
   ```
8. **Deploy**

### 4. Run locally

```bash
pip install -r requirements.txt
export GROQ_API_KEY=gsk_...
streamlit run app.py
```

## Cost

**Zero.** Groq free tier covers all usage for personal/research use. Llama-4-Scout is the model — fast and capable.

## Stack

- Streamlit — UI framework
- Groq API — LLM inference (Llama-4-Scout)
- Pure HTML/CSS — WWII paper aesthetic rendered via `st.markdown`
- No database, no backend, no paid services
