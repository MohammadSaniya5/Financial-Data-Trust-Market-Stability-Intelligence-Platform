"""
Anomaly Detection Engine Module
Real-time statistical monitoring using Z-score deviation
"""

import numpy as np
from detection.anomaly_config import WINDOW_SIZE, Z_THRESHOLD


class AnomalyDetector:
    """
    Real-time anomaly detector using Z-score statistical analysis.
    Detects abnormal price deviations from recent history.
    """
    
    def __init__(self, z_threshold=Z_THRESHOLD):
        """Initialize anomaly detector with empty price window."""
        self.price_window = []
        self.z_threshold = z_threshold
        self.cooldown = 0
    
    def process_tick(self, tick):
        """
        Process market tick and detect anomalies.
        
        Args:
            tick: Market data dictionary with price
            
        Returns:
            Tick dictionary with anomaly flag and z-score added
        """
        price = tick["price"]
        
        anomaly = False
        z_score = 0
        
        # Only detect after collecting sufficient data
        if self.cooldown > 0:
            self.cooldown -= 1

        if len(self.price_window) >= min(3, WINDOW_SIZE):
            mean = np.mean(self.price_window)
            std = np.std(self.price_window)
            
            if std > 0:
                z_score = abs((price - mean) / std)
                
                if z_score > self.z_threshold and self.cooldown == 0:
                    anomaly = True
                    self.cooldown = 2 # prevent double counting next tick as it returns back to normal
                    print("⚠ ANOMALY DETECTED | Z =", round(z_score, 2))
        
        # Update rolling window
        if not anomaly:
            self.price_window.append(price)
        else:
            # Prevent the anomalous spike from skewing the rolling window
            self.price_window.append(mean)
        
        if len(self.price_window) > WINDOW_SIZE:
            self.price_window.pop(0)
        
        # Add detection results to tick
        tick["anomaly"] = anomaly
        tick["z_score"] = z_score
        
        return tick
