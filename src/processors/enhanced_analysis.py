"""
Enhanced Stock Analysis Module

Core stock analysis functionality including:
- Volatility analysis
- Volume pattern analysis
- Price velocity calculations
- Breakout potential detection
- Momentum exhaustion analysis
- Signal generation
"""

import logging

import numpy as np

from .enhanced_config import AnalysisConfig
from .enhanced_industry import IndustryAnalyzer
from .enhanced_patterns import EnhancedPatternAnalyzer


class EnhancedStockAnalyzer:
    """Enhanced stock analyzer with advanced pattern recognition and industry analysis"""

    def __init__(self, config: AnalysisConfig = None):
        self.config = config or AnalysisConfig()
        self.pattern_analyzer = EnhancedPatternAnalyzer(self.config)
        self.industry_analyzer = IndustryAnalyzer(self.config)

    def calculate_zscore(self, value, values):
        if not values or len(values) == 0:
            return 0
        mean = np.mean(values)
        std = np.std(values)
        if std == 0:
            return 0
        return (value - mean) / std

    def calculate_advanced_volatility(self, snapshot):
        """Enhanced volatility calculation with multiple metrics"""
        try:
            daily_high = float(snapshot.daily_bar.high or 0)
            daily_low = float(snapshot.daily_bar.low or 0)
            daily_open = float(snapshot.daily_bar.open or 0)
            daily_close = float(snapshot.daily_bar.close or 0)
            prev_close = float(snapshot.prev_daily_bar.close or 0)

            # True Range calculation
            true_range = max(
                daily_high - daily_low,
                abs(daily_high - prev_close),
                abs(daily_low - prev_close),
            )

            # Multiple volatility metrics
            atr_volatility = true_range / max(prev_close, 0.01) * 100
            intraday_volatility = (daily_high - daily_low) / max(daily_open, 0.01) * 100
            price_velocity = abs(daily_close - daily_open) / max(
                daily_high - daily_low, 0.01
            )

            # Gap analysis
            gap_percent = abs(daily_open - prev_close) / max(prev_close, 0.01) * 100

            # Volatility classification
            vol_class = "LOW"
            if atr_volatility > self.config.extreme_volatility_threshold:
                vol_class = "EXTREME"
            elif atr_volatility > self.config.high_volatility_threshold:
                vol_class = "HIGH"
            elif atr_volatility > 1.5:
                vol_class = "MODERATE"

            return {
                "volatility": atr_volatility,
                "intraday_volatility": intraday_volatility,
                "price_velocity": price_velocity,
                "gap_percent": gap_percent,
                "volatility_class": vol_class,
            }
        except Exception:
            return {
                "volatility": 0,
                "intraday_volatility": 0,
                "price_velocity": 0,
                "gap_percent": 0,
                "volatility_class": "LOW",
            }

    def _classify_volume(self, vol_ratio):
        """Classify volume level based on ratio.

        Args:
            vol_ratio: Volume ratio vs historical average

        Returns:
            str: Volume classification
        """
        if vol_ratio > self.config.extreme_volume_threshold:
            return "EXTREME"
        elif vol_ratio > self.config.high_volume_threshold:
            return "HIGH"
        elif vol_ratio < 0.5:
            return "LOW"
        return "NORMAL"

    def _prepare_historical_volumes(self, historical_volumes, daily_vol):
        """Prepare and validate historical volume data.

        Args:
            historical_volumes: Raw historical volumes
            daily_vol: Current daily volume

        Returns:
            list: Validated historical volumes
        """
        volumes = [v for v in historical_volumes if v > 0]
        if not volumes:
            volumes = [daily_vol]
        return volumes

    def analyze_volume_pattern(self, snapshot, historical_volumes, historical_trades):
        """Enhanced volume analysis with multiple metrics"""
        try:
            minute_vol = float(snapshot.minute_bar.volume or 0)
            daily_vol = float(snapshot.daily_bar.volume or 0)
            trades = int(snapshot.daily_bar.trades or 0)

            historical_volumes = self._prepare_historical_volumes(
                historical_volumes, daily_vol
            )

            # Enhanced volume metrics
            avg_minute_vol = max(daily_vol / 390, 1)
            vol_acceleration = minute_vol / avg_minute_vol

            # Z-scores and ratios
            trades_zscore = self.calculate_zscore(trades, historical_trades)
            avg_historical_volume = max(np.mean(historical_volumes), 1)

            vol_ratio = daily_vol / avg_historical_volume
            vol_zscore = self.calculate_zscore(daily_vol, historical_volumes)

            # Volume profile analysis
            avg_trade_size = daily_vol / max(trades, 1)
            volume_intensity = vol_ratio * vol_acceleration

            vol_class = self._classify_volume(vol_ratio)

            return {
                "vol_acceleration": vol_acceleration,
                "vol_ratio": vol_ratio,
                "trades": trades,
                "trades_zscore": trades_zscore,
                "volume_zscore": vol_zscore,
                "avg_trade_size": avg_trade_size,
                "volume_intensity": volume_intensity,
                "volume_class": vol_class,
            }
        except Exception:
            return {
                "vol_acceleration": 0,
                "vol_ratio": 0,
                "trades": 0,
                "trades_zscore": 0,
                "volume_zscore": 0,
                "avg_trade_size": 0,
                "volume_intensity": 0,
                "volume_class": "NORMAL",
            }

    def analyze_price_velocity(self, snapshot):
        """Enhanced price velocity analysis"""
        try:
            current_price = float(snapshot.latest_trade.price or 0)
            minute_vwap = float(snapshot.minute_bar.vwap or 0)
            daily_vwap = float(snapshot.daily_bar.vwap or 0)
            prev_vwap = float(snapshot.prev_daily_bar.vwap or 0)

            # Multiple velocity calculations
            minute_velocity = (current_price - minute_vwap) / max(minute_vwap, 0.01)
            daily_velocity = (current_price - daily_vwap) / max(daily_vwap, 0.01)
            multi_day_velocity = (current_price - prev_vwap) / max(prev_vwap, 0.01)

            # Momentum acceleration
            momentum_acceleration = minute_velocity - daily_velocity

            # Velocity classification
            max_velocity = max(abs(minute_velocity), abs(daily_velocity))
            velocity_class = "NEUTRAL"
            if max_velocity > self.config.extreme_momentum_threshold:
                velocity_class = "EXTREME"
            elif max_velocity > self.config.strong_momentum_threshold:
                velocity_class = "STRONG"
            elif max_velocity > 0.005:
                velocity_class = "MODERATE"

            return {
                "minute_velocity": minute_velocity,
                "daily_velocity": daily_velocity,
                "multi_day_velocity": multi_day_velocity,
                "momentum_acceleration": momentum_acceleration,
                "velocity_class": velocity_class,
            }
        except Exception:
            return {
                "minute_velocity": 0,
                "daily_velocity": 0,
                "multi_day_velocity": 0,
                "momentum_acceleration": 0,
                "velocity_class": "NEUTRAL",
            }

    def analyze_breakout_potential(self, snapshot):
        """Enhanced breakout analysis"""
        try:
            price = float(snapshot.latest_trade.price or 0)
            daily_high = float(snapshot.daily_bar.high or 0)
            daily_low = float(snapshot.daily_bar.low or 0)
            prev_high = float(snapshot.prev_daily_bar.high or 0)
            prev_low = float(snapshot.prev_daily_bar.low or 0)

            # Multiple timeframe resistance/support
            resistance = max(daily_high, prev_high)
            support = min(daily_low, prev_low)
            range_size = resistance - support

            # Distance calculations with percentage
            dist_to_resistance = (resistance - price) / max(price, 0.01)
            dist_to_support = (price - support) / max(price, 0.01)

            # Breakout proximity scoring
            resistance_proximity = 1 - min(dist_to_resistance / 0.02, 1)  # Within 2%
            support_proximity = 1 - min(dist_to_support / 0.02, 1)  # Within 2%

            # Trade activity analysis
            minute_trades = int(snapshot.minute_bar.trades or 0)
            daily_trades = int(snapshot.daily_bar.trades or 0)
            trade_acceleration = (
                minute_trades / max(daily_trades / 390, 1) if daily_trades else 0
            )

            return {
                "range_size": range_size,
                "dist_to_resistance": dist_to_resistance,
                "dist_to_support": dist_to_support,
                "resistance_proximity": resistance_proximity,
                "support_proximity": support_proximity,
                "trade_acceleration": trade_acceleration,
            }
        except Exception:
            return {
                "range_size": 0,
                "dist_to_resistance": 0,
                "dist_to_support": 0,
                "resistance_proximity": 0,
                "support_proximity": 0,
                "trade_acceleration": 0,
            }

    def _calculate_price_position(self, price, daily_high, daily_low):
        """Calculate price position within daily range.

        Args:
            price: Current price
            daily_high: Daily high
            daily_low: Daily low

        Returns:
            float: Price position (0 to 1)
        """
        if (daily_high - daily_low) > 0:
            return (price - daily_low) / (daily_high - daily_low)
        return 0.5

    def _calculate_vwap_divergences(self, price, minute_vwap, daily_vwap):
        """Calculate VWAP divergences.

        Args:
            price: Current price
            minute_vwap: Minute VWAP
            daily_vwap: Daily VWAP

        Returns:
            tuple: (minute_vwap_divergence, daily_vwap_divergence)
        """
        minute_div = (price - minute_vwap) / max(minute_vwap, 0.01)
        daily_div = (price - daily_vwap) / max(daily_vwap, 0.01)
        return minute_div, daily_div

    def _calculate_momentum_sustainability(self, volume_exhaustion, price_position):
        """Calculate momentum sustainability score.

        Args:
            volume_exhaustion: Volume exhaustion metric
            price_position: Price position in range

        Returns:
            float: Momentum sustainability score
        """
        sustainability = min(volume_exhaustion, 3.0) / 3.0
        if price_position > 0.9 or price_position < 0.1:
            sustainability *= 0.7
        return sustainability

    def analyze_momentum_exhaustion(self, snapshot):
        """Enhanced momentum exhaustion analysis"""
        try:
            price = float(snapshot.latest_trade.price or 0)
            minute_vwap = float(snapshot.minute_bar.vwap or 0)
            daily_vwap = float(snapshot.daily_bar.vwap or 0)
            daily_high = float(snapshot.daily_bar.high or 0)
            daily_low = float(snapshot.daily_bar.low or 0)

            price_position = self._calculate_price_position(
                price, daily_high, daily_low
            )

            minute_vwap_divergence, daily_vwap_divergence = (
                self._calculate_vwap_divergences(price, minute_vwap, daily_vwap)
            )

            # Volume exhaustion indicators
            minute_vol = float(snapshot.minute_bar.volume or 0)
            daily_vol = float(snapshot.daily_bar.volume or 0)
            expected_minute_vol = daily_vol / 390
            volume_exhaustion = minute_vol / max(expected_minute_vol, 1)

            momentum_sustainability = self._calculate_momentum_sustainability(
                volume_exhaustion, price_position
            )

            return {
                "price_position": price_position,
                "minute_vwap_divergence": minute_vwap_divergence,
                "daily_vwap_divergence": daily_vwap_divergence,
                "volume_exhaustion": volume_exhaustion,
                "momentum_sustainability": momentum_sustainability,
            }
        except Exception:
            return {
                "price_position": 0,
                "minute_vwap_divergence": 0,
                "daily_vwap_divergence": 0,
                "volume_exhaustion": 0,
                "momentum_sustainability": 0,
            }

    def _generate_position_signals(self, momentum_data, signals, signal_strength):
        """Generate position-based signals from momentum data.

        Args:
            momentum_data: Momentum analysis results
            signals: List to append signals to
            signal_strength: Current signal strength

        Returns:
            int: Updated signal strength
        """
        if not momentum_data:
            return signal_strength

        price_pos = momentum_data["price_position"]
        sustainability = momentum_data.get("momentum_sustainability", 0)

        if price_pos > 0.95 and sustainability < 0.3:
            signals.append("EXTREME_HIGH_EXHAUSTION")
            signal_strength -= 3
        elif price_pos < 0.05 and sustainability < 0.3:
            signals.append("EXTREME_LOW_EXHAUSTION")
            signal_strength += 3
        elif price_pos > 0.9:
            signals.append("NEAR_DAY_HIGH")
        elif price_pos < 0.1:
            signals.append("NEAR_DAY_LOW")

        return signal_strength

    def _generate_momentum_confirmed_signals(
        self, velocity_data, volume_data, signals, signal_strength, confidence_score
    ):
        """Generate volume-confirmed momentum signals.

        Args:
            velocity_data: Velocity analysis results
            volume_data: Volume analysis results
            signals: List to append signals to
            signal_strength: Current signal strength
            confidence_score: Current confidence score

        Returns:
            tuple: (updated signal_strength, updated confidence_score)
        """
        if not velocity_data or not volume_data:
            return signal_strength, confidence_score

        minute_vel = velocity_data["minute_velocity"]
        vol_class = volume_data.get("volume_class", "NORMAL")

        if abs(minute_vel) > self.config.strong_momentum_threshold:
            if vol_class in ["HIGH", "EXTREME"]:
                direction = "UPWARD" if minute_vel > 0 else "DOWNWARD"
                strength_multiplier = 3 if vol_class == "EXTREME" else 2
                signals.append(f"STRONG_{direction}_MOMENTUM_CONFIRMED")
                signal_strength += strength_multiplier * (1 if minute_vel > 0 else -1)
                confidence_score += 0.3

        return signal_strength, confidence_score

    def _generate_volatility_signals(
        self,
        volatility_data,
        volume_data,
        velocity_data,
        signals,
        signal_strength,
        confidence_score,
    ):
        """Generate volatility breakout signals.

        Args:
            volatility_data: Volatility analysis results
            volume_data: Volume analysis results
            velocity_data: Velocity analysis results
            signals: List to append signals to
            signal_strength: Current signal strength
            confidence_score: Current confidence score

        Returns:
            tuple: (updated signal_strength, updated confidence_score)
        """
        if not volatility_data or not volume_data:
            return signal_strength, confidence_score

        vol_class = volatility_data.get("volatility_class", "LOW")
        trades_zscore = volume_data.get("trades_zscore", 0)

        if (
            vol_class in ["HIGH", "EXTREME"]
            and abs(trades_zscore) > self.config.significant_zscore
        ):
            signals.append(f"{vol_class}_VOLATILITY_BREAKOUT")
            signal_strength += (
                abs(velocity_data["minute_velocity"] * 3) if velocity_data else 2
            )
            confidence_score += 0.4

        return signal_strength, confidence_score

    def _generate_pattern_signals(
        self, snapshot, volume_data, signals, signal_strength, confidence_score
    ):
        """Generate consolidation and breakout pattern signals.

        Args:
            snapshot: Market snapshot
            volume_data: Volume analysis results
            signals: List to append signals to
            signal_strength: Current signal strength
            confidence_score: Current confidence score

        Returns:
            tuple: (updated signal_strength, updated confidence_score)
        """
        price = float(snapshot.latest_trade.price or 0)
        daily_high = float(snapshot.daily_bar.high or 0)
        daily_low = float(snapshot.daily_bar.low or 0)
        daily_volume = float(snapshot.daily_bar.volume or 0)
        vol_ratio = volume_data.get("vol_ratio", 1)

        # Consolidation detection
        if self.pattern_analyzer.detect_consolidation(
            daily_high, daily_low, daily_volume, daily_volume
        ):
            signals.append("CONSOLIDATION")
            confidence_score += 0.2

        # Enhanced breakout detection
        avg_volume = daily_volume / max(vol_ratio, 0.1)
        pattern = self.pattern_analyzer.detect_breakout_pattern(
            price, daily_high, daily_low, daily_volume, avg_volume
        )
        if pattern:
            signals.append(pattern)
            strength_mod = 3 if "L3" in pattern else 2 if "L2" in pattern else 1
            signal_strength += strength_mod * (1 if "UP" in pattern else -1)
            confidence_score += 0.5

        return signal_strength, confidence_score

    def generate_enhanced_signals(
        self,
        snapshot,
        breakout_data,
        momentum_data,
        volume_data,
        velocity_data,
        volatility_data,
    ):
        """Enhanced signal generation with pattern recognition"""
        signals = []
        signal_strength = 0
        confidence_score = 0

        try:
            # Advanced pattern detection
            reversal_patterns = self.pattern_analyzer.detect_reversal_patterns(
                snapshot, momentum_data, volume_data
            )
            momentum_patterns = self.pattern_analyzer.detect_momentum_patterns(
                velocity_data, volume_data, volatility_data
            )

            signals.extend(reversal_patterns)
            signals.extend(momentum_patterns)

            # Generate various signal types
            signal_strength = self._generate_position_signals(
                momentum_data, signals, signal_strength
            )

            signal_strength, confidence_score = (
                self._generate_momentum_confirmed_signals(
                    velocity_data,
                    volume_data,
                    signals,
                    signal_strength,
                    confidence_score,
                )
            )

            signal_strength, confidence_score = self._generate_volatility_signals(
                volatility_data,
                volume_data,
                velocity_data,
                signals,
                signal_strength,
                confidence_score,
            )

            signal_strength, confidence_score = self._generate_pattern_signals(
                snapshot, volume_data, signals, signal_strength, confidence_score
            )

            # Normalize confidence score
            confidence_score = min(confidence_score, 1.0)

            return signals, signal_strength, confidence_score

        except Exception as e:
            logging.error(f"Error generating signals: {e}")
            return [], 0, 0
