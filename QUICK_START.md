# 🚀 QUICK START GUIDE - Fraud Prevention System

## ⚡ 3-Minute Setup

### **Step 1: Setup (First Time Only)**
```powershell
.\setup.ps1
```

### **Step 2: Add API Key**
Edit `backend/.env`:
```env
OPENAI_API_KEY=sk-proj-your_key_here
```
Get key: https://platform.openai.com/api-keys

### **Step 3: Run**
```powershell
.\run.ps1
```

✅ **Done!** Open http://localhost:8501

---

## 🧪 Quick Test

1. **Open UI:** http://localhost:8501
2. **Click:** "High Risk - RBI Scam" example
3. **Click:** "Analyze for Fraud" button
4. **See:** Instant risk assessment

---

## 📍 Important URLs

| Service | URL | Purpose |
|---------|-----|---------|
| **Streamlit UI** | http://localhost:8501 | Main interface |
| **API Docs** | http://localhost:8000/docs | Interactive API testing |
| **API Endpoint** | http://localhost:8000/v1/analyze | Direct API calls |
| **Health Check** | http://localhost:8000/health | Server status |

---

## 🐛 Troubleshooting

| Problem | Solution |
|---------|----------|
| "Python not found" | Install Python 3.9+ |
| "OpenAI API key not found" | Add key to `backend/.env` |
| "Port 8000 in use" | Kill process: `netstat -ano \| findstr :8000` |
| "Module not found" | Run `pip install -r requirements.txt` |
| "Cannot connect to API" | Check backend is running at :8000 |

---

## 📊 Example Test Cases

### ✅ **High Risk**
```
"Hi, I am from RBI. Your account will be frozen in 1 hour. 
Pay Rs.999 via UPI immediately. Don't inform your bank."
```
**Expected:** Risk Score 80-95, High Risk

### ⚡ **Medium Risk**
```
"Congratulations! You won Rs.1 lakh. 
Share your OTP and bank details to claim."
```
**Expected:** Risk Score 40-65, Medium Risk

### ✓ **Low Risk**
```
"Your HDFC account ending 1234 credited Rs.5000. 
Balance: Rs.25000. Call 18002586161 for queries."
```
**Expected:** Risk Score 0-25, Low Risk

---

## 🔧 Manual Start (Alternative)

**Terminal 1 - Backend:**
```powershell
cd backend
.\venv\Scripts\Activate
uvicorn app.main:app --reload
```

**Terminal 2 - Frontend:**
```powershell
cd frontend
streamlit run streamlit_app.py
```

---

## 📚 Key Files

| File | Purpose |
|------|---------|
| `backend/app/main.py` | FastAPI server |
| `backend/app/services/rules_engine.py` | Fraud rules (12 patterns) |
| `backend/app/services/llm_service.py` | AI reasoning |
| `backend/app/services/scoring_service.py` | Risk scoring |
| `frontend/streamlit_app.py` | Web UI |
| `backend/.env` | Configuration |
| `MVP_README.md` | Full documentation |

---

## 🎯 What It Does

```
INPUT: Suspicious message/chat
  ↓
ANALYZE: 12 fraud rules + AI reasoning
  ↓
OUTPUT: Risk level + Explanation + Action advice
```

---

## 💡 Tips

- **Best Performance:** Use with OpenAI API key
- **Works Offline:** Rules-only mode still functional
- **Try Examples:** Click sidebar examples in UI
- **Adjust Sensitivity:** Edit `scoring_service.py` thresholds
- **Add Rules:** Edit `rules_engine.py` → `_initialize_rules()`

---

## 📞 Need Help?

1. Check `MVP_README.md` for detailed guide
2. Check `IMPLEMENTATION_COMPLETE.md` for architecture
3. Run test script: `python backend/test_system.py`
4. Check API docs: http://localhost:8000/docs

---

## ✅ System Status Checklist

After starting, verify:
- [ ] Backend responds at http://localhost:8000/health
- [ ] Frontend loads at http://localhost:8501
- [ ] Example message analyzes successfully
- [ ] Risk score displayed correctly
- [ ] Recommendations shown clearly

---

**🎉 You're Ready! Test it now at http://localhost:8501**
