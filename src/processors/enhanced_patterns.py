"""Enhanced Pattern Recognition.

Advanced pattern detection for stock market analysis including:
- Consolidation patterns
- Breakout detection
- Reversal patterns
- Momentum patterns
"""

from typing import List

from .enhanced_config import AnalysisConfig  # noqa: TC001


class EnhancedPatternAnalyzer:
    """Advanced pattern recognition with configurable parameters."""

    def __init__(self, config: AnalysisConfig):
        """Initialize pattern analyzer with configuration."""
        self.config = config

    def detect_consolidation(self, high, low, volume, avg_volume):
        """Enhanced consolidation detection with configurable thresholds."""
        range_percent = (high - low) / low if low > 0 else 0
        volume_ratio = volume / avg_volume if avg_volume > 0 else 1

        is_tight_range = range_percent < self.config.consolidation_range_threshold
        is_low_volume = volume_ratio < self.config.consolidation_volume_ratio

        return is_tight_range and is_low_volume

    def detect_breakout_pattern(self, price, resistance, support, volume, avg_volume):
        """Enhanced breakout detection with momentum confirmation."""
        volume_ratio = volume / avg_volume if avg_volume > 0 else 1
        breakout_volume_met = volume_ratio > self.config.breakout_volume_multiplier

        resistance_breakout = price > resistance * 1.001  # 0.1% buffer
        support_breakdown = price < support * 0.999  # 0.1% buffer

        if resistance_breakout and breakout_volume_met:
            strength = min(3, int(volume_ratio))  # Scale 1-3
            return f"BREAKOUT_UP_L{strength}"
        elif support_breakdown and breakout_volume_met:
            strength = min(3, int(volume_ratio))
            return f"BREAKOUT_DOWN_L{strength}"
        return None

    def _detect_exhaustion_patterns(self, price_position, volume_exhaustion, vol_ratio):
        """Detect exhaustion reversal patterns.

        Args:
            price_position: Price position in daily range
            volume_exhaustion: Volume exhaustion metric
            vol_ratio: Volume ratio

        Returns:
            list: Detected exhaustion patterns
        """
        patterns = []
        if volume_exhaustion < 0.5 and vol_ratio > 2:
            if price_position > 0.95:
                patterns.append("BULLISH_EXHAUSTION")
            elif price_position < 0.05:
                patterns.append("BEARISH_EXHAUSTION")
        return patterns

    def _detect_divergence_patterns(self, vwap_div, vol_ratio):
        """Detect volume divergence patterns.

        Args:
            vwap_div: VWAP divergence
            vol_ratio: Volume ratio

        Returns:
            list: Detected divergence patterns
        """
        patterns = []
        if abs(vwap_div) > 0.02 and vol_ratio < 0.7:
            if vwap_div > 0:
                patterns.append("BULLISH_DIVERGENCE")
            else:
                patterns.append("BEARISH_DIVERGENCE")
        return patterns

    def detect_reversal_patterns(self, snapshot, momentum_data, volume_data):
        """Detect potential reversal patterns."""
        patterns: List[str] = []

        if not momentum_data or not volume_data:
            return patterns

        price_position = momentum_data.get("price_position", 0.5)
        volume_exhaustion = momentum_data.get("volume_exhaustion", 0)
        vol_ratio = volume_data.get("vol_ratio", 1)
        vwap_div = momentum_data.get("daily_vwap_divergence", 0)

        patterns.extend(
            self._detect_exhaustion_patterns(
                price_position, volume_exhaustion, vol_ratio
            )
        )
        patterns.extend(self._detect_divergence_patterns(vwap_div, vol_ratio))

        return patterns

    def detect_momentum_patterns(self, velocity_data, volume_data, volatility_data):
        """Advanced momentum pattern detection."""
        patterns: List[str] = []

        if not all([velocity_data, volume_data, volatility_data]):
            return patterns

        minute_vel = velocity_data.get("minute_velocity", 0)
        daily_vel = velocity_data.get("daily_velocity", 0)
        vol_ratio = volume_data.get("vol_ratio", 1)

        # Strong momentum with volume confirmation
        if abs(minute_vel) > self.config.strong_momentum_threshold:
            if vol_ratio > self.config.high_volume_threshold:
                direction = "BULLISH" if minute_vel > 0 else "BEARISH"

                if abs(minute_vel) > self.config.extreme_momentum_threshold:
                    patterns.append(f"EXTREME_{direction}_MOMENTUM")
                else:
                    patterns.append(f"STRONG_{direction}_MOMENTUM")

        # Acceleration patterns
        if abs(daily_vel - minute_vel) > 0.01:  # Acceleration detected
            if minute_vel > daily_vel > 0:
                patterns.append("BULLISH_ACCELERATION")
            elif minute_vel < daily_vel < 0:
                patterns.append("BEARISH_ACCELERATION")

        return patterns
