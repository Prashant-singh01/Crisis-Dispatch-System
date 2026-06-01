# ✅ How to Verify CrewAI is Running

## 🎯 Quick Verification (1 minute)

### Step 1: Start the Dashboard
```bash
cd c:\Users\HP\crisis_dispatch_system
streamlit run streamlit_app.py
```

### Step 2: Watch the Terminal
When you click **"Run live crisis monitor"**, watch the terminal for:

```
⚡ Offline LLM (Ollama)
Model: ollama/llama3
Base URL: http://localhost:11434

🤖 Creating Agent: Scout Agent
🤖 Creating Agent: Verification Agent  
🤖 Creating Agent: Orchestrator Agent

🔧 Agent Scout Agent is executing: scout_task
   Using tool: LiveIncidentFeedTool
   Using tool: GoogleNewsSearchTool
   ...agent reasoning...

🔧 Agent Verification Agent is executing: verification_task
   Using tool: OpenStreetMapGeoTool
   ...agent reasoning...

🔧 Agent Orchestrator Agent is executing: orchestrator_task
   Using tool: ResourceAllocationTool
   Using tool: EmergencyDispatchTool
   ...agent reasoning...

✅ Crew execution completed
```

**If you see this ↑ in the terminal → CrewAI is running!** ✨

---

## 🔍 Method 1: Check Execution Mode Badge

In the Streamlit dashboard, look for:

```
┌──────────────────────────────────────┐
│ Execution Mode: crewai               │  ✅ Agents ran successfully
└──────────────────────────────────────┘
```

vs.

```
┌──────────────────────────────────────┐
│ Execution Mode: fallback             │  ⚠️ Agents timed out
└──────────────────────────────────────┘
```

**crewai** = Real CrewAI agents executed
**fallback** = Agents timed out, using rule-based plan

---

## 💻 Method 2: Check Terminal Logs

### What to Look For:

**✅ SUCCESS INDICATORS:**
```
[Agent Scout Agent] Task execution started
[Agent Scout Agent] Using tool: LiveIncidentFeedTool
Event: Agent.tool_start, Agent: scout_agent
```

**✅ LLM CALLS (proving reasoning):**
```
LLM Chat Endpoint: http://localhost:11434/v1/chat/completions
Prompt tokens: 1,345
Completion tokens: 789
Total tokens: 2,134
```

**✅ TOOL EXECUTION:**
```
Tool: LiveIncidentFeedTool
Input: {"region": "India", "count": 12}
Output: {"incidents": [...], "count": 12}
```

**✅ TASK COMPLETION:**
```
[Task scout_task] Task execution completed
Task output type: ScoutBrief
Tokens used: 2,134
```

---

### What to Look For if it FAILED:

**⚠️ TIMEOUT:**
```
ERROR: subprocess timed out after 20 seconds
Execution mode: fallback
```

**⚠️ OLLAMA OFFLINE:**
```
ERROR: Connection refused (Ollama not running on localhost:11434)
Execution mode: fallback
```

**⚠️ MISSING TOOL:**
```
ERROR: Tool 'XYZ' not found
Execution mode: fallback
```

---

## 📊 Method 3: Check Token Usage

In the dashboard, find the **Token Usage** section:

```
Token Usage:
├─ Input tokens: 3,245      ← Non-zero = agents ran
├─ Output tokens: 1,678     ← Non-zero = LLM generated output
└─ Total: 4,923
```

**If all zeros:**
```
Token Usage:
├─ Input tokens: 0          ← Agents didn't run (fallback mode)
├─ Output tokens: 0
└─ Total: 0
```

---

## 🗂️ Method 4: Check Saved Results

### View the latest execution result:

```bash
cd c:\Users\HP\crisis_dispatch_system
python -c "
from pathlib import Path
import json

# Find latest dispatch run
runs_dir = Path('data/dispatch_runs')
latest_run = sorted(runs_dir.glob('*.json'))[-1]

with open(latest_run) as f:
    result = json.load(f)

print(f'Execution Mode: {result[\"execution_mode\"]}')
print(f'Scout Agent: {result[\"scout_report\"][\"agent\"]}')
print(f'Verification Agent: {result[\"verification_report\"][\"agent\"]}')
print(f'Dispatch Agent: {result[\"dispatch_plan\"][\"agent\"]}')
print(f'Total Tasks: {len(result[\"task_outputs\"])}')
"
```

**Output if CrewAI ran:**
```
Execution Mode: crewai
Scout Agent: Disaster Scout Agent
Verification Agent: Verification Agent
Dispatch Agent: Dispatch Orchestrator Agent
Total Tasks: 3
```

**Output if fallback:**
```
Execution Mode: fallback
Scout Agent: Disaster Scout Agent
Verification Agent: Verification Agent
Dispatch Agent: Dispatch Orchestrator Agent
Total Tasks: 3
```

---

## 🧪 Method 5: Manual Direct Execution

Run CrewAI crew directly without Streamlit:

```bash
cd c:\Users\HP\crisis_dispatch_system

python -c "
from crisis_dispatch_system.crew import CrisisDispatchSystem
from crisis_dispatch_system.models import DisasterScenario
import json

# Create scenario
scenario = DisasterScenario(
    region='India',
    disaster_type='Flood',
    report_count=6,
    seed=7,
)

# Run crew directly
crew = CrisisDispatchSystem()
result = crew.crew().kickoff(inputs=scenario.model_dump())

# Print results
print('=== CREW EXECUTION SUCCESSFUL ===')
print(f'Raw output: {result.raw[:200]}...')
print(f'Tasks completed: {len(result.tasks_output)}')
print(f'Tokens used: {result.usage_metrics}')
"
```

**If this works → CrewAI is 100% functional!** ✅

---

## 🔌 Method 6: Check Ollama Connection

First, verify Ollama is running:

```bash
# Test Ollama
curl http://localhost:11434/api/models

# Expected output:
{
  "models": [
    {
      "name": "llama3:latest",
      "model": "llama3:latest",
      "size": 4891959731,
      ...
    }
  ]
}
```

If Ollama is offline:
```bash
# Start Ollama
ollama serve

# Or install from: https://ollama.ai
```

---

## 📈 Method 7: Monitor Resource Usage

While CrewAI is running, open another terminal:

```bash
# On Windows (PowerShell)
Get-Process python | Select-Object ProcessName, Handles, Memory

# Should show high memory/CPU while crew is reasoning
```

**CrewAI running will show:**
- Python process using 30-50% CPU
- Memory usage: 500MB - 1GB
- Multiple subprocess instances

**Idle (not running):**
- Python: <5% CPU
- Memory: <100MB

---

## ✨ The Definitive Check

**The simplest way to confirm CrewAI is running:**

1. Click "Run live crisis monitor" in Streamlit
2. **Open the terminal running Streamlit**
3. **Look for:**
   ```
   [Agent Scout Agent] Task execution started
   [Agent Verification Agent] Task execution started
   [Agent Orchestrator Agent] Task execution started
   ✅ Crew execution completed
   ```

**If you see these lines → CrewAI is definitely running!** 🎉

---

## 🚨 Troubleshooting

### Problem: "Execution Mode: fallback"

**Solution 1: Check Ollama**
```bash
curl http://localhost:11434/api/models
```

If error, start Ollama:
```bash
ollama serve
```

**Solution 2: Increase timeout**
```bash
set CREWAI_TIMEOUT_SECONDS=30
streamlit run streamlit_app.py
```

**Solution 3: Check CrewAI logs**
```bash
set DEBUG=true
streamlit run streamlit_app.py
```

---

### Problem: No terminal output

**Solution: Add verbose logging**

Edit `src/crisis_dispatch_system/crew.py`:
```python
@agent
def scout_agent(self) -> Agent:
    return Agent(
        ...
        verbose=True,     # ← Already set
        logger=True,      # ← Add this
    )
```

---

### Problem: "Connection refused: localhost:11434"

**Solution:**
```bash
# Make sure Ollama is running
ollama serve

# Check it's responsive
curl http://localhost:11434/api/models

# If it shows models, Ollama is ready
```

---

## 📝 Summary Checklist

- [ ] Ollama running on localhost:11434
- [ ] CrewAI package installed (`uv add crewai`)
- [ ] Streamlit running (`streamlit run streamlit_app.py`)
- [ ] Terminal shows agent execution logs
- [ ] Execution mode shows "crewai" (not "fallback")
- [ ] Token usage is non-zero
- [ ] Crew completes in 30-45 seconds
- [ ] Dispatch results show 3 task outputs

**All boxes checked? → CrewAI is fully operational!** ✅

---

## 🎓 Learn More

See `EXECUTION_FLOW.md` for detailed architecture and data flow diagrams.

---

**Need help? Check the terminal output first - that's where the truth is!** 🔍
