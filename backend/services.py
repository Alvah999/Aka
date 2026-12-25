"""Network boundaries for owner-approved actions. No agent-controlled URLs."""
import base64,os,re
from email.message import EmailMessage
from email.utils import parseaddr
from urllib.parse import urlsplit
import httpx
from connect import credential

GMAIL="https://gmail.googleapis.com/gmail/v1/users/me/"
YT="https://www.googleapis.com/youtube/v3/"
TT="https://open.tiktokapis.com/v2/"
def enabled():
    return os.getenv("AKA_EXECUTION_MODE")=="local" and os.getenv("AKA_PERSONAL_LIVE")=="1"

def api(service,method,url,**kw):
    if not enabled():
        raise RuntimeError("Live mode disabled")
    if service=="tiktok":
        import keyring
        token=os.getenv("AKA_TIKTOK_TOKEN") or keyring.get_password("AKA-OS","tiktok")
        if not token:raise RuntimeError("Connect TikTok")
    else:
        token=credential(service)
    headers=kw.pop("headers",{})
    headers["Authorization"]="Bearer "+token
    response=httpx.request(method,url,headers=headers,timeout=90,trust_env=False,**kw)
    response.raise_for_status()
    return response

def identity(service):
    if service=="youtube":
        data=api(service,"GET",YT+"channels",params={"part":"snippet","mine":"true"}).json()["items"][0]
        return data["id"],data["snippet"]["title"]
    if service=="tiktok":
        info=api(service,"GET",TT+"user/info/",params={"fields":"open_id,display_name"}).json()["data"]["user"]
        return info["open_id"],info["display_name"]
    if service=="gmail":
        address=api(service,"GET",GMAIL+"profile").json()["emailAddress"]
        return address,address
    return "manual","Instagram Personal"

def deliver(post,media):
    service=post["platform"]
    if service=="instagram":
        return "manual",""
    if not enabled() or identity(service)[0]!=post["account"]:
        return "check_account",""
    size=len(media)
    if service=="youtube":
        data={"snippet":{"title":post["title"],"description":post["caption"]},
              "status":{"privacyStatus":post["visibility"],"selfDeclaredMadeForKids":bool(post["kids"])}}
        session=api(service,"POST","https://www.googleapis.com/upload/youtube/v3/videos",
            params={"uploadType":"resumable","part":"snippet,status"},
            headers={"X-Upload-Content-Type":"video/mp4","X-Upload-Content-Length":str(size)},json=data)
        url=session.headers["location"]
        if urlsplit(url).scheme!="https" or urlsplit(url).hostname not in ("www.googleapis.com","youtube.googleapis.com"):
            raise ValueError("Invalid upload host")
        result=api(service,"PUT",url,headers={"Content-Type":"video/mp4"},content=media).json()
        return "uploaded_"+result["status"]["privacyStatus"],result["id"]
    if service!="tiktok":
        raise ValueError("Unknown destination")
    data=api("tiktok","POST",TT+"post/publish/inbox/video/init/",
             json={"source_info":{"source":"FILE_UPLOAD","video_size":size,"chunk_size":size,"total_chunk_count":1}}).json()["data"]
    url=data["upload_url"]
    if urlsplit(url).scheme!="https" or not (urlsplit(url).hostname or "").endswith(".tiktokapis.com"):
        raise ValueError("Invalid TikTok host")
    httpx.put(url,content=media,headers={"Content-Type":"video/mp4","Content-Range":f"bytes 0-{size-1}/{size}"},timeout=120,trust_env=False).raise_for_status()
    return "draft_uploaded",data["publish_id"]

def inbox():
    items=api("gmail","GET",GMAIL+"messages",params={"labelIds":"INBOX","maxResults":10}).json()
    return [message(m["id"]) for m in items.get("messages",[])]

def message(mid):
    if not re.fullmatch("[a-f0-9]+",mid):
        raise ValueError("Invalid ID")
    m=api("gmail","GET",GMAIL+"messages/"+mid,params={"format":"full","fields":"id,threadId,snippet,payload(headers)"}).json()
    h={i["name"].lower():i["value"] for i in m["payload"]["headers"]}
    return dict(id=mid,thread=m["threadId"],subject=h.get("subject",""),sender=h.get("from",""),
                to=parseaddr(h.get("reply-to") or h.get("from",""))[1],
                ref=h.get("message-id",""),snippet=m.get("snippet",""))

def mail_action(m,action,body):
    if action=="archive":
        api("gmail","POST",GMAIL+"messages/"+m["id"]+"/modify",json={"removeLabelIds":["INBOX"]})
        return
    if action!="reply" or not body.strip() or not re.fullmatch(r"[^@\s,;<>]+@[^@\s,;<>]+",m["to"]):
        raise ValueError("Invalid reply")
    mail=EmailMessage()
    mail["To"]=m["to"]
    mail["Subject"]=m["subject"] if m["subject"].lower().startswith("re:") else "Re: "+m["subject"]
    if m["ref"]:
        mail["References"]=mail["In-Reply-To"]=m["ref"]
    mail.set_content(body)
    api("gmail","POST",GMAIL+"messages/send",json={"threadId":m["thread"],"raw":base64.urlsafe_b64encode(mail.as_bytes()).decode()})
