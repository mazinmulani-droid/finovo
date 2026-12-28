"""Advanced stock prediction engine with ML models and technical analysis."""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.ensemble import RandomForestClassifier

from utils.cache import BoundedTTLCache

logger = logging.getLogger(__name__)

HORIZON_DAYS = 5  # trading days ahead the model predicts


class Verdict(Enum):
    """Trading verdict types."""
    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    HOLD = "HOLD"
    SELL = "SELL"
    STRONG_SELL = "STRONG_SELL"


@dataclass
class PredictionResult:
    """Stock prediction result with confidence and risk assessment."""
    symbol: str
    current_price: float
    verdict: Verdict
    confidence: float  # 0-100
    target_price: float
    stop_loss: float
    risk_reward_ratio: float
    time_horizon: str  # "1D", "1W", "1M"
    technical_score: float
    momentum_score: float
    volume_score: float
    sentiment_score: float
    overall_score: float
    key_indicators: Dict[str, Any]
    risk_factors: List[str]
    opportunities: List[str]
    prediction_date: datetime
    ml_score: float  # 0-100, chance of a rise
    model_check: Optional[Dict[str, float]]  # accuracy on days the model had not seen


class TechnicalIndicators:
    """Advanced technical analysis indicators."""
    
    @staticmethod
    def calculate_rsi(data: pd.Series, period: int = 14) -> pd.Series:
        """Calculate Relative Strength Index."""
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    @staticmethod
    def calculate_macd(data: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
        """Calculate MACD indicator."""
        exp1 = data.ewm(span=fast).mean()
        exp2 = data.ewm(span=slow).mean()
        macd = exp1 - exp2
        signal_line = macd.ewm(span=signal).mean()
        histogram = macd - signal_line
        return {
            'macd': macd,
            'signal': signal_line,
            'histogram': histogram
        }
    
    @staticmethod
    def calculate_bollinger_bands(data: pd.Series, period: int = 20, std_dev: int = 2) -> Dict[str, pd.Series]:
        """Calculate Bollinger Bands."""
        sma = data.rolling(window=period).mean()
        std = data.rolling(window=period).std()
        upper_band = sma + (std * std_dev)
        lower_band = sma - (std * std_dev)
        return {
            'upper': upper_band,
            'middle': sma,
            'lower': lower_band
        }
    
    @staticmethod
    def calculate_stochastic(high: pd.Series, low: pd.Series, close: pd.Series, k_period: int = 14, d_period: int = 3) -> Dict[str, pd.Series]:
        """Calculate Stochastic Oscillator."""
        lowest_low = low.rolling(window=k_period).min()
        highest_high = high.rolling(window=k_period).max()
        k_percent = 100 * ((close - lowest_low) / (highest_high - lowest_low))
        d_percent = k_percent.rolling(window=d_period).mean()
        return {
            'k': k_percent,
            'd': d_percent
        }
    
    @staticmethod
    def calculate_atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
        """Calculate Average True Range."""
        high_low = high - low
        high_close = np.abs(high - close.shift())
        low_close = np.abs(low - close.shift())
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        atr = true_range.rolling(window=period).mean()
        return atr
    
    @staticmethod
    def calculate_obv(close: pd.Series, volume: pd.Series) -> pd.Series:
        """Calculate On-Balance Volume."""
        obv = np.where(close > close.shift(), volume, 
                      np.where(close < close.shift(), -volume, 0)).cumsum()
        return pd.Series(obv, index=close.index)


class StockPredictionEngine:
    """Advanced stock prediction engine with ML and technical analysis."""
    
    def __init__(self):
        self.technical_indicators = TechnicalIndicators()
        self.cache = BoundedTTLCache(max_size=200, ttl_seconds=900)  # a market scan asks for 45 stocks

    async def predict_stock(self, symbol: str, timeframe: str = "1D") -> PredictionResult:
        """
        Generate comprehensive stock prediction with ML and technical analysis.
        
        Args:
            symbol: Stock symbol
            timeframe: Prediction timeframe ("1D", "1W", "1M")
            
        Returns:
            PredictionResult with detailed analysis
        """
        try:
            cached = self.cache.get(f"{symbol}:{timeframe}")
            if cached:
                return cached

            # Slow work runs in a thread so other visitors are not blocked
            data = await asyncio.to_thread(self._fetch_stock_data, symbol)
            
            if data is None or len(data) < 50:
                raise ValueError(f"Insufficient data for {symbol}")
            
            # Calculate technical indicators
            indicators = self._calculate_all_indicators(data)
            
            # Generate technical scores
            technical_score = self._calculate_technical_score(data, indicators)
            momentum_score = self._calculate_momentum_score(data, indicators)
            volume_score = self._calculate_volume_score(data, indicators)
            sentiment_score = self._calculate_sentiment_score(symbol, data, indicators)
            
            # ML prediction
            ml_prediction, model_check = await asyncio.to_thread(self._ml_predict, data, indicators)
            
            # Generate verdict
            verdict, confidence = self._generate_verdict(
                technical_score, momentum_score, volume_score, 
                sentiment_score, ml_prediction, indicators
            )
            
            # Calculate target and stop loss
            current_price = data['Close'].iloc[-1]
            target_price, stop_loss = self._calculate_targets(
                current_price, verdict, indicators, timeframe
            )
            
            # Risk assessment
            risk_factors = self._identify_risk_factors(indicators, data)
            opportunities = self._identify_opportunities(indicators, data)
            
            # Overall score
            overall_score = (technical_score * 0.3 + momentum_score * 0.25 + 
                           volume_score * 0.2 + sentiment_score * 0.15 + 
                           ml_prediction * 0.1)
            
            result = PredictionResult(
                symbol=symbol,
                current_price=current_price,
                verdict=verdict,
                confidence=confidence,
                target_price=target_price,
                stop_loss=stop_loss,
                risk_reward_ratio=abs(target_price - current_price) / abs(current_price - stop_loss),
                time_horizon=timeframe,
                technical_score=technical_score,
                momentum_score=momentum_score,
                volume_score=volume_score,
                sentiment_score=sentiment_score,
                overall_score=overall_score,
                key_indicators=indicators,
                risk_factors=risk_factors,
                opportunities=opportunities,
                prediction_date=datetime.now(),
                ml_score=ml_prediction,
                model_check=model_check,
            )
            self.cache.set(f"{symbol}:{timeframe}", result)
            return result
            
        except Exception as e:
            logger.error(f"Error predicting {symbol}: {e}")
            raise
    
    def _fetch_stock_data(self, symbol: str, period: str = "3y") -> Optional[pd.DataFrame]:
        """Fetch historical stock data. Yahoo sometimes fails once, so try a second time."""
        for attempt in (1, 2):
            try:
                data = yf.Ticker(symbol + ".NS").history(period=period, interval="1d")
                if not data.empty:
                    return data
            except Exception as e:
                logger.warning(f"Try {attempt}: could not load {symbol}: {e}")
            if attempt == 1:
                time.sleep(1)
        return None
    
    def _calculate_all_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Calculate all technical indicators."""
        indicators = {}
        
        # Basic indicators
        indicators['rsi'] = self.technical_indicators.calculate_rsi(data['Close'])
        indicators['macd'] = self.technical_indicators.calculate_macd(data['Close'])
        indicators['bollinger'] = self.technical_indicators.calculate_bollinger_bands(data['Close'])
        indicators['stochastic'] = self.technical_indicators.calculate_stochastic(
            data['High'], data['Low'], data['Close']
        )
        indicators['atr'] = self.technical_indicators.calculate_atr(
            data['High'], data['Low'], data['Close']
        )
        indicators['obv'] = self.technical_indicators.calculate_obv(data['Close'], data['Volume'])
        
        # Moving averages
        indicators['sma_20'] = data['Close'].rolling(window=20).mean()
        indicators['sma_50'] = data['Close'].rolling(window=50).mean()
        indicators['sma_200'] = data['Close'].rolling(window=200).mean()
        indicators['ema_12'] = data['Close'].ewm(span=12).mean()
        indicators['ema_26'] = data['Close'].ewm(span=26).mean()
        
        # Price levels
        indicators['current_price'] = data['Close'].iloc[-1]
        indicators['high_20'] = data['High'].rolling(window=20).max().iloc[-1]
        indicators['low_20'] = data['Low'].rolling(window=20).min().iloc[-1]
        indicators['high_52'] = data['High'].rolling(window=252).max().iloc[-1]
        indicators['low_52'] = data['Low'].rolling(window=252).min().iloc[-1]
        
        # Volume indicators
        indicators['volume_sma'] = data['Volume'].rolling(window=20).mean()
        indicators['volume_ratio'] = data['Volume'].iloc[-1] / indicators['volume_sma'].iloc[-1]
        
        return indicators
    
    def _calculate_technical_score(self, data: pd.DataFrame, indicators: Dict[str, Any]) -> float:
        """Calculate technical analysis score (0-100)."""
        score = 50  # Base score
        
        current_price = indicators['current_price']
        current_rsi = indicators['rsi'].iloc[-1]
        current_macd = indicators['macd']['macd'].iloc[-1]
        current_signal = indicators['macd']['signal'].iloc[-1]
        current_bb_upper = indicators['bollinger']['upper'].iloc[-1]
        current_bb_lower = indicators['bollinger']['lower'].iloc[-1]
        current_sma_20 = indicators['sma_20'].iloc[-1]
        current_sma_50 = indicators['sma_50'].iloc[-1]
        current_sma_200 = indicators['sma_200'].iloc[-1]
        current_stoch_k = indicators['stochastic']['k'].iloc[-1]
        current_stoch_d = indicators['stochastic']['d'].iloc[-1]
        
        # RSI scoring
        if 30 <= current_rsi <= 70:
            score += 10  # Neutral zone
        elif current_rsi < 30:
            score += 15  # Oversold (bullish)
        elif current_rsi > 70:
            score -= 15  # Overbought (bearish)
        
        # MACD scoring
        if current_macd > current_signal:
            score += 10  # Bullish crossover
        else:
            score -= 10  # Bearish crossover
        
        # Bollinger Bands scoring
        if current_price < current_bb_lower:
            score += 15  # Oversold
        elif current_price > current_bb_upper:
            score -= 15  # Overbought
        
        # Moving averages scoring
        if current_price > current_sma_20 > current_sma_50 > current_sma_200:
            score += 20  # Strong uptrend
        elif current_price < current_sma_20 < current_sma_50 < current_sma_200:
            score -= 20  # Strong downtrend
        elif current_price > current_sma_20 > current_sma_50:
            score += 10  # Uptrend
        elif current_price < current_sma_20 < current_sma_50:
            score -= 10  # Downtrend
        
        # Stochastic scoring
        if current_stoch_k > current_stoch_d and current_stoch_k < 80:
            score += 10  # Bullish momentum
        elif current_stoch_k < current_stoch_d and current_stoch_k > 20:
            score -= 10  # Bearish momentum
        
        return max(0, min(100, score))
    
    def _calculate_momentum_score(self, data: pd.DataFrame, indicators: Dict[str, Any]) -> float:
        """Calculate momentum score (0-100)."""
        score = 50
        
        # Price momentum
        returns_5d = (data['Close'].iloc[-1] / data['Close'].iloc[-6] - 1) * 100
        returns_20d = (data['Close'].iloc[-1] / data['Close'].iloc[-21] - 1) * 100
        
        if returns_5d > 2:
            score += 15
        elif returns_5d > 0:
            score += 10
        elif returns_5d < -2:
            score -= 15
        elif returns_5d < 0:
            score -= 10
        
        if returns_20d > 5:
            score += 15
        elif returns_20d > 0:
            score += 10
        elif returns_20d < -5:
            score -= 15
        elif returns_20d < 0:
            score -= 10
        
        # Volume momentum
        volume_ratio = indicators['volume_ratio']
        if volume_ratio > 2:
            score += 15
        elif volume_ratio > 1.5:
            score += 10
        elif volume_ratio < 0.5:
            score -= 10
        
        # OBV momentum
        obv_slope = np.polyfit(range(10), indicators['obv'].iloc[-10:], 1)[0]
        if obv_slope > 0:
            score += 10
        else:
            score -= 10
        
        return max(0, min(100, score))
    
    def _calculate_volume_score(self, data: pd.DataFrame, indicators: Dict[str, Any]) -> float:
        """Calculate volume analysis score (0-100)."""
        score = 50
        
        current_volume = data['Volume'].iloc[-1]
        avg_volume = indicators['volume_sma'].iloc[-1]
        volume_ratio = current_volume / avg_volume
        
        # Volume ratio scoring
        if volume_ratio > 3:
            score += 25
        elif volume_ratio > 2:
            score += 20
        elif volume_ratio > 1.5:
            score += 15
        elif volume_ratio > 1.2:
            score += 10
        elif volume_ratio < 0.5:
            score -= 15
        
        # Volume trend
        volume_trend = np.polyfit(range(10), data['Volume'].iloc[-10:], 1)[0]
        if volume_trend > 0:
            score += 10
        else:
            score -= 10
        
        # Price-volume relationship
        price_change = (data['Close'].iloc[-1] / data['Close'].iloc[-2] - 1) * 100
        if price_change > 0 and volume_ratio > 1.5:
            score += 15  # Accumulation
        elif price_change < 0 and volume_ratio > 1.5:
            score -= 15  # Distribution
        
        return max(0, min(100, score))
    
    def _calculate_sentiment_score(self, symbol: str, data: pd.DataFrame, indicators: Dict[str, Any]) -> float:
        """Calculate market sentiment score (0-100)."""
        score = 50
        
        # Market position relative to 52-week high/low
        current_price = data['Close'].iloc[-1]
        high_52 = indicators['high_52']
        low_52 = indicators['low_52']
        
        position_52 = (current_price - low_52) / (high_52 - low_52) * 100
        
        if position_52 > 80:
            score += 10  # Near highs (bullish)
        elif position_52 < 20:
            score -= 10  # Near lows (bearish)
        
        # Recent volatility (inverse relationship with sentiment)
        volatility = data['Close'].pct_change().rolling(window=20).std().iloc[-1]
        if volatility < 0.02:
            score += 10  # Low volatility (stable)
        elif volatility > 0.05:
            score -= 10  # High volatility (uncertain)
        
        return max(0, min(100, score))
    
    def _ml_predict(self, data: pd.DataFrame, indicators: Dict[str, Any]) -> Tuple[float, Optional[Dict[str, float]]]:
        """Chance (0-100) that the price is higher in HORIZON_DAYS days, and how well the model did on unseen days."""
        features = self._prepare_features(data, indicators)
        future_return = data['Close'].shift(-HORIZON_DAYS) / data['Close'] - 1
        known = features[future_return.reindex(features.index).notna()]  # the last days have no answer yet
        goes_up = (future_return[known.index] > 0).astype(int)

        split = int(len(known) * 0.8)
        if split < 100 or goes_up.iloc[:split - HORIZON_DAYS].nunique() < 2:
            return 50.0, None  # not enough history to learn from

        # Test on the newest 20% of days. The gap keeps training answers from reaching into the test days.
        train = slice(0, split - HORIZON_DAYS)
        test_answers = goes_up.iloc[split:]
        model = self._new_model().fit(known.iloc[train], goes_up.iloc[train])
        always = int(goes_up.iloc[train].mean() >= 0.5)  # a "model" that repeats the more common answer
        check = {
            'accuracy': round(float(model.score(known.iloc[split:], test_answers)) * 100, 1),
            'baseline': round(float((test_answers == always).mean()) * 100, 1),
            'days': len(test_answers),
        }

        # For the real prediction, learn from every day with a known answer.
        model = self._new_model().fit(known, goes_up)
        if len(model.classes_) < 2:
            return 50.0, check
        return float(model.predict_proba(features.iloc[-1:])[0][1]) * 100, check

    @staticmethod
    def _new_model() -> RandomForestClassifier:
        return RandomForestClassifier(n_estimators=100, min_samples_leaf=5, random_state=42)

    def _prepare_features(self, data: pd.DataFrame, indicators: Dict[str, Any]) -> pd.DataFrame:
        """One row per day, using only what was known on that day."""
        close, volume = data['Close'], data['Volume']
        features = pd.DataFrame({
            'price_change_1d': close.pct_change(1),
            'price_change_5d': close.pct_change(5),
            'price_change_20d': close.pct_change(20),
            'rsi': indicators['rsi'],
            'macd': indicators['macd']['macd'] / close,
            'macd_signal': indicators['macd']['signal'] / close,
            'stoch_k': indicators['stochastic']['k'],
            'stoch_d': indicators['stochastic']['d'],
            'volume_ratio': volume / indicators['volume_sma'],
            'volume_change': volume.pct_change(1),
            'price_sma20_ratio': close / indicators['sma_20'],
            'price_sma50_ratio': close / indicators['sma_50'],
            'price_sma200_ratio': close / indicators['sma_200'],
            'volatility': close.pct_change().rolling(window=20).std(),
        })
        return features.replace([np.inf, -np.inf], np.nan).dropna()

    def _generate_verdict(self, technical_score: float, momentum_score: float, 
                         volume_score: float, sentiment_score: float, 
                         ml_score: float, indicators: Dict[str, Any]) -> Tuple[Verdict, float]:
        """Generate trading verdict with confidence."""
        
        # Weighted overall score
        overall_score = (technical_score * 0.3 + momentum_score * 0.25 + 
                        volume_score * 0.2 + sentiment_score * 0.15 + 
                        ml_score * 0.1)
        
        # Generate verdict based on score
        if overall_score >= 85:
            verdict = Verdict.STRONG_BUY
            confidence = min(95, overall_score + 5)
        elif overall_score >= 70:
            verdict = Verdict.BUY
            confidence = min(85, overall_score + 10)
        elif overall_score >= 55:
            verdict = Verdict.HOLD
            confidence = 70
        elif overall_score >= 40:
            verdict = Verdict.SELL
            confidence = min(85, (100 - overall_score) + 10)
        else:
            verdict = Verdict.STRONG_SELL
            confidence = min(95, (100 - overall_score) + 5)
        
        return verdict, confidence
    
    def _calculate_targets(self, current_price: float, verdict: Verdict, 
                          indicators: Dict[str, Any], timeframe: str) -> Tuple[float, float]:
        """Calculate target price and stop loss based on verdict and indicators."""
        
        atr = indicators['atr'].iloc[-1]
        volatility = indicators.get('volatility', 0.02)
        
        if verdict in [Verdict.STRONG_BUY, Verdict.BUY]:
            # Bullish targets
            if timeframe == "1D":
                target = current_price + (atr * 1.5)
                stop_loss = current_price - (atr * 0.8)
            elif timeframe == "1W":
                target = current_price + (atr * 3)
                stop_loss = current_price - (atr * 1.5)
            else:  # 1M
                target = current_price + (atr * 5)
                stop_loss = current_price - (atr * 2)
        else:
            # Bearish targets
            if timeframe == "1D":
                target = current_price - (atr * 1.5)
                stop_loss = current_price + (atr * 0.8)
            elif timeframe == "1W":
                target = current_price - (atr * 3)
                stop_loss = current_price + (atr * 1.5)
            else:  # 1M
                target = current_price - (atr * 5)
                stop_loss = current_price + (atr * 2)
        
        return target, stop_loss
    
    def _identify_risk_factors(self, indicators: Dict[str, Any], data: pd.DataFrame) -> List[str]:
        """Identify potential risk factors."""
        risks = []
        
        current_rsi = indicators['rsi'].iloc[-1]
        current_price = indicators['current_price']
        volume_ratio = indicators['volume_ratio']
        
        if current_rsi > 80:
            risks.append("Extremely overbought conditions (RSI > 80)")
        elif current_rsi < 20:
            risks.append("Extremely oversold conditions (RSI < 20)")
        
        if volume_ratio < 0.5:
            risks.append("Low volume indicates lack of interest")
        
        if current_price > indicators['high_52'] * 0.95:
            risks.append("Trading near 52-week highs")
        elif current_price < indicators['low_52'] * 1.05:
            risks.append("Trading near 52-week lows")
        
        volatility = data['Close'].pct_change().rolling(window=20).std().iloc[-1]
        if volatility > 0.05:
            risks.append("High volatility increases risk")
        
        return risks
    
    def _identify_opportunities(self, indicators: Dict[str, Any], data: pd.DataFrame) -> List[str]:
        """Identify trading opportunities."""
        opportunities = []
        
        current_rsi = indicators['rsi'].iloc[-1]
        current_price = indicators['current_price']
        current_macd = indicators['macd']['macd'].iloc[-1]
        current_signal = indicators['macd']['signal'].iloc[-1]
        volume_ratio = indicators['volume_ratio']
        
        if 30 <= current_rsi <= 40 and volume_ratio > 1.5:
            opportunities.append("Oversold with increasing volume - potential reversal")
        
        if current_macd > current_signal and current_macd > 0:
            opportunities.append("MACD bullish crossover confirmed")
        
        if current_price > indicators['sma_20'].iloc[-1] and indicators['sma_20'].iloc[-1] > indicators['sma_50'].iloc[-1]:
            opportunities.append("Golden cross pattern - bullish trend")
        
        if volume_ratio > 2 and current_price > data['Close'].iloc[-2]:
            opportunities.append("High volume breakout pattern")
        
        if current_price < indicators['bollinger']['lower'].iloc[-1]:
            opportunities.append("Price at lower Bollinger Band - potential bounce")
        
        return opportunities


# Global prediction engine
prediction_engine = StockPredictionEngine()
