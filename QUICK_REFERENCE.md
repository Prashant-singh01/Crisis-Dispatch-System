# 🚨 Crisis Dispatch Dashboard - Quick Reference Card

## ⚡ Quick Start (30 seconds)

```bash
cd c:\Users\HP\crisis_dispatch_system
streamlit run streamlit_app.py
# Opens at http://localhost:8501
```

### Then:
1. **Sidebar:** Select "India" (country)
2. **Sidebar:** Click [Run live crisis monitor]
3. **Wait:** 20-40 seconds for results
4. **Browse:** Click any [Crisis 1] [Crisis 2] ... tab
5. **Dispatch:** Click [📤 Send Dispatch Alert]

---

## 📍 Sidebar Controls

| Control | Purpose | Example |
|---------|---------|---------|
| **Country scope** | Select country | India, USA, UK, etc. |
| **Search country** | Restrict search to that country | ✓ Checked |
| **Crisis focus** | Disaster type | Flood, Fire, Earthquake |
| **Focus area** | City/region (optional) | Dehradun, Mumbai |
| **Keywords** | Extra search terms | Leave blank or add custom |
| **Report cap** | Max signals to fetch | 6-12 (good balance) |
| **Seed** | Random seed for consistency | 7 (default) |
| **Emergency Services** | Select service for numbers | Police, Fire, Ambulance, etc. |

---

## 🗂️ Main Dashboard Areas

### Top-Right
- **[Dispatch Resources]** - Edit resources.json in sidebar

### Left Panel (Sidebar)
```
Scenario Controls
├─ Country scope dropdown
├─ Search checkbox
├─ Crisis/region/keywords/seed inputs
├─ [Run button]
├─ Emergency Services dropdown + details
└─ Stack info
```

### Right Panel (Main Area)
```
Live Preview Results
├─ 4-metric cards (Discovery, Crises, Reports, Services)
├─ Map with all crisis locations
├─ Crisis tabs [1] [2] [3] ... [12]
│  └─ Each tab shows full details + resources + services
├─ Crisis Summary Grid (all at once)
└─ Crisis Stream + Resource tables
```

---

## 📊 Each Crisis Tab Shows

```
Crisis N - Location - Incident Type
🚨 Severity: HIGH/MEDIUM/LOW

📈 Metrics:
  Reports: 8    Sources: 3    Confidence: 92%

📝 Summary:
  [Full incident description]

📍 Details:
  Source mix: google_news, ndma
  Type: Flood
  Location: Dehradun, Uttarakhand
  People affected: 200
  Coordinates: 30.3256°N, 78.0437°E
  Timestamp: 2026-06-01 10:15 UTC
  Medical: Yes ⚠️

🔗 Proof Links:
  [Proof 1] [Proof 2] [Proof 3]

🚑 Resources:
  Required: Rescue Boat, Ambulance, Water Tanker, Medical Team
  ✅ All available OR ⚠️ Shortages: [list]
  
  Allocated:
  Resource      │ Location    │ Distance
  Rescue Boat   │ Rishikesh   │ 45.3 km
  Ambulance     │ Dehradun    │ 5.1 km
  Water Tanker  │ Haridwar    │ 52.0 km
  Medical Team  │ Dehradun    │ 3.2 km

📞 Emergency Services (India):
  Service     │ #   │ Purpose
  Police      │ 100 │ Crowd control
  Fire        │ 101 │ Rescue
  Ambulance   │ 108 │ Medical
  Emergency   │ 112 │ Unified

[📤 Send Dispatch Alert]  ← Click to dispatch
✅ Dispatch alert sent for Dehradun!
```

---

## 🌍 Emergency Numbers by Country

### India 🇮🇳
```
100  - Police (security, crowd control)
101  - Fire Brigade (rescue, fire suppression)
102  - Maternal & child ambulance
108  - Ambulance (medical evacuation)
112  - National Emergency (unified response)
181  - Women Helpline
1098 - Child Helpline
```

### United States 🇺🇸
```
911  - Police, Fire, Ambulance (all)
```

### United Kingdom 🇬🇧
```
999  - Police, Fire, Ambulance (all)
```

### Europe 🇪🇺
```
112  - Police, Fire, Ambulance (all)
```

---

## 🎯 Typical Workflow

### Flood Response (India)
```
1. Select Country: India
2. Crisis Focus: Flood
3. Area: Dehradun (optional)
4. Run search
5. See 12 crises in tabs
6. Click Crisis 1 (Dehradun flood)
7. View resources needed
8. Confirm rescue boat, ambulance, medical team available
9. Click "Send Dispatch Alert"
10. Repeat for Crisis 2, 3, etc.
```

### Fire Response (USA)
```
1. Select Country: United States
2. Crisis Focus: Wildfire
3. Area: California
4. Run search
5. See crises in tabs
6. Click Crisis tabs, check fire tenders available
7. Contact 911 (fire department)
8. Dispatch resources per tab
```

---

## ⚠️ Severity Legend

| Level | Color | Meaning | Action |
|-------|-------|---------|--------|
| 🔴 HIGH | Red | Immediate threat | Dispatch NOW |
| 🟠 MEDIUM | Orange | Urgent | Dispatch soon |
| 🟢 LOW | Green | Monitor | Follow up |

---

## 💾 Resource Management

Click **[Dispatch Resources]** button (top-right):

### View/Edit Resources
```json
[
  {
    "resource_id": "AMB001",
    "type": "Ambulance",
    "location": "Dehradun",
    "available": true
  },
  {
    "resource_id": "BOAT001",
    "type": "Rescue Boat",
    "location": "Rishikesh",
    "available": true
  }
]
```

### Save Changes
Click **[Save resources]** to persist edits

---

## 🔍 Data Sources

- **NDMA** - India's National Disaster Management
- **Google News** - Global crisis news (rate limited)
- **GDACS** - Global Disaster Alert System
- **GDELT** - News articles and event detection
- **Optional:** ReliefWeb (needs RELIEFWEB_APPNAME env var)

---

## ⏱️ Timing

| Operation | Time |
|-----------|------|
| Search live feeds | 20-40 sec |
| Display tabs | <1 sec |
| Load single crisis tab | 1-3 sec |
| Allocate resources | ~2 sec |
| Get emergency services | <1 sec |
| Send dispatch alert | <1 sec |

---

## 🐛 Troubleshooting

| Problem | Solution |
|---------|----------|
| No crises found | Try broader region or different disaster type |
| No resources allocated | Check resource locations are valid |
| Emergency services not showing | Verify country selection |
| Map is blank | Check incidents have coordinates |
| App won't start | Check Ollama running (port 11434) |
| Crashes on run | Check Python 3.10+ installed |

---

## 📚 Documentation Files

- **README.md** - Original project docs
- **IMPROVEMENTS.md** - What changed
- **DASHBOARD_LAYOUT.md** - Visual layout
- **USAGE_GUIDE.md** - Detailed how-to
- **IMPLEMENTATION_SUMMARY.md** - Full technical details
- **This file** - Quick reference

---

## ✨ Key Features

✅ **12+ Crisis Tabs** - See all crises at once  
✅ **Country Scoping** - Search specific countries  
✅ **Emergency Numbers** - Country-specific phone numbers  
✅ **Per-Crisis Resources** - Allocate resources to each crisis  
✅ **Per-Crisis Dispatch** - Send help individually  
✅ **Summary Grid** - Quick view of all crises  
✅ **Resource Editor** - Manage resources in UI  
✅ **Map Display** - Visual location overview  
✅ **Proof Links** - Evidence for each crisis  

---

## 🚀 Next Steps

1. Run the app (see Quick Start above)
2. Select a country and run search
3. Browse crisis tabs
4. Send dispatch alerts
5. Monitor response
6. Refresh for updates

---

## 📞 Support

For detailed help:
- See **USAGE_GUIDE.md** for step-by-step examples
- See **DASHBOARD_LAYOUT.md** for layout details
- See **IMPROVEMENTS.md** for technical details
- Check app logs in terminal

---

**Version:** 1.0.0  
**Status:** ✅ Production Ready  
**Last Updated:** 2026-06-01  

**Happy Dispatching! 🚨**
