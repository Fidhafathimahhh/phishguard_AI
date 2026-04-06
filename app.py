from flask import Flask, request, render_template_string, redirect, url_for, session
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression

app = Flask(__name__)
app.secret_key = "phishguard_secret_key_2024"

# ---------------- IN-MEMORY USER STORE ----------------
users = {}  # { username: { password, scans } }

# ---------------- DATA ----------------
data = {
    "url": [
        "http://secure-login-paypal.com",
        "http://update-bank-info.net",
        "http://verify-account-alert.com",
        "http://free-gift-card.com",
        "http://login-facebook-security.com",
        "https://google.com",
        "https://github.com",
        "https://wikipedia.org",
        "https://amazon.in",
        "https://stackoverflow.com"
    ],
    "label": [1,1,1,1,1,0,0,0,0,0]
}
df = pd.DataFrame(data)

vectorizer = CountVectorizer()
X = vectorizer.fit_transform(df["url"])
y = df["label"]
model = LogisticRegression()
model.fit(X, y)

# ---------------- ML FUNCTIONS ----------------
def predict_url(url):
    url_vec = vectorizer.transform([url])
    result = model.predict(url_vec)[0]
    prob = model.predict_proba(url_vec)[0][1]
    if result == 1:
        return "Phishing", round(prob * 100, 2)
    else:
        return "Safe", round((1 - prob) * 100, 2)

def explain_url(url):
    reasons = []
    if "@" in url:
        reasons.append({"icon": "!", "text": "Contains '@' symbol — can disguise the real domain", "type": "danger"})
    if "-" in url:
        reasons.append({"icon": "!", "text": "Uses hyphens, a common pattern in phishing URLs", "type": "warning"})
    if any(word in url.lower() for word in ["login", "verify", "update", "bank"]):
        reasons.append({"icon": "!", "text": "Contains suspicious keywords like login, verify, or bank", "type": "danger"})
    if len(url) > 30:
        reasons.append({"icon": "!", "text": "URL is unusually long — often used to obscure the real address", "type": "warning"})
    if "https" not in url:
        reasons.append({"icon": "!", "text": "Does not use HTTPS — connection is not encrypted", "type": "danger"})
    if len(reasons) == 0:
        reasons.append({"icon": "✓", "text": "Uses HTTPS — your connection is secure", "type": "safe"})
        reasons.append({"icon": "✓", "text": "No suspicious keywords detected in the URL", "type": "safe"})
        reasons.append({"icon": "✓", "text": "URL length is normal and readable", "type": "safe"})
        reasons.append({"icon": "✓", "text": "No unusual or deceptive symbols found", "type": "safe"})
    return reasons

# ================================================================
#  SHARED CSS
# ================================================================
BASE_STYLE = """
<link href="https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700&family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500&display=swap" rel="stylesheet">
<style>
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{
  --bg:#f0f2f7;--surface:#ffffff;--surface2:#f5f7fc;
  --border:rgba(0,0,0,0.08);--border-hover:rgba(0,0,0,0.16);
  --text:#0f1623;--muted:#6b7a99;
  --accent:#2563eb;--accent-light:rgba(37,99,235,0.10);
  --danger:#dc2626;--danger-light:rgba(220,38,38,0.08);
  --safe:#059669;--safe-light:rgba(5,150,105,0.08);
  --warn:#d97706;--warn-light:rgba(217,119,6,0.10);
  --radius:14px;--radius-sm:9px;
  --shadow:0 1px 3px rgba(0,0,0,0.06),0 4px 16px rgba(0,0,0,0.06);
}
[data-theme="dark"]{
  --bg:#080c14;--surface:#0e1520;--surface2:#141e2e;
  --border:rgba(255,255,255,0.07);--border-hover:rgba(255,255,255,0.14);
  --text:#e8edf5;--muted:#5a6a88;
  --accent:#3b82f6;--accent-light:rgba(59,130,246,0.13);
  --danger:#ef4444;--danger-light:rgba(239,68,68,0.13);
  --safe:#10b981;--safe-light:rgba(16,185,129,0.13);
  --warn:#f59e0b;--warn-light:rgba(245,158,11,0.12);
  --shadow:0 1px 3px rgba(0,0,0,0.3),0 4px 16px rgba(0,0,0,0.3);
}
body{font-family:'DM Sans',sans-serif;background:var(--bg);color:var(--text);min-height:100vh;transition:background .3s,color .3s;}
[data-theme="dark"] body::before{content:'';position:fixed;inset:0;background-image:linear-gradient(rgba(59,130,246,.025) 1px,transparent 1px),linear-gradient(90deg,rgba(59,130,246,.025) 1px,transparent 1px);background-size:44px 44px;pointer-events:none;z-index:0;}
.page-wrap{position:relative;z-index:1;max-width:740px;margin:0 auto;padding:0 18px 80px;}
.navbar{display:flex;align-items:center;justify-content:space-between;padding:18px 0 0;}
.nav-brand{font-family:'Syne',sans-serif;font-size:18px;font-weight:700;color:var(--accent);letter-spacing:-.3px;text-decoration:none;display:flex;align-items:center;gap:8px;}
.nav-right{display:flex;align-items:center;gap:10px;}
.nav-link{font-size:13px;font-weight:500;color:var(--muted);text-decoration:none;padding:7px 14px;border-radius:999px;border:1px solid transparent;transition:all .2s;}
.nav-link:hover{color:var(--text);background:var(--surface);border-color:var(--border);}
.nav-link.active{color:var(--accent);background:var(--accent-light);}
.theme-btn{width:36px;height:36px;border-radius:50%;background:var(--surface);border:1px solid var(--border);display:flex;align-items:center;justify-content:center;cursor:pointer;font-size:16px;transition:all .2s;}
.theme-btn:hover{border-color:var(--border-hover);}
.user-chip{display:flex;align-items:center;gap:8px;background:var(--surface);border:1px solid var(--border);border-radius:999px;padding:5px 14px 5px 8px;font-size:13px;font-weight:500;}
.avatar{width:24px;height:24px;border-radius:50%;background:var(--accent-light);color:var(--accent);display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;}
.logout-btn{font-size:12px;color:var(--muted);text-decoration:none;padding:4px 10px;border-radius:999px;border:1px solid var(--border);transition:all .2s;}
.logout-btn:hover{color:var(--danger);border-color:var(--danger);background:var(--danger-light);}
.card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);box-shadow:var(--shadow);transition:background .3s,border-color .3s;}
.field-label{font-size:12px;font-weight:500;color:var(--muted);margin-bottom:6px;display:block;letter-spacing:.04em;text-transform:uppercase;}
.field-input{width:100%;background:var(--surface2);border:1px solid var(--border);border-radius:var(--radius-sm);padding:12px 14px;font-family:'DM Mono',monospace;font-size:13.5px;color:var(--text);outline:none;transition:border-color .2s,box-shadow .2s;}
.field-input::placeholder{color:var(--muted);}
.field-input:focus{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-light);}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;border:none;border-radius:var(--radius-sm);font-family:'DM Sans',sans-serif;font-size:14px;font-weight:500;cursor:pointer;transition:all .2s;padding:12px 22px;}
.btn-primary{background:var(--accent);color:#fff;}
.btn-primary:hover{opacity:.88;}
.btn-primary:active{transform:scale(.97);}
.btn-outline{background:transparent;color:var(--text);border:1px solid var(--border);}
.btn-outline:hover{border-color:var(--border-hover);background:var(--surface2);}
.btn-full{width:100%;}
.flash{padding:12px 16px;border-radius:var(--radius-sm);font-size:13px;margin-bottom:16px;border:1px solid transparent;}
.flash-error{background:var(--danger-light);color:var(--danger);border-color:rgba(220,38,38,.2);}
.flash-success{background:var(--safe-light);color:var(--safe);border-color:rgba(5,150,105,.2);}
.divider{display:flex;align-items:center;gap:12px;margin:18px 0;}
.divider::before,.divider::after{content:'';flex:1;height:1px;background:var(--border);}
.divider span{font-size:12px;color:var(--muted);}
.result-banner{border-radius:var(--radius);padding:20px 22px;display:flex;align-items:center;gap:14px;margin-bottom:16px;border:1px solid transparent;}
.result-banner.phishing{background:var(--danger-light);border-color:rgba(220,38,38,.2);}
.result-banner.safe-result{background:var(--safe-light);border-color:rgba(5,150,105,.2);}
.result-icon{font-size:26px;flex-shrink:0;}
.result-label{font-family:'Syne',sans-serif;font-size:19px;font-weight:700;}
.result-banner.phishing .result-label{color:var(--danger);}
.result-banner.safe-result .result-label{color:var(--safe);}
.result-sub{font-size:13px;color:var(--muted);margin-top:3px;}
.confidence-pill{margin-left:auto;font-size:13px;font-weight:600;padding:6px 14px;border-radius:999px;font-family:'DM Mono',monospace;white-space:nowrap;}
.phishing .confidence-pill{background:var(--danger-light);color:var(--danger);border:1px solid rgba(220,38,38,.2);}
.safe-result .confidence-pill{background:var(--safe-light);color:var(--safe);border:1px solid rgba(5,150,105,.2);}
.section-title{font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.1em;color:var(--muted);margin-bottom:14px;}
.reason-list{display:flex;flex-direction:column;gap:7px;}
.reason-item{display:flex;align-items:flex-start;gap:10px;padding:10px 12px;border-radius:var(--radius-sm);font-size:13px;line-height:1.5;}
.reason-item.danger{background:var(--danger-light);color:var(--danger);}
.reason-item.warning{background:var(--warn-light);color:var(--warn);}
.reason-item.safe{background:var(--safe-light);color:var(--safe);}
.reason-icon{font-size:13px;margin-top:1px;flex-shrink:0;font-family:'DM Mono',monospace;font-weight:500;}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;}
@media(max-width:540px){.two-col{grid-template-columns:1fr;}.input-row{flex-direction:column;}}
.chart-wrap{position:relative;height:170px;display:flex;align-items:center;justify-content:center;}
.stats-row{display:flex;justify-content:space-around;margin-top:12px;padding-top:12px;border-top:1px solid var(--border);}
.stat{text-align:center;}
.stat-val{font-size:20px;font-weight:600;font-family:'DM Mono',monospace;}
.stat-lbl{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:.08em;margin-top:2px;}
.scanned-url{font-family:'DM Mono',monospace;font-size:12px;color:var(--muted);word-break:break-all;background:var(--surface2);padding:10px 14px;border-radius:var(--radius-sm);margin-bottom:14px;border:1px solid var(--border);}
.scanned-url span{color:var(--muted);font-size:10px;text-transform:uppercase;letter-spacing:.08em;display:block;margin-bottom:4px;}
@keyframes fadeUp{from{opacity:0;transform:translateY(10px);}to{opacity:1;transform:translateY(0);}}
.animate{animation:fadeUp .35s ease both;}
.d1{animation-delay:.05s;}.d2{animation-delay:.10s;}.d3{animation-delay:.15s;}.d4{animation-delay:.20s;}
</style>
"""

THEME_SCRIPT = """
<script>
(function(){
  var t=localStorage.getItem('pgTheme')||'dark';
  document.documentElement.setAttribute('data-theme',t);
})();
</script>
"""

TOGGLE_SCRIPT = """
<script>
function toggleTheme(){
  var cur=document.documentElement.getAttribute('data-theme');
  var next=cur==='dark'?'light':'dark';
  document.documentElement.setAttribute('data-theme',next);
  localStorage.setItem('pgTheme',next);
  document.querySelectorAll('.theme-btn').forEach(function(b){b.textContent=next==='dark'?'☀':'☾';});
}
document.addEventListener('DOMContentLoaded',function(){
  var t=localStorage.getItem('pgTheme')||'dark';
  document.querySelectorAll('.theme-btn').forEach(function(b){b.textContent=t==='dark'?'☀':'☾';});
});
</script>
"""

# ================================================================
#  LOGIN PAGE
# ================================================================
LOGIN_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PhishGuard — Sign In</title>
""" + BASE_STYLE + THEME_SCRIPT + """
<style>
body{display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:100vh;padding:24px;}
.auth-wrap{width:100%;max-width:400px;}
.auth-card{padding:38px 32px;}
.auth-header{text-align:center;margin-bottom:30px;}
.auth-logo{font-family:'Syne',sans-serif;font-size:24px;font-weight:700;color:var(--accent);margin-bottom:6px;}
.auth-sub{font-size:13px;color:var(--muted);}
.form-group{margin-bottom:16px;}
.theme-float{position:fixed;top:18px;right:18px;}
</style>
</head>
<body>
<div class="theme-float"><button class="theme-btn" onclick="toggleTheme()">☀</button></div>
<div class="auth-wrap animate">
  <div class="card auth-card">
    <div class="auth-header">
      <div class="auth-logo">🛡 PhishGuard AI</div>
      <div class="auth-sub">Detect · Explain · Protect</div>
    </div>
    {% if error %}<div class="flash flash-error">{{ error }}</div>{% endif %}
    {% if success %}<div class="flash flash-success">{{ success }}</div>{% endif %}
    <form method="POST" action="/login">
      <div class="form-group">
        <label class="field-label">Username</label>
        <input class="field-input" type="text" name="username" placeholder="your_username" required autocomplete="username">
      </div>
      <div class="form-group">
        <label class="field-label">Password</label>
        <input class="field-input" type="password" name="password" placeholder="••••••••" required autocomplete="current-password">
      </div>
      <button class="btn btn-primary btn-full" type="submit" style="margin-top:6px;">Sign In</button>
    </form>
    <div class="divider"><span>or</span></div>
    <a href="/guest" style="text-decoration:none;">
      <button class="btn btn-outline btn-full" type="button">Continue as Guest</button>
    </a>
    <div style="text-align:center;margin-top:22px;font-size:13px;color:var(--muted);">
      Don't have an account? <a href="/register" style="color:var(--accent);text-decoration:none;font-weight:500;">Create one</a>
    </div>
  </div>
</div>
""" + TOGGLE_SCRIPT + "</body></html>"

# ================================================================
#  REGISTER PAGE
# ================================================================
REGISTER_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PhishGuard — Register</title>
""" + BASE_STYLE + THEME_SCRIPT + """
<style>
body{display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:100vh;padding:24px;}
.auth-wrap{width:100%;max-width:400px;}
.auth-card{padding:38px 32px;}
.auth-header{text-align:center;margin-bottom:30px;}
.auth-logo{font-family:'Syne',sans-serif;font-size:24px;font-weight:700;color:var(--accent);margin-bottom:6px;}
.auth-sub{font-size:13px;color:var(--muted);}
.form-group{margin-bottom:16px;}
.theme-float{position:fixed;top:18px;right:18px;}
</style>
</head>
<body>
<div class="theme-float"><button class="theme-btn" onclick="toggleTheme()">☀</button></div>
<div class="auth-wrap animate">
  <div class="card auth-card">
    <div class="auth-header">
      <div class="auth-logo">🛡 PhishGuard AI</div>
      <div class="auth-sub">Create your free account</div>
    </div>
    {% if error %}<div class="flash flash-error">{{ error }}</div>{% endif %}
    <form method="POST" action="/register">
      <div class="form-group">
        <label class="field-label">Username</label>
        <input class="field-input" type="text" name="username" placeholder="your_username" required autocomplete="username">
      </div>
      <div class="form-group">
        <label class="field-label">Password</label>
        <input class="field-input" type="password" name="password" placeholder="Min. 6 characters" required autocomplete="new-password">
      </div>
      <div class="form-group">
        <label class="field-label">Confirm Password</label>
        <input class="field-input" type="password" name="confirm" placeholder="••••••••" required autocomplete="new-password">
      </div>
      <button class="btn btn-primary btn-full" type="submit" style="margin-top:6px;">Create Account</button>
    </form>
    <div style="text-align:center;margin-top:22px;font-size:13px;color:var(--muted);">
      Already have an account? <a href="/login" style="color:var(--accent);text-decoration:none;font-weight:500;">Sign in</a>
    </div>
  </div>
</div>
""" + TOGGLE_SCRIPT + "</body></html>"

# ================================================================
#  MAIN APP PAGE
# ================================================================
MAIN_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PhishGuard AI</title>
""" + BASE_STYLE + THEME_SCRIPT + """
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
.hero{text-align:center;padding:52px 0 40px;}
.hero-badge{display:inline-flex;align-items:center;gap:7px;background:var(--accent-light);color:var(--accent);border:1px solid rgba(37,99,235,.2);border-radius:999px;padding:5px 14px;font-size:12px;font-weight:500;letter-spacing:.04em;margin-bottom:20px;}
.hero h1{font-family:'Syne',sans-serif;font-size:40px;font-weight:700;letter-spacing:-1px;line-height:1.1;margin-bottom:14px;}
.hero h1 span{color:var(--accent);}
.hero p{font-size:15px;color:var(--muted);max-width:480px;margin:0 auto;line-height:1.7;}
.intro-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:32px 0 28px;}
@media(max-width:540px){.intro-grid{grid-template-columns:1fr;}}
.intro-card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:20px 18px;box-shadow:var(--shadow);}
.intro-icon{font-size:22px;margin-bottom:10px;}
.intro-title{font-family:'Syne',sans-serif;font-size:14px;font-weight:600;margin-bottom:6px;}
.intro-desc{font-size:12.5px;color:var(--muted);line-height:1.6;}
.how-title{font-family:'Syne',sans-serif;font-size:16px;font-weight:700;margin-bottom:16px;}
.steps{display:flex;flex-direction:column;gap:0;}
.step{display:flex;align-items:flex-start;gap:14px;padding:14px 0;border-bottom:1px solid var(--border);}
.step:last-child{border-bottom:none;}
.step-num{width:28px;height:28px;border-radius:50%;flex-shrink:0;background:var(--accent-light);color:var(--accent);display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:700;font-family:'DM Mono',monospace;margin-top:1px;}
.step-title{font-size:14px;font-weight:500;margin-bottom:3px;}
.step-desc{font-size:12.5px;color:var(--muted);line-height:1.6;}
.scan-label{font-family:'Syne',sans-serif;font-size:16px;font-weight:700;margin-bottom:14px;}
.scan-card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:24px;box-shadow:var(--shadow);}
.input-row{display:flex;gap:10px;}
.url-input{flex:1;background:var(--surface2);border:1px solid var(--border);border-radius:var(--radius-sm);padding:13px 16px;font-family:'DM Mono',monospace;font-size:13.5px;color:var(--text);outline:none;transition:border-color .2s,box-shadow .2s;}
.url-input::placeholder{color:var(--muted);}
.url-input:focus{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-light);}
.hint{margin-top:11px;font-size:12px;color:var(--muted);}
.guest-banner{background:var(--warn-light);border:1px solid rgba(217,119,6,.2);border-radius:var(--radius-sm);padding:10px 16px;font-size:13px;color:var(--warn);margin-bottom:18px;display:flex;align-items:center;gap:8px;}
</style>
</head>
<body>
<div class="page-wrap">

  <nav class="navbar">
    <a class="nav-brand" href="/home">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
      PhishGuard
    </a>
    <div class="nav-right">
      {% if user and user != 'guest' %}
        <div class="user-chip">
          <div class="avatar">{{ user[0].upper() }}</div>
          {{ user }}
        </div>
        <a class="logout-btn" href="/logout">Sign out</a>
      {% else %}
        <a class="nav-link" href="/login">Sign in</a>
        <a class="nav-link active" href="/register">Register</a>
      {% endif %}
      <button class="theme-btn" onclick="toggleTheme()">☀</button>
    </div>
  </nav>

  <div class="hero animate">
    <div class="hero-badge">🛡 AI-Powered URL Scanner</div>
    <h1>Is this URL <span>safe</span><br>or a phishing trap?</h1>
    <p>PhishGuard uses machine learning to instantly detect phishing URLs, explain the risk factors, and help you stay safe online.</p>
  </div>

  {% if user == 'guest' %}
  <div class="guest-banner animate d1">
    ⚡ You're browsing as a guest —
    <a href="/register" style="color:var(--warn);font-weight:500;">create a free account</a>
    to save your scan history.
  </div>
  {% endif %}

  <div class="intro-grid animate d1">
    <div class="intro-card">
      <div class="intro-icon">🤖</div>
      <div class="intro-title">ML Detection</div>
      <div class="intro-desc">A trained logistic regression model analyses URL patterns to detect phishing attempts in real time.</div>
    </div>
    <div class="intro-card">
      <div class="intro-icon">🔎</div>
      <div class="intro-title">Clear Explanations</div>
      <div class="intro-desc">Every result includes plain-language reasons — no jargon, just actionable insight.</div>
    </div>
    <div class="intro-card">
      <div class="intro-icon">📊</div>
      <div class="intro-title">Risk Visualisation</div>
      <div class="intro-desc">A confidence score and donut chart show exactly how certain the AI is about its verdict.</div>
    </div>
  </div>

  <div class="card animate d2" style="padding:22px 24px;margin-bottom:28px;">
    <div class="how-title">📖 How to use PhishGuard</div>
    <div class="steps">
      <div class="step">
        <div class="step-num">1</div>
        <div><div class="step-title">Copy a suspicious URL</div><div class="step-desc">Find any link you're unsure about — from an email, text message, or website.</div></div>
      </div>
      <div class="step">
        <div class="step-num">2</div>
        <div><div class="step-title">Paste it into the scanner below</div><div class="step-desc">Type or paste the full URL (including https://) into the input field.</div></div>
      </div>
      <div class="step">
        <div class="step-num">3</div>
        <div><div class="step-title">Click "Scan URL"</div><div class="step-desc">The AI model analyses the URL structure and patterns instantly.</div></div>
      </div>
      <div class="step">
        <div class="step-num">4</div>
        <div><div class="step-title">Read the result and explanation</div><div class="step-desc">You'll see a verdict (Safe / Phishing), a confidence score, and a list of specific risk signals detected.</div></div>
      </div>
    </div>
  </div>

  <div style="margin-bottom:28px;" class="animate d3">
    <div class="scan-label">🔍 Scan a URL</div>
    <div class="scan-card">
      <form method="POST">
        <div class="input-row">
          <input class="url-input" type="text" name="url"
            placeholder="https://example.com"
            value="{{ submitted_url or '' }}"
            required autocomplete="off" spellcheck="false">
          <button class="btn btn-primary" type="submit">Scan URL</button>
        </div>
        <p class="hint">Tip: Always include the full URL with http:// or https://</p>
      </form>
    </div>
  </div>

  {% if result %}
  <div class="scanned-url animate">
    <span>Analysed URL</span>{{ submitted_url }}
  </div>

  <div class="result-banner {{ 'phishing' if result == 'Phishing' else 'safe-result' }} animate d1">
    <div class="result-icon">{{ '🚨' if result == 'Phishing' else '✅' }}</div>
    <div>
      <div class="result-label">{{ result }} Website</div>
      <div class="result-sub">{{ 'This URL shows signs of a phishing attack. Do not proceed.' if result == 'Phishing' else 'No phishing indicators were detected in this URL.' }}</div>
    </div>
    <div class="confidence-pill">{{ confidence }}%</div>
  </div>

  <div class="two-col animate d2">
    <div class="card" style="padding:20px;">
      <p class="section-title">Risk Factors</p>
      <div class="reason-list">
        {% for r in reasons %}
        <div class="reason-item {{ r.type }}">
          <span class="reason-icon">{{ r.icon }}</span>
          <span>{{ r.text }}</span>
        </div>
        {% endfor %}
      </div>
    </div>
    <div class="card" style="padding:20px;">
      <p class="section-title">Risk Breakdown</p>
      <div class="chart-wrap"><canvas id="riskChart"></canvas></div>
      <div class="stats-row">
        <div class="stat">
          <div class="stat-val" style="color:{{ 'var(--danger)' if result == 'Phishing' else 'var(--safe)' }}">{{ confidence }}%</div>
          <div class="stat-lbl">{{ result }}</div>
        </div>
        <div class="stat">
          <div class="stat-val" style="color:var(--muted)">{{ (100 - confidence)|round(2) }}%</div>
          <div class="stat-lbl">{{ 'Safe' if result == 'Phishing' else 'Risk' }}</div>
        </div>
        <div class="stat">
          <div class="stat-val" style="color:var(--accent)">{{ reasons|length }}</div>
          <div class="stat-lbl">Signals</div>
        </div>
      </div>
    </div>
  </div>

  <script>
  (function(){
    var isPhishing={{ 'true' if result=='Phishing' else 'false' }};
    var conf={{ confidence }};
    var isDark=document.documentElement.getAttribute('data-theme')==='dark';
    new Chart(document.getElementById('riskChart').getContext('2d'),{
      type:'doughnut',
      data:{
        labels:[isPhishing?'Phishing':'Safe',isPhishing?'Safe':'Risk'],
        datasets:[{
          data:[conf,100-conf],
          backgroundColor:[
            isPhishing?'rgba(220,38,38,0.75)':'rgba(5,150,105,0.75)',
            isDark?'rgba(255,255,255,0.07)':'rgba(0,0,0,0.06)'
          ],
          borderColor:['transparent','transparent'],
          borderWidth:0,hoverOffset:4
        }]
      },
      options:{
        cutout:'74%',
        plugins:{
          legend:{display:false},
          tooltip:{
            backgroundColor:isDark?'#0e1520':'#ffffff',
            borderColor:isDark?'rgba(255,255,255,0.1)':'rgba(0,0,0,0.1)',
            borderWidth:1,
            titleColor:isDark?'#e8edf5':'#0f1623',
            bodyColor:'#6b7a99',padding:10,
            callbacks:{label:function(c){return ' '+c.parsed+'%';}}
          }
        }
      }
    });
    if('speechSynthesis' in window){
      var m=new SpeechSynthesisUtterance(isPhishing?'Warning! Phishing website detected. Do not proceed.':'This website appears to be safe.');
      m.rate=0.95;
      window.speechSynthesis.speak(m);
    }
  })();
  </script>
  {% endif %}

</div>
""" + TOGGLE_SCRIPT + "</body></html>"

# ================================================================
#  ROUTES
# ================================================================
@app.route("/")
def index():
    if "user" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("home"))

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    success = request.args.get("success")
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        if username in users and users[username]["password"] == password:
            session["user"] = username
            return redirect(url_for("home"))
        else:
            error = "Invalid username or password."
    return render_template_string(LOGIN_HTML, error=error, success=success)

@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        confirm  = request.form["confirm"]
        if not username or not password:
            error = "Username and password cannot be empty."
        elif username in users:
            error = "That username is already taken. Please choose another."
        elif password != confirm:
            error = "Passwords do not match."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        else:
            users[username] = {"password": password, "scans": []}
            return redirect(url_for("login") + "?success=Account+created!+Please+sign+in.")
    return render_template_string(REGISTER_HTML, error=error)

@app.route("/guest")
def guest():
    session["user"] = "guest"
    return redirect(url_for("home"))

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))

@app.route("/home", methods=["GET", "POST"])
def home():
    if "user" not in session:
        return redirect(url_for("login"))
    user = session["user"]
    result = ""
    confidence = ""
    reasons = []
    submitted_url = ""

    if request.method == "POST":
        submitted_url = request.form["url"]
        result, confidence = predict_url(submitted_url)
        reasons = explain_url(submitted_url)
        if user != "guest" and user in users:
            users[user]["scans"].append({
                "url": submitted_url,
                "result": result,
                "confidence": confidence
            })

    return render_template_string(
        MAIN_HTML,
        result=result, confidence=confidence,
        reasons=reasons, submitted_url=submitted_url,
        user=user
    )

if __name__ == "__main__":
    app.run(debug=True)