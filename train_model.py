import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, classification_report
import joblib
import json
import sys

# ============================================================
# 1. LOAD DATASET (Sesuai input)
# ============================================================
dataset_file = "data_clean.csv"
if len(sys.argv) > 1:
    dataset_file = sys.argv[1]

print("=" * 60)
print(f"1. Loading dataset: {dataset_file}...")
df = pd.read_csv(dataset_file, dtype=str, low_memory=False)
print(f"   Total data: {len(df)} baris")

# ============================================================
# 2. PENGURANGAN DATA (RANDOM SAMPLING) - SESUAI DOSEN
# ============================================================
TARGET_SIZE = 10000

if len(df) > TARGET_SIZE:
    df = df.sample(n=TARGET_SIZE, random_state=42)
    print(f"[INFO] Data dikurangi menjadi: {len(df)} baris (dari {TARGET_SIZE} baris awal)")
else:
    print(f"[INFO] Data tetap {len(df)} baris (tidak perlu dikurangi)")

# ============================================================
# 3. PILIH FITUR (AKURAT, TANPA probabilitas)
# ============================================================
FEATURE_COLS = [
    "url_len", "dom_len", "is_ip", "tld_len", "subdom_cnt",
    "letter_cnt", "digit_cnt", "special_cnt", "eq_cnt", "qm_cnt",
    "amp_cnt", "dot_cnt", "dash_cnt", "under_cnt", "letter_ratio",
    "digit_ratio", "spec_ratio", "is_https", "slash_cnt", "entropy",
    "path_len", "query_len"
]

# Hilangkan kolom yang tidak dibutuhkan (probabilitas, url, dom)
columns_to_drop = ['probabilitas', 'url', 'dom']
for col in columns_to_drop:
    if col in df.columns:
        df = df.drop(columns=[col])
        print(f"[INFO] Kolom '{col}' dihapus")

X = df[FEATURE_COLS].copy()

# ============================================================
# 4. KONVERSI LABEL KE ANGKA (0 = Legitimate, 1 = Phishing)
# ============================================================
if "label" in df.columns:
    y = df["label"].astype(str).str.strip().str.lower().map({
        "0": 0, "1": 1,
        "legitimate": 0, "phishing": 1,
        "false": 0, "true": 1,
        "no": 0, "yes": 1
    }).fillna(0).astype(int)
    print(f"   Distribusi label:\n{y.value_counts()}")
else:
    print("⚠️ Kolom label tidak ditemukan!")
    y = pd.Series([], dtype=int)

# ============================================================
# 5. SPLIT & SCALING
# ============================================================
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# ============================================================
# 6. TRAINING
# ============================================================
print("2. Training Random Forest...")
model = RandomForestClassifier(
    n_estimators=200, max_depth=20, min_samples_split=5,
    min_samples_leaf=2, class_weight="balanced",
    random_state=42, n_jobs=-1
)
model.fit(X_train_scaled, y_train)

# ============================================================
# 7. EVALUASI
# ============================================================
y_pred = model.predict(X_test_scaled)
acc = accuracy_score(y_test, y_pred)
prec = precision_score(y_test, y_pred)
rec = recall_score(y_test, y_pred)
f1 = f1_score(y_test, y_pred)
cm = confusion_matrix(y_test, y_pred)

# ============================================================
# 8. SIMPAN MODEL (DENGAN METRICS)
# ============================================================
importance_df = pd.DataFrame({
    "feature": FEATURE_COLS,
    "importance": model.feature_importances_
}).sort_values("importance", ascending=False)

artifact = {
    "model": model,
    "scaler": scaler,
    "feature_cols": FEATURE_COLS,
    "metrics": {
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1_score": f1,
        "confusion_matrix": cm.tolist(),
        "feature_importance": importance_df.to_dict(orient="records")
    }
}
joblib.dump(artifact, "model_rf.pkl")
print("3. Model tersimpan di: model_rf.pkl")

# Simpan metrics.json
with open("metrics.json", "w") as f:
    json.dump(artifact["metrics"], f, indent=2)
print("4. Metrics tersimpan di: metrics.json")