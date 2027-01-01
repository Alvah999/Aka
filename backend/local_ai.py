"""Local-only Ollama transport. No cloud credentials or fallback."""
import json, os, urllib.request
class Unavailable(Exception): pass
class Draft(str):
    """Model text. complete is False when it still hit the length limit after one continuation."""
    complete=True
KEEP_LOADED="30m"   # Loading a model is slow. Keep it ready between steps and owner approvals.
CONTEXT=8192
DRAFT_TOKENS=1024
def is_local(entry):
    """Ollama lists cloud models next to local ones. They run on remote servers, so refuse them."""
    name=entry.get("name")
    if not isinstance(name,str) or ":" not in name:return False
    tag=name.rsplit(":",1)[1].lower()
    return tag!="cloud" and not tag.endswith("-cloud") and not entry.get("remote_host") and not entry.get("remote_model")
class LocalOnly:
    def __init__(self):
        self.url="http://ollama:11434" if os.getenv("AKA_OLLAMA_NETWORK")=="compose" else "http://127.0.0.1:11434"
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    def request(self,path,body=None):
        try:
            req=urllib.request.Request(self.url+path,data=json.dumps(body).encode() if body is not None else None,headers={"Content-Type":"application/json"})
            with self.opener.open(req,timeout=300) as r:
                return json.loads(r.read(2_000_000))
        except (OSError,ValueError) as e: raise Unavailable("Local Ollama unavailable") from e
    def models(self):
        return [m["name"] for m in self.request("/api/tags").get("models",[]) if is_local(m)]
    def chat(self,model,messages,tokens,**extra):
        options={"num_predict":tokens,"num_ctx":CONTEXT,**extra.pop("options",{})}
        result=self.request("/api/chat",{"model":model,"stream":False,"keep_alive":KEEP_LOADED,"messages":messages,"options":options,**extra})
        content=(result.get("message") or {}).get("content")
        if result.get("done") is not True or not isinstance(content,str) or not content.strip():
            raise Unavailable("Incomplete response")
        return content,result.get("done_reason")=="length"
    def structured(self, instructions, data, schema, tokens):
        model = os.getenv("AKA_LOCAL_MODEL","")
        if not model or model not in self.models():
            raise Unavailable("Approved local model not installed")
        messages=[{"role":"system","content":instructions},
                  {"role":"user","content":json.dumps(data,ensure_ascii=False)}]
        # Text cut at the limit is broken JSON. Try once more with room to finish.
        for attempt in (1,2):
            content,cut=self.chat(model,messages,tokens*attempt,format=schema,options={"temperature":0 if attempt==1 else .2})
            try:value=json.loads(content)
            except ValueError:value=None
            if isinstance(value,dict) and not cut:return value
        raise Unavailable("Invalid response")
    def generate(self,model,instructions,context):
        allowed=os.getenv("AKA_LOCAL_MODEL","")
        if not allowed or model!=allowed or model not in self.models(): raise Unavailable("Approved local model not installed")
        messages=[{"role":"system","content":instructions},{"role":"user","content":context[-24000:]}]
        text,cut=self.chat(model,messages,DRAFT_TOKENS)
        if cut:
            more,cut=self.chat(model,messages+[{"role":"assistant","content":text},
                {"role":"user","content":"Таслагдсан газраасаа шууд үргэлжлүүлж дуусга. Өмнөх хэсгийг бүү давт."}],DRAFT_TOKENS)
            text+=more
        draft=Draft(text)
        draft.complete=not cut
        return draft
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
