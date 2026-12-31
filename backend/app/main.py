from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from app.core.config import settings
from app.api.routes import router

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Student opportunity discovery and messaging API"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(router, prefix=settings.api_v1_prefix)

@app.get("/health")
def health():
    return {"status": "ok", "service": "opportunudge-api"}


# Change this to the email where users can reach you.
CONTACT_EMAIL = "lavisha1207@gmail.com"


def page(title: str, body: str) -> str:
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>body{{font-family:sans-serif;max-width:680px;margin:auto;padding:24px;line-height:1.6}}</style></head>
<body><h1>{title}</h1>{body}
<p>Contact: {CONTACT_EMAIL}</p>
<p><a href="/">Home</a> | <a href="/privacy">Privacy Policy</a> | <a href="/terms">Terms of Service</a></p>
</body></html>"""


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home():
    return page("Opportunudge", """<p>Opportunudge is a student project that finds internships,
hackathons, scholarships and other opportunities in your WhatsApp notifications, and can add
their deadlines to your Google Calendar.</p>""")


@app.get("/privacy", response_class=HTMLResponse, include_in_schema=False)
def privacy():
    return page("Privacy Policy", """<p>Last updated: 31 December 2026</p>
<h2>What we collect</h2>
<ul><li>Your name, email and a hashed password.</li>
<li>With Android Notification Access on, the app sends WhatsApp notification titles and text to
our server to check for opportunities. Messages not detected as opportunities are not stored.
Detected ones are stored, and detection can sometimes pick up an ordinary message.</li>
<li>Your saved opportunities, reminders and settings.</li>
<li>If you connect Google Calendar, an encrypted token that lets us add events.</li></ul>
<h2>Google user data</h2>
<p>We use Google Calendar access only to add opportunity deadlines when you ask. We do not sell
this data, use it for advertising or share it for any other purpose. Our use of information
received from Google APIs follows the
<a href="https://developers.google.com/terms/api-services-user-data-policy">Google API Services
User Data Policy</a>, including the Limited Use requirements.</p>
<h2>Where it is stored</h2>
<p>The service is hosted on Vercel and the database on Neon. The developer can access the
database. We do not sell your data.</p>
<h2>Your choices</h2>
<p>You can turn off Notification Access at any time, and remove calendar access in your Google
Account settings. To have your account and data deleted, contact us.</p>""")


@app.get("/terms", response_class=HTMLResponse, include_in_schema=False)
def terms():
    return page("Terms of Service", """<p>Last updated: 31 December 2026</p>
<ul><li>Opportunudge is a free student project, provided as is, without guarantees.</li>
<li>It may miss or misread opportunities and deadlines. Always check the original source.</li>
<li>Check links before opening them or sharing personal details.</li>
<li>Use the app only with your own account and phone, and do not misuse the service.</li>
<li>The service may change or stop at any time.</li></ul>""")
