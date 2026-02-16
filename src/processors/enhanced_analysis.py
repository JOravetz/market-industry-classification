"""Enhanced Stock Analysis Module.

Core stock analysis functionality including:
- Volatility analysis
- Volume pattern analysis
- Price velocity calculations
- Breakout potential detection
- Momentum exhaustion analysis
- Signal generation
"""

import logging
from typing import Optional

import numpy as np

from .enhanced_config import AnalysisConfig
from .enhanced_industry import IndustryAnalyzer
from .enhanced_patterns import EnhancedPatternAnalyzer


class EnhancedStockAnalyzer:
    """Enhanced stock analyzer with advanced pattern recognition and industry analysis."""

    def __init__(self, config: Optional[AnalysisConfig] = None):
        """Initialize analyzer with optional configuration."""
        self.config = config or AnalysisConfig()
        self.pattern_analyzer = EnhancedPatternAnalyzer(self.config)
        self.industry_analyzer = IndustryAnalyzer(self.config)

    def calculate_zscore(self, value, values):
        """Calculate z-score of a value against a list of values."""
        if not values or len(values) == 0:
            return 0
        mean = np.mean(values)
        std = np.std(values)
        if std == 0:
            return 0
        return (value - mean) / std

    def _calculate_true_range(self, daily_high, daily_low, prev_close):
        """Calculate True Range for volatility analysis.

        Args:
            daily_high: Daily high price
            daily_low: Daily low price
            prev_close: Previous close price

        Returns:
            float: True Range value
        """
        return max(
            daily_high - daily_low,
            abs(daily_high - prev_close),
            abs(daily_low - prev_close),
        )

    def _calculate_volatility_metrics(
        self, true_range, prev_close, daily_high, daily_low, daily_open, daily_close
    ):
        """Calculate multiple volatility metrics.

        Args:
            true_range: True Range value
            prev_close: Previous close price
            daily_high: Daily high price
            daily_low: Daily low price
            daily_open: Daily open price
            daily_close: Daily close price

        Returns:
            tuple: (atr_volatility, intraday_volatility, price_velocity, gap_percent)
        """
        atr_volatility = true_range / max(prev_close, 0.01) * 100
        intraday_volatility = (daily_high - daily_low) / max(daily_open, 0.01) * 100
        price_velocity = abs(daily_close - daily_open) / max(
            daily_high - daily_low, 0.01
        )
        gap_percent = abs(daily_open - prev_close) / max(prev_close, 0.01) * 100
        return atr_volatility, intraday_volatility, price_velocity, gap_percent

    def _classify_volatility(self, atr_volatility):
        """Classify volatility level.

        Args:
            atr_volatility: ATR volatility percentage

        Returns:
            str: Volatility classification
        """
        if atr_volatility > self.config.extreme_volatility_threshold:
            return "EXTREME"
        elif atr_volatility > self.config.high_volatility_threshold:
            return "HIGH"
        elif atr_volatility > 1.5:
            return "MODERATE"
        return "LOW"

    def _extract_volatility_prices(self, snapshot):
        """Extract price values for volatility analysis.

        Args:
            snapshot: Market snapshot

        Returns:
            tuple: (daily_high, daily_low, daily_open, daily_close, prev_close)
        """
        return (
            float(snapshot.daily_bar.high or 0),
            float(snapshot.daily_bar.low or 0),
            float(snapshot.daily_bar.open or 0),
            float(snapshot.daily_bar.close or 0),
            float(snapshot.prev_daily_bar.close or 0),
        )

    def _create_volatility_result(
        self,
        atr_volatility,
        intraday_volatility,
        price_velocity,
        gap_percent,
        vol_class,
    ):
        """Create volatility analysis result dictionary.

        Args:
            atr_volatility: ATR volatility percentage
            intraday_volatility: Intraday volatility percentage
            price_velocity: Price velocity metric
            gap_percent: Gap percentage
            vol_class: Volatility classification

        Returns:
            dict: Volatility analysis results
        """
        return {
            "volatility": atr_volatility,
            "intraday_volatility": intraday_volatility,
            "price_velocity": price_velocity,
            "gap_percent": gap_percent,
            "volatility_class": vol_class,
        }

    def calculate_advanced_volatility(self, snapshot):
        """Enhanced volatility calculation with multiple metrics."""
        try:
            (
                daily_high,
                daily_low,
                daily_open,
                daily_close,
                prev_close,
            ) = self._extract_volatility_prices(snapshot)

            true_range = self._calculate_true_range(daily_high, daily_low, prev_close)

            (
                atr_volatility,
                intraday_volatility,
                price_velocity,
                gap_percent,
            ) = self._calculate_volatility_metrics(
                true_range,
                prev_close,
                daily_high,
                daily_low,
                daily_open,
                daily_close,
            )

            vol_class = self._classify_volatility(atr_volatility)

            return self._create_volatility_result(
                atr_volatility,
                intraday_volatility,
                price_velocity,
                gap_percent,
                vol_class,
            )
        except Exception:
            return self._create_volatility_result(0, 0, 0, 0, "LOW")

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
        """Enhanced volume analysis with multiple metrics."""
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

    def _calculate_velocity_values(
        self, current_price, minute_vwap, daily_vwap, prev_vwap
    ):
        """Calculate velocity values across timeframes.

        Args:
            current_price: Current price
            minute_vwap: Minute VWAP
            daily_vwap: Daily VWAP
            prev_vwap: Previous day VWAP

        Returns:
            tuple: (minute_velocity, daily_velocity, multi_day_velocity)
        """
        minute_velocity = (current_price - minute_vwap) / max(minute_vwap, 0.01)
        daily_velocity = (current_price - daily_vwap) / max(daily_vwap, 0.01)
        multi_day_velocity = (current_price - prev_vwap) / max(prev_vwap, 0.01)
        return minute_velocity, daily_velocity, multi_day_velocity

    def _classify_velocity(self, minute_velocity, daily_velocity):
        """Classify velocity level.

        Args:
            minute_velocity: Minute velocity
            daily_velocity: Daily velocity

        Returns:
            str: Velocity classification
        """
        max_velocity = max(abs(minute_velocity), abs(daily_velocity))
        if max_velocity > self.config.extreme_momentum_threshold:
            return "EXTREME"
        elif max_velocity > self.config.strong_momentum_threshold:
            return "STRONG"
        elif max_velocity > 0.005:
            return "MODERATE"
        return "NEUTRAL"

    def _extract_velocity_vwaps(self, snapshot):
        """Extract VWAP values for velocity analysis.

        Args:
            snapshot: Market snapshot

        Returns:
            tuple: (current_price, minute_vwap, daily_vwap, prev_vwap)
        """
        return (
            float(snapshot.latest_trade.price or 0),
            float(snapshot.minute_bar.vwap or 0),
            float(snapshot.daily_bar.vwap or 0),
            float(snapshot.prev_daily_bar.vwap or 0),
        )

    def _create_velocity_result(
        self,
        minute_velocity,
        daily_velocity,
        multi_day_velocity,
        momentum_acceleration,
        velocity_class,
    ):
        """Create velocity analysis result dictionary.

        Args:
            minute_velocity: Minute velocity
            daily_velocity: Daily velocity
            multi_day_velocity: Multi-day velocity
            momentum_acceleration: Momentum acceleration
            velocity_class: Velocity classification

        Returns:
            dict: Velocity analysis results
        """
        return {
            "minute_velocity": minute_velocity,
            "daily_velocity": daily_velocity,
            "multi_day_velocity": multi_day_velocity,
            "momentum_acceleration": momentum_acceleration,
            "velocity_class": velocity_class,
        }

    def analyze_price_velocity(self, snapshot):
        """Enhanced price velocity analysis."""
        try:
            (
                current_price,
                minute_vwap,
                daily_vwap,
                prev_vwap,
            ) = self._extract_velocity_vwaps(snapshot)

            (
                minute_velocity,
                daily_velocity,
                multi_day_velocity,
            ) = self._calculate_velocity_values(
                current_price, minute_vwap, daily_vwap, prev_vwap
            )

            momentum_acceleration = minute_velocity - daily_velocity
            velocity_class = self._classify_velocity(minute_velocity, daily_velocity)

            return self._create_velocity_result(
                minute_velocity,
                daily_velocity,
                multi_day_velocity,
                momentum_acceleration,
                velocity_class,
            )
        except Exception:
            return self._create_velocity_result(0, 0, 0, 0, "NEUTRAL")

    def _calculate_resistance_support(self, daily_high, daily_low, prev_high, prev_low):
        """Calculate resistance and support levels.

        Args:
            daily_high: Current daily high
            daily_low: Current daily low
            prev_high: Previous daily high
            prev_low: Previous daily low

        Returns:
            tuple: (resistance, support, range_size)
        """
        resistance = max(daily_high, prev_high)
        support = min(daily_low, prev_low)
        range_size = resistance - support
        return resistance, support, range_size

    def _calculate_breakout_distances(self, price, resistance, support):
        """Calculate distances to resistance and support.

        Args:
            price: Current price
            resistance: Resistance level
            support: Support level

        Returns:
            tuple: (dist_to_resistance, dist_to_support)
        """
        dist_to_resistance = (resistance - price) / max(price, 0.01)
        dist_to_support = (price - support) / max(price, 0.01)
        return dist_to_resistance, dist_to_support

    def _calculate_proximity_scores(self, dist_to_resistance, dist_to_support):
        """Calculate proximity scores for resistance and support.

        Args:
            dist_to_resistance: Distance to resistance
            dist_to_support: Distance to support

        Returns:
            tuple: (resistance_proximity, support_proximity)
        """
        resistance_proximity = 1 - min(dist_to_resistance / 0.02, 1)
        support_proximity = 1 - min(dist_to_support / 0.02, 1)
        return resistance_proximity, support_proximity

    def _calculate_trade_acceleration(self, minute_trades, daily_trades):
        """Calculate trade activity acceleration.

        Args:
            minute_trades: Current minute trades
            daily_trades: Daily trades

        Returns:
            float: Trade acceleration factor
        """
        if daily_trades:
            return minute_trades / max(daily_trades / 390, 1)
        return 0

    def _extract_breakout_prices(self, snapshot):
        """Extract price values for breakout analysis.

        Args:
            snapshot: Market snapshot

        Returns:
            tuple: (price, daily_high, daily_low, prev_high, prev_low)
        """
        return (
            float(snapshot.latest_trade.price or 0),
            float(snapshot.daily_bar.high or 0),
            float(snapshot.daily_bar.low or 0),
            float(snapshot.prev_daily_bar.high or 0),
            float(snapshot.prev_daily_bar.low or 0),
        )

    def _create_breakout_result(
        self,
        range_size,
        dist_to_resistance,
        dist_to_support,
        resistance_proximity,
        support_proximity,
        trade_acceleration,
    ):
        """Create breakout analysis result dictionary.

        Args:
            range_size: Trading range size
            dist_to_resistance: Distance to resistance
            dist_to_support: Distance to support
            resistance_proximity: Resistance proximity score
            support_proximity: Support proximity score
            trade_acceleration: Trade acceleration factor

        Returns:
            dict: Breakout analysis results
        """
        return {
            "range_size": range_size,
            "dist_to_resistance": dist_to_resistance,
            "dist_to_support": dist_to_support,
            "resistance_proximity": resistance_proximity,
            "support_proximity": support_proximity,
            "trade_acceleration": trade_acceleration,
        }

    def analyze_breakout_potential(self, snapshot):
        """Enhanced breakout analysis."""
        try:
            (
                price,
                daily_high,
                daily_low,
                prev_high,
                prev_low,
            ) = self._extract_breakout_prices(snapshot)

            resistance, support, range_size = self._calculate_resistance_support(
                daily_high, daily_low, prev_high, prev_low
            )

            dist_to_resistance, dist_to_support = self._calculate_breakout_distances(
                price, resistance, support
            )

            resistance_proximity, support_proximity = self._calculate_proximity_scores(
                dist_to_resistance, dist_to_support
            )

            minute_trades = int(snapshot.minute_bar.trades or 0)
            daily_trades = int(snapshot.daily_bar.trades or 0)
            trade_acceleration = self._calculate_trade_acceleration(
                minute_trades, daily_trades
            )

            return self._create_breakout_result(
                range_size,
                dist_to_resistance,
                dist_to_support,
                resistance_proximity,
                support_proximity,
                trade_acceleration,
            )
        except Exception:
            return self._create_breakout_result(0, 0, 0, 0, 0, 0)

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

    def _calculate_volume_exhaustion(self, minute_vol, daily_vol):
        """Calculate volume exhaustion metric.

        Args:
            minute_vol: Current minute volume
            daily_vol: Daily volume

        Returns:
            float: Volume exhaustion ratio
        """
        expected_minute_vol = daily_vol / 390
        return minute_vol / max(expected_minute_vol, 1)

    def _extract_momentum_prices(self, snapshot):
        """Extract price values for momentum analysis.

        Args:
            snapshot: Market snapshot

        Returns:
            tuple: (price, minute_vwap, daily_vwap, daily_high, daily_low)
        """
        return (
            float(snapshot.latest_trade.price or 0),
            float(snapshot.minute_bar.vwap or 0),
            float(snapshot.daily_bar.vwap or 0),
            float(snapshot.daily_bar.high or 0),
            float(snapshot.daily_bar.low or 0),
        )

    def _create_momentum_result(
        self,
        price_position,
        minute_vwap_divergence,
        daily_vwap_divergence,
        volume_exhaustion,
        momentum_sustainability,
    ):
        """Create momentum exhaustion result dictionary.

        Args:
            price_position: Price position in range
            minute_vwap_divergence: Minute VWAP divergence
            daily_vwap_divergence: Daily VWAP divergence
            volume_exhaustion: Volume exhaustion metric
            momentum_sustainability: Momentum sustainability score

        Returns:
            dict: Momentum exhaustion results
        """
        return {
            "price_position": price_position,
            "minute_vwap_divergence": minute_vwap_divergence,
            "daily_vwap_divergence": daily_vwap_divergence,
            "volume_exhaustion": volume_exhaustion,
            "momentum_sustainability": momentum_sustainability,
        }

    def analyze_momentum_exhaustion(self, snapshot):
        """Enhanced momentum exhaustion analysis."""
        try:
            (
                price,
                minute_vwap,
                daily_vwap,
                daily_high,
                daily_low,
            ) = self._extract_momentum_prices(snapshot)

            price_position = self._calculate_price_position(
                price, daily_high, daily_low
            )

            (
                minute_vwap_divergence,
                daily_vwap_divergence,
            ) = self._calculate_vwap_divergences(price, minute_vwap, daily_vwap)

            minute_vol = float(snapshot.minute_bar.volume or 0)
            daily_vol = float(snapshot.daily_bar.volume or 0)
            volume_exhaustion = self._calculate_volume_exhaustion(minute_vol, daily_vol)

            momentum_sustainability = self._calculate_momentum_sustainability(
                volume_exhaustion, price_position
            )

            return self._create_momentum_result(
                price_position,
                minute_vwap_divergence,
                daily_vwap_divergence,
                volume_exhaustion,
                momentum_sustainability,
            )
        except Exception:
            return self._create_momentum_result(0, 0, 0, 0, 0)

    def _check_extreme_exhaustion(self, price_pos, sustainability, signals):
        """Check for extreme exhaustion conditions.

        Args:
            price_pos: Price position in range
            sustainability: Momentum sustainability
            signals: List to append signals to

        Returns:
            int: Signal strength adjustment
        """
        if price_pos > 0.95 and sustainability < 0.3:
            signals.append("EXTREME_HIGH_EXHAUSTION")
            return -3
        elif price_pos < 0.05 and sustainability < 0.3:
            signals.append("EXTREME_LOW_EXHAUSTION")
            return 3
        return 0

    def _check_near_extremes(self, price_pos, signals):
        """Check for near-extreme positions.

        Args:
            price_pos: Price position in range
            signals: List to append signals to
        """
        if price_pos > 0.9:
            signals.append("NEAR_DAY_HIGH")
        elif price_pos < 0.1:
            signals.append("NEAR_DAY_LOW")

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

        strength_adj = self._check_extreme_exhaustion(
            price_pos, sustainability, signals
        )
        signal_strength += strength_adj

        self._check_near_extremes(price_pos, signals)

        return signal_strength

    def _calculate_momentum_adjustments(self, minute_vel, vol_class):
        """Calculate strength and confidence adjustments for momentum.

        Args:
            minute_vel: Minute velocity
            vol_class: Volume classification

        Returns:
            tuple: (direction, strength_multiplier)
        """
        direction = "UPWARD" if minute_vel > 0 else "DOWNWARD"
        strength_multiplier = 3 if vol_class == "EXTREME" else 2
        return direction, strength_multiplier

    def _check_strong_momentum_with_volume(
        self, minute_vel, vol_class, signals, signal_strength, confidence_score
    ):
        """Check for strong momentum confirmed by volume.

        Args:
            minute_vel: Minute velocity
            vol_class: Volume classification
            signals: List to append signals to
            signal_strength: Current signal strength
            confidence_score: Current confidence score

        Returns:
            tuple: (strength_adjustment, confidence_adjustment)
        """
        if abs(minute_vel) <= self.config.strong_momentum_threshold:
            return 0, 0

        if vol_class not in ["HIGH", "EXTREME"]:
            return 0, 0

        direction, strength_multiplier = self._calculate_momentum_adjustments(
            minute_vel, vol_class
        )
        signals.append(f"STRONG_{direction}_MOMENTUM_CONFIRMED")

        strength_adj = strength_multiplier * (1 if minute_vel > 0 else -1)
        confidence_adj = 0.3

        return strength_adj, confidence_adj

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

        strength_adj, confidence_adj = self._check_strong_momentum_with_volume(
            minute_vel, vol_class, signals, signal_strength, confidence_score
        )

        signal_strength += strength_adj
        confidence_score += confidence_adj

        return signal_strength, confidence_score

    def _check_volatility_breakout(
        self, vol_class, trades_zscore, velocity_data, signals
    ):
        """Check for volatility breakout conditions.

        Args:
            vol_class: Volatility classification
            trades_zscore: Trades z-score
            velocity_data: Velocity analysis results
            signals: List to append signals to

        Returns:
            tuple: (strength_adjustment, confidence_adjustment)
        """
        if vol_class not in ["HIGH", "EXTREME"]:
            return 0, 0

        if abs(trades_zscore) <= self.config.significant_zscore:
            return 0, 0

        signals.append(f"{vol_class}_VOLATILITY_BREAKOUT")
        strength_adj = abs(velocity_data["minute_velocity"] * 3) if velocity_data else 2
        confidence_adj = 0.4

        return strength_adj, confidence_adj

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

        strength_adj, confidence_adj = self._check_volatility_breakout(
            vol_class, trades_zscore, velocity_data, signals
        )

        signal_strength += strength_adj
        confidence_score += confidence_adj

        return signal_strength, confidence_score

    def _check_consolidation_pattern(
        self, daily_high, daily_low, daily_volume, signals, confidence_score
    ):
        """Check for consolidation pattern.

        Args:
            daily_high: Daily high
            daily_low: Daily low
            daily_volume: Daily volume
            signals: List to append signals to
            confidence_score: Current confidence score

        Returns:
            float: Confidence adjustment
        """
        if self.pattern_analyzer.detect_consolidation(
            daily_high, daily_low, daily_volume, daily_volume
        ):
            signals.append("CONSOLIDATION")
            return 0.2
        return 0

    def _check_breakout_pattern(
        self, price, daily_high, daily_low, daily_volume, vol_ratio, signals
    ):
        """Check for breakout pattern.

        Args:
            price: Current price
            daily_high: Daily high
            daily_low: Daily low
            daily_volume: Daily volume
            vol_ratio: Volume ratio
            signals: List to append signals to

        Returns:
            tuple: (strength_adjustment, confidence_adjustment)
        """
        avg_volume = daily_volume / max(vol_ratio, 0.1)
        pattern = self.pattern_analyzer.detect_breakout_pattern(
            price, daily_high, daily_low, daily_volume, avg_volume
        )
        if not pattern:
            return 0, 0

        signals.append(pattern)
        strength_mod = 3 if "L3" in pattern else 2 if "L2" in pattern else 1
        strength_adj = strength_mod * (1 if "UP" in pattern else -1)
        confidence_adj = 0.5

        return strength_adj, confidence_adj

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

        confidence_adj = self._check_consolidation_pattern(
            daily_high, daily_low, daily_volume, signals, confidence_score
        )
        confidence_score += confidence_adj

        strength_adj, confidence_adj = self._check_breakout_pattern(
            price, daily_high, daily_low, daily_volume, vol_ratio, signals
        )
        signal_strength += strength_adj
        confidence_score += confidence_adj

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
        """Enhanced signal generation with pattern recognition."""
        signals = []
        signal_strength = 0
        confidence_score: float = 0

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

            (
                signal_strength,
                confidence_score,
            ) = self._generate_momentum_confirmed_signals(
                velocity_data,
                volume_data,
                signals,
                signal_strength,
                confidence_score,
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
