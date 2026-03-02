from detection.anomaly_engine import AnomalyDetector
from attack.attack_engine import AttackEngine

# 100 ticks of price 100 to avoid natural volatility triggering anomalies
data = [{"Datetime": f"T{i}", "Close": 100.0} for i in range(100)]

# attack at steps 30 and 60
attacker = AttackEngine(attack_enabled=True, attack_step="30, 60", attack_multiplier="1.15, 1.15")
detector = AnomalyDetector(z_threshold=3.0)

anomalies = 0
for step, row in enumerate(data):
    tick = {"timestamp": row.get("Datetime", ""), "symbol": "TEST", "price": row["Close"]}
    
    # attack
    tick = attacker.process_tick(tick)
    
    # detect
    tick = detector.process_tick(tick)
    
    if tick.get("anomaly"):
        anomalies += 1
        print(f"Anomaly at step {step+1}: z_score={tick.get('z_score')}")

print("Total anomalies:", anomalies)
