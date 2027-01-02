import os
import sys
import pickle
import webbrowser
from google_auth_oauthlib.flow import InstalledAppFlow

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

CLIENT_SECRETS_FILE = "client_secret.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
TOKEN_PATH = "youtube_token.pickle"

flow = InstalledAppFlow.from_client_secrets_file(
    CLIENT_SECRETS_FILE,
    scopes=SCOPES
)

print("\nStarting local server on http://localhost:8090 ...", flush=True)
creds = flow.run_local_server(port=8090, prompt="consent", open_browser=True)

with open(TOKEN_PATH, "wb") as token:
    pickle.dump(creds, token)

print("\n🎉 SUCCESS! Token saved to youtube_token.pickle", flush=True)
print("YouTube Data API is now permanently authenticated!", flush=True)
