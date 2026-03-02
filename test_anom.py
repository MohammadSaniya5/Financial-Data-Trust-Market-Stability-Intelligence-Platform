import pandas as pd
from data_stream.data_loader import load_market_data
from detection.anomaly_engine import AnomalyDetector
from attack.attack_engine import AttackEngine

# default AAPL 1d 1m
data = load_market_data("AAPL", "1d", "1m")

attacker = AttackEngine(attack_enabled=True, attack_step="30, 60", attack_multiplier="1.15, 1.15")
detector = AnomalyDetector(z_threshold=3.0)

anomalies = 0
for step, row in enumerate(data.to_dict('records')):
    tick = {"timestamp": row.get("Datetime", ""), "symbol": "AAPL", "price": row["Close"]}
    
    # attack
    tick = attacker.process_tick(tick)
    
    # detect
    tick = detector.process_tick(tick)
    
    if tick.get("anomaly"):
        anomalies += 1
        print(f"Anomaly at step {step+1}: z_score={tick.get('z_score')}")

print("Total anomalies:", anomalies)
