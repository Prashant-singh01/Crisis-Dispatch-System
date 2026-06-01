# Crisis Dispatch Dashboard - Usage Guide

## Quick Start

### Step 1: Run the Streamlit App
```bash
cd c:\Users\HP\crisis_dispatch_system
streamlit run streamlit_app.py
```
The dashboard will open at `http://localhost:8501`

### Step 2: Configure Your Search
**Sidebar Settings:**

1. **Country Scope** → Select "India" (or your country)
2. **Search only selected country** → ✓ Checked
3. **Crisis focus** → "Flood" (or disaster type)
4. **Focus area** → "Dehradun" (optional city name)
5. **Extra keywords** → Leave blank or add custom search terms
6. **Report cap** → Keep at 6-12 for good coverage
7. **Seed** → 7 (for consistent results)
8. **Notes** → Optional operator notes

### Step 3: Run the Search
Click **[▶ Run live crisis monitor]**

The system will:
- ✓ Search live feeds (NDMA, Google News, GDACS, GDELT)
- ✓ Cluster similar incidents into crises
- ✓ Geocode and verify locations
- ✓ Display all crises in tabs

### Step 4: Browse Crises
1. Look at the **map** showing all crisis locations
2. Review the **Crisis Summary Grid** at the bottom (all crises at once)
3. Click any **tab (Crisis 1, Crisis 2, ...)** to view full details

### Step 5: Dispatch Help for a Crisis
For each crisis, you can:

**View Details:**
- Full location and coordinates
- Number of reports and sources
- Severity and confidence level
- People affected
- Proof/evidence links

**Allocate Resources:**
- See required resources for this crisis
- Check which resources are available nearby
- View shortages (⚠️ if any)
- See distance from resource location to crisis

**Contact Emergency Services:**
- Country-specific phone numbers (e.g., 100 Police, 108 Ambulance in India)
- Service purpose and priority
- Instructions for each service

**Send Dispatch:**
- Click **[📤 Send Dispatch Alert]** button
- Confirmation message and celebration 🎉

---

## Real-World Example

### Scenario: Flood in Dehradun, India

#### Input Configuration
```
Country:          India
Search Country:   ✓ (checked)
Crisis Focus:     Flood
Focus Area:       Dehradun
Report Cap:       12
```

#### Expected Results
```
Found 48 live signals grouped into 12 crisis clusters
```

#### Crisis Tabs (Sample)
```
[Crisis 1] [Crisis 2] [Crisis 3] [Crisis 4] [Crisis 5] [Crisis 6]
[Crisis 7] [Crisis 8] [Crisis 9] [Crisis 10] [Crisis 11] [Crisis 12]
```

#### Crisis 1 Details
```
📍 DEHRADUN - FLOOD
🚨 Severity: HIGH ⚠️

Key Metrics:
├─ Reports: 8
├─ Sources: 3
├─ Confidence: 92%
└─ People Affected: 200

Summary: Heavy rainfall caused urban flooding in low-lying areas 
near Rajpur Road. Water levels rising. Evacuation underway.

Coordinates: 30.3256°N, 78.0437°E
Timestamp: 2026-06-01 10:15 UTC
Medical Emergency: Yes ⚠️

Proof Links:
├─ 🔗 NDMA Alert: https://sachet.ndma.gov.in
├─ 🔗 Google News: https://news.google.com...
└─ 🔗 Twitter: https://twitter.com/...

Resources Needed:
├─ Rescue Boat
├─ Ambulance
├─ Water Tanker
└─ Medical Team

Resource Allocation:
┌──────────────┬───────────────┬──────────┐
│ Resource     │ Location      │ Distance │
├──────────────┼───────────────┼──────────┤
│ Rescue Boat  │ Rishikesh     │ 45.3 km  │
│ Ambulance    │ Dehradun      │ 5.1 km   │
│ Water Tanker │ Haridwar      │ 52.0 km  │
│ Medical Team │ Dehradun      │ 3.2 km   │
└──────────────┴───────────────┴──────────┘

Shortages: None ✅

Emergency Services (India):
┌─────────────┬──────┬──────────────────────────────┐
│ Service     │ #    │ Purpose                      │
├─────────────┼──────┼──────────────────────────────┤
│ Police      │ 100  │ Crowd control & security     │
│ Fire        │ 101  │ Rescue & suppression         │
│ Ambulance   │ 108  │ Medical evacuation           │
│ Emergency   │ 112  │ Unified multi-agency response│
└─────────────┴──────┴──────────────────────────────┘

[📤 Send Dispatch Alert] ← Click to dispatch help
✅ Dispatch alert sent for Dehradun!
```

---

## Country-Specific Examples

### India 🇮🇳
**Emergency Numbers:**
- **100** - Police (security, crowd control)
- **101** - Fire Brigade (rescue, fire suppression)
- **102** - Maternal & child ambulance
- **108** - Ambulance (medical evacuation)
- **112** - National Emergency (unified response)
- **181** - Women Helpline
- **1098** - Child Helpline

**Example Crisis:** Flood in Dehradun
```
Search Region: India > Dehradun
Disaster Type: Flood
Result: 12 crises found, resources allocated to 4 priority areas
```

### United States 🇺🇸
**Emergency Numbers:**
- **911** - All services (police, fire, ambulance)

**Example Crisis:** Wildfire in California
```
Search Region: United States > California
Disaster Type: Wildfire
Result: 8 crises found, fire resources prioritized
```

### United Kingdom 🇬🇧
**Emergency Numbers:**
- **999** - All services (police, fire, ambulance)

**Example Crisis:** Storm in London
```
Search Region: United Kingdom > London
Disaster Type: Storm
Result: 5 crises found, wind damage response
```

---

## Sidebar Features

### 1. Emergency Services Dropdown
```
Show service: [Police ▼]
↓
Service: Police
Number: 100
Purpose: Immediate police response, crowd control, security
Notes: Use alongside 112 when public safety at risk
```

**Available Services (in India):**
- National Emergency (112)
- Police (100)
- Fire Brigade (101)
- Ambulance (108)
- Women Helpline (181)
- Child Helpline (1098)
- Medical Helpline (102)

### 2. Dispatch Resources Button (Top-Right)
Click **[Dispatch Resources]** to:

**View Current Resources:**
```
Resources JSON:
[
  {"resource_id": "AMB001", "type": "Ambulance", "location": "Dehradun", "available": true},
  {"resource_id": "BOAT001", "type": "Rescue Boat", "location": "Rishikesh", "available": true},
  ...
]
```

**Edit Resources:**
- Add new resources
- Change availability (available: true/false)
- Update locations
- Modify types

**Save Changes:**
Click **[Save resources]** button to persist to file

---

## Crisis Summary Grid

Shows all detected crises in one table:

```
🔢 #  │ 📍 Location       │ 🚨 Type    │ ⚠️ Severity │ 👥 Reports │ 📰 Sources │ 🎯 Confidence │ 🏥 Medical
──────┼─────────────────┼────────────┼──────────────┼────────────┼────────────┼────────────────┼──────────
  1   │ Dehradun        │ Flood      │ HIGH         │ 8          │ 3          │ 92%            │ Yes
  2   │ Garhwal         │ Fire       │ MEDIUM       │ 5          │ 2          │ 75%            │ No
  3   │ Shimla          │ Landslide  │ HIGH         │ 6          │ 3          │ 88%            │ Yes
  4   │ Haridwar        │ Flood      │ MEDIUM       │ 3          │ 2          │ 65%            │ No
  5   │ Mussoorie       │ Avalanche  │ LOW          │ 2          │ 1          │ 50%            │ No
  6   │ Rishikesh       │ Flood      │ MEDIUM       │ 4          │ 2          │ 72%            │ Yes
  7   │ New Delhi       │ Storm      │ MEDIUM       │ 7          │ 4          │ 80%            │ No
  8   │ Jaipur          │ Fire       │ LOW          │ 2          │ 1          │ 55%            │ No
  9   │ Lucknow         │ Flood      │ HIGH         │ 9          │ 3          │ 85%            │ Yes
  10  │ Chandigarh      │ Storm      │ MEDIUM       │ 4          │ 2          │ 70%            │ No
  11  │ Patna           │ Flood      │ MEDIUM       │ 5          │ 2          │ 68%            │ Yes
  12  │ Bangalore       │ Fire       │ LOW          │ 1          │ 1          │ 45%            │ No
```

**Quick Actions:**
- Click Crisis 1 tab to view full Dehradun flood details
- Click Crisis 3 tab to view Shimla landslide
- Etc.

---

## Troubleshooting

### Issue: No crises found
**Solution:**
- Check internet connection (needs to fetch live feeds)
- Try a broader region ("India" instead of "Dehradun")
- Try different disaster type ("Any disaster")
- Check crisis feeds are online (NDMA, Google News, etc.)

### Issue: Resources not allocated
**Solution:**
- Click [Dispatch Resources] and verify resources exist
- Check resource locations are valid (geocodable)
- Try a different region

### Issue: Emergency services not showing
**Solution:**
- Verify country is set correctly (sidebar)
- Check if location is recognized by geocoder
- Fallback to global emergency numbers (112)

### Issue: Crises map is empty
**Solution:**
- Check that incidents have coordinates (geocoding successful)
- Try a different region with better data coverage
- Manually enter coordinates if needed

---

## Performance Tips

1. **Search Cap:** Start with 6-12 reports, increase if needed
2. **Refresh Rate:** Let the initial search complete before running again
3. **Multiple Searches:** Each search overwrites the previous result
4. **Map Rendering:** 12+ crises may take a few seconds to render
5. **Resource Allocation:** Done per-crisis, so each tab loads independently

---

## Data Sources

The system searches these live crisis feeds:

- **NDMA** - India's National Disaster Management Authority
- **Google News** - Global news aggregator (region-scoped)
- **GDACS** - Global Disaster Alert and Coordination System
- **GDELT** - Global Event Database (news articles)
- **ReliefWeb** - Humanitarian crisis database (optional)

All data is free and public. No authentication required (except ReliefWeb).

---

## Privacy & Ethics

✓ No personal data collected  
✓ Only public crisis information aggregated  
✓ Designed for emergency response professionals  
✓ Respects source attribution  
✓ Local processing (your Ollama instance)  

---

**For Questions:** Check IMPROVEMENTS.md and DASHBOARD_LAYOUT.md for detailed technical info.
