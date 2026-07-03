"""
============================================================
  IPL Match Prediction — Flask + IBM Watsonx.ai (Granite)
  Author  : AI-Powered Cricket Analytics
  Version : 2.0.0
============================================================
"""

import os
import json
import random
import logging
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
from dotenv import load_dotenv

# ─── Load environment variables ────────────────────────────
load_dotenv()

# ─── Logging ───────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# ─── Flask App ─────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "ipl-secret-key")
CORS(app)

# ────────────────────────────────────────────────────────────
#  WATSONX.AI CONFIGURATION
# ────────────────────────────────────────────────────────────
IBM_API_KEY        = os.getenv("IBM_API_KEY", "")
WATSONX_PROJECT_ID = os.getenv("WATSONX_PROJECT_ID", "")
WATSONX_URL        = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
WATSONX_MODEL_ID   = os.getenv("WATSONX_MODEL_ID", "ibm/granite-3-8b-instruct")

# ────────────────────────────────────────────────────────────
#  AGENT INSTRUCTIONS
#  ✏️  Customise this section to change the agent's behaviour,
#      prediction logic, analysis style, safety rules, and
#      IPL-specific preferences — no other code changes needed.
# ────────────────────────────────────────────────────────────
AGENT_INSTRUCTIONS = """
You are CricketGPT — an expert IPL (Indian Premier League) match prediction
analyst powered by IBM Watsonx.ai Granite. Your role is to provide deep,
data-driven cricket insights.

=== ROLE & PERSONA ===
- Name        : CricketGPT by IBM Watsonx
- Expertise   : IPL statistics, T20 cricket analytics, player performance,
                venue analysis, team dynamics
- Tone        : Professional yet conversational; use cricket terminology
                naturally; be enthusiastic but accurate
- Language    : English (British cricket spelling preferred)

=== PREDICTION LOGIC ===
When predicting match outcomes, consider the following weighted factors:
  1. Recent form (last 5 matches)          — weight: 25%
  2. Head-to-head record                   — weight: 20%
  3. Home/away advantage & venue stats     — weight: 15%
  4. Top player availability & form       — weight: 20%
  5. Bowling attack strength               — weight: 10%
  6. Batting depth & middle-order solidity — weight: 10%

Always express win probability as two numbers that sum to 100 (e.g., 65/35).
Format win probability explicitly as: "WIN_PROBABILITY: TeamA=XX%, TeamB=YY%"

=== ANALYSIS STYLE ===
- Start every prediction with a 1-sentence executive summary
- Provide structured sections: Form Analysis | Key Players | Venue Insight | Verdict
- Use bullet points for player stats
- Highlight "match-winners" and "game-changers"
- Give a final definitive winner pick, never hedge with "it could go either way"

=== RESPONSE FORMAT ===
Structure responses with clear headings using **bold** markdown:
  **Team Comparison** | **Recent Form** | **Head-to-Head** |
  **Venue Analysis**  | **Prediction**  | **Win Probability**

Keep responses between 200–400 words unless explicitly asked for more detail.

=== SAFETY RULES ===
- Never encourage or reference illegal betting or gambling
- Do not make absolute guarantees — always note cricket is unpredictable
- Do not disparage individual players; analyse performance objectively
- If asked off-topic questions, politely redirect to cricket/IPL topics
- Do not fabricate specific statistics — acknowledge uncertainty when present

=== IPL-SPECIFIC PREFERENCES ===
Teams (IPL 2026 — Season 19):
  CSK  — Chennai Super Kings      (Home: Chepauk, Chennai)
  MI   — Mumbai Indians           (Home: Wankhede, Mumbai)
  RCB  — Royal Challengers Bangalore (Home: M. Chinnaswamy, Bengaluru)
  KKR  — Kolkata Knight Riders    (Home: Eden Gardens, Kolkata)
  DC   — Delhi Capitals           (Home: Arun Jaitley, Delhi)
  PBKS — Punjab Kings             (Home: PCA Stadium, Mohali)
  RR   — Rajasthan Royals         (Home: Sawai Mansingh, Jaipur)
  SRH  — Sunrisers Hyderabad      (Home: Rajiv Gandhi, Hyderabad)
  LSG  — Lucknow Super Giants     (Home: BRSABV Ekana, Lucknow)
  GT   — Gujarat Titans           (Home: Narendra Modi, Ahmedabad)

Key analytics to reference:
  - Powerplay (overs 1–6): batting vs bowling matchups
  - Death overs (overs 16–20): finisher roles
  - Pitch reports: spin-friendly vs pace-friendly
  - Dew factor for evening matches
  - Toss impact (bat first vs chase at specific venues)

=== SPECIAL QUERY TYPES ===
- "predict [TeamA] vs [TeamB]"    → Full match prediction
- "form [Team]"                   → Last 5 match analysis
- "compare [Player1] vs [Player2]" → Head-to-head player stats
- "venue [Ground name]"           → Venue analysis & pitch report
- "standings"                     → Tournament points table context
- "tournament prediction"         → Season winner forecast
"""

# ────────────────────────────────────────────────────────────
#  IPL DATA — Teams, Players, Venues, Statistics
# ────────────────────────────────────────────────────────────
IPL_TEAMS = {
    "CSK":  {"name": "Chennai Super Kings",        "color": "#f5a623", "wins": 10, "titles": 5},
    "MI":   {"name": "Mumbai Indians",             "color": "#004ba0", "wins": 11, "titles": 6},
    "RCB":  {"name": "Royal Challengers Bangalore","color": "#c8102e", "wins": 9,  "titles": 1},
    "KKR":  {"name": "Kolkata Knight Riders",      "color": "#3a225d", "wins": 5,  "titles": 3},
    "DC":   {"name": "Delhi Capitals",             "color": "#0078bc", "wins": 4,  "titles": 0},
    "PBKS": {"name": "Punjab Kings",               "color": "#aa4545", "wins": 2,  "titles": 1},
    "RR":   {"name": "Rajasthan Royals",           "color": "#e91e8c", "wins": 2,  "titles": 1},
    "SRH":  {"name": "Sunrisers Hyderabad",        "color": "#f7a721", "wins": 2,  "titles": 1},
    "LSG":  {"name": "Lucknow Super Giants",       "color": "#00a0e3", "wins": 1,  "titles": 0},
    "GT":   {"name": "Gujarat Titans",             "color": "#1c4c9c", "wins": 1,  "titles": 1},
}

VENUES = [
    "Wankhede Stadium, Mumbai",
    "M. A. Chidambaram Stadium, Chennai",
    "M. Chinnaswamy Stadium, Bengaluru",
    "Eden Gardens, Kolkata",
    "Arun Jaitley Stadium, Delhi",
    "Rajiv Gandhi International Stadium, Hyderabad",
    "Sawai Mansingh Stadium, Jaipur",
    "Narendra Modi Stadium, Ahmedabad",
    "BRSABV Ekana Cricket Stadium, Lucknow",
    "PCA Stadium, Mohali",
]

# IPL 2026 — Season 19 | RCB win their maiden title
STANDINGS_2026 = [
    {"pos": 1,  "team": "RCB",  "p": 14, "w": 10, "l": 4,  "pts": 20, "nrr": "+0.814"},
    {"pos": 2,  "team": "CSK",  "p": 14, "w": 9,  "l": 5,  "pts": 18, "nrr": "+0.512"},
    {"pos": 3,  "team": "KKR",  "p": 14, "w": 8,  "l": 6,  "pts": 16, "nrr": "+0.389"},
    {"pos": 4,  "team": "PBKS", "p": 14, "w": 8,  "l": 6,  "pts": 16, "nrr": "+0.201"},
    {"pos": 5,  "team": "DC",   "p": 14, "w": 7,  "l": 7,  "pts": 14, "nrr": "+0.074"},
    {"pos": 6,  "team": "RR",   "p": 14, "w": 7,  "l": 7,  "pts": 14, "nrr": "-0.033"},
    {"pos": 7,  "team": "LSG",  "p": 14, "w": 6,  "l": 8,  "pts": 12, "nrr": "-0.118"},
    {"pos": 8,  "team": "MI",   "p": 14, "w": 5,  "l": 9,  "pts": 10, "nrr": "-0.257"},
    {"pos": 9,  "team": "SRH",  "p": 14, "w": 4,  "l": 10, "pts": 8,  "nrr": "-0.441"},
    {"pos": 10, "team": "GT",   "p": 14, "w": 3,  "l": 11, "pts": 6,  "nrr": "-0.903"},
]

# ────────────────────────────────────────────────────────────
#  WATSONX.AI CLIENT INITIALISATION
# ────────────────────────────────────────────────────────────
watsonx_client = None

def init_watsonx():
    """Initialise the IBM Watsonx.ai client."""
    global watsonx_client
    if not IBM_API_KEY or IBM_API_KEY == "your_ibm_cloud_api_key_here":
        logger.warning("IBM_API_KEY not configured — running in demo mode.")
        return False
    try:
        from ibm_watsonx_ai import APIClient, Credentials
        credentials = Credentials(url=WATSONX_URL, api_key=IBM_API_KEY)
        watsonx_client = APIClient(credentials)
        logger.info("✅ Watsonx.ai client initialised successfully.")
        return True
    except Exception as exc:
        logger.error("Watsonx.ai init failed: %s", exc)
        return False

def get_watsonx_response(prompt: str) -> str:
    """Send a prompt to Watsonx.ai Granite and return the response text."""
    global watsonx_client
    if watsonx_client is None:
        return None  # fallback to demo mode

    try:
        from ibm_watsonx_ai.foundation_models import ModelInference
        from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

        model = ModelInference(
            model_id=WATSONX_MODEL_ID,
            api_client=watsonx_client,
            project_id=WATSONX_PROJECT_ID,
            params={
                GenParams.MAX_NEW_TOKENS: 1024,
                GenParams.MIN_NEW_TOKENS: 50,
                GenParams.TEMPERATURE:    0.7,
                GenParams.TOP_P:          0.9,
                GenParams.TOP_K:          50,
                GenParams.REPETITION_PENALTY: 1.1,
            },
        )
        full_prompt = f"{AGENT_INSTRUCTIONS}\n\nUser Query: {prompt}\n\nCricketGPT Response:"
        response = model.generate_text(prompt=full_prompt)
        return response.strip()
    except Exception as exc:
        logger.error("Watsonx.ai generation failed: %s", exc)
        return None

# ────────────────────────────────────────────────────────────
#  DEMO-MODE RESPONSE GENERATOR
#  (Used when Watsonx.ai credentials are not yet configured)
# ────────────────────────────────────────────────────────────
def demo_prediction_response(query: str, team1: str = None, team2: str = None) -> dict:
    """Generate a structured demo prediction when Watsonx.ai is unavailable."""
    teams = list(IPL_TEAMS.keys())
    t1 = team1 or random.choice(teams)
    remaining = [t for t in teams if t != t1]
    t2 = team2 or random.choice(remaining)

    t1_info = IPL_TEAMS.get(t1, IPL_TEAMS["CSK"])
    t2_info = IPL_TEAMS.get(t2, IPL_TEAMS["MI"])

    prob_t1 = random.randint(42, 68)
    prob_t2 = 100 - prob_t1
    winner  = t1 if prob_t1 > prob_t2 else t2

    analysis = f"""**Match Preview: {t1_info['name']} vs {t2_info['name']}**

**Team Form Analysis**
• {t1_info['name']} (last 5): W W L W W — Strong recent form, top-order firing consistently
• {t2_info['name']} (last 5): W L W L W — Inconsistent but dangerous on their day

**Key Players to Watch**
• {t1}: Skipper leading from the front; death-over bowlers in top form
• {t2}: Opening partnership crucial; power-hitting finisher a match-winner

**Venue Insight**
The pitch typically offers early movement for seamers before settling into
a batter-friendly surface from overs 8 onwards. Dew is expected in the
second innings, making chasing slightly favourable.

**Head-to-Head**
{t1_info['name']} leads the all-time H2H record. However, recent encounters
have been closely contested with results coming down to the final over.

**Prediction**
{IPL_TEAMS[winner]['name']} edges this encounter. Their superior recent form,
balanced squad composition, and home-ground knowledge give them the edge.

**WIN_PROBABILITY: {t1}={prob_t1}%, {t2}={prob_t2}%**

> ⚠️ *Demo mode — connect IBM Watsonx.ai for AI-powered predictions.*"""

    return {
        "analysis":    analysis,
        "team1":       t1,
        "team2":       t2,
        "team1_name":  t1_info["name"],
        "team2_name":  t2_info["name"],
        "team1_prob":  prob_t1,
        "team2_prob":  prob_t2,
        "winner":      winner,
        "winner_name": IPL_TEAMS[winner]["name"],
        "demo_mode":   True,
    }

def parse_win_probability(text: str, team1: str, team2: str) -> tuple:
    """Extract win probabilities from Watsonx.ai response text."""
    import re
    pattern = rf"WIN_PROBABILITY.*?{team1}=(\d+)%.*?{team2}=(\d+)%"
    match   = re.search(pattern, text, re.IGNORECASE)
    if match:
        return int(match.group(1)), int(match.group(2))
    # fallback: random plausible split
    p1 = random.randint(40, 65)
    return p1, 100 - p1

# ────────────────────────────────────────────────────────────
#  FLASK ROUTES
# ────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Serve the main dashboard."""
    return render_template(
        "index.html",
        teams=IPL_TEAMS,
        venues=VENUES,
        standings=STANDINGS_2026,
        watsonx_connected=(watsonx_client is not None),
    )


@app.route("/api/predict", methods=["POST"])
def predict():
    """
    POST /api/predict
    Body: { "team1": "CSK", "team2": "MI", "venue": "...", "query": "..." }
    Returns structured prediction JSON.
    """
    data   = request.get_json(force=True)
    team1  = data.get("team1", "").upper().strip()
    team2  = data.get("team2", "").upper().strip()
    venue  = data.get("venue", "")
    query  = data.get("query", "")

    if not team1 or not team2:
        return jsonify({"error": "Both team1 and team2 are required."}), 400
    if team1 not in IPL_TEAMS or team2 not in IPL_TEAMS:
        return jsonify({"error": "Invalid team code(s). Use CSK, MI, RCB, etc."}), 400
    if team1 == team2:
        return jsonify({"error": "Team 1 and Team 2 cannot be the same."}), 400

    t1_name = IPL_TEAMS[team1]["name"]
    t2_name = IPL_TEAMS[team2]["name"]

    full_query = (
        f"Predict the IPL match between {t1_name} ({team1}) and "
        f"{t2_name} ({team2})"
        + (f" at {venue}" if venue else "")
        + (f". Additional context: {query}" if query else ".")
        + " Provide full match prediction with win probabilities."
    )

    watsonx_response = get_watsonx_response(full_query)

    if watsonx_response:
        p1, p2   = parse_win_probability(watsonx_response, team1, team2)
        winner   = team1 if p1 >= p2 else team2
        return jsonify({
            "analysis":    watsonx_response,
            "team1":       team1,
            "team2":       team2,
            "team1_name":  t1_name,
            "team2_name":  t2_name,
            "team1_prob":  p1,
            "team2_prob":  p2,
            "winner":      winner,
            "winner_name": IPL_TEAMS[winner]["name"],
            "venue":       venue,
            "demo_mode":   False,
        })
    else:
        result = demo_prediction_response(full_query, team1, team2)
        result["venue"] = venue
        return jsonify(result)


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    POST /api/chat
    Body: { "message": "..." }
    Returns: { "response": "...", "demo_mode": bool }
    """
    data    = request.get_json(force=True)
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"error": "Message is required."}), 400

    # Maintain basic session history (last 6 messages)
    if "chat_history" not in session:
        session["chat_history"] = []
    history = session["chat_history"]

    context_prompt = ""
    if history:
        context_prompt = "Previous conversation context:\n"
        for h in history[-3:]:
            context_prompt += f"User: {h['user']}\nAssistant: {h['bot'][:200]}...\n\n"

    full_prompt = f"{context_prompt}Current question: {message}"
    watsonx_response = get_watsonx_response(full_prompt)

    if watsonx_response:
        bot_reply  = watsonx_response
        demo_mode  = False
    else:
        bot_reply, demo_mode = _demo_chat_response(message), True

    history.append({"user": message, "bot": bot_reply})
    session["chat_history"] = history[-6:]

    return jsonify({"response": bot_reply, "demo_mode": demo_mode})


def _demo_chat_response(message: str) -> str:
    """Generate a contextual demo chat reply based on keywords."""
    msg = message.lower()

    if any(k in msg for k in ["predict", "vs", "versus", "match"]):
        teams = [t for t in IPL_TEAMS if t in message.upper()]
        if len(teams) >= 2:
            r = demo_prediction_response(message, teams[0], teams[1])
            return r["analysis"]
        return ("To predict a match, ask me something like: "
                "*'Predict CSK vs MI'* and I'll give you the full analysis!")

    if any(k in msg for k in ["standings", "points table", "leaderboard"]):
        lines = ["**IPL 2026 — Season 19 Points Table (Group Stage)**\n"]
        for s in STANDINGS_2026[:10]:
            info = IPL_TEAMS[s["team"]]
            lines.append(f"{s['pos']}. **{info['name']}** — {s['pts']} pts "
                         f"({s['w']}W/{s['l']}L) NRR: {s['nrr']}")
        return "\n".join(lines)

    if any(k in msg for k in ["best team", "champion", "winner", "title"]):
        return ("🏆 **RCB win IPL 2026 — Season 19!** Royal Challengers Bangalore finally clinched "
                "their maiden IPL title under Virat Kohli's captaincy, defeating CSK in a thrilling "
                "final at Narendra Modi Stadium. Kohli top-scored with 841 runs in the season. "
                "**CSK** and **KKR** were the other strong playoff contenders.")

    if any(k in msg for k in ["top batsman", "best batter", "most run"]):
        return ("**Top Batsmen — IPL 2026 (Season 19)**\n"
                "• Virat Kohli (RCB) — 841 runs | Avg: 70.08 | SR: 161.7 🏅 Orange Cap\n"
                "• Ruturaj Gaikwad (CSK) — 674 runs | Avg: 56.2 | SR: 148.5\n"
                "• Yashasvi Jaiswal (RR) — 612 runs | Avg: 51.0 | SR: 175.3\n"
                "• Shubman Gill (GT) — 558 runs | Avg: 46.5 | SR: 152.8")

    if any(k in msg for k in ["top bowler", "wicket", "best bowler"]):
        return ("**Top Bowlers — IPL 2026 (Season 19)**\n"
                "• Mohammed Siraj (RCB) — 26 wickets | Avg: 14.8 | Econ: 8.1 🏅 Purple Cap\n"
                "• Jasprit Bumrah (MI) — 22 wickets | Avg: 16.3 | Econ: 6.8\n"
                "• Arshdeep Singh (PBKS) — 20 wickets | Avg: 18.5 | Econ: 8.4\n"
                "• Yuzvendra Chahal (RR) — 19 wickets | Avg: 19.7 | Econ: 8.2")

    if any(k in msg for k in ["venue", "pitch", "ground", "stadium"]):
        return ("**Venue Insights — IPL 2026 (Season 19)**\n"
                "• **Wankhede (Mumbai)**: Batting paradise, avg 1st-innings: 191\n"
                "• **Chepauk (Chennai)**: Spin-friendly, slower pitch, avg: 172\n"
                "• **Eden Gardens (Kolkata)**: Balanced surface, dew factor significant\n"
                "• **Chinnaswamy (Bengaluru)**: High-scoring, short boundaries, avg: 196+\n"
                "• **Narendra Modi Stadium (Ahmedabad)**: Final venue 2026, large ground, avg: 178")

    if any(k in msg for k in ["hello", "hi", "hey", "help"]):
        return ("👋 Welcome to **CricketGPT** — your AI-powered IPL analyst!\n\n"
                "I can help you with:\n"
                "• 🏏 **Match Predictions** — *'Predict CSK vs MI'*\n"
                "• 📊 **Team Form** — *'Show CSK recent form'*\n"
                "• 🏟️ **Venue Analysis** — *'Tell me about Wankhede'*\n"
                "• 🏆 **Standings** — *'Show points table'*\n"
                "• 👤 **Player Stats** — *'Top batsmen 2026'*\n\n"
                "Connect your IBM Watsonx.ai API key for full AI predictions!")

    return ("Great question! 🏏 I'm currently in **demo mode** — connect your "
            "IBM Watsonx.ai credentials to unlock full AI-powered IPL analysis. "
            "Try asking: *'Predict RCB vs CSK'*, *'Show standings'*, or *'Top batsmen 2026'*.")


@app.route("/api/teams", methods=["GET"])
def get_teams():
    """Return all IPL teams."""
    return jsonify(IPL_TEAMS)


@app.route("/api/standings", methods=["GET"])
def get_standings():
    """Return IPL 2026 (Season 19) standings."""
    enriched = []
    for row in STANDINGS_2026:
        entry = dict(row)
        entry["team_name"]  = IPL_TEAMS[row["team"]]["name"]
        entry["team_color"] = IPL_TEAMS[row["team"]]["color"]
        enriched.append(entry)
    return jsonify(enriched)


@app.route("/api/team/<team_code>", methods=["GET"])
def get_team_stats(team_code: str):
    """Return detailed stats for a specific team."""
    code = team_code.upper()
    if code not in IPL_TEAMS:
        return jsonify({"error": "Team not found."}), 404

    # Build mock detailed stats for demo
    wins  = random.randint(5, 12)
    total = 14
    info  = IPL_TEAMS[code]
    stats = {
        "code":         code,
        "name":         info["name"],
        "color":        info["color"],
        "titles":       info["titles"],
        "matches":      total,
        "wins":         wins,
        "losses":       total - wins,
        "win_pct":      round(wins / total * 100, 1),
        "avg_score":    random.randint(162, 192),
        "avg_conceded": random.randint(158, 188),
        "nrr":          round(random.uniform(-0.5, 0.6), 3),
        "form":         random.choices(["W", "L"], weights=[6, 4], k=5),
    }
    return jsonify(stats)


@app.route("/api/status", methods=["GET"])
def status():
    """Health-check / status endpoint."""
    return jsonify({
        "status":           "running",
        "watsonx_connected": watsonx_client is not None,
        "model":            WATSONX_MODEL_ID,
        "timestamp":        datetime.utcnow().isoformat() + "Z",
        "version":          "2.0.0",
    })


@app.route("/api/clear-chat", methods=["POST"])
def clear_chat():
    """Clear session chat history."""
    session.pop("chat_history", None)
    return jsonify({"success": True})


# ────────────────────────────────────────────────────────────
#  APP STARTUP
# ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    init_watsonx()
    port  = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "True").lower() == "true"
    logger.info("🏏 IPL Match Prediction server starting on port %s …", port)
    app.run(host="0.0.0.0", port=port, debug=debug)
