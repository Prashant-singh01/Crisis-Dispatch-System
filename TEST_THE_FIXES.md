# ✅ How to Test the Fixes

## 🚀 Quick Start (5 minutes)

### Step 1: Run the App
```bash
cd c:\Users\HP\crisis_dispatch_system
streamlit run streamlit_app.py
```
Opens at `http://localhost:8501`

---

### Step 2: Test Country Filtering

#### Test Case 1: India Only
```
1. Country scope: [India ▼]
2. Search only selected country: ✓ CHECK
3. Crisis focus: [Any disaster]
4. Click [Run live crisis monitor]

Expected Result:
✅ ALL crises should be from India
✅ No Madagascar, Angola, Afghanistan, China, Indonesia, Thailand
✅ Examples: Uttarkashi, Delhi, Mumbai, Bangalore, Hyderabad
```

#### Test Case 2: USA Only
```
1. Country scope: [USA ▼]
2. Search only selected country: ✓ CHECK
3. Crisis focus: [Any disaster]
4. Click [Run live crisis monitor]

Expected Result:
✅ ALL crises should be from USA
✅ Examples: California, Texas, Florida, New York
```

#### Test Case 3: UK Only
```
1. Country scope: [UK ▼]
2. Search only selected country: ✓ CHECK
3. Crisis focus: [Any disaster]
4. Click [Run live crisis monitor]

Expected Result:
✅ ALL crises should be from UK
✅ Examples: London, Manchester, Scotland
```

---

### Step 3: Test Web Keyword Scanner

#### Test Case 4: Search for Floods
```
1. Country scope: [India ▼]
2. Search only selected country: ✓ CHECK
3. Crisis focus: [Flood]
4. Extra search keywords: (leave empty - uses "flood" by default)
5. Click [Run live crisis monitor]

Expected Result:
✅ Flood-related incidents from India
✅ From all 7 sources including web scan
✅ Look for keyword "flood" in titles
```

#### Test Case 5: Custom Keywords
```
1. Country scope: [India ▼]
2. Search only selected country: ✓ CHECK
3. Crisis focus: [Any disaster]
4. Extra search keywords: wildfire, evacuation, emergency
5. Click [Run live crisis monitor]

Expected Result:
✅ Web scanned for "wildfire", "evacuation", "emergency"
✅ Latest incidents with those keywords from India
✅ New "web_keywords" source appears in results
```

#### Test Case 6: Storm Search
```
1. Country scope: [USA ▼]
2. Search only selected country: ✓ CHECK
3. Crisis focus: [Any disaster]
4. Extra search keywords: storm, tornado, weather
5. Click [Run live crisis monitor]

Expected Result:
✅ Web scanned for storm-related keywords in USA
✅ Latest weather incidents from USA
✅ Web keyword source included
```

---

## 🔍 What to Check in Results

### Look in Crisis Summary Grid:

✅ **Location Column:**
- All should match selected country
- No random global locations
- Should see city/state/region names

✅ **Type Column:**
- Flood, Wildfire, Storm, etc.
- Matches your search focus

✅ **Sources Column:**
- Mix of: NDMA, Google News, GDACS, GDELT, ReliefWeb, IMD, web_keywords
- web_keywords = new source!

---

## 📊 Example Test Results

### PASS ✅
```
Country: India
Results:
  1. Uttarkashi, Uttarakhand (GDELT) → ✅ From India
  2. Delhi (Google News) → ✅ From India
  3. Mumbai, Maharashtra (NDMA) → ✅ From India
  4. Bangalore, Karnataka (web_keywords) → ✅ From India
  5. Hyderabad (GDACS) → ✅ From India
  6. Dehradun, Uttarakhand (ReliefWeb) → ✅ From India

Score: 6/6 = 100% ✅✅✅
```

### FAIL ❌
```
Country: India
Results:
  1. Madagascar (drought) → ❌ NOT from India!
  2. Angola (drought) → ❌ NOT from India!
  3. Afghanistan (drought) → ❌ NOT from India!
  4. China (drought) → ❌ NOT from India!

Score: 0/4 = 0% ❌❌❌
(This is the BUG we fixed - should NOT happen anymore)
```

---

## 🐛 Troubleshooting

### Problem 1: Still seeing non-India results
```
✓ Troubleshooting steps:
1. Check "Search only selected country" is ✓ CHECKED
2. Verify country dropdown shows "India"
3. Look at terminal - should show "Post-filter by Country"
4. Clear browser cache: Ctrl+Shift+Delete
5. Refresh page: F5
6. Try again
```

### Problem 2: Web keyword scanner not working
```
✓ Troubleshooting steps:
1. Check internet connection
2. Test DuckDuckGo API:
   curl https://api.duckduckgo.com/?q=disaster&format=json
3. Check Python console for errors
4. If DuckDuckGo is down, try again later
```

### Problem 3: Performance is slow
```
✓ Troubleshooting steps:
1. Reduce "Live signal cap" to 3-4 (default 6)
2. Wait for all sources to respond (some take 5-8s)
3. Total should be <50s
4. Check terminal for any timeouts
```

### Problem 4: "web_keywords" source shows errors
```
✓ Troubleshooting steps:
1. Check internet connection
2. Verify DuckDuckGo is accessible
3. Clear browser cache
4. Restart Streamlit app
5. Try again
```

---

## 📈 Performance Expectations

### Execution Timeline
```
Time    Event
────────────────────────────────
0s      User clicks [Run live crisis monitor]
         │
3-5s    │ NDMA API responds
         │
5-8s    │ Google News API responds
         │
8-12s   │ GDACS feeds loaded
         │
10-15s  │ GDELT articles fetched
         │
12-15s  │ ReliefWeb reports loaded
         │
15-18s  │ IMD weather data ready
         │
18-22s  │ Web keyword scanner searches
         │
22-25s  │ Post-filter applied
         │
25-30s  │ Results sorted & formatted
         │
30-35s  │ Dashboard renders results
         │ [Results visible on screen]
────────────────────────────────
Total: 30-50 seconds
```

---

## ✅ Verification Checklist

After running tests, verify:

- [ ] All crises shown are from selected country (not global)
- [ ] "web_keywords" source appears in Crisis Summary Grid
- [ ] Web scan results include custom keywords
- [ ] No timeouts or errors in terminal
- [ ] Dashboard renders in 30-50 seconds
- [ ] Each crisis tab shows correct location
- [ ] Resources allocated to correct locations
- [ ] Emergency services match country
- [ ] Multiple countries tested (India, USA, UK work correctly)

---

## 📝 Test Log Template

Save this and fill it out:

```
TEST LOG - Crisis Dispatch System Fixes

Date: ____________
Tester: ____________

TEST 1: India Filtering
  Country: India ✓
  Result: _____ (PASS/FAIL)
  Notes: _________________

TEST 2: USA Filtering  
  Country: USA ✓
  Result: _____ (PASS/FAIL)
  Notes: _________________

TEST 3: Web Keyword Scan
  Keywords: flood, storm, fire
  Result: _____ (PASS/FAIL)
  Notes: _________________

TEST 4: Performance
  Start time: _____
  End time: _____
  Duration: _____s
  Result: _____ (PASS/FAIL - expect <50s)

TEST 5: Multiple Sources
  NDMA ✓ (working?)
  Google News ✓ (working?)
  GDACS ✓ (working?)
  GDELT ✓ (working?)
  ReliefWeb ✓ (working?)
  IMD ✓ (working?)
  web_keywords ✓ (working?)

Overall Status: _____ (PASS/FAIL)
Issues Found: _________________
```

---

## 🎯 Success Criteria

✅ **Test is SUCCESSFUL if:**
1. India → Only India crises (0 global)
2. USA → Only USA crises (0 global)
3. UK → Only UK crises (0 global)
4. Web scan finds crisis keywords
5. Execution time < 60 seconds
6. No error messages in terminal
7. All 7 sources contribute results

❌ **Test FAILED if:**
- Any non-country crisis appears
- Performance > 60 seconds
- Error messages in console
- web_keywords source missing

---

## 🚀 Next After Testing

If all tests pass ✅:
1. Commit changes to git
2. Deploy to production
3. Monitor for issues
4. Gather user feedback

If tests fail ❌:
1. Check terminal for errors
2. Review FIXES_AND_ENHANCEMENTS.md
3. Check Python syntax: `python -m py_compile src/crisis_dispatch_system/ingestion.py`
4. Restart Streamlit: Stop (Ctrl+C) and restart

---

## 📞 Support

**Questions?** Check:
- FIXES_AND_ENHANCEMENTS.md (detailed explanations)
- BEFORE_AFTER_COMPARISON.md (side-by-side code changes)
- Terminal output (error messages)
- Browser console (F12 → Console tab)

**Found a bug?** Note:
1. Exact steps to reproduce
2. Expected vs actual result
3. Screenshots
4. Terminal output

---

**Ready to test? Let's go! 🚀**
