"""Desktop-only OAuth. Store credentials in the OS keyring, never in the repo."""
import sys

SCOPES = {
    "gmail":["https://www.googleapis.com/auth/gmail.modify"],
    "youtube":["https://www.googleapis.com/auth/youtube.upload","https://www.googleapis.com/auth/youtube.readonly"]
}

def credential(service):
    import keyring
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    raw=keyring.get_password("AKA-OS",service)
    if not raw:
        raise RuntimeError("Sign in first")
    creds=Credentials.from_authorized_user_info(__import__("json").loads(raw))
    if not creds.valid:
        creds.refresh(Request())
        keyring.set_password("AKA-OS",service,creds.to_json())
    return creds.token

if __name__=="__main__":
    import keyring
    from google_auth_oauthlib.flow import InstalledAppFlow
    if len(sys.argv)!=3 or sys.argv[1] not in SCOPES:
        raise SystemExit("python connect.py gmail|youtube PATH_TO_DESKTOP_CLIENT_JSON")
    service=sys.argv[1]
    flow=InstalledAppFlow.from_client_secrets_file(sys.argv[2],SCOPES[service])
    creds=flow.run_local_server(host="127.0.0.1",port=0,prompt="consent",access_type="offline")
    if not creds.refresh_token or not creds.has_scopes(SCOPES[service]):
        raise SystemExit("Required access missing")
    keyring.set_password("AKA-OS",service,creds.to_json())
    print("Connected",service)
