"""Regional failure-domain health monitoring and threshold-gated failover."""

from config.settings import ReliabilitySettings


class AllRegionsUnavailableError(RuntimeError):
    """Raised when both primary and secondary failure domains are down."""


class HealthService:
    """Tracks regional health streaks and shifts route when failures hit threshold."""

    def __init__(self, settings: ReliabilitySettings) -> None:
        self.settings = settings
        self.primary_healthy = True
        self.secondary_healthy = True
        self.primary_failure_streak = 0
        self.active_region = settings.primary_region
        self.failover_active = False

    def record_probe(self, *, region: str, healthy: bool) -> str:
        """Update regional health and trigger Route53-style failover if threshold met."""
        if region == "primary":
            self.primary_healthy = healthy
            if healthy:
                self.primary_failure_streak = 0
            else:
                self.primary_failure_streak += 1
                if self.primary_failure_streak >= self.settings.failover_threshold:
                    if not self.secondary_healthy:
                        raise AllRegionsUnavailableError("Both primary and secondary regions down")
                    self.active_region = self.settings.secondary_region
                    self.failover_active = True
        elif region == "secondary":
            self.secondary_healthy = healthy
            if not healthy and self.failover_active and not self.primary_healthy:
                raise AllRegionsUnavailableError("Both primary and secondary regions down")
        else:
            raise ValueError(f"Unknown region slot: {region}")

        if not self.primary_healthy and not self.secondary_healthy:
            raise AllRegionsUnavailableError("Both primary and secondary regions down")
        return self.active_region

    def failback_to_primary(self) -> str:
        """Switch traffic back to primary after health restoration."""
        self.primary_healthy = True
        self.primary_failure_streak = 0
        self.active_region = self.settings.primary_region
        self.failover_active = False
        return self.active_region
