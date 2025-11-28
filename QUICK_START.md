# Quick Start: Leak Probability Migration

## What Changed?
✅ System now stores and displays **actual ML model probability** (0.0-1.0) instead of binary (0 or 1)
✅ Work orders show **percentage values** like 87.5%, 65.2%, etc.
✅ Sorting by probability now has **meaningful gradation**

## To Apply Changes - Run These Commands:

### 1. Migrate Database (2 minutes)
```powershell
cd "C:\Users\Jian Wen Lee\SUMNet\backend"
.\venv\Scripts\activate
python migrate_leak_probability.py
```

### 2. Restart Backend Server
Press `Ctrl+C` in the backend terminal, then:
```powershell
python app.py
```

### 3. (Optional) Re-inject Fresh Data
To see the probability percentages immediately:
```powershell
# Clear old data first (optional - in HANA Studio)
# DELETE FROM WORK_ORDERS;
# DELETE FROM ALERTS;
# DELETE FROM PREDICTIONS;
# DELETE FROM TELEMETRY;

# Inject new telemetry with probability values
python batch_inject_telemetry.py --batch-size 20 --interval 5
```

## What You'll See After Migration

### Before (Binary)
```
Work Order: W-ABC123
Priority: 🔴 High Priority
Leak Probability: 1 (Confirmed Leak)
```

### After (Percentage)
```
Work Order: W-ABC123
Priority: 🔴 High Priority | 87.5%
Leak Probability: 87.5% (High Risk)
```

### Low Priority Example
```
Work Order: W-XYZ789
Priority: ✓ Low Priority | 12.3%
Leak Probability: 12.3% (Low Risk)
```

## Thresholds
- **High Priority** (Red): Leak probability ≥ 50%
- **Low Priority** (Green): Leak probability < 50%

## Sorting
When sorted by "Leak Probability", work orders appear in descending order:
1. 95.2% probability
2. 87.5% probability
3. 72.1% probability
4. 45.0% probability
5. 12.3% probability

This proves the ML model's confidence levels are being properly captured and displayed!
