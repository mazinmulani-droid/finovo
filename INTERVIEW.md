# Finovo: interview guide

## Say this first (30 seconds)

"Finovo is a dashboard for Indian stocks. It gets real prices, calculates technical signals, and shows a score with the reasons. It also has a small machine-learning model, and the page shows how often that model was right on days it had never seen."

## Show this (3 minutes)

1. **Today**: market overview.
2. **Prediction**: type `RELIANCE`. Show the score bars, then read the "Model check" line aloud.
3. **Scanner**: about 45 large companies, with gainers, losers and breakouts.
4. **Watchlist** or **Portfolio**: saved for your account. A visitor gets a private guest account automatically.

## How it works

```
React page → FastAPI → Yahoo Finance prices → pandas indicators → score
                    ↘ SQLAlchemy → SQLite (or PostgreSQL)
```

| Part | File |
|---|---|
| Score and model | `services/stock_prediction_engine.py` |
| Prediction API | `routes/stock_prediction.py` |
| Login | `services/auth_service.py`, `routes/auth.py`, `dependencies/deps.py` |
| Cache | `utils/cache.py` |
| Login in the browser | `src/context/AuthContext.jsx` |

**Score:** 30% technical, 25% momentum, 20% volume, 15% price position and calmness, 10% model.

**Indicators in plain words**
- **RSI:** has the price risen or fallen too fast? Above 70 is "too high", under 30 is "too low".
- **MACD:** is the short trend stronger than the long trend?
- **ATR:** how much the price normally moves in a day. Used for the target and stop loss.

## The best story: I found data leakage

"The model was supposed to predict the next 5 days. But its training answer was the 5-day change ending **tomorrow**. Four of those five days were already in the input. So it was mostly repeating the past, and it looked smart.

I changed the answer to the real next 5 days, tested only on the newest 20% of days, and left a 5-day gap between training and testing. I also show a baseline: how often you are right by always giving the same answer. My test uses random prices. If the model scores high on random prices, there is a leak."

More bugs you can talk about:
- The model was trained on the first stock someone asked for, then used for every other stock.
- Without `JWT_SECRET`, the public server signed logins with the word `true`. Anyone could log in as anyone. Now it refuses to start.
- Two pages read the login under the wrong name in the browser, so they never loaded data.

## Questions you may get

**Can it really predict prices?** Not reliably. On some stocks it beats the baseline, on others it does not, and about 107 test days is a small sample. That is why the page shows both numbers.

**Why Random Forest?** It works on small tables of numbers, needs no scaling, and is easy to explain: 100 decision trees vote.

**What is "signal strength"?** It comes from the score. It is not a probability.

**Why is the first market scan slow?** It loads and trains for about 45 stocks. Results are then cached for 15 minutes.

**How does login work?** The password is hashed with bcrypt. The server gives a signed token (JWT) that lasts 7 days, and the browser sends it with each request.

## Be honest about the limits

- Yahoo Finance is unofficial and can block or slow down requests.
- On free hosting the accounts are lost when the server restarts, unless `DATABASE_URL` is set.
- It ignores trading costs. It is a learning project, not investment advice.
- The AI summaries need a Gemini key. Without it, the app uses simple rules.

## Learn it in this order

1. `deps.py` 2. `cache.py` 3. `_ml_predict` in the engine 4. `_calculate_technical_score` 5. `AuthContext.jsx`

Tests: `python -m unittest discover tests`
