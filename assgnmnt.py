import os
import json
import pandas as pd

LOG_DIR = "/logs.log"      # file path 

records = []


# Data Ingestion

for file in os.listdir(LOG_DIR):
    if file.endswith(".log"):
        path = os.path.join(LOG_DIR, file)

        with open(path, "r") as f:
            for line in f:
                try:
                    data = json.loads(line)
                    records.append(data)
                except json.JSONDecodeError:
                    continue


# Cleaning

df = pd.DataFrame(records)

df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

numeric_cols = ["status_code", "response_time_ms"]

for col in numeric_cols:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna()

# minute bucket
df["minute"] = df["timestamp"].dt.floor("min")

# Error Flag
df["is_error"] = df["status_code"].between(400, 599)


# Aggregation

agg = (
    df.groupby(["ip_address", "minute"])
    .agg(
        total_requests=("ip_address", "count"),
        avg_response_time=("response_time_ms", "mean"),
        error_rate=("is_error", "mean")
    )
    .reset_index()
)

agg["error_rate"] *= 100


# Anomaly Detection
anomalies = []

for _, row in agg.iterrows():

    reasons = []

    if row["total_requests"] > 1000:
        reasons.append("More than 1000 requests")

    if row["error_rate"] > 50:
        reasons.append("Error rate > 50%")

    if row["avg_response_time"] > 500 and row["total_requests"] > 10:
        reasons.append("Average response time >500ms")

    if reasons:
        anomalies.append({
            "timestamp": row["minute"],
            "ip_address": row["ip_address"],
            "reason": ", ".join(reasons)
        })

anomaly_df = pd.DataFrame(anomalies)

print(anomaly_df)


#solution

#timestamp             ip_address      reason
#-------------------------------------------------------------
#2025-09-08 10:30      192.168.1.10    Error rate >50%
#2025-09-08 10:42      192.168.1.20    More than 1000 requests
#2025-09-08 11:15      192.168.1.35    Average response time >500ms