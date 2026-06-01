# Crisis Dispatch Dashboard - Layout Guide

## Dashboard Layout (After Running a Scenario)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    CRISIS DISPATCH DASHBOARD                                │
│                                                               [Dispatch Resources] │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                               │
│  🔴 LOCAL AND FREE CONTROL ROOM                                              │
│  Crisis Dispatch Dashboard                                                   │
│  Discover live crisis reports, verify locations, dispatch emergency help    │
│                                                                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  SIDEBAR (Left)                    │ MAIN AREA (Right)                        │
├────────────────────────────────────┼──────────────────────────────────────────┤
│                                    │                                          │
│ ## Scenario Controls               │ [Metrics Bar]                            │
│                                    │ Discovery: India  Crises: 12            │
│ 🌍 Country scope: [India     ▼]   │ Reports: 48       Services: 7           │
│ ☑️  Search only selected country   │                                          │
│                                    │ ┌──────────────────────────────────────┐ │
│ 🚨 Crisis focus: [Flood       ▼]  │ │ Discovery Scope                      │ │
│ 📍 Focus area: [Dehradun    ]     │ │ ────────────────────────────────────│ │
│ 🔑 Keywords: [            ]        │ │ Region: Dehradun, Uttarakhand      │ │
│                                    │ │ Lat/Lon: 30.33, 78.04             │ │
│ Report cap: ▮▮▮▮▮▮ (6)            │ │                                    │ │
│ Seed: [7]                         │ │ #### Weather Snapshot              │ │
│ Notes: Focus on rescue routes... │ │ Temp: 32°C  Rain: 2mm              │ │
│                                    │ │ Wind: 15 km/h  Risk: Low          │ │
│ [▶ Run live crisis monitor]        │ │                                    │ │
│                                    │ │ #### Source Status                │ │
│ ---                                │ │ NDMA - OK (1 alert)               │ │
│                                    │ │ Google News - OK (12 results)     │ │
│ ### Emergency Services            │ │ GDACS - OK (8 events)             │ │
│                                    │ │ GDELT - OK (5 articles)           │ │
│ Show service: [Police        ▼]   │ │                                    │ │
│                                    │ │ └──────────────────────────────────┘ │
│ **Number:** 100                   │ │                                          │
│ **Purpose:** Police response      │ │ ┌──────────────────────────────────────┐ │
│ **Notes:** Emergency line          │ │ │ Live Crisis Signals (Map)           │ │
│                                    │ │ ├────────────────────────────────────┤ │
│ ---                                │ │ │  [📍 Map showing 12 crisis points]  │ │
│                                    │ │ │                                     │ │
│ ### Stack                         │ │ │ Fetched 48 signals, grouped into 12 │ │
│ • Ollama + Llama 3.x             │ │ │ crises. Click tabs to inspect.      │ │
│ • CrewAI                         │ │ └────────────────────────────────────┘ │
│ • OpenStreetMap                  │ │                                          │
│ • Open-Meteo                     │ │ [Crisis 1] [Crisis 2] [Crisis 3] ...   │
│ • Streamlit                      │ │                                          │
│                                    │ │ ╔════════════════════════════════════╗ │
│                                    │ │ ║ CRISIS 1 - DEHRADUN                ║ │
│                                    │ │ ║ Flood Incident ⚠️ HIGH             ║ │
│                                    │ ║ ║ ═══════════════════════════════════ ║ │
│                                    │ ║ ║                                     ║ │
│                                    │ ║ ║ Reports: 8    Sources: 3 Conf: 92% ║ │
│                                    │ ║ ║                                     ║ │
│                                    │ ║ ║ **Crisis Summary:**                 ║ │
│                                    │ ║ ║ Heavy rainfall caused urban flooding ║ │
│                                    │ ║ ║ in low-lying areas near Rajpur Road.║ │
│                                    │ ║ ║                                     ║ │
│                                    │ ║ ║ Source mix: google_news, ndma      ║ │
│                                    │ ║ ║ What happened: Flood               ║ │
│                                    │ ║ ║ Where: Dehradun, Uttarakhand      ║ │
│                                    │ ║ ║ People affected: 200               ║ │
│                                    │ ║ ║ Coordinates: 30.3256, 78.0437    ║ │
│                                    │ ║ ║ Reported at: 2026-06-01 10:15 UTC ║ │
│                                    │ ║ ║ Medical Emergency: Yes ⚠️          ║ │
│                                    │ ║ ║                                     ║ │
│                                    │ ║ ║ **Proof links:**                    ║ │
│                                    │ ║ ║ [🔗 Proof 1] [🔗 Proof 2]          ║ │
│                                    │ ║ ║                                     ║ │
│                                    │ ║ ║ ─────────────────────────────────── ║ │
│                                    │ ║ ║                                     ║ │
│                                    │ ║ ║ **Dispatch Resources:**             ║ │
│                                    │ ║ ║ Required: Rescue Boat, Ambulance,  ║ │
│                                    │ ║ ║            Water Tanker, Medical    ║ │
│                                    │ ║ ║ ✅ All resources available         ║ │
│                                    │ ║ ║                                     ║ │
│                                    │ ║ ║ Allocated Resources:               ║ │
│                                    │ ║ ║ ┌──────────────────────────────────┐║ │
│                                    │ ║ ║ │ Resource Type │ Location │ Dist │║ │
│                                    │ ║ ║ │ Rescue Boat   │ Rishikesh│ 45km││ │
│                                    │ ║ ║ │ Ambulance     │ Dehradun │ 5km ││ │
│                                    │ ║ ║ │ Water Tanker  │ Haridwar │ 52km││ │
│                                    │ ║ ║ │ Medical Team  │ Dehradun │ 3km ││ │
│                                    │ ║ ║ └──────────────────────────────────┘║ │
│                                    │ ║ ║                                     ║ │
│                                    │ ║ ║ ─────────────────────────────────── ║ │
│                                    │ ║ ║                                     ║ │
│                                    │ ║ ║ **Emergency Services to Contact:**  ║ │
│                                    │ ║ ║ ┌──────────────────────────────────┐║ │
│                                    │ ║ ║ │ Service │ Number │ Purpose      ││ │
│                                    │ ║ ║ │ Police  │ 100    │ Security    ││ │
│                                    │ ║ ║ │ Fire    │ 101    │ Rescue      ││ │
│                                    │ ║ ║ │ Ambulance│ 108   │ Medical     ││ │
│                                    │ ║ ║ │ Emergency│ 112   │ Unified     ││ │
│                                    │ ║ ║ └──────────────────────────────────┘║ │
│                                    │ ║ ║                                     ║ │
│                                    │ ║ ║ [📤 Send Dispatch Alert]           ║ │
│                                    │ ║ ║ ✅ Dispatch alert sent for Dehradun!║ │
│                                    │ ║ ║                                     ║ │
│                                    │ ╚════════════════════════════════════╝ │
│                                    │                                          │
│                                    │ ## Crisis Summary Grid (All 12)         │
│                                    │ ┌──────────────────────────────────────┐ │
│                                    │ │ # │Location  │Type  │Severity│...  │ │
│                                    │ ├──┼──────────┼──────┼────────┼─────┤ │
│                                    │ │ 1│ Dehradun │Flood │HIGH    │... │ │
│                                    │ │ 2│ Garhwal  │Fire  │MEDIUM  │... │ │
│                                    │ │ 3│ Shimla   │Snow  │LOW     │... │ │
│                                    │ │...                              │ │
│                                    │ │12│ Rishikesh│Flood │MEDIUM  │... │ │
│                                    │ └──────────────────────────────────────┘ │
│                                    │                                          │
├────────────────────────────────────┴──────────────────────────────────────────┤
│                                                                               │
│ Crisis Stream                      │ Resource Preview                        │
│ ┌──────────────────────────────┐  │ ┌─────────────────────────────────────┐ │
│ │Location │Type  │Reports │...│  │ │ Allocated Resources:               │ │
│ ├──────────┼──────┼────────┼─┤  │ │ ┌─────────────────────────────────┐ │ │
│ │Dehradun  │Flood │   8    │...  │ │ │ Resource │ Type │ Distance    │ │ │
│ │Garhwal   │Fire  │   5    │...  │ │ │ BOAT001  │ Boat │ 45.3 km    │ │ │
│ │Shimla    │Snow  │   3    │...  │ │ │ AMB001   │ Amb  │ 5.1 km     │ │ │
│ │...       │...   │  ...   │...  │ │ │ TANK001  │Tank │ 52.0 km    │ │ │
│ └──────────────────────────────┘  │ │ └─────────────────────────────────┘ │ │
│                                    │ │                                     │ │
│                                    │ │ Shortages: None ✅                  │ │
│                                    │ └─────────────────────────────────────┘ │
│                                    │                                          │
└────────────────────────────────────────────────────────────────────────────────┘
```

## Key Interactive Elements

### 1. **Top Right: "Dispatch Resources" Button**
- Opens sidebar with editable resources.json
- Add/remove emergency resources
- Manage resource locations and availability

### 2. **Sidebar: Country Selector**
- Choose country: Global, India, USA, UK, etc.
- Restricts crisis search to that country
- Updates emergency services numbers

### 3. **Crisis Tabs (Main Area)**
- One tab per crisis (Crisis 1, Crisis 2, ..., Crisis 12+)
- Each tab shows full details, resources, and services
- "Send Dispatch Alert" button per crisis

### 4. **Crisis Summary Grid**
- Quick view of all 12+ crises
- Shows key metrics: severity, reports, sources, confidence
- Click tabs above to jump to specific crisis

### 5. **Emergency Services (Sidebar)**
- Dropdown of country-specific services
- Shows phone number and purpose
- Example: India (100 Police, 101 Fire, 108 Ambulance, 112 Emergency)

## Color Coding

- 🔴 **RED (HIGH severity):** Immediate action required
- 🟠 **ORANGE (MEDIUM severity):** Urgent response needed
- 🟢 **GREEN (LOW severity):** Monitor and follow up
- ⚠️ **Yellow badges:** Shortages or warnings

## Mobile Responsive

- Sidebar collapses on smaller screens
- Tabs stack vertically
- Maps and tables reflow
- One-column layout on mobile

---

**Navigation Tip:** Use Crisis tabs to browse all incidents, sidebar for country/services, and the summary grid for quick crisis stats.
