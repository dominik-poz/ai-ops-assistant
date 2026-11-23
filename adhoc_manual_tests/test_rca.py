from root_cause import analyze

query = f"""
Detected anomaly: HIGH_CPU

CPU: 98%
Memory: 62%
Load: 5.8
"""

print(analyze(query))